import uuid
from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB

from .db import Base


def now():
    return datetime.now(UTC)


def uid():
    return str(uuid.uuid4())


def primary():
    return Column(String(36), primary_key=True, default=uid)


def workspace():
    return Column(ForeignKey("workspaces.id"), nullable=False, index=True)


def vendor():
    return Column(ForeignKey("vendors.id"), nullable=False, index=True)


def created():
    return Column(DateTime(timezone=True), default=now, nullable=False, index=True)


def document():
    return Column(JSON().with_variant(JSONB(), "postgresql"), nullable=False)


class Workspace(Base):
    __tablename__ = "workspaces"
    id = primary()
    name = Column(String(150), unique=True, nullable=False)
    created_at = created()


class User(Base):
    __tablename__ = "users"
    id = primary()
    workspace_id = workspace()
    email = Column(String(240), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class LoginSession(Base):
    __tablename__ = "sessions"
    id = Column(String(64), primary_key=True)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)


class Connector(Base):
    __tablename__ = "connectors"
    id = primary()
    workspace_id = workspace()
    token_hash = Column(String(64), unique=True, nullable=False)
    scopes = document()
    is_active = Column(Boolean, default=True, nullable=False)
    expires_at = Column(DateTime(timezone=True))
    last_used_at = Column(DateTime(timezone=True))


class Vendor(Base):
    __tablename__ = "vendors"
    id = primary()
    workspace_id = workspace()
    vendor_code = Column(String(20), unique=True, nullable=False)
    name = Column(String(150), nullable=False)
    category = Column(String(80), nullable=False)
    description = Column(Text, nullable=False)
    owner = Column(String(150), nullable=False)
    currency = Column(String(3), nullable=False, default="INR")
    created_at = created()
    __table_args__ = (UniqueConstraint("workspace_id", "name"),)


class Passport(Base):
    __tablename__ = "passports"
    id = primary()
    workspace_id = workspace()
    vendor_id = vendor()
    version = Column(Integer, nullable=False)
    approved_scope = document()
    approved_by = Column(String(240), nullable=False)
    approved_at = created()
    expires_at = Column(Date, nullable=False)
    evidence_snapshot = document()
    policy_version = Column(String(20), nullable=False, default="TG-1")
    approval_id = Column(ForeignKey("decisions.id"))
    __table_args__ = (UniqueConstraint("vendor_id", "version"),)


class ChangeRequest(Base):
    __tablename__ = "change_requests"
    id = primary()
    workspace_id = workspace()
    vendor_id = vendor()
    request_code = Column(String(20), unique=True, nullable=False)
    title = Column(String(180), nullable=False)
    description = Column(Text, nullable=False)
    source = Column(String(20), nullable=False)
    source_reference = Column(String(240))
    base_passport_id = Column(ForeignKey("passports.id"), nullable=False)
    proposed_scope = document()
    workflow_status = Column(String(20), nullable=False, index=True)
    revision = Column(Integer, nullable=False, default=1)
    idempotency_key = Column(String(128))
    input_hash = Column(String(64))
    created_at = created()
    updated_at = Column(DateTime(timezone=True), default=now, onupdate=now, nullable=False)
    __table_args__ = (UniqueConstraint("workspace_id", "source", "idempotency_key"),)
    __mapper_args__ = {"version_id_col": revision}


class Evidence(Base):
    __tablename__ = "evidence"
    id = primary()
    workspace_id = workspace()
    vendor_id = vendor()
    title = Column(String(180), nullable=False)
    evidence_type = Column(String(60), nullable=False)
    reference = Column(String(500), nullable=False)
    issued_at = Column(Date, nullable=False)
    expires_at = Column(Date, nullable=False)
    review_status = Column(String(20), nullable=False, default="PENDING_REVIEW")
    reviewed_by = Column(String(240))
    reviewed_at = Column(DateTime(timezone=True))
    revision = Column(Integer, default=1, nullable=False)
    __mapper_args__ = {"version_id_col": revision}


class Decision(Base):
    __tablename__ = "decisions"
    id = primary()
    workspace_id = workspace()
    request_id = Column(String(36), ForeignKey("change_requests.id",use_alter=True,name="fk_decision_request"), unique=True, nullable=False)
    request_revision = Column(Integer, nullable=False)
    reviewed_passport_id = Column(String(36), nullable=False)
    decision = Column(String(20), nullable=False)
    reason = Column(Text, nullable=False)
    reviewer_id = Column(ForeignKey("users.id"), nullable=False)
    evaluation_snapshot = document()
    evidence_snapshot = document()
    created_at = created()


class Audit(Base):
    __tablename__ = "audit"
    id = primary()
    workspace_id = workspace()
    actor = Column(String(240), nullable=False)
    actor_id = Column(String(36), nullable=False)
    actor_type = Column(String(20), nullable=False)
    action = Column(String(80), nullable=False)
    entity_type = Column(String(30), nullable=False)
    entity_id = Column(String(36), nullable=False, index=True)
    detail = Column(Text, nullable=False)
    created_at = created()
