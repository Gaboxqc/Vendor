"""The backup command (task 26). These build the `pg_dump` run without starting it; the full round
trip, backup and restore into an empty database, was checked on the PC (decision 030)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app import backup

NEON = "postgresql+psycopg://vendor:s3cr3t-pass@ep-x.neon.tech/neondb?sslmode=require"


def test_the_password_goes_in_the_environment_never_in_the_arguments() -> None:
    run = backup.dump("pg_dump", NEON, Path("backups/vendor.dump"))

    assert run.env == {"PGPASSWORD": "s3cr3t-pass"}
    assert not any("s3cr3t" in arg for arg in run.args)


def test_it_dumps_vendors_tables_in_the_format_pg_restore_reads() -> None:
    run = backup.dump("pg_dump", NEON, Path("backups/vendor.dump"))

    assert run.args == [
        "pg_dump", "--format=custom", "--no-owner", "--no-privileges", "--table=vendor_*",
        f"--file={Path('backups/vendor.dump')}",
        "--dbname=postgresql://vendor@ep-x.neon.tech/neondb?sslmode=require",
    ]


def test_an_address_without_a_password_adds_nothing_to_the_environment() -> None:
    run = backup.dump("pg_dump", "postgresql://vendor@localhost:5432/vendor", Path("b.dump"))

    assert run.env == {}
    assert run.args[-1] == "--dbname=postgresql://vendor@localhost:5432/vendor"


def test_the_file_is_named_by_the_time_in_managua() -> None:
    # 00:30 UTC on the 18th is still the 17th in Managua.
    assert backup.file_name(datetime(2026, 12, 18, 0, 30, tzinfo=UTC)) == (
        "vendor-2026-12-17-1830.dump")


def test_without_the_live_address_it_says_what_to_do_and_saves_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("LIVE_DATABASE_URL", raising=False)

    assert backup.main(["backup", str(tmp_path / "backups")]) == 1
    assert "LIVE_DATABASE_URL" in capsys.readouterr().out
    assert not (tmp_path / "backups").exists()


def test_a_failed_dump_leaves_no_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LIVE_DATABASE_URL", NEON)
    monkeypatch.setattr(backup, "find_pg_dump", lambda: "pg_dump")

    def half_written(args: list[str], env: dict[str, str]) -> int:
        Path(args[5].removeprefix("--file=")).write_bytes(b"PGDMP")
        return 1

    monkeypatch.setattr("subprocess.call", half_written)

    assert backup.main(["backup", str(tmp_path)]) == 1
    assert list(tmp_path.iterdir()) == []
    assert "Nothing was saved" in capsys.readouterr().out
