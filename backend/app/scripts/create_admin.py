"""Create an administrator for a company workspace (there is no public sign-up).

The workspace is created if it doesn't exist. The very first user ever created becomes
the platform owner, who can then create and suspend other companies' workspaces.

Run from backend/:
    .venv\\Scripts\\python.exe -m app.scripts.create_admin
"""

import getpass
import sys

from app.core.config import get_settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import connect
from app.services import audit_service, user_service, workspace_service


def main() -> int:
    settings = get_settings()
    client, db = connect(settings)
    try:
        ensure_indexes(db)
        company = input(f"Company / workspace name [{settings.default_workspace_name}]: ").strip()
        company = company or settings.default_workspace_name
        name = input("Admin name: ").strip()
        email = input("Admin email: ").strip()
        password = getpass.getpass("Password (min 10 characters, hidden): ")
        if getpass.getpass("Repeat password: ") != password:
            print("Passwords don't match.")
            return 1
        if not name or "@" not in email or len(password) < 10:
            print("Enter a name, a valid email and a password of at least 10 characters.")
            return 1
        workspace_service.migrate_to_workspaces(db, settings.default_workspace_name)
        ws = db.workspaces.find_one({"slug": workspace_service.slugify(company)})
        try:
            ws = ws or workspace_service.create(db, company)
            first_ever = db.users.count_documents({}, limit=1) == 0
            user = user_service.create_user(db, name=name, email=email, password=password, role="ADMIN",
                                            workspace_id=str(ws["_id"]), is_platform_owner=first_ever)
        except (user_service.UserError, workspace_service.WorkspaceError) as exc:
            print(exc.message)
            return 1
        audit_service.record(db, action="user.created", resource_type="user", resource_id=str(user["_id"]),
                             actor_email="cli:create_admin", workspace_id=str(ws["_id"]),
                             metadata={"email": user["email"], "role": "ADMIN"})
        owner = " - platform owner" if user["is_platform_owner"] else ""
        print(f"Admin created: {user['email']} in workspace '{ws['name']}'{owner}")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
