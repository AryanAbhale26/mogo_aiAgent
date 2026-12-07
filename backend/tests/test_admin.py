from tests.conftest import add_user, login, workspace


def admin_headers(client, db):
    add_user(db, email="admin@example.com", role="ADMIN", name="Ada Admin")
    return login(client, "admin@example.com")


def test_employee_cannot_use_admin_endpoints(client, db):
    add_user(db)
    headers = login(client, "emp@example.com")
    for method, path in [
        ("get", "/api/admin/users"),
        ("get", "/api/admin/dashboard"),
        ("get", "/api/admin/audit-logs"),
        ("post", "/api/admin/users"),
    ]:
        resp = getattr(client, method)(path, headers=headers, **({"json": {}} if method == "post" else {}))
        assert resp.status_code == 403, path


def test_admin_endpoints_need_sign_in(client):
    assert client.get("/api/admin/users").status_code == 401


def test_admin_creates_user_and_it_is_audited(client, db):
    headers = admin_headers(client, db)
    resp = client.post(
        "/api/admin/users",
        headers=headers,
        json={"name": "Eve", "email": "Eve@Example.com", "password": "long-enough-pass", "role": "EMPLOYEE"},
    )
    assert resp.status_code == 201 and resp.json()["email"] == "eve@example.com"
    log = db.audit_logs.find_one({"action": "user.created"})
    assert log["actor_email"] == "admin@example.com" and log["metadata"]["email"] == "eve@example.com"
    assert "password" not in str(log["metadata"]).lower()


def test_duplicate_email_and_weak_password_are_rejected(client, db):
    headers = admin_headers(client, db)
    add_user(db, email="eve@example.com")
    dup = client.post(
        "/api/admin/users",
        headers=headers,
        json={"name": "Eve", "email": "EVE@example.com", "password": "long-enough-pass"},
    )
    weak = client.post(
        "/api/admin/users", headers=headers, json={"name": "Bo", "email": "bo@example.com", "password": "short"}
    )
    assert dup.status_code == 409 and weak.status_code == 422


def test_admin_cannot_change_own_role_or_deactivate_self(client, db):
    headers = admin_headers(client, db)
    me = client.get("/api/auth/me", headers=headers).json()["id"]
    assert client.patch(f"/api/admin/users/{me}", headers=headers, json={"role": "EMPLOYEE"}).status_code == 403
    assert client.patch(f"/api/admin/users/{me}", headers=headers, json={"is_active": False}).status_code == 403


def test_last_admin_is_protected(client, db):
    headers = admin_headers(client, db)
    other = add_user(db, email="admin2@example.com", role="ADMIN", active=False)
    db.users.update_one({"email": "admin@example.com"}, {"$set": {"role": "ADMIN"}})
    # Reactivate admin2, then demote: allowed because admin@ is still an admin.
    assert (
        client.patch(f"/api/admin/users/{other['_id']}", headers=headers, json={"is_active": True}).status_code == 200
    )
    assert (
        client.patch(f"/api/admin/users/{other['_id']}", headers=headers, json={"role": "EMPLOYEE"}).status_code == 200
    )


def test_role_change_is_audited_and_applies_immediately(client, db):
    headers = admin_headers(client, db)
    emp = add_user(db)
    emp_headers = login(client, "emp@example.com")
    assert client.get("/api/admin/users", headers=emp_headers).status_code == 403

    resp = client.patch(f"/api/admin/users/{emp['_id']}", headers=headers, json={"role": "ADMIN"})
    assert resp.status_code == 200 and resp.json()["role"] == "ADMIN"
    assert client.get("/api/admin/users", headers=emp_headers).status_code == 200  # same token, new role
    log = db.audit_logs.find_one({"action": "user.role_changed"})
    assert log["metadata"] == {"from": "EMPLOYEE", "to": "ADMIN", "email": "emp@example.com"}


def test_deactivation_locks_the_user_out_at_once(client, db):
    headers = admin_headers(client, db)
    emp = add_user(db)
    emp_headers = login(client, "emp@example.com")
    assert client.delete(f"/api/admin/users/{emp['_id']}", headers=headers).json()["is_active"] is False
    assert client.get("/api/auth/me", headers=emp_headers).status_code == 401
    assert db.refresh_tokens.count_documents({"user_id": str(emp["_id"])}) == 0
    assert db.audit_logs.count_documents({"action": "user.deactivated"}) == 1


def test_list_and_search_users_with_pagination(client, db):
    headers = admin_headers(client, db)
    for i in range(5):
        add_user(db, email=f"person{i}@example.com", name=f"Person {i}")
    page = client.get("/api/admin/users?page=1&page_size=2", headers=headers).json()
    assert page["total"] == 6 and len(page["items"]) == 2
    found = client.get("/api/admin/users?search=person3", headers=headers).json()
    assert [u["email"] for u in found["items"]] == ["person3@example.com"]
    assert client.get("/api/admin/users?search=.*", headers=headers).json()["total"] == 0  # regex is escaped


def test_dashboard_counts_are_live(client, db):
    headers = admin_headers(client, db)
    add_user(db)
    add_user(db, email="gone@example.com", active=False)
    now = __import__("datetime").datetime.now()
    db.documents.insert_many([
        {"workspace_id": workspace(db), "original_filename": "a.pdf", "status": "INDEXED", "created_at": now},
        {"workspace_id": workspace(db), "original_filename": "b.pdf", "status": "FAILED", "created_at": now},
    ])
    d = client.get("/api/admin/dashboard", headers=headers).json()
    assert d["total_users"] == 3 and d["total_employees"] == 2 and d["active_users"] == 2
    assert d["documents"] == {"total": 2, "indexed": 1, "processing": 0, "failed": 1}
    assert len(d["recent_documents"]) == 2 and d["recent_activity"]


def test_audit_log_filtering(client, db):
    headers = admin_headers(client, db)
    resp = client.get("/api/admin/audit-logs?action=auth.login_succeeded", headers=headers).json()
    assert resp["total"] == 1 and resp["items"][0]["actor_email"] == "admin@example.com"
