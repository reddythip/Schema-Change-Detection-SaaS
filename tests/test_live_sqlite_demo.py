"""Tests for the source DB location used by scripts/run_live_sqlite_demo.py."""

from __future__ import annotations

import importlib.util
import sqlite3
import tempfile
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_live_sqlite_demo.py"


@pytest.fixture
def demo() -> ModuleType:
    """Load the script as a module (scripts/ is not a package)."""
    spec = importlib.util.spec_from_file_location("run_live_sqlite_demo", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("value", [None, ""])
def test_defaults_to_temp_dir(
    demo: ModuleType, monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv("LIVE_DEMO_DB_PATH", raising=False)
    else:
        monkeypatch.setenv("LIVE_DEMO_DB_PATH", value)
    expected = Path(tempfile.gettempdir()).resolve() / "live_demo_source.db"
    assert demo.resolve_source_db_path() == expected


def test_env_var_is_made_absolute(
    demo: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LIVE_DEMO_DB_PATH", "data/source.db")
    assert demo.resolve_source_db_path() == tmp_path.resolve() / "data" / "source.db"


def test_reset_creates_missing_parent_and_seeds(
    demo: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = tmp_path / "nested" / "source.db"
    monkeypatch.setattr(demo, "SOURCE_DB_PATH", target)
    demo.reset_source_db()
    demo.reset_source_db()  # a second run must start from a clean database
    conn = sqlite3.connect(target)
    try:
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone() == (2,)
    finally:
        conn.close()
