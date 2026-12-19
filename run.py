"""One entry point for project commands, the same on Windows and Linux.

Usage: python run.py <command>

Commands:
  dev               Run the screens and the search engine on this PC, against the Gabox API
  test              Run the search engine's and the screens' tests
  types             Regenerate the TypeScript types in frontend/src/api/schema.d.ts from the API
  check             Run everything CI runs: tests, linting, types, dependencies, secrets
  backup            Save a copy of Vendor's live tables into backups/, which git ignores

The data, logins and accounts live in the Gabox API (decision 032); its repo, gabox-api, has the
database, migrations and the command that copies the old database.
"""

import os
import secrets as tokens
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
ENV_FILE = ROOT / ".env"
# openapi-typescript lives in its own folder with TypeScript 5 (decision 016).
TYPES_TOOL = FRONTEND / "tools" / "types"
SCHEMA_FILE = FRONTEND / "src" / "api" / "schema.d.ts"

# Where the screens' types come from: the Gabox API's Vendor section (decision 032).
# VENDOR_OPENAPI_URL points at a local one, such as http://localhost:8000/vendor/openapi.json.
OPENAPI_URL = "https://api.gabrielmayorga.dev/vendor/openapi.json"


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
    """Read the Gabox API's schema for Vendor, then turn it into TypeScript at target."""
    if not (TYPES_TOOL / "node_modules").is_dir() and npm("ci", cwd=TYPES_TOOL) != 0:
        return 1
    url = os.environ.get("VENDOR_OPENAPI_URL") or OPENAPI_URL
    with tempfile.TemporaryDirectory() as folder:
        schema = Path(folder) / "openapi.json"
        try:
            # The address is Vendor's own API, or the one the person set in .env.
            # Cloudflare in front of the API refuses Python's default User-Agent.
            request = urllib.request.Request(url, headers={"User-Agent": "vendor-run-py"})
            with urllib.request.urlopen(request, timeout=60) as answer:  # noqa: S310
                schema.write_bytes(answer.read())
        except OSError as failed:
            print(f"Could not read the API's schema at {url}: {failed}")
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


def dev() -> int:
    """Run the screens and the search engine together until Ctrl+C. The screens send /vendor/api
    to a Gabox API running on this PC at http://localhost:8000 (`uvicorn main:app`), and
    the engine sends its results to VENDOR_API_URL."""
    if not os.environ.get("SEARCH_SECRET"):
        add_to_env_file("SEARCH_SECRET", tokens.token_urlsafe(32))
        print("Wrote a new SEARCH_SECRET into .env. A local Gabox API needs the same value.")
    npm_exe = shutil.which("npm")
    if npm_exe is None:
        print("npm not found. Install Node.js: winget install OpenJS.NodeJS.LTS")
        return 1
    processes = [
        subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--reload", "--port", "8001"],
            cwd=BACKEND,
        ),
        subprocess.Popen([npm_exe, "run", "dev"], cwd=FRONTEND),
    ]
    print("\nScreens: http://localhost:5173/vendor/   Engine: http://localhost:8001/api/health")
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


def backup() -> int:
    """Save Vendor's tables from the database LIVE_DATABASE_URL in .env names into backups/
    (decisions 030 and 032)."""
    return python("app.backup", str(ROOT / "backups"))


def test() -> int:
    backend = python("pytest")
    frontend = npm("test")
    return backend or frontend


CHECKS: list[tuple[str, Callable[[], int]]] = [
    ("Backend tests (pytest)", lambda: python("pytest")),
    ("Backend linting (ruff)", lambda: python("ruff", "check", ".")),
    ("Backend types (mypy)", lambda: python("mypy")),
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


COMMANDS = {"dev": dev, "test": test, "types": types, "check": check, "backup": backup}


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command not in COMMANDS or len(sys.argv) != 2:
        print(__doc__)
        return 2
    load_env()
    return COMMANDS[command]()


if __name__ == "__main__":
    sys.exit(main())
