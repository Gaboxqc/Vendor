"""One entry point for project commands, the same on Windows and Linux.

Usage: python run.py <command>

Commands:
  dev               Run the API and the screens against the database on this PC
  migration "name"  Create a database migration from the changes in backend/app/models.py
  test              Run the backend and frontend tests
  types             Regenerate the TypeScript types in frontend/src/api/schema.d.ts from the API
  check             Run everything CI runs: tests, linting, types, migrations, dependencies, secrets
  admin <username>  Create the first admin account, asking for its password
  backup            Save a copy of the live database into backups/, which git ignores
"""

import os
import secrets as tokens
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
ENV_FILE = ROOT / ".env"
# openapi-typescript lives in its own folder with TypeScript 5 (decision 016).
TYPES_TOOL = FRONTEND / "tools" / "types"
SCHEMA_FILE = FRONTEND / "src" / "api" / "schema.d.ts"

# The PostgreSQL installed on the PC (decision 010). Its admin password is in .env.
LOCAL_HOST = "localhost"
LOCAL_PORT = 5432
LOCAL_DATABASES = {"DATABASE_URL": "vendor", "TEST_DATABASE_URL": "vendor_test"}


def load_env() -> None:
    """Read KEY=VALUE lines from .env into the environment. Values already set win."""
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def add_to_env_file(key: str, value: str) -> None:
    text = ENV_FILE.read_text(encoding="utf-8") if ENV_FILE.exists() else ""
    if text and not text.endswith("\n"):
        text += "\n"
    ENV_FILE.write_text(f"{text}{key}={value}\n", encoding="utf-8")
    os.environ[key] = value


def local_databases() -> int:
    """The first time, create the `vendor` user and the `vendor` and `vendor_test` databases on
    this PC, and write their addresses into .env. Later runs find the addresses and do nothing."""
    if all(os.environ.get(key) for key in LOCAL_DATABASES):
        return 0
    admin_password = os.environ.get("POSTGRES_SUPERUSER_PASSWORD")
    if not admin_password:
        print("The database addresses are not in .env, and neither is POSTGRES_SUPERUSER_PASSWORD.")
        print("Install PostgreSQL 17 (winget install PostgreSQL.PostgreSQL.17) and put its admin")
        print("password in .env as POSTGRES_SUPERUSER_PASSWORD=..., then run this again.")
        return 1

    import psycopg  # only installed with the backend packages
    from psycopg import sql

    password = tokens.token_hex(16)
    with psycopg.connect(
        host=LOCAL_HOST, port=LOCAL_PORT, user="postgres", password=admin_password,
        dbname="postgres", autocommit=True,
    ) as admin:
        role_exists = admin.execute("SELECT 1 FROM pg_roles WHERE rolname = 'vendor'").fetchone()
        statement = "ALTER ROLE {} WITH LOGIN PASSWORD {}" if role_exists else (
            "CREATE ROLE {} WITH LOGIN PASSWORD {}"
        )
        admin.execute(sql.SQL(statement).format(sql.Identifier("vendor"), sql.Literal(password)))
        for name in LOCAL_DATABASES.values():
            if not admin.execute("SELECT 1 FROM pg_database WHERE datname = %s", [name]).fetchone():
                admin.execute(
                    sql.SQL("CREATE DATABASE {} OWNER {}").format(
                        sql.Identifier(name), sql.Identifier("vendor")
                    )
                )
                print(f"Created the database {name}.")
    for key, name in LOCAL_DATABASES.items():
        os.environ.pop(key, None)
        url = f"postgresql+psycopg://vendor:{password}@{LOCAL_HOST}:{LOCAL_PORT}/{name}"
        lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
        ENV_FILE.write_text(
            "".join(f"{line}\n" for line in lines if not line.startswith(f"{key}=")),
            encoding="utf-8",
        )
        add_to_env_file(key, url)
    print("Wrote the database addresses into .env.")
    return 0


def alembic(*args: str, url_key: str = "DATABASE_URL") -> int:
    """Run Alembic in the backend folder against the database named by url_key."""
    env = {**os.environ, "DATABASE_URL": os.environ[url_key]}
    return subprocess.call([sys.executable, "-m", "alembic", *args], cwd=BACKEND, env=env)


def npm(*args: str, cwd: Path = FRONTEND) -> int:
    """Run npm in the frontend folder. On Windows npm is npm.cmd, which which() finds."""
    exe = shutil.which("npm")
    if exe is None:
        print("npm not found. Install Node.js 20.19 or newer.")
        return 1
    return subprocess.call([exe, *args], cwd=cwd)


def python(*args: str) -> int:
    """Run a Python module in the backend folder, with the same Python that runs this script."""
    return subprocess.call([sys.executable, "-m", *args], cwd=BACKEND)


def secrets() -> int:
    """Scan the history of the checked-out commit for secrets. CI always runs it; a PC without
    gitleaks skips it. Other branches are left out, so a throwaway branch cannot fail this one."""
    exe = shutil.which("gitleaks")
    if exe is None:
        if os.environ.get("CI"):
            print("gitleaks not found. CI must install it.")
            return 1
        print("WARNING: gitleaks is not installed, so secrets were not checked here.")
        print("CI still checks them. To check here too: winget install gitleaks")
        return 0
    return subprocess.call([exe, "git", "--redact", "--no-banner", "--log-opts=HEAD", str(ROOT)])


def generate_types(target: Path) -> int:
    """Write FastAPI's schema to a file, then turn it into TypeScript at target. Needs no database:
    the schema comes from the code."""
    if not (TYPES_TOOL / "node_modules").is_dir() and npm("ci", cwd=TYPES_TOOL) != 0:
        return 1
    with tempfile.TemporaryDirectory() as folder:
        schema = Path(folder) / "openapi.json"
        dump = "import json, sys; from app.main import app; json.dump(app.openapi(), sys.stdout)"
        with schema.open("w", encoding="utf-8") as out:
            if subprocess.call([sys.executable, "-c", dump], cwd=BACKEND, stdout=out) != 0:
                return 1
        exe = shutil.which("npx")
        if exe is None:
            print("npx not found. Install Node.js 20.19 or newer.")
            return 1
        return subprocess.call(
            [exe, "--no-install", "openapi-typescript", str(schema), "--output", str(target)],
            cwd=TYPES_TOOL,
        )


def types() -> int:
    return generate_types(SCHEMA_FILE)


def types_match() -> int:
    """Fail if schema.d.ts is not what the API gives now, so a changed field breaks CI (decision
    007). Line endings are ignored: git on Windows may check the file out with CRLF."""
    with tempfile.TemporaryDirectory() as folder:
        fresh = Path(folder) / "schema.d.ts"
        if generate_types(fresh) != 0:
            return 1
        expected = fresh.read_text(encoding="utf-8").splitlines()
        current = (
            SCHEMA_FILE.read_text(encoding="utf-8").splitlines() if SCHEMA_FILE.exists() else []
        )
    if expected != current:
        print(f"{SCHEMA_FILE.relative_to(ROOT)} does not match the API. Run: python run.py types")
        return 1
    print("The TypeScript types match the API.")
    return 0


def migrations() -> int:
    """Build the test database from the migrations, take it all the way back, build it again, and
    check that models.py has no change without a migration. CI gives TEST_DATABASE_URL; on the PC
    it comes from .env."""
    if not os.environ.get("TEST_DATABASE_URL"):
        if os.environ.get("CI"):
            print("TEST_DATABASE_URL is not set. CI must start a PostgreSQL.")
            return 1
        if local_databases() != 0:
            return 1
    for step in (["downgrade", "base"], ["upgrade", "head"], ["downgrade", "base"],
                 ["upgrade", "head"], ["check"]):
        print(f"alembic {' '.join(step)}", flush=True)
        if alembic(*step, url_key="TEST_DATABASE_URL") != 0:
            return 1
    return 0


def dev() -> int:
    """Prepare the database on this PC, bring it up to date, then run the API and the screens
    together until Ctrl+C."""
    if local_databases() != 0 or alembic("upgrade", "head") != 0:
        return 1
    if not os.environ.get("SEARCH_SECRET"):
        add_to_env_file("SEARCH_SECRET", tokens.token_urlsafe(32))
        print("Wrote a new SEARCH_SECRET into .env.")
    npm_exe = shutil.which("npm")
    if npm_exe is None:
        print("npm not found. Install Node.js: winget install OpenJS.NodeJS.LTS")
        return 1
    processes = [
        subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"],
            cwd=BACKEND,
        ),
        subprocess.Popen([npm_exe, "run", "dev"], cwd=FRONTEND),
    ]
    print("\nScreens: http://localhost:5173/vendor/   API: http://localhost:8000/api/health")
    print("Press Ctrl+C to stop.\n", flush=True)
    try:
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            process.wait()
    return 0


def migration() -> int:
    """Create a migration from the difference between models.py and the database."""
    name = sys.argv[2]
    if local_databases() != 0 or alembic("upgrade", "head") != 0:
        return 1
    return alembic("revision", "--autogenerate", "-m", name)


def admin() -> int:
    """Create an admin account in the database DATABASE_URL names, after bringing it up to date.
    The password is asked for, never taken as an argument, so it stays out of the shell history."""
    if not os.environ.get("DATABASE_URL") and local_databases() != 0:
        return 1
    if alembic("upgrade", "head") != 0:
        return 1
    return python("app.create_admin", sys.argv[2])


def backup() -> int:
    """Save the database LIVE_DATABASE_URL in .env names into backups/ (decision 030)."""
    return python("app.backup", str(ROOT / "backups"))


def test() -> int:
    backend = python("pytest")
    frontend = npm("test")
    return backend or frontend


CHECKS: list[tuple[str, Callable[[], int]]] = [
    ("Backend tests (pytest)", lambda: python("pytest")),
    ("Backend linting (ruff)", lambda: python("ruff", "check", ".")),
    ("Backend types (mypy)", lambda: python("mypy")),
    ("Database migrations (up, down, up)", migrations),
    ("Backend dependencies (pip-audit)", lambda: python("pip_audit", "--skip-editable")),
    ("Frontend types match the API (openapi-typescript)", types_match),
    ("Frontend tests (vitest)", lambda: npm("test")),
    ("Frontend linting (oxlint)", lambda: npm("run", "lint")),
    ("Frontend types (tsc)", lambda: npm("run", "types")),
    ("Frontend dependencies (npm audit)", lambda: npm("audit", "--audit-level=high")
     or npm("audit", "--audit-level=high", cwd=TYPES_TOOL)),
    ("Secrets (gitleaks)", secrets),
]


def check() -> int:
    """Run every check, even after one fails, then list what failed."""
    failed = []
    for name, run in CHECKS:
        print(f"\n=== {name} ===", flush=True)
        if run() != 0:
            failed.append(name)
    print()
    if failed:
        print("FAILED:")
        for name in failed:
            print(f"  - {name}")
        return 1
    print(f"All {len(CHECKS)} checks passed.")
    return 0


COMMANDS = {
    "dev": dev, "migration": migration, "test": test, "types": types, "check": check,
    "admin": admin, "backup": backup,
}


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    expected_args = 3 if command in ("migration", "admin") else 2
    if command not in COMMANDS or len(sys.argv) != expected_args:
        print(__doc__)
        return 2
    load_env()
    return COMMANDS[command]()


if __name__ == "__main__":
    sys.exit(main())
