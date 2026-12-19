"""The full check (task 27): `docs/verification.md` has a row for every box in `requirements.md`
and every risk in `design.md`, and every test it names still exists. A renamed or deleted test
fails here instead of leaving the list quietly wrong."""

import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
VERIFICATION = (ROOT / "docs" / "verification.md").read_text(encoding="utf-8")
WAITING = "**Waiting for Gabriel:**"

BOX = re.compile(r"^- \[( |x)\] (.+)$", re.MULTILINE)
PYTEST = re.compile(r"`(backend/tests/[\w/]+\.py)::(\w+)`")
# Tests of the screens' data moved to the Gabox API with the data (decision 032).
GABOX = re.compile(r"`gabox-api/(tests/vendor/[\w/]+\.py)::(\w+)`")
GABOX_API = Path(os.environ.get("GABOX_API_DIR") or ROOT.parent / "gabox-api")
VITEST = re.compile(r"`(frontend/src/[\w/.]+\.test\.tsx?) > \"([^\"]+)\"`")


def boxes() -> list[tuple[bool, str]]:
    text = (ROOT / "requirements.md").read_text(encoding="utf-8")
    return [(mark == "x", line) for mark, line in BOX.findall(text)]


def risks() -> list[str]:
    text = (ROOT / "design.md").read_text(encoding="utf-8")
    section = text.split("## Security risks", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")]
    return [row.split("|")[1].strip() for row in rows[1:]]  # the first row is the heading


def row_for(first_cell: str) -> str:
    """The row of verification.md whose first cell is exactly `first_cell`."""
    found = [line for line in VERIFICATION.splitlines() if line.startswith(f"| {first_cell} |")]
    assert len(found) == 1, f"verification.md needs one row for: {first_cell}"
    return found[0]


def test_there_is_something_to_check() -> None:
    assert len(boxes()) >= 28
    assert len(risks()) >= 8


@pytest.mark.parametrize(("ticked", "box"), boxes(), ids=lambda value: str(value)[:40])
def test_every_box_has_a_row_and_is_ticked_only_when_checked(ticked: bool, box: str) -> None:
    row = row_for(box)
    assert ticked == (WAITING not in row), f"tick the box exactly when its check is done: {box}"


@pytest.mark.parametrize("risk", risks())
def test_every_risk_has_a_row(risk: str) -> None:
    assert WAITING not in row_for(risk)


def test_every_pytest_named_still_exists() -> None:
    named = PYTEST.findall(VERIFICATION)
    assert len(named) + len(GABOX.findall(VERIFICATION)) > 30
    for file, name in named:
        source = (ROOT / file).read_text(encoding="utf-8")
        assert re.search(rf"^def {name}\(", source, re.MULTILINE), f"{file}::{name} is gone"


def test_every_vitest_named_still_exists() -> None:
    named = VITEST.findall(VERIFICATION)
    assert len(named) > 10
    for file, name in named:
        source = (ROOT / file).read_text(encoding="utf-8")
        assert f'it("{name}"' in source, f'{file} > "{name}" is gone'


@pytest.mark.skipif(
    not (GABOX_API / "tests" / "vendor").is_dir(),
    reason="needs the gabox-api clone next to this one, or GABOX_API_DIR",
)
def test_every_gabox_api_test_named_still_exists() -> None:
    named = GABOX.findall(VERIFICATION)
    assert len(named) > 20
    for file, name in named:
        source = (GABOX_API / file).read_text(encoding="utf-8")
        assert re.search(rf"^def {name}\(", source, re.MULTILINE), f"gabox-api/{file}::{name}"
