"""The monthly backup: `python run.py backup` (task 26, decision 030).

It saves Vendor's tables (`vendor_...`) from the live database, the Gabox API's, which
LIVE_DATABASE_URL in .env names (decision 032), with PostgreSQL's own `pg_dump`, into one file that
git ignores. The password goes to `pg_dump` in its environment, never
in its arguments, so it does not show in the list of running programs. `backend/README.md` has the
steps to restore."""

import glob
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.engine import URL, make_url

from app.api import MANAGUA

URL_KEY = "LIVE_DATABASE_URL"
TABLES = "vendor_*"
# Where the PostgreSQL 17 installer puts its programs on Windows, when they are not on the PATH.
WINDOWS_PROGRAMS = "C:/Program Files/PostgreSQL/*/bin/pg_dump.exe"


@dataclass(frozen=True)
class Dump:
    """A `pg_dump` run: its arguments and the variables to add to its environment."""

    args: list[str]
    env: dict[str, str]


def file_name(now: datetime) -> str:
    """`vendor-2026-12-18-1830.dump`, by the clock in Managua."""
    return f"vendor-{now.astimezone(MANAGUA):%Y-%m-%d-%H%M}.dump"


def dump(pg_dump: str, url: str, target: Path) -> Dump:
    """The `pg_dump` run that saves the database at `url` into `target`, in PostgreSQL's own
    compressed format that `pg_restore` reads. Only Vendor's tables: the database also holds the
    Gabox API's other projects. The driver name SQLAlchemy needs is dropped, since
    `pg_dump` does not know it, and the password moves to PGPASSWORD."""
    parsed = make_url(url)
    password = parsed.password
    plain = URL.create("postgresql", username=parsed.username, host=parsed.host,
                       port=parsed.port, database=parsed.database, query=parsed.query)
    env = {"PGPASSWORD": str(password)} if password is not None else {}
    return Dump(
        args=[pg_dump, "--format=custom", "--no-owner", "--no-privileges", f"--table={TABLES}",
              f"--file={target}", f"--dbname={plain.render_as_string(hide_password=False)}"],
        env=env,
    )


def find_pg_dump() -> str | None:
    """`pg_dump` on the PATH, or else the newest one the Windows installer put in Program Files."""
    found = shutil.which("pg_dump")
    if found:
        return found
    installed = sorted(glob.glob(WINDOWS_PROGRAMS), key=lambda p: int(Path(p).parts[-3]))
    return installed[-1] if installed else None


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python -m app.backup <folder>")
        return 2
    url = os.environ.get(URL_KEY)
    if not url:
        print(f"{URL_KEY} is not in .env. Copy the Gabox API's DATABASE_URL from Vercel into")
        print(f".env as {URL_KEY}=..., then run this again. It never goes in the repo.")
        return 1
    pg_dump = find_pg_dump()
    if pg_dump is None:
        print("pg_dump not found. Install PostgreSQL 17 (winget install PostgreSQL.PostgreSQL.17).")
        return 1

    folder = Path(argv[1])
    folder.mkdir(exist_ok=True)
    target = folder / file_name(datetime.now(UTC))
    run = dump(pg_dump, url, target)
    # The program is pg_dump, found above; the address is Gabriel's own, from .env.
    if subprocess.call(run.args, env={**os.environ, **run.env}) != 0:  # noqa: S603
        target.unlink(missing_ok=True)  # never leave half a backup that looks whole
        print("The backup failed. Nothing was saved.")
        return 1
    print(f"Saved {target} ({target.stat().st_size / 1024:,.0f} KB).")
    print("It holds every account and password hash: keep it private, never on GitHub.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
