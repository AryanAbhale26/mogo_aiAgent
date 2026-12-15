"""Create a demo account that can ask only a few questions, or give it a fresh allowance.

The demo account is the ADMIN of its own company (default "Demo") marked as a demo, so it can
upload a few documents and chat, but can't open Users, Audit, Settings or Evals. It has a question
limit; when it's used up, DEMO_NOTIFY_EMAIL gets a "Reset demo" link. Re-running this command
also refills the questions (it doesn't delete uploads or chats; the emailed link does).

Run from backend/ (it uses the MONGODB_URI in .env):
    .venv\\Scripts\\python.exe -m app.scripts.demo_user              # demo@example.com, company "Demo", 4 questions
    .venv\\Scripts\\python.exe -m app.scripts.demo_user --limit 10   # reset with 10 questions
    .venv\\Scripts\\python.exe -m app.scripts.demo_user --email x@example.com --company Acme
"""

import argparse
import getpass
import sys

from app.core.config import get_settings
from app.database.indexes import ensure_indexes
from app.database.mongodb import connect
from app.services import audit_service, user_service, workspace_service


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create or reset a demo account with a question limit.")
    parser.add_argument("--email", default="demo@example.com", help="login email (default: demo@example.com)")
    parser.add_argument("--name", default="Demo Visitor", help="display name")
    parser.add_argument("--company", default="Demo", help="company the demo account chats with (default: Demo)")
    parser.add_argument("--limit", type=int, default=4, help="how many questions it may ask (default: 4)")
    args = parser.parse_args(argv)
    if args.limit < 1:
        print("--limit must be at least 1.")
        return 1

    client, db = connect(get_settings())
    try:
        ensure_indexes(db)
        existing = user_service.get_by_email(db, args.email)
        if existing is None:
            password = getpass.getpass(
                f"Password for {args.email} ({user_service.MIN_PASSWORD_CHARS}+ characters, hidden): ")
            if getpass.getpass("Repeat password: ") != password:
                print("Passwords don't match.")
                return 1
            try:
                user_service.check_new_password(password)
                ws = db.workspaces.find_one({"slug": workspace_service.slugify(args.company)})
                wid = str((ws or workspace_service.create(db, args.company))["_id"])
                created = user_service.create_user(db, name=args.name, email=args.email, password=password,
                                                   role="ADMIN", workspace_id=wid)
                db.users.update_one({"_id": created["_id"]}, {"$set": {"is_demo": True}})
            except (user_service.UserError, workspace_service.WorkspaceError) as exc:
                print(exc.message)
                return 1
            audit_service.record(db, action="user.created", resource_type="user", resource_id=str(created["_id"]),
                                 actor_email="cli:demo_user", workspace_id=wid,
                                 metadata={"email": created["email"], "role": "ADMIN", "demo": True})
            print(f"Created demo account {created['email']} in company '{args.company}'.")
        elif not existing.get("is_demo"):
            print(f"{existing['email']} is a real {existing['role']} account, not a demo account. Pick another email.")
            return 1

        user = user_service.set_question_limit(db, email=args.email, limit=args.limit)
        audit_service.record(db, action="user.question_limit_set", resource_type="user", resource_id=str(user["_id"]),
                             actor_email="cli:demo_user", workspace_id=user.get("workspace_id"),
                             metadata={"email": user["email"], "limit": args.limit})
        print(f"{user['email']} can ask {args.limit} questions.")
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    sys.exit(main())
