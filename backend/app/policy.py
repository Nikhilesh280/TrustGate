from datetime import UTC, datetime

MANDATORY = ("DATA_PROCESSING_AGREEMENT", "ACCESS_CONTROL")
PERMISSIONS = ("NONE", "READ", "WRITE", "ADMIN")
ALLOWED_INTEGRATIONS = {"internal_storage", "internal_knowledge_base"}
SENSITIVE = {"CUSTOMER_PERSONAL", "FINANCIAL", "EMPLOYEE_SENSITIVE"}


def today():
    return datetime.now(UTC).date()


def evidence_status(record):
    if record.review_status == "REJECTED":
        return "REJECTED"
    if record.expires_at < today():
        return "EXPIRED"
    if record.issued_at > today():
        return "PENDING_REVIEW"
    return record.review_status


def evidence_basis(evidence):
    basis = {}
    for kind in MANDATORY:
        accepted = [r for r in evidence if r.evidence_type == kind and evidence_status(r) == "ACCEPTED"]
        if accepted:
            record = max(accepted, key=lambda r: (r.expires_at, r.id))
            basis[kind] = {"id": record.id, "revision": record.revision}
    return basis


def evaluate(approved, proposed, evidence, passport_expiry, stale=False):
    rows, findings = [], []

    def row(field, before, after, severity, code, explanation, resolution, changed=True):
        return dict(field=field, approved=before, proposed=after, changed=changed,
                    severity=severity, policy_code=code, explanation=explanation, resolution=resolution)

    for field, before in approved.items():
        after = proposed[field]
        changed = before != after
        severity, code, explanation, resolution = "UNCHANGED", None, "Within the approved scope.", ""
        if changed:
            severity, explanation = "INFO", "This change is permitted under workspace policy."
        if after is None:
            severity, code, explanation, resolution = "BLOCKING", "TG-010", "The proposed value is unknown.", "Confirm this value before approval."
        elif field == "data_categories" and (set(after) - set(before or [])) & SENSITIVE:
            severity, code, explanation, resolution = "REVIEW", "TG-001", "Adds access to sensitive information.", "Review the data need or remove the category."
        elif field == "permission" and before and PERMISSIONS.index(after) > PERMISSIONS.index(before):
            severity, code, explanation, resolution = "REVIEW", "TG-002", "The proposed permission grants more access.", "Confirm the access review or reduce permissions."
        elif field == "integrations" and set(after) - ALLOWED_INTEGRATIONS:
            severity, code, explanation, resolution = "BLOCKING", "TG-003", "An integration falls outside the approved internal systems catalog.", "Use internal_storage or internal_knowledge_base."
        elif field == "ai_training" and after:
            severity, code, explanation, resolution = "BLOCKING", "TG-004", "Company data may not be used to train models.", "Disable AI training."
        elif field == "retention_days" and after > 30:
            severity, code, explanation, resolution = "BLOCKING", "TG-005", "Retention exceeds the 30-day workspace limit.", "Set retention to 30 days or fewer."
        elif field == "annual_spend_minor" and before is not None and after > before:
            severity, code, explanation, resolution = "REVIEW", "TG-006", "Annual spending exceeds the current authorization.", "Confirm financial review or reduce the amount."
        item = row(field, before, after, severity, code, explanation, resolution, changed)
        rows.append(item)
        if code:
            findings.append(item)

    basis = evidence_basis(evidence)
    for kind in MANDATORY:
        if kind in basis:
            continue
        records = [r for r in evidence if r.evidence_type == kind]
        status = evidence_status(max(records, key=lambda r: (r.expires_at, r.id))) if records else "MISSING"
        code = "TG-008" if status in {"EXPIRED", "REJECTED"} else "TG-007"
        findings.append(row(kind, "ACCEPTED", status, "BLOCKING", code,
                            "Current accepted evidence is required.", "Have a reviewer accept a current evidence record.", False))
    if passport_expiry < today():
        findings.append(row("passport_expiry", passport_expiry.isoformat(), None, "REVIEW", "TG-009",
                            "The passport has expired.", "Review the complete scope for renewal.", False))
    if stale:
        findings.append(row("base_version", None, None, "BLOCKING", "TG-011", "A newer passport exists.",
                            "Submit a new request against the current version.", False))
    blocks = sum(r["severity"] == "BLOCKING" for r in findings)
    reviews = sum(r["severity"] == "REVIEW" for r in findings)
    before, after = approved["annual_spend_minor"], proposed["annual_spend_minor"]
    return dict(clearance="HOLD" if blocks else "REVIEW_REQUIRED" if reviews else "ELIGIBLE_FOR_APPROVAL",
                changes=sum(r["changed"] for r in rows), blocking_count=blocks, review_count=reviews,
                diff=rows, findings=findings, policy_code="TG-012" if not blocks and not reviews else None,
                previous_spend_minor=before, proposed_spend_minor=after,
                additional_spend_minor=after-before if after is not None and before is not None else None)
