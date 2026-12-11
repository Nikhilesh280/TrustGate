from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3000)]
Slug = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-z][a-z0-9_]{0,63}$")]
Permission = Literal["NONE", "READ", "WRITE", "ADMIN"]
Category = Literal["INTERNAL_DOCUMENTS", "CUSTOMER_PERSONAL", "FINANCIAL", "EMPLOYEE_SENSITIVE"]
EvidenceType = Literal["DATA_PROCESSING_AGREEMENT", "ACCESS_CONTROL", "ISO_27001", "SOC_2", "PEN_TEST", "RETENTION_POLICY"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ScopePatch(Input):
    """Omitted fields inherit. Explicit null means unknown and blocks approval."""
    data_categories: list[Category] | None = Field(None, max_length=4)
    permission: Permission | None = None
    integrations: list[Slug] | None = Field(None, max_length=24)
    ai_training: bool | None = Field(None, strict=True)
    retention_days: int | None = Field(None, ge=0, le=36500, strict=True)
    annual_spend_minor: int | None = Field(None, ge=0, le=10**14, strict=True)
    business_purpose: Description | None = None

    @field_validator("data_categories", "integrations")
    @classmethod
    def canonical_set(cls, value):
        return sorted(set(value)) if value is not None else None


class VendorMetadata(Input):
    name: Name
    category: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    owner: Name
    description: str = Field("", max_length=3000)


class VendorCreate(VendorMetadata):
    scope: ScopePatch


class RequestCreate(Input):
    vendor_id: Name
    base_version: int = Field(ge=1, strict=True)
    title: Title
    description: Description
    proposed_scope: ScopePatch
    source_reference: str | None = Field(None, max_length=240)
    idempotency_key: str | None = Field(None, min_length=1, max_length=128)


class RequestEdit(Input):
    revision: int = Field(ge=1)
    title: Title | None = None
    description: Description | None = None
    proposed_scope: ScopePatch


class DecisionInput(Input):
    revision: int = Field(ge=1)
    reason: Description
    confirm_reviews: bool = Field(False, strict=True)


class EvidenceInput(Input):
    title: Title
    evidence_type: EvidenceType
    reference: str = Field(min_length=1, max_length=500)
    issued_at: date
    expires_at: date

    @model_validator(mode="after")
    def dates_in_order(self):
        if self.expires_at < self.issued_at:
            raise ValueError("Expiry must be on or after the issue date.")
        return self


class EvidenceEdit(EvidenceInput):
    revision: int = Field(ge=1)


class EvidenceReview(Input):
    revision: int = Field(ge=1)
    status: Literal["ACCEPTED", "REJECTED"]
    reason: str = Field("", max_length=3000)


class Login(Input):
    email: str = Field(min_length=3, max_length=240)
    password: str = Field(min_length=1, max_length=512)


class PasswordChange(Input):
    current_password: str = Field(min_length=1, max_length=512)
    new_password: str = Field(min_length=12, max_length=512)

    @model_validator(mode="after")
    def password_changed(self):
        if self.new_password == self.current_password:
            raise ValueError("New password must differ from the current password.")
        return self


Email = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=240, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Role = Literal["REVIEWER", "VIEWER"]


class UserCreate(Input):
    email: Email
    password: str = Field(min_length=12, max_length=512)
    role: Role

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str):
        return value.lower()


class UserUpdate(Input):
    role: Role | None = None
    is_active: bool | None = Field(None, strict=True)

    @model_validator(mode="after")
    def require_field(self):
        if self.role is None and self.is_active is None:
            raise ValueError("Provide a role or active state update.")
        return self

class MetadataPatch(Input):
    name: Name | None = None
    category: str | None = Field(None, min_length=1, max_length=80)
    owner: Name | None = None
    description: str | None = Field(None, max_length=3000)

