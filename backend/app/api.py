"""Browser API. All mutations are scoped to one server-managed session."""
import os
import secrets
from collections import Counter, OrderedDict
from datetime import timedelta
from threading import Lock
from time import monotonic
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy import delete, func, select

from . import db as database, models as m, schemas as s, services as svc, policy

router = APIRouter(prefix="/api/v1")
passwords = PasswordHasher()
dummy_hash = passwords.hash(secrets.token_urlsafe(32))
_attempts = OrderedDict()
_rate_lock = Lock()


def transaction():
    with database.SessionLocal.begin() as session:
        yield session


DB = Annotated[object, Depends(transaction, scope="function")]


def identity(request: Request, db: DB):
    token = request.cookies.get("trustgate_session", "")
    login = db.get(m.LoginSession, svc.digest(token)) if token and len(token) < 128 else None
    user = db.get(m.User, login.user_id) if login and svc.utc(login.expires_at) > m.now() else None
    if not user or not user.is_active:
        raise HTTPException(401, "Please sign in.")
    return svc.Actor(user.workspace_id, user.id, user.role, user.email)


Actor = Annotated[svc.Actor, Depends(identity, scope="function")]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=100000)]


def public_user(db, actor):
    return dict(id=actor.actor_id, email=actor.name, role=actor.role, workspace=db.get(m.Workspace, actor.workspace_id).name)


@router.post("/auth/login")
def login(body: s.Login, req: Request, response: Response, db: DB):
    ip = req.client.host if req.client else "local"
    with _rate_lock:
        now = monotonic()
        entries = [t for t in _attempts.pop(ip, []) if t > now-60]
        if len(entries) >= 12:
            _attempts[ip] = entries
            raise HTTPException(429, "Too many attempts. Try again in a minute.")
        _attempts[ip] = entries + [now]
        if len(_attempts) > 4096:
            _attempts.popitem(last=False)
    user = db.scalar(select(m.User).where(m.User.email == body.email.lower()))
    try:
        passwords.verify(user.password_hash if user else dummy_hash, body.password)
    except VerificationError:
        raise HTTPException(401, "Email or password is incorrect.")
    if not user or not user.is_active:
        raise HTTPException(401, "Email or password is incorrect.")
    token = secrets.token_urlsafe(48)
    db.add(m.LoginSession(id=svc.digest(token), user_id=user.id, expires_at=m.now()+timedelta(hours=8)))
    response.set_cookie("trustgate_session", token, max_age=8*3600, path="/api/v1", httponly=True,
                        secure=database.PRODUCTION or os.getenv("SESSION_COOKIE_SECURE", "false").lower()=="true", samesite="strict")
    return public_user(db, svc.Actor(user.workspace_id, user.id, user.role, user.email))


@router.post("/auth/logout")
def logout(req: Request, response: Response, actor: Actor, db: DB):
    row = db.get(m.LoginSession, svc.digest(req.cookies["trustgate_session"]))
    if row:
        db.delete(row)
    response.delete_cookie("trustgate_session", path="/api/v1")
    return {"signed_out": True}


@router.get("/auth/me")
def me(actor: Actor, db: DB):
    return public_user(db, actor)


@router.post("/auth/change-password")
def change_password(body: s.PasswordChange, req: Request, actor: Actor, db: DB):
    user = db.scalar(select(m.User).where(m.User.id == actor.actor_id, m.User.workspace_id == actor.workspace_id).with_for_update())
    if not user or not user.is_active:
        raise HTTPException(401, "Please sign in.")
    try:
        passwords.verify(user.password_hash, body.current_password)
    except VerificationError:
        raise HTTPException(401, "Current password is incorrect.")
    user.password_hash = passwords.hash(body.new_password)
    current_token = req.cookies.get("trustgate_session", "")
    current_digest = svc.digest(current_token) if current_token else ""
    db.execute(delete(m.LoginSession).where(m.LoginSession.user_id == user.id, m.LoginSession.id != current_digest))
    svc.log(db, actor, "Password changed", "user", user.id, user.email)
    return {"password_changed": True}


def user_view(user: m.User):
    return dict(id=user.id, email=user.email, role=user.role, is_active=user.is_active)


@router.get("/users")
def users(actor: Actor, db: DB, limit: Limit=50, offset: Offset=0):
    svc.require_reviewer(actor)
    query = select(m.User).where(m.User.workspace_id == actor.workspace_id).order_by(m.User.email).limit(limit).offset(offset)
    return [user_view(u) for u in db.scalars(query)]


@router.post("/users", status_code=201)
def create_user(body: s.UserCreate, actor: Actor, db: DB):
    svc.require_reviewer(actor)
    if db.scalar(select(m.User.id).where(m.User.email == body.email)):
        raise HTTPException(409, "A user with this email already exists.")
    user = m.User(workspace_id=actor.workspace_id, email=body.email,
                  password_hash=passwords.hash(body.password), role=body.role, is_active=True)
    db.add(user)
    db.flush()
    svc.log(db, actor, "User added", "user", user.id, f"{user.email} · {user.role}")
    return user_view(user)


@router.patch("/users/{user_id}")
def update_user(user_id: str, body: s.UserUpdate, actor: Actor, db: DB):
    svc.require_reviewer(actor)
    user = svc.owned(db, actor, m.User, user_id, lock=True)
    next_role = body.role if body.role is not None else user.role
    next_active = body.is_active if body.is_active is not None else user.is_active
    if user.id == actor.actor_id and (not next_active or next_role != "REVIEWER"):
        raise HTTPException(409, "You cannot deactivate or demote your own active reviewer account.")
    if user.role == "REVIEWER" and user.is_active and (next_role != "REVIEWER" or not next_active):
        others = db.scalar(select(func.count(m.User.id)).where(
            m.User.workspace_id == actor.workspace_id, m.User.id != user.id,
            m.User.role == "REVIEWER", m.User.is_active.is_(True),
        ))
        if not others:
            raise HTTPException(409, "At least one active reviewer is required in the workspace.")
    user.role = next_role
    user.is_active = next_active
    if not user.is_active:
        db.execute(delete(m.LoginSession).where(m.LoginSession.user_id == user.id))
    svc.log(db, actor, "User updated", "user", user.id,
            f"{user.email} · {user.role} · {'active' if user.is_active else 'inactive'}")
    db.flush()
    return user_view(user)


@router.get("/vendors")
def vendors(actor: Actor, db: DB, search: str = Query("", max_length=120), limit: Limit=50, offset: Offset=0):
    return svc.list_vendors(db, actor, search, limit, offset)


@router.post("/vendors", status_code=201)
def add_vendor(body: s.VendorCreate, actor: Actor, db: DB):
    return svc.vendor_view(db, actor, svc.create_vendor(db, actor, body))


@router.get("/vendors/{vendor_id}")
def vendor(vendor_id: str, actor: Actor, db: DB):
    return svc.vendor_view(db, actor, svc.owned(db, actor, m.Vendor, vendor_id))


@router.patch("/vendors/{vendor_id}")
def edit_vendor(vendor_id: str, body: s.MetadataPatch, actor: Actor, db: DB):
    svc.require_reviewer(actor)
    vendor = svc.owned(db, actor, m.Vendor, vendor_id, lock=True)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(vendor, key, value)
    svc.log(db, actor, "Vendor updated", "vendor", vendor.id, vendor.name)
    return svc.vendor_view(db, actor, vendor)


@router.get("/vendors/{vendor_id}/passport")
def passport(vendor_id: str, actor: Actor, db: DB):
    return svc.get_passport(db, actor, vendor_id)


@router.get("/vendors/{vendor_id}/passports")
def passports(vendor_id: str, actor: Actor, db: DB, limit: Limit=50, offset: Offset=0):
    svc.owned(db, actor, m.Vendor, vendor_id)
    query = select(m.Passport).where(m.Passport.workspace_id==actor.workspace_id, m.Passport.vendor_id==vendor_id)
    return [svc.passport_view(v) for v in db.scalars(query.order_by(m.Passport.version.desc()).limit(limit).offset(offset))]


@router.get("/passports/{passport_id}")
def passport_version(passport_id: str, actor: Actor, db: DB):
    return svc.passport_view(svc.owned(db, actor, m.Passport, passport_id))


@router.get("/requests")
def requests(actor: Actor, db: DB, vendor_id: str|None=None, limit: Limit=50, offset: Offset=0):
    query = select(m.ChangeRequest.id).where(m.ChangeRequest.workspace_id==actor.workspace_id)
    if vendor_id:
        query = query.where(m.ChangeRequest.vendor_id==vendor_id)
    return [svc.get_request(db, actor, r) for r in db.scalars(query.order_by(m.ChangeRequest.created_at.desc()).limit(limit).offset(offset))]


@router.post("/requests", status_code=201)
def add_request(body: s.RequestCreate, actor: Actor, db: DB):
    return svc.submit_request(db, actor, body)


@router.get("/requests/{request_id}")
def request_detail(request_id: str, actor: Actor, db: DB):
    return svc.get_request(db, actor, request_id)


@router.patch("/requests/{request_id}")
def edit_request(request_id: str, body: s.RequestEdit, actor: Actor, db: DB):
    return svc.edit_request(db, actor, request_id, body)


@router.get("/requests/{request_id}/diff")
@router.post("/requests/{request_id}/evaluate")
@router.get("/requests/{request_id}/clearance")
def request_evaluation(request_id: str, actor: Actor, db: DB):
    return svc.get_request(db, actor, request_id)["evaluation"]


@router.get("/vendors/{vendor_id}/clearance")
def clearance(vendor_id: str, actor: Actor, db: DB):
    return svc.vendor_clearance(db, actor, vendor_id)


@router.post("/requests/{request_id}/approve")
def approve(request_id: str, body: s.DecisionInput, actor: Actor, db: DB):
    return svc.decide(db, actor, request_id, body, "APPROVED")


@router.post("/requests/{request_id}/reject")
def reject(request_id: str, body: s.DecisionInput, actor: Actor, db: DB):
    return svc.decide(db, actor, request_id, body, "REJECTED")


@router.get("/vendors/{vendor_id}/evidence")
def vendor_evidence(vendor_id: str, actor: Actor, db: DB):
    vendor = svc.owned(db, actor, m.Vendor, vendor_id)
    return [svc.evidence_view(e,vendor.name) for e in svc.vendor_evidence(db,actor,vendor_id)]


@router.get("/evidence")
def all_evidence(actor: Actor, db: DB, limit: Limit=100, offset: Offset=0):
    query = select(m.Evidence,m.Vendor.name).join(m.Vendor).where(m.Evidence.workspace_id==actor.workspace_id)
    return [svc.evidence_view(e,name) for e,name in db.execute(query.order_by(m.Evidence.expires_at,m.Evidence.id).limit(limit).offset(offset))]


@router.post("/vendors/{vendor_id}/evidence",status_code=201)
def add_evidence(vendor_id: str, body: s.EvidenceInput, actor: Actor, db: DB):
    svc.require_reviewer(actor)
    vendor = svc.owned(db, actor, m.Vendor, vendor_id,lock=True)
    record = m.Evidence(workspace_id=actor.workspace_id,vendor_id=vendor_id,**body.model_dump())
    db.add(record)
    db.flush()
    svc.log(db,actor,"Evidence submitted","evidence",record.id,record.title+" · "+vendor.name)
    return svc.evidence_view(record,vendor.name)


def editable_evidence(db,actor,evidence_id,revision):
    svc.require_reviewer(actor)
    record = svc.owned(db, actor, m.Evidence, evidence_id)
    vendor = svc.owned(db, actor, m.Vendor, record.vendor_id, lock=True)
    record = svc.owned(db, actor, m.Evidence, evidence_id, lock=True)
    if record.revision != revision:
        raise HTTPException(409,"This evidence changed. Refresh before continuing.")
    return vendor, record


@router.patch("/evidence/{evidence_id}")
def edit_evidence(evidence_id: str, body: s.EvidenceEdit, actor: Actor, db: DB):
    vendor, record = editable_evidence(db, actor, evidence_id, body.revision)
    for field, value in body.model_dump(exclude={"revision"}).items():
        setattr(record,field,value)
    record.review_status, record.reviewed_by, record.reviewed_at = "PENDING_REVIEW", None, None
    record.revision += 1
    svc.log(db,actor,"Evidence revised","evidence",record.id,record.title)
    db.flush()
    return svc.evidence_view(record,vendor.name)


@router.post("/evidence/{evidence_id}/review")
def review_evidence(evidence_id: str, body: s.EvidenceReview, actor: Actor, db: DB):
    vendor, record = editable_evidence(db, actor, evidence_id, body.revision)
    if body.status == "ACCEPTED" and not record.issued_at <= policy.today() <= record.expires_at:
        raise HTTPException(409,"Only currently valid evidence can be accepted.")
    record.review_status, record.reviewed_by, record.reviewed_at = body.status, actor.name, m.now()
    svc.log(db,actor,"Evidence "+body.status.lower(),"evidence",record.id,record.title + (" · "+body.reason if body.reason else ""))
    db.flush()
    return svc.evidence_view(record,vendor.name)


def audit_rows(db, actor, limit, offset, entity_id=None):
    query = select(m.Audit).where(m.Audit.workspace_id==actor.workspace_id).order_by(m.Audit.created_at.desc(),m.Audit.id)
    if entity_id is not None:
        query = query.where(m.Audit.entity_id == entity_id)
    return [dict(id=e.id,action=e.action,entity_type=e.entity_type,entity_id=e.entity_id,actor=e.actor,
            detail=e.detail,created_at=svc.date_string(e.created_at)) for e in db.scalars(query.limit(limit).offset(offset))]


@router.get("/audit")
def audit(actor: Actor, db: DB, limit: Limit=50, offset: Offset=0, entity_id: str | None=None):
    return audit_rows(db,actor,limit,offset,entity_id)


@router.get("/dashboard/summary")
def dashboard(actor: Actor, db: DB):
    vendor_ids = db.scalars(select(m.Vendor.id).where(m.Vendor.workspace_id==actor.workspace_id)).all()
    clearance_counts = Counter(svc.vendor_clearance(db,actor,v)["clearance"] for v in vendor_ids)
    evidence = db.scalars(select(m.Evidence).where(m.Evidence.workspace_id==actor.workspace_id)).all()
    evidence_counts = Counter(policy.evidence_status(e) for e in evidence)
    open_requests = db.scalars(select(m.ChangeRequest).where(m.ChangeRequest.workspace_id==actor.workspace_id,
                               m.ChangeRequest.workflow_status=="PENDING_REVIEW")).all()
    open_vendors = {r.vendor_id for r in open_requests}
    exposure = sum(svc.current_passport(db,actor,v).approved_scope["annual_spend_minor"] for v in open_vendors)
    hold = sum(svc.evaluate_request(db,actor,r)["clearance"]=="HOLD" for r in open_requests)
    return dict(active_vendors=len(vendor_ids),cleared_vendors=clearance_counts["CLEARED"],pending_requests=len(open_requests),
                held_requests=hold,evidence_review=sum(count for k,count in evidence_counts.items() if k!="ACCEPTED"),
                open_spend_minor=exposure,clearance_counts=dict(clearance_counts),evidence_counts=dict(evidence_counts),
                recent_requests=requests(actor,db,limit=5,offset=0),recent_audit=audit_rows(db,actor,5,0))
