from datetime import timedelta
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app import policy
from app.schemas import ScopePatch


BASE = dict(data_categories=["INTERNAL_DOCUMENTS"], permission="READ", integrations=["internal_storage"],
            ai_training=False, retention_days=30, annual_spend_minor=24000000, business_purpose="Documents")


def record(kind, days=1, status="ACCEPTED"):
    return SimpleNamespace(id=kind, revision=1, evidence_type=kind, review_status=status,
         issued_at=policy.today()-timedelta(days=30), expires_at=policy.today()+timedelta(days=days))


def evaluate(changes=None, evidence=None, **kwargs):
    return policy.evaluate(BASE, {**BASE, **(changes or {})},
         evidence if evidence is not None else [record(kind) for kind in policy.MANDATORY],
         kwargs.pop("passport_expiry", policy.today()), **kwargs)


@pytest.mark.parametrize(("patch","code","outcome"), [
    ({"data_categories":["CUSTOMER_PERSONAL"]},"TG-001","REVIEW_REQUIRED"),
    ({"permission":"ADMIN"},"TG-002","REVIEW_REQUIRED"),
    ({"integrations":["production_crm"]},"TG-003","HOLD"),
    ({"ai_training":True},"TG-004","HOLD"),
    ({"retention_days":31},"TG-005","HOLD"),
    ({"annual_spend_minor":24000001},"TG-006","REVIEW_REQUIRED"),
    ({"annual_spend_minor":None},"TG-010","HOLD"),
])
def test_policy_catalog(patch,code,outcome):
    result = evaluate(patch)
    assert result["clearance"] == outcome
    assert [r["policy_code"] for r in result["findings"]] == [code]
    assert result["changes"] == 1


@pytest.mark.parametrize("status,days,expected", [("ACCEPTED",-1,"TG-008"),("REJECTED",10,"TG-008"),("PENDING_REVIEW",10,"TG-007")])
def test_evidence_and_expiry(status,days,expected):
    evidence = [record(policy.MANDATORY[0],days,status), record(policy.MANDATORY[1])]
    result = evaluate(evidence=evidence)
    assert result["clearance"] == "HOLD"
    assert result["findings"][0]["policy_code"] == expected


def test_baseline_drift_and_money():
    assert evaluate()["policy_code"] == "TG-012"
    assert evaluate(evidence=[])["blocking_count"] == 2
    assert evaluate(stale=True)["findings"][0]["policy_code"] == "TG-011"
    assert evaluate(passport_expiry=policy.today()-timedelta(days=1))["findings"][0]["policy_code"] == "TG-009"
    assert evaluate({"annual_spend_minor":60000000})["additional_spend_minor"] == 36000000
    assert evaluate({"annual_spend_minor":None})["additional_spend_minor"] is None
    assert evaluate({"integrations":["internal_knowledge_base"]})["clearance"] == "ELIGIBLE_FOR_APPROVAL"


def test_canonical_scope_and_inheritance():
    scope = ScopePatch(integrations=["internal_storage","internal_knowledge_base","internal_storage"], ai_training=None)
    assert scope.model_dump(exclude_unset=True) == {"integrations":["internal_knowledge_base","internal_storage"],"ai_training":None}
    with pytest.raises(ValidationError):
        ScopePatch(annual_spend_minor=1.2)
    with pytest.raises(ValidationError):
        ScopePatch(permission="root")


def test_downgrade_and_unknown_fields():
    elevated = {**BASE, "data_categories": ["INTERNAL_DOCUMENTS", "CUSTOMER_PERSONAL"], "permission": "WRITE"}
    reduced = policy.evaluate(elevated, BASE, [record(k) for k in policy.MANDATORY], policy.today())
    assert reduced["clearance"] == "ELIGIBLE_FOR_APPROVAL"
    assert reduced["findings"] == []
    assert all(r["severity"] == "INFO" for r in reduced["diff"] if r["changed"])

    from_none = policy.evaluate({**BASE, "permission": "NONE"}, BASE, [record(k) for k in policy.MANDATORY], policy.today())
    assert from_none["findings"][0]["policy_code"] == "TG-002"

    for field in ("data_categories", "permission", "integrations", "ai_training", "retention_days", "annual_spend_minor", "business_purpose"):
        res = evaluate({field: None})
        assert res["clearance"] == "HOLD"
        assert res["findings"][0]["policy_code"] == "TG-010"

    future_evidence = SimpleNamespace(id="ev1", revision=1, evidence_type=policy.MANDATORY[0], review_status="ACCEPTED",
                                      issued_at=policy.today()+timedelta(days=5), expires_at=policy.today()+timedelta(days=30))
    res_future = evaluate(evidence=[future_evidence, record(policy.MANDATORY[1])])
    assert res_future["clearance"] == "HOLD"
    assert res_future["findings"][0]["policy_code"] == "TG-007"
