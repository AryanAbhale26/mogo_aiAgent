"""Create the first administrator (there is no public sign-up).

Run from backend/:
    .venv\\Scripts\\python.exe -m app.scripts.create_admin
"""

import getpass
import sys

from app.core.config import get_settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import connect
from app.services import audit_service, user_service


def main() -> int:
    settings = get_settings()
    client, db = connect(settings)
    try:
        ensure_indexes(db)
        name = input("Admin name: ").strip()
        email = input("Admin email: ").strip()
        password = getpass.getpass("Password (min 10 characters, hidden): ")
        if getpass.getpass("Repeat password: ") != password:
            print("Passwords don't match.")
            return 1
        if not name or "@" not in email or len(password) < 10:
            print("Enter a name, a valid email and a password of at least 10 characters.")
            return 1
        try:
            user = user_service.create_user(db, name=name, email=email, password=password, role="ADMIN")
        except user_service.UserError as exc:
            print(exc.message)
            return 1
        audit_service.record(db, action="user.created", resource_type="user", resource_id=str(user["_id"]),
                             actor_email="cli:create_admin", metadata={"email": user["email"], "role": "ADMIN"})
        print(f"Admin created: {user['email']} (database '{settings.mongodb_database}')")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
