"""Create the first admin: `python run.py admin <username>`. The password is typed twice and never
shown, saved or logged. Against Neon, set DATABASE_URL to its address for that one run."""

import sys
from datetime import UTC, datetime
from getpass import getpass

from app import db
from app.accounts import AccountError, create_account


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python -m app.create_admin <username>")
        return 2
    password = getpass("Password: ")
    if getpass("The same password again: ") != password:
        print("The two passwords are different. Nothing was created.")
        return 1
    try:
        create_account(db.engine(), argv[1], password, datetime.now(UTC), is_admin=True)
    except AccountError as problem:
        print(f"{problem} Nothing was created.")
        return 1
    print(f"Created the admin account {argv[1].strip().lower()}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
