import os
from datetime import timedelta

from argon2 import PasswordHasher
from sqlalchemy import select

from . import models as m
from . import policy
from .db import SessionLocal
from .schemas import RequestCreate
from .services import Actor, code, decide, digest, log, submit_request


def seed(db):
    name = os.getenv("DEMO_WORKSPACE", "Meridian Demo")
    workspace = db.scalar(select(m.Workspace).where(m.Workspace.name == name))
    if workspace:
        return workspace.id
    email = os.environ["DEMO_REVIEWER_EMAIL"].strip().lower()
    password = os.environ["DEMO_REVIEWER_PASSWORD"]
    token = os.environ["MCP_CONNECTOR_TOKEN"]
    if len(password) < 12 or len(token) < 32:
        raise ValueError("Set a reviewer password of 12+ characters and connector token of 32+ characters.")
    workspace = m.Workspace(name=name)
    db.add(workspace)
    db.flush()
    reviewer = m.User(workspace_id=workspace.id, email=email, password_hash=PasswordHasher().hash(password), role="REVIEWER")
    db.add_all([reviewer, m.Connector(workspace_id=workspace.id, token_hash=digest(token), scopes=["read", "submit"])])
    db.flush()
    actor = Actor(workspace.id, reviewer.id, reviewer.role, email)
    vendors = [
        ("NovaDesk AI", "AI SaaS", "Document productivity", "Marketing", 240000),
        ("PayCloud", "Payroll", "Payroll processing", "Finance", 600000),
        ("CloudBridge", "Cloud infrastructure", "Hosted workspaces", "Engineering", 480000),
        ("MarketPulse", "Marketing SaaS", "Campaign reporting", "Marketing", 120000),
        ("DataSync", "Data integration", "Internal document synchronization", "Operations", 360000),
    ]
    for name, category, purpose, owner, annual in vendors:
        vendor = m.Vendor(workspace_id=workspace.id, vendor_code=code("VN"), name=name, category=category,
                          description=purpose, owner=owner)
        db.add(vendor)
        db.flush()
        evidence = []
        for kind, title in zip(policy.MANDATORY, ["Data processing agreement", "Access control statement"]):
            expired = name == "PayCloud" and kind == "ACCESS_CONTROL"
            days = -8 if expired else 180
            item = m.Evidence(workspace_id=workspace.id, vendor_id=vendor.id, evidence_type=kind, title=title,
                              reference=f"Synthetic evidence register / {vendor.vendor_code} / {kind}",
                              issued_at=policy.today()-timedelta(days=90), expires_at=policy.today()+timedelta(days=days),
                              review_status="ACCEPTED", reviewed_by=email, reviewed_at=m.now()-timedelta(days=60))
            evidence.append(item)
            db.add(item)
        db.flush()
        scope = dict(data_categories=["INTERNAL_DOCUMENTS"], permission="READ", integrations=["internal_storage"],
                     ai_training=False, retention_days=30, annual_spend_minor=100*annual, business_purpose=purpose)
        basis = {r.evidence_type: {"id": r.id, "revision": r.revision} for r in evidence}
        p = m.Passport(workspace_id=workspace.id, vendor_id=vendor.id, version=1, approved_scope=scope,
                       approved_by=email, approved_at=m.now()-timedelta(days=60), evidence_snapshot=basis,
                       expires_at=policy.today()+timedelta(days=-3 if name=="MarketPulse" else 305))
        db.add(p)
        log(db, actor, "Passport issued", "vendor", vendor.id, f"{name} · Initial trust passport")
        if name == "DataSync":
            submit_request(db, actor, RequestCreate(vendor_id=vendor.id, base_version=1, title="Expand reporting permissions",
                          description="Operations requested write access for internal reports.", proposed_scope={"permission":"WRITE"}))
        if name == "PayCloud":
            submit_request(db, actor, RequestCreate(vendor_id=vendor.id, base_version=1, title="Renew payroll agreement",
                          description="Reassess payroll processing with the current evidence.", proposed_scope={}))
        if name == "MarketPulse":
            submit_request(db, actor, RequestCreate(vendor_id=vendor.id, base_version=1, title="Renew campaign reporting access",
                          description="Review the existing authorization for another year.", proposed_scope={}))
    return workspace.id


if __name__ == "__main__":
    with SessionLocal.begin() as db:
        seed(db)
    print("Demo workspace ready.")
