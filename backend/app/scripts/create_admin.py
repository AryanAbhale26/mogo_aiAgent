"""Create accounts from the command line (there is no public sign-up).

The first run creates the SUPERADMIN (Mogo's own operator, who belongs to no company).
Later runs create a company admin, creating the company if needed. Normally the super
admin does that in the website instead.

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
        workspace_service.migrate_to_workspaces(db, settings.default_workspace_name)
        workspace_service.migrate_platform_owner(db)
        first = db.users.count_documents({"role": "SUPERADMIN"}, limit=1) == 0
        if first:
            print("No super admin yet: creating the SUPERADMIN account.")
            company = None
        else:
            company = input(f"Company name [{settings.default_workspace_name}]: ").strip()
            company = company or settings.default_workspace_name
        name = input("Name: ").strip()
        email = input("Email: ").strip()
        password = getpass.getpass("Password (min 10 characters, hidden): ")
        if getpass.getpass("Repeat password: ") != password:
            print("Passwords don't match.")
            return 1
        if not name or "@" not in email or len(password) < 10:
            print("Enter a name, a valid email and a password of at least 10 characters.")
            return 1
        try:
            wid = None
            if company:
                ws = db.workspaces.find_one({"slug": workspace_service.slugify(company)})
                wid = str((ws or workspace_service.create(db, company))["_id"])
            role = "SUPERADMIN" if first else "ADMIN"
            user = user_service.create_user(db, name=name, email=email, password=password, role=role,
                                            workspace_id=wid)
        except (user_service.UserError, workspace_service.WorkspaceError) as exc:
            print(exc.message)
            return 1
        audit_service.record(db, action="user.created", resource_type="user", resource_id=str(user["_id"]),
                             actor_email="cli:create_admin", workspace_id=wid,
                             metadata={"email": user["email"], "role": role})
        where = f" for company '{company}'" if company else ""
        print(f"Created {role} {user['email']}{where}.")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
