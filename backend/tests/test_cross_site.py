"""A website on one domain (e.g. Vercel) calling this API on another (e.g. Render)."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.conftest import PASSWORD, add_user, make_service


def client_for(db, settings, knowledge_base, mailer, **overrides):
    s = settings.model_copy(update=overrides)
    return TestClient(create_app(chat_service=make_service(), settings=s, db=db,
                                 knowledge_base=knowledge_base, mailer=mailer))


def test_cross_site_cookie_is_samesite_none_and_secure(db, settings, knowledge_base, mailer):
    add_user(db)
    with client_for(db, settings, knowledge_base, mailer, refresh_cookie_samesite="none") as c:
        resp = c.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD})
    cookie = resp.headers["set-cookie"].lower()
    assert "samesite=none" in cookie and "secure" in cookie and "httponly" in cookie


def test_default_cookie_stays_lax(client, db):
    add_user(db)
    cookie = client.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD})
    assert "samesite=lax" in cookie.headers["set-cookie"].lower()


def test_logout_clears_the_cross_site_cookie_with_the_same_options(db, settings, knowledge_base, mailer):
    add_user(db)
    with client_for(db, settings, knowledge_base, mailer, refresh_cookie_samesite="none") as c:
        token = c.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD}).json()
        resp = c.post("/api/auth/logout", headers={"Authorization": f"Bearer {token['access_token']}"})
    cleared = resp.headers["set-cookie"].lower()
    assert "max-age=0" in cleared and "samesite=none" in cleared and "secure" in cleared


def test_frontend_and_extra_origins_may_call_the_api(db, settings, knowledge_base, mailer):
    with client_for(db, settings, knowledge_base, mailer, frontend_url="https://mogo.vercel.app",
                    cors_origins="https://preview-1.vercel.app, https://preview-2.vercel.app/") as c:
        for origin in ("https://mogo.vercel.app", "https://preview-2.vercel.app"):
            pre = c.options("/api/auth/login", headers={"Origin": origin, "Access-Control-Request-Method": "POST"})
            assert pre.headers.get("access-control-allow-origin") == origin
            assert pre.headers.get("access-control-allow-credentials") == "true"
        other = c.options("/api/auth/login", headers={"Origin": "https://evil.example",
                                                      "Access-Control-Request-Method": "POST"})
        assert "access-control-allow-origin" not in other.headers


def test_allowed_origins_list():
    s = Settings(_env_file=None, frontend_url="https://a.app/", cors_origins="https://b.app,,https://a.app")
    assert s.allowed_origins == ["https://a.app", "https://b.app"]


def test_super_admin_company_header_is_allowed_cross_site(db, settings, knowledge_base, mailer):
    """The super admin's screens send X-Workspace-Id; a cross-site preflight must allow it."""
    with client_for(db, settings, knowledge_base, mailer, frontend_url="https://mogo.vercel.app") as c:
        pre = c.options("/api/admin/settings", headers={
            "Origin": "https://mogo.vercel.app",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,x-workspace-id",
        })
    assert pre.status_code == 200, pre.text
    assert "x-workspace-id" in pre.headers.get("access-control-allow-headers", "").lower()
