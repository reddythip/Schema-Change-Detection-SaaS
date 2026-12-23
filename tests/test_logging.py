"""Tests for app.core.logging (JSON formatter and logger setup)."""

from __future__ import annotations

import json
import logging
import sys

import pytest

from app.core.logging import JsonFormatter, setup_logging


def _record(
    msg: str = "hello %s", args: tuple = ("world",), **extra
) -> logging.LogRecord:
    record = logging.LogRecord(
        name="test.logger",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg=msg,
        args=args,
        exc_info=None,
    )
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_formatter_emits_core_fields_as_json() -> None:
    payload = json.loads(JsonFormatter().format(_record()))
    assert payload["level"] == "WARNING"
    assert payload["logger"] == "test.logger"
    assert payload["message"] == "hello world"
    assert payload["timestamp"].endswith("+00:00")
    assert "exception" not in payload


def test_formatter_includes_context_fields_only_when_present() -> None:
    payload = json.loads(
        JsonFormatter().format(_record(request_id="r-1", user_id="u-1"))
    )
    assert payload["request_id"] == "r-1"
    assert payload["user_id"] == "u-1"
    assert "endpoint" not in payload


def test_formatter_includes_exception_traceback() -> None:
    try:
        raise ValueError("kaboom")
    except ValueError:
        record = _record()
        record.exc_info = sys.exc_info()
    payload = json.loads(JsonFormatter().format(record))
    assert "ValueError: kaboom" in payload["exception"]


def test_formatter_escapes_non_ascii() -> None:
    raw = JsonFormatter().format(_record(msg="café", args=()))
    assert raw.isascii()
    assert json.loads(raw)["message"] == "café"


@pytest.fixture
def restore_logging():
    root = logging.getLogger()
    handlers, level = list(root.handlers), root.level
    noisy = {
        n: logging.getLogger(n).level for n in ("uvicorn.access", "sqlalchemy.engine")
    }
    yield
    root.handlers[:] = handlers
    root.setLevel(level)
    for n, lvl in noisy.items():
        logging.getLogger(n).setLevel(lvl)


def test_setup_logging_replaces_handlers_and_sets_level(restore_logging) -> None:
    root = logging.getLogger()
    root.addHandler(logging.NullHandler())
    setup_logging("debug")
    assert len(root.handlers) == 1
    assert isinstance(root.handlers[0].formatter, JsonFormatter)
    assert root.level == logging.DEBUG


def test_setup_logging_is_idempotent(restore_logging) -> None:
    setup_logging("INFO")
    setup_logging("INFO")
    assert len(logging.getLogger().handlers) == 1


def test_setup_logging_silences_noisy_loggers(restore_logging) -> None:
    setup_logging("INFO")
    assert logging.getLogger("uvicorn.access").level == logging.WARNING
    assert logging.getLogger("sqlalchemy.engine").level == logging.WARNING
