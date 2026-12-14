"""Reset a forgotten password from the command line (there is no "forgot password" email).

Works for any account, including the SUPERADMIN. The user is signed out everywhere.

Run from backend/ (it uses the MONGODB_URI in .env):
    .venv\\Scripts\\python.exe -m app.scripts.reset_password
    .venv\\Scripts\\python.exe -m app.scripts.reset_password --list   # show account emails first
"""

import argparse
import getpass
import sys

from app.core.config import get_settings
from app.database.mongodb import connect
from app.services import audit_service, user_service


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reset a user's password.")
    parser.add_argument("--list", action="store_true", help="list SUPERADMIN and ADMIN emails, then exit")
    args = parser.parse_args(argv)

    client, db = connect(get_settings())
    try:
        if args.list:
            for u in db.users.find({"role": {"$in": ["SUPERADMIN", "ADMIN"]}}, {"email": 1, "role": 1}):
                print(f"{u['role']:<10} {u['email']}")
            return 0

        email = input("Email: ").strip()
        password = getpass.getpass(
            f"New password ({user_service.MIN_PASSWORD_CHARS}-{user_service.MAX_PASSWORD_BYTES} characters, hidden): ")
        if getpass.getpass("Repeat password: ") != password:
            print("Passwords don't match.")
            return 1
        try:
            user = user_service.set_password(db, email=email, new_password=password)
        except user_service.UserError as exc:
            print(exc.message)
            return 1
        audit_service.record(db, action="user.password_reset", resource_type="user", resource_id=str(user["_id"]),
                             actor_email="cli:reset_password", workspace_id=user.get("workspace_id"),
                             metadata={"email": user["email"], "role": user["role"]})
        print(f"Password changed for {user['role']} {user['email']}. They have been signed out everywhere.")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
