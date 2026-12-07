from tests.conftest import PASSWORD, add_user, login


def test_login_returns_token_user_and_cookie(client, db):
    add_user(db, email="Emp@Example.com")
    resp = client.post("/api/auth/login", json={"email": "  EMP@example.COM ", "password": PASSWORD})
    assert resp.status_code == 200
    body = resp.json()
    assert body["user"]["email"] == "emp@example.com" and body["user"]["role"] == "EMPLOYEE"
    assert "password_hash" not in body["user"]
    assert "mogo_refresh" in resp.cookies
    assert db.audit_logs.count_documents({"action": "auth.login_succeeded"}) == 1


def test_wrong_password_and_unknown_email_look_the_same(client, db):
    add_user(db)
    wrong = client.post("/api/auth/login", json={"email": "emp@example.com", "password": "nope-nope-nope"})
    unknown = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "nope-nope-nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json()["detail"] == unknown.json()["detail"]
    reasons = {a["metadata"]["reason"] for a in db.audit_logs.find({"action": "auth.login_failed"})}
    assert reasons == {"wrong_password", "unknown_email"}


def test_password_is_hashed(db):
    user = add_user(db)
    assert user["password_hash"] != PASSWORD and user["password_hash"].startswith("$2")


def test_deactivated_account_cannot_sign_in(client, db):
    add_user(db, active=False)
    resp = client.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD})
    assert resp.status_code == 401 and "deactivated" in resp.json()["detail"]


def test_me_needs_a_valid_token(client, db):
    add_user(db)
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    me = client.get("/api/auth/me", headers=login(client, "emp@example.com"))
    assert me.status_code == 200 and me.json()["email"] == "emp@example.com"


def test_refresh_rotates_and_old_token_stops_working(client, db):
    add_user(db)
    client.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD})
    old = client.cookies.get("mogo_refresh")
    first = client.post("/api/auth/refresh")
    assert first.status_code == 200 and first.json()["access_token"]
    assert client.cookies.get("mogo_refresh") != old
    client.cookies.clear()
    client.cookies.set("mogo_refresh", old)  # replay the used token
    assert client.post("/api/auth/refresh").status_code == 401


def test_logout_ends_the_session(client, db):
    add_user(db)
    headers = login(client, "emp@example.com")
    assert client.post("/api/auth/logout", headers=headers).status_code == 204
    assert client.post("/api/auth/refresh").status_code == 401
    assert db.refresh_tokens.count_documents({}) == 0
    assert db.audit_logs.count_documents({"action": "auth.logout"}) == 1


def test_there_is_no_public_signup(client):
    resp = client.post("/api/auth/register", json={"email": "x@y.z", "password": "whatever-123", "role": "ADMIN"})
    assert resp.status_code in (404, 405)
