"""One entry point for project commands, the same on Windows and Linux.

Usage: python run.py <command>

Commands:
  test    Run the backend tests
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"


def test() -> int:
    return subprocess.call([sys.executable, "-m", "pytest"], cwd=BACKEND)


COMMANDS = {"test": test}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        return 2
    return COMMANDS[sys.argv[1]]()


if __name__ == "__main__":
    sys.exit(main())
