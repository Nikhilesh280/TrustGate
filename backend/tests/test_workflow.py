import secrets

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import api, db, models as m, services
from app.seed import seed

P = "/api/v1"


@pytest.fixture(scope="module")
def browser():
    from app.main import app
    with TestClient(app, base_url="http://127.0.0.1:8000", headers={"X-Requested-With":"TrustGate"}) as client:
        yield client


@pytest.fixture
def site(tmp_path,monkeypatch,browser):

    engine = create_engine("sqlite:///"+(tmp_path/"workflow.sqlite").as_posix())
    sessions = sessionmaker(bind=engine,expire_on_commit=False)
    db.Base.metadata.create_all(engine)
    monkeypatch.setattr(db,"SessionLocal",sessions)
    monkeypatch.setattr(db,"engine",engine)
    monkeypatch.setenv("SESSION_COOKIE_SECURE","false")
    password = secrets.token_urlsafe(32)
    token = secrets.token_urlsafe(48)
    email = "reviewer@example.invalid"
    for key,value in {"DEMO_REVIEWER_PASSWORD":password,"DEMO_REVIEWER_EMAIL":email,
            "DEMO_WORKSPACE":"Quality assurance","MCP_CONNECTOR_TOKEN":token}.items():
        monkeypatch.setenv(key,value)
    with sessions.begin() as session:
        ws = seed(session)
        assert seed(session) == ws
    api._attempts.clear()
    browser.cookies.clear()
    yield browser, sessions, email, password, token
    engine.dispose()


def login(site):
    client, _, email, password, _ = site
    result = client.post(P+"/auth/login",json={"email":email,"password":password})
    assert result.status_code == 200, result.text
    return client


def open_request(client, vendor, patch):
    response = client.post(P+"/requests",json=dict(vendor_id=vendor["id"],base_version=vendor["passport_version"],
             title="Renew agreement",description="Procurement renewal",proposed_scope=patch))
    assert response.status_code == 201, response.text
    return response.json()


def novadesk(client):
    return client.get(P+"/vendors",params={"search":"NovaDesk"}).json()[0]


def test_human_review_workflow(site):
    client = login(site)
    vendor = novadesk(client)
    original = client.get(f"{P}/vendors/{vendor['id']}/passport").json()
    record = open_request(client,vendor,{"retention_days":365,"annual_spend_minor":60000000})
    path = P+"/requests/"+record["id"]
    assert record["source"]=="HUMAN" and record["evaluation"]["clearance"]=="HOLD"
    assert client.get(f"{P}/vendors/{vendor['id']}/clearance").json()["clearance"]=="CLEARED"
    assert client.post(path+"/approve",json={"revision":1,"reason":"Reviewed"}).status_code == 409
    result = client.patch(path,json={"revision":1,"proposed_scope":{"retention_days":30,"integrations":["internal_knowledge_base"]}})
    assert result.status_code == 200, result.text
    assert result.json()["evaluation"]["clearance"]=="REVIEW_REQUIRED"
    assert client.post(path+"/approve",json={"revision":1,"reason":"Reviewed"}).status_code == 409
    assert client.post(path+"/approve",json={"revision":2,"reason":"Reviewed"}).status_code == 409
    body = {"revision":2,"reason":"Finance confirmed the new annual amount.","confirm_reviews":True}
    approved = client.post(path+"/approve",json=body)
    assert approved.status_code == 200, approved.text
    assert approved.json()["evaluation"]["clearance"]=="CLEARED"
    assert client.post(path+"/approve",json=body).status_code == 409
    assert client.patch(path,json={"revision":3,"proposed_scope":{}}).status_code == 409
    history = client.get(f"{P}/vendors/{vendor['id']}/passports").json()
    assert history[1] == original
    assert history[0]["version"] == 2
    assert history[0]["approved_scope"]["annual_spend_minor"]==60000000
    assert any(event["action"]=="Request approved" for event in client.get(P+"/audit").json())
    client.post(P+"/auth/logout")
    assert client.get(P+"/auth/me").status_code == 401
    assert login(site).get(path).json()["decision"]["reason"] == body["reason"]


def test_stale_passport_and_rejection(site):
    client = login(site)
    vendor = novadesk(client)
    a,b = [open_request(client,vendor,{}) for _ in range(2)]
    review = {"revision":1,"reason":"Security reviewed the existing scope"}
    assert client.post(P+"/requests/"+a["id"]+"/approve",json=review).status_code == 200
    assert client.post(P+"/requests/"+b["id"]+"/approve",json=review).status_code == 409
    assert client.post(P+"/requests/"+b["id"]+"/reject",json=review).json()["workflow_status"]=="REJECTED"
    assert client.get(P+"/dashboard/summary").json()["active_vendors"] == 5


def test_evidence_requires_reauthorization(site):
    client = login(site)
    vendor = novadesk(client)
    path = P+"/vendors/"+vendor["id"]
    evidence = client.get(path+"/evidence").json()[0]
    url = P+"/evidence/"+evidence["id"]
    def review(revision,status):
        response = client.post(url+"/review",json={"revision":revision,"status":status})
        assert response.status_code == 200, response.text
        return response.json()["revision"]
    revision = review(evidence["revision"],"REJECTED")
    assert client.get(path+"/clearance").json()["clearance"]=="HOLD"
    review(revision,"ACCEPTED")
    assert client.get(path+"/clearance").json()["clearance"]=="REVIEW_REQUIRED"
    r = open_request(client,vendor,{})
    assert client.post(P+"/requests/"+r["id"]+"/approve",json={"revision":1,"reason":"Reauthorized evidence basis"}).status_code == 200
    assert client.get(path+"/clearance").json()["clearance"]=="CLEARED"


def test_access_boundaries(site):
    client,sessions,email,password,token=site
    assert client.get(P+"/vendors").status_code == 401
    assert client.post(P+"/auth/login",json={"email":email,"password":"incorrect"}).status_code == 401
    assert client.get(P+"/auth/me",headers={"x-api-key":token}).status_code == 401
    assert client.post(P+"/auth/login",headers={"X-Requested-With":""},json={"email":email,"password":password}).status_code == 403
    login(site)
    r = open_request(client,novadesk(client),{})
    assert client.patch(P+"/requests/"+r["id"],json={"revision":1,"proposed_scope":{},"source":"CLAUDE_MCP"}).status_code == 422
    with sessions.begin() as session:
        user = session.scalar(select(m.User))
        user.role = "VIEWER"
    assert client.post(P+"/requests/"+r["id"]+"/approve",json={"revision":1,"reason":"Review"}).status_code == 403
    with sessions.begin() as session:
        other = m.Workspace(name="Independent")
        session.add(other)
        session.flush()
        user = session.scalar(select(m.User))
        user.workspace_id,user.role = other.id,"REVIEWER"
    assert client.get(P+"/requests/"+r["id"]).status_code == 404
    assert client.get(P+"/vendors").json() == []
    assert client.get(P+"/audit").json() == []


def test_register_vendor_and_review_initial_evidence(site):
    client = login(site)
    sample = novadesk(client)
    scope = client.get(f"{P}/vendors/{sample['id']}/passport").json()["approved_scope"]
    response = client.post(P+"/vendors", json={"name":"Document Desk","category":"SaaS",
        "description":"Fictional document workspace","owner":"Operations","scope":scope})
    assert response.status_code == 201, response.text
    vendor = response.json()
    assert vendor["clearance"] == "HOLD"
    path = P + "/vendors/" + vendor["id"]
    assert client.patch(path, json={"owner":"Procurement"}).json()["owner"] == "Procurement"
    dates = {"issued_at":"2020-01-01", "expires_at":"2090-01-01"}
    for kind in ("ACCESS_CONTROL","DATA_PROCESSING_AGREEMENT"):
        metadata = dict(title=kind,evidence_type=kind,reference="Internal evidence reference",**dates)
        initial = client.post(path+"/evidence",json=metadata).json()
        assert initial["status"] == "PENDING_REVIEW"
        url = P+"/evidence/"+initial["id"]
        revised = client.patch(url,json={**metadata,"title":"Verified document reference","revision":1}).json()
        assert revised["revision"] == 2
        assert client.post(url+"/review",json={"revision":1,"status":"ACCEPTED"}).status_code == 409
        assert client.post(url+"/review",json={"revision":2,"status":"ACCEPTED"}).json()["status"] == "ACCEPTED"
    assert client.get(path+"/clearance").json()["clearance"] == "REVIEW_REQUIRED"
    r = open_request(client,vendor,{})
    assert client.post(P+"/requests/"+r["id"]+"/approve",json={"revision":1,"reason":"Verified both mandatory documents"}).status_code == 200
    assert client.get(path+"/clearance").json()["clearance"] == "CLEARED"
    events = client.get(P+"/audit",params={"entity_id":r["id"],"limit":1}).json()
    assert len(events) == 1 and events[0]["entity_id"] == r["id"]


def test_expired_session_and_structured_validation(site):
    from datetime import timedelta
    client = login(site)
    pwd = site[3]
    token = site[4]
    r = client.post(P+"/auth/login", json={"email":"x","password":pwd})
    assert r.status_code == 422 and pwd not in r.text
    assert r.json()["error"]["correlation_id"]
    for endpoint in ("/vendors", "/requests", "/audit", "/auth/me", "/dashboard/summary"):
        body = client.get(P + endpoint).text
        assert pwd not in body and token not in body and "password_hash" not in body and "token_hash" not in body
    with site[1].begin() as session:
        session.scalar(select(m.LoginSession)).expires_at = m.now()-timedelta(seconds=1)
    assert client.get(P+"/auth/me").status_code == 401


def test_viewer_mutations_rate_limit_and_payload_bounds(site):
    client, sessions, email, password, _ = site
    login(site)
    v = novadesk(client)
    req = open_request(client, v, {})
    ev = client.get(f"{P}/vendors/{v['id']}/evidence").json()[0]
    scope = client.get(f"{P}/vendors/{v['id']}/passport").json()["approved_scope"]
    with sessions.begin() as session:
        session.scalar(select(m.User)).role = "VIEWER"
    assert client.post(P+"/vendors", json={"name":"Blocked","category":"SaaS","description":"x","owner":"Ops","scope":scope}).status_code == 403
    assert client.patch(f"{P}/vendors/{v['id']}", json={"owner":"Changed"}).status_code == 403
    assert client.post(P+"/requests", json={"vendor_id":v["id"],"base_version":1,"title":"T","description":"D","proposed_scope":{}}).status_code == 403
    assert client.patch(f"{P}/requests/{req['id']}", json={"revision":1,"proposed_scope":{}}).status_code == 403
    assert client.post(f"{P}/requests/{req['id']}/reject", json={"revision":1,"reason":"Denied"}).status_code == 403
    assert client.post(f"{P}/vendors/{v['id']}/evidence", json={"title":"Doc","evidence_type":"ISO_27001","reference":"ref","issued_at":"2025-01-01","expires_at":"2027-01-01"}).status_code == 403
    assert client.patch(f"{P}/evidence/{ev['id']}", json={"title":"Doc","evidence_type":"ISO_27001","reference":"ref","issued_at":"2025-01-01","expires_at":"2027-01-01","revision":ev["revision"]}).status_code == 403
    assert client.post(f"{P}/evidence/{ev['id']}/review", json={"revision":ev["revision"],"status":"ACCEPTED"}).status_code == 403

    assert client.post(P+"/auth/login", json={"email":email,"password":password,"padding":"x"*(130*1024)}).status_code == 413
    api._attempts.clear()
    for _ in range(12):
        assert client.post(P+"/auth/login", json={"email":email,"password":"wrong-password"}).status_code == 401
    assert client.post(P+"/auth/login", json={"email":email,"password":"wrong-password"}).status_code == 429


def test_change_password_and_workspace_user_management(site):
    client, sessions, email, password, token = site
    assert client.get(P+"/users", headers={"x-api-key": token}).status_code == 401
    assert client.post(P+"/auth/change-password", headers={"x-api-key": token},
                       json={"current_password": password, "new_password": secrets.token_urlsafe(16)}).status_code == 401

    login(site)
    new_pwd = secrets.token_urlsafe(18)
    assert client.post(P+"/auth/change-password", json={"current_password": "wrong", "new_password": new_pwd}).status_code == 401
    assert client.post(P+"/auth/change-password", json={"current_password": password, "new_password": password}).status_code == 422
    assert client.post(P+"/auth/change-password", json={"current_password": password, "new_password": "short"}).status_code == 422
    assert client.post(P+"/auth/change-password", json={"current_password": password, "new_password": new_pwd}).status_code == 200
    assert client.post(P+"/auth/logout").status_code == 200
    assert client.post(P+"/auth/login", json={"email": email, "password": password}).status_code == 401
    assert client.post(P+"/auth/login", json={"email": email, "password": new_pwd}).status_code == 200

    viewer_pwd = secrets.token_urlsafe(18)
    created = client.post(P+"/users", json={"email": "Viewer@Example.Invalid", "password": viewer_pwd, "role": "VIEWER"})
    assert created.status_code == 201, created.text
    viewer = created.json()
    assert viewer["email"] == "viewer@example.invalid" and "password_hash" not in created.text and viewer_pwd not in created.text
    assert client.post(P+"/users", json={"email": "viewer@example.invalid", "password": viewer_pwd, "role": "VIEWER"}).status_code == 409

    members = client.get(P+"/users").json()
    me_row = next(u for u in members if u["email"] == email)
    assert client.patch(f"{P}/users/{me_row['id']}", json={"is_active": False}).status_code == 409
    assert client.patch(f"{P}/users/{me_row['id']}", json={"role": "VIEWER"}).status_code == 409

    # Viewer can change own password, cannot manage users
    assert client.post(P+"/auth/login", json={"email": viewer["email"], "password": viewer_pwd}).status_code == 200
    assert client.get(P+"/users").status_code == 403
    assert client.post(P+"/users", json={"email": "other@example.invalid", "password": viewer_pwd, "role": "VIEWER"}).status_code == 403
    assert client.patch(f"{P}/users/{me_row['id']}", json={"role": "VIEWER"}).status_code == 403
    viewer_pwd2 = secrets.token_urlsafe(18)
    assert client.post(P+"/auth/change-password", json={"current_password": viewer_pwd, "new_password": viewer_pwd2}).status_code == 200

    # Reviewer promotes then deactivates the member, revoking active sessions
    assert client.post(P+"/auth/login", json={"email": email, "password": new_pwd}).status_code == 200
    promoted = client.patch(f"{P}/users/{viewer['id']}", json={"role": "REVIEWER"})
    assert promoted.status_code == 200 and promoted.json()["role"] == "REVIEWER"
    deactivated = client.patch(f"{P}/users/{viewer['id']}", json={"is_active": False})
    assert deactivated.status_code == 200 and deactivated.json()["is_active"] is False
    assert client.post(P+"/auth/login", json={"email": viewer["email"], "password": viewer_pwd2}).status_code == 401

    # Cross-workspace isolation
    with sessions.begin() as session:
        other_ws = m.Workspace(name="Separate Team")
        session.add(other_ws)
        session.flush()
        other_user = m.User(workspace_id=other_ws.id, email="alien@example.invalid",
                            password_hash=api.passwords.hash(viewer_pwd), role="REVIEWER")
        session.add(other_user)
        other_id = other_user.id
    assert client.patch(f"{P}/users/{other_id}", json={"is_active": False}).status_code == 404
    audit_text = client.get(P+"/audit").text
    assert new_pwd not in audit_text and viewer_pwd not in audit_text and viewer_pwd2 not in audit_text
