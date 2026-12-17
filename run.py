"""One entry point for project commands, the same on Windows and Linux.

Usage: python run.py <command>

Commands:
  test    Run the backend and frontend tests
"""

import shutil
import subprocess
import sys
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


def test() -> int:
    backend = subprocess.call([sys.executable, "-m", "pytest"], cwd=BACKEND)
    frontend = npm("test")
    return backend or frontend


COMMANDS = {"test": test}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        return 2
    return COMMANDS[sys.argv[1]]()


if __name__ == "__main__":
    sys.exit(main())
