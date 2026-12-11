import hashlib
import json
import secrets
from dataclasses import dataclass
from datetime import UTC, timedelta

from fastapi import HTTPException
from sqlalchemy import select

from . import models as m
from . import policy


@dataclass(frozen=True)
class Actor:
    workspace_id: str
    actor_id: str
    role: str
    name: str


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def utc(value):
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def date_string(value):
    return utc(value).isoformat() if value is not None else None


def require_reviewer(actor):
    if actor.role != "REVIEWER":
        raise HTTPException(403, "A human reviewer is required.")


def authenticate_connector(db, raw_token, scope):
    credential = db.scalar(select(m.Connector).where(m.Connector.token_hash == digest(raw_token), m.Connector.is_active.is_(True)))
    if not credential or (credential.expires_at and utc(credential.expires_at) <= m.now()):
        raise HTTPException(401, "Invalid connector credential.")
    if scope not in credential.scopes:
        raise HTTPException(403, "The connector lacks the required scope.")
    credential.last_used_at = m.now()
    return Actor(credential.workspace_id, credential.id, "MCP_CONNECTOR", "Claude connector")


def owned(db, actor, model, record_id, lock=False):
    query = select(model).where(model.workspace_id == actor.workspace_id, model.id == record_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    record = db.scalar(query)
    if record is None:
        raise HTTPException(404, "Record not found.")
    return record


def log(db, actor, action, entity_type, entity_id, detail):
    db.add(m.Audit(workspace_id=actor.workspace_id, actor=actor.name, actor_type=actor.role,
                   actor_id=actor.actor_id, action=action, entity_type=entity_type, entity_id=entity_id, detail=detail))


def current_passport(db, actor, vendor_id):
    passport = db.scalar(select(m.Passport).where(m.Passport.workspace_id == actor.workspace_id,
                        m.Passport.vendor_id == vendor_id).order_by(m.Passport.version.desc()).limit(1))
    if passport is None:
        raise HTTPException(404, "Passport not found.")
    return passport


def passport_view(p):
    return dict(id=p.id, vendor_id=p.vendor_id, version=p.version, approved_scope=p.approved_scope,
                approved_at=date_string(p.approved_at), approved_by=p.approved_by,
                expires_at=p.expires_at.isoformat(), policy_version=p.policy_version,
                mandatory_evidence=list(policy.MANDATORY), evidence_snapshot=p.evidence_snapshot)


def get_passport(db, actor, vendor_id):
    return passport_view(current_passport(db, actor, vendor_id))


def vendor_evidence(db, actor, vendor_id):
    return db.scalars(select(m.Evidence).where(m.Evidence.workspace_id == actor.workspace_id,
                      m.Evidence.vendor_id == vendor_id).order_by(m.Evidence.title)).all()


def evidence_view(item, vendor_name):
    return dict(id=item.id, vendor_id=item.vendor_id, vendor_name=vendor_name, evidence_type=item.evidence_type,
                title=item.title, reference=item.reference, issued_at=item.issued_at.isoformat(),
                expires_at=item.expires_at.isoformat(), status=policy.evidence_status(item),
                review_status=item.review_status, reviewed_by=item.reviewed_by, revision=item.revision,
                reviewed_at=date_string(item.reviewed_at), mandatory=item.evidence_type in policy.MANDATORY)


def vendor_clearance(db, actor, vendor_id):
    p = current_passport(db, actor, vendor_id)
    evidence = vendor_evidence(db, actor, vendor_id)
    result = policy.evaluate(p.approved_scope, p.approved_scope, evidence, p.expires_at)
    outcome = result["clearance"]
    requirements = [r["explanation"] for r in result["findings"]]
    if outcome == "ELIGIBLE_FOR_APPROVAL":
        if policy.evidence_basis(evidence) == p.evidence_snapshot:
            outcome = "CLEARED"
        else:
            outcome = "REVIEW_REQUIRED"
            requirements.append("Evidence supporting the passport has changed. A reviewer must reauthorize this scope.")
    return dict(vendor_id=vendor_id, clearance=outcome, passport_version=p.version,
                requirements=requirements, evaluated_at=date_string(m.now()))


def vendor_view(db, actor, vendor):
    p = current_passport(db, actor, vendor.id)
    return dict(id=vendor.id, name=vendor.name, category=vendor.category, owner=vendor.owner,
                currency=vendor.currency, description=vendor.description, vendor_code=vendor.vendor_code,
                passport_version=p.version, expires_at=p.expires_at.isoformat(),
                annual_spend_minor=p.approved_scope["annual_spend_minor"],
                clearance=vendor_clearance(db, actor, vendor.id)["clearance"])


def list_vendors(db, actor, search="", limit=50, offset=0):
    query = select(m.Vendor).where(m.Vendor.workspace_id == actor.workspace_id)
    if search:
        query = query.where(m.Vendor.name.icontains(search, autoescape=True))
    return [vendor_view(db, actor, v) for v in db.scalars(query.order_by(m.Vendor.name).limit(min(100,limit)).offset(offset))]


def code(prefix):
    return prefix + "-" + secrets.token_hex(4).upper()


def create_vendor(db, actor, body):
    require_reviewer(actor)
    scope = body.scope.model_dump()
    errors = policy.evaluate(scope, scope, [], policy.today())["diff"]
    if any(row["severity"] == "BLOCKING" for row in errors):
        raise HTTPException(422, "Initial scope must have confirmed values within organizational limits.")
    vendor = m.Vendor(workspace_id=actor.workspace_id, vendor_code=code("VN"), **body.model_dump(exclude={"scope"}))
    db.add(vendor)
    db.flush()
    p = m.Passport(workspace_id=actor.workspace_id, vendor_id=vendor.id, version=1, approved_scope=scope,
                   approved_by=actor.name, expires_at=policy.today()+timedelta(days=365), evidence_snapshot={})
    db.add(p)
    log(db, actor, "Vendor registered", "vendor", vendor.id, vendor.name + " · Trust Passport v1")
    db.flush()
    return vendor


def evaluate_request(db, actor, record):
    p = owned(db, actor, m.Passport, record.base_passport_id)
    latest = current_passport(db, actor, record.vendor_id)
    evidence = vendor_evidence(db, actor, record.vendor_id)
    return policy.evaluate(p.approved_scope, record.proposed_scope, evidence, p.expires_at, latest.id != p.id)


def get_request(db, actor, request_id):
    record = owned(db, actor, m.ChangeRequest, request_id)
    vendor = owned(db, actor, m.Vendor, record.vendor_id)
    p = owned(db, actor, m.Passport, record.base_passport_id)
    decision = db.scalar(select(m.Decision).where(m.Decision.request_id == record.id,
                                                 m.Decision.workspace_id == actor.workspace_id))
    if decision:
        result = dict(decision.evaluation_snapshot)
        if decision.decision == "REJECTED":
            result["clearance"] = "HOLD"
        else:
            issued = db.scalar(select(m.Passport.version).where(m.Passport.approval_id == decision.id))
            effective = vendor_clearance(db, actor, vendor.id)
            result["clearance"] = effective["clearance"] if effective["passport_version"] == issued else "REVIEW_REQUIRED"
    else:
        result = evaluate_request(db, actor, record)
    return dict(id=record.id, request_code=record.request_code, vendor_id=vendor.id, vendor_name=vendor.name,
                title=record.title, description=record.description, source=record.source, revision=record.revision,
                workflow_status=record.workflow_status, base_version=p.version, approved_scope=p.approved_scope,
                proposed_scope=record.proposed_scope, evaluation=result, created_at=date_string(record.created_at),
                updated_at=date_string(record.updated_at),
                decision=None if not decision else dict(reason=decision.reason, decision=decision.decision,
                    request_revision=decision.request_revision, created_at=date_string(decision.created_at)))


def submit_request(db, actor, body):
    if actor.role not in {"MCP_CONNECTOR", "REVIEWER"}:
        raise HTTPException(403, "Request creation is restricted.")
    vendor = owned(db, actor, m.Vendor, body.vendor_id, lock=True)
    source = "CLAUDE_MCP" if actor.role == "MCP_CONNECTOR" else "HUMAN"
    fingerprint = digest(json.dumps(body.model_dump(exclude_unset=True), sort_keys=True))
    if body.idempotency_key:
        existing = db.scalar(select(m.ChangeRequest).where(m.ChangeRequest.workspace_id == actor.workspace_id,
                m.ChangeRequest.source == source, m.ChangeRequest.idempotency_key == body.idempotency_key))
        if existing:
            if existing.input_hash != fingerprint:
                raise HTTPException(409, "This idempotency key was used for different input.")
            return get_request(db, actor, existing.id)
    p = current_passport(db, actor, vendor.id)
    if p.version != body.base_version:
        raise HTTPException(409, "The passport changed. Retrieve its current version.")
    scope = {**p.approved_scope, **body.proposed_scope.model_dump(exclude_unset=True)}
    record = m.ChangeRequest(workspace_id=actor.workspace_id, vendor_id=vendor.id, request_code=code("CR"),
             base_passport_id=p.id, source=source, source_reference=body.source_reference, title=body.title,
             description=body.description, proposed_scope=scope, workflow_status="PENDING_REVIEW",
             idempotency_key=body.idempotency_key, input_hash=fingerprint)
    db.add(record)
    db.flush()
    log(db, actor, "Change requested", "request", record.id, record.title + " · " + vendor.name)
    return get_request(db, actor, record.id)


def mutable_request(db, actor, request_id, revision):
    require_reviewer(actor)
    record = owned(db, actor, m.ChangeRequest, request_id)
    owned(db, actor, m.Vendor, record.vendor_id, lock=True)
    record = owned(db, actor, m.ChangeRequest, request_id, lock=True)
    if record.workflow_status != "PENDING_REVIEW" or record.revision != revision:
        raise HTTPException(409, "This request has changed or already has a decision. Refresh before continuing.")
    return record


def edit_request(db, actor, request_id, body):
    record = mutable_request(db, actor, request_id, body.revision)
    record.proposed_scope = {**record.proposed_scope, **body.proposed_scope.model_dump(exclude_unset=True)}
    if body.title:
        record.title = body.title
    if body.description:
        record.description = body.description
    record.revision += 1
    log(db, actor, "Request revised", "request", record.id, record.title + f" · revision {record.revision}")
    db.flush()
    return get_request(db, actor, record.id)


def decide(db, actor, request_id, body, decision):
    record = mutable_request(db, actor, request_id, body.revision)
    result = evaluate_request(db, actor, record)
    if decision == "APPROVED":
        if result["blocking_count"]:
            raise HTTPException(409, "Resolve blocking findings before approval.")
        if result["review_count"] and not body.confirm_reviews:
            raise HTTPException(409, "Confirm the required reviews before approval.")
    basis = policy.evidence_basis(vendor_evidence(db, actor, record.vendor_id))
    previous = current_passport(db, actor, record.vendor_id)
    event = m.Decision(workspace_id=actor.workspace_id, request_id=record.id, request_revision=record.revision,
                       reviewed_passport_id=record.base_passport_id, decision=decision, reason=body.reason,
                       evaluation_snapshot=result, evidence_snapshot=basis, reviewer_id=actor.actor_id)
    db.add(event)
    db.flush()
    if decision == "APPROVED":
        db.add(m.Passport(workspace_id=actor.workspace_id, vendor_id=record.vendor_id, version=previous.version+1,
                          approved_scope=record.proposed_scope, approved_by=actor.name, approval_id=event.id,
                          evidence_snapshot=basis, expires_at=policy.today()+timedelta(days=365)))
    record.workflow_status = decision
    log(db, actor, "Request " + decision.lower(), "request", record.id, record.title + " · " + body.reason)
    db.flush()
    return get_request(db, actor, record.id)
