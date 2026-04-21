"""تست ولیداتورها."""

from __future__ import annotations

import pytest

from bot.utils.validator import (
    sanitize_text,
    validate_decimal,
    validate_host,
    validate_port,
    validate_positive_int,
)


def test_validate_host_ok() -> None:
    assert validate_host("panel.example.com") == "panel.example.com"
    assert validate_host("127.0.0.1") == "127.0.0.1"


def test_validate_host_invalid() -> None:
    with pytest.raises(ValueError):
        validate_host("not a host")


def test_validate_port_bounds() -> None:
    assert validate_port("80") == 80
    with pytest.raises(ValueError):
        validate_port("70000")
    with pytest.raises(ValueError):
        validate_port("abc")


def test_positive_int() -> None:
    assert validate_positive_int("5", min_val=1, max_val=10) == 5
    with pytest.raises(ValueError):
        validate_positive_int("0", min_val=1)
    with pytest.raises(ValueError):
        validate_positive_int("xyz")


def test_validate_decimal() -> None:
    assert validate_decimal("1.5") == __import__("decimal").Decimal("1.5")
    with pytest.raises(ValueError):
        validate_decimal("-1", min_val=0)


def test_sanitize_text() -> None:
    assert sanitize_text("   hello   ") == "hello"
    assert len(sanitize_text("a" * 1000, max_len=10)) == 10
