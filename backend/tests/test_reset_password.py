import pytest

from app.core.security import verify_password
from app.scripts import reset_password
from app.services import user_service
from tests.conftest import PASSWORD, add_user

NEW = "brand-new-password-42"


def test_new_password_works_and_old_one_stops(client, db):
    add_user(db, email="boss@example.com", role="SUPERADMIN")
    user_service.set_password(db, email="  BOSS@example.com ", new_password=NEW)
    old = client.post("/api/auth/login", json={"email": "boss@example.com", "password": PASSWORD})
    new = client.post("/api/auth/login", json={"email": "boss@example.com", "password": NEW})
    assert old.status_code == 401
    assert new.status_code == 200


def test_reset_signs_the_user_out_everywhere(client, db):
    add_user(db)
    client.post("/api/auth/login", json={"email": "emp@example.com", "password": PASSWORD})
    assert db.refresh_tokens.count_documents({}) == 1
    user_service.set_password(db, email="emp@example.com", new_password=NEW)
    assert db.refresh_tokens.count_documents({}) == 0
    assert client.post("/api/auth/refresh").status_code == 401


def test_password_is_stored_hashed(db):
    user = add_user(db)
    user_service.set_password(db, email="emp@example.com", new_password=NEW)
    stored = db.users.find_one({"_id": user["_id"]})["password_hash"]
    assert stored != NEW and verify_password(NEW, stored)


@pytest.mark.parametrize("bad, message", [
    ("short", "at least 10"),
    ("x" * 73, "at most 72 bytes"),
])
def test_bad_passwords_are_rejected(db, bad, message):
    add_user(db)
    with pytest.raises(user_service.UserError, match=message):
        user_service.set_password(db, email="emp@example.com", new_password=bad)


def test_unknown_email_is_rejected(db):
    with pytest.raises(user_service.UserError) as exc:
        user_service.set_password(db, email="ghost@example.com", new_password=NEW)
    assert exc.value.status_code == 404


class _NoCloseClient:
    def close(self):
        pass


def _run_cli(monkeypatch, db, typed_email, passwords, argv=None):
    monkeypatch.setattr(reset_password, "connect", lambda settings: (_NoCloseClient(), db))
    monkeypatch.setattr("builtins.input", lambda prompt="": typed_email)
    answers = iter(passwords)
    monkeypatch.setattr(reset_password.getpass, "getpass", lambda prompt="": next(answers))
    return reset_password.main(argv or [])


def test_cli_resets_and_writes_an_audit_entry(monkeypatch, db, capsys):
    add_user(db, email="boss@example.com", role="SUPERADMIN")
    assert _run_cli(monkeypatch, db, "boss@example.com", [NEW, NEW]) == 0
    assert "Password changed for SUPERADMIN boss@example.com" in capsys.readouterr().out
    entry = db.audit_logs.find_one({"action": "user.password_reset"})
    assert entry["actor_email"] == "cli:reset_password"
    assert NEW not in str(entry)


def test_cli_refuses_when_passwords_dont_match(monkeypatch, db, capsys):
    add_user(db)
    assert _run_cli(monkeypatch, db, "emp@example.com", [NEW, NEW + "x"]) == 1
    assert "don't match" in capsys.readouterr().out
    assert verify_password(PASSWORD, db.users.find_one({"email": "emp@example.com"})["password_hash"])


def test_cli_list_shows_admin_emails(monkeypatch, db, capsys):
    add_user(db, email="boss@example.com", role="SUPERADMIN")
    add_user(db, email="admin@example.com", role="ADMIN")
    add_user(db, email="emp@example.com")
    assert _run_cli(monkeypatch, db, "", [], argv=["--list"]) == 0
    out = capsys.readouterr().out
    assert "boss@example.com" in out and "admin@example.com" in out and "emp@example.com" not in out
