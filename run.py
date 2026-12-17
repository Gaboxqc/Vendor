"""One entry point for project commands, the same on Windows and Linux.

Usage: python run.py <command>

Commands:
  test    Run the backend and frontend tests
  check   Run everything CI runs: tests, linting, types, dependencies, secrets
"""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def npm(*args: str) -> int:
    """Run npm in the frontend folder. On Windows npm is npm.cmd, which which() finds."""
    exe = shutil.which("npm")
    if exe is None:
        print("npm not found. Install Node.js 20.19 or newer.")
        return 1
    return subprocess.call([exe, *args], cwd=FRONTEND)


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


def test() -> int:
    backend = python("pytest")
    frontend = npm("test")
    return backend or frontend


CHECKS: list[tuple[str, Callable[[], int]]] = [
    ("Backend tests (pytest)", lambda: python("pytest")),
    ("Backend linting (ruff)", lambda: python("ruff", "check", ".")),
    ("Backend types (mypy)", lambda: python("mypy")),
    ("Backend dependencies (pip-audit)", lambda: python("pip_audit", "--skip-editable")),
    ("Frontend tests (vitest)", lambda: npm("test")),
    ("Frontend linting (oxlint)", lambda: npm("run", "lint")),
    ("Frontend types (tsc)", lambda: npm("run", "types")),
    ("Frontend dependencies (npm audit)", lambda: npm("audit", "--audit-level=high")),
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


COMMANDS = {"test": test, "check": check}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        return 2
    return COMMANDS[sys.argv[1]]()


if __name__ == "__main__":
    sys.exit(main())
