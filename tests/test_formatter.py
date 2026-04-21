"""تست ابزارهای formatter."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from bot.utils.formatter import (
    days_left,
    format_bytes,
    format_gb,
    format_price,
    progress_bar,
)


def test_format_bytes_basic() -> None:
    assert "KB" in format_bytes(2048)
    assert "GB" in format_bytes(5 * 1024**3)


def test_format_gb() -> None:
    assert format_gb(1.5) == "1.50 GB"


def test_format_price() -> None:
    assert "1,000" in format_price(1000)


def test_progress_bar_extremes() -> None:
    assert "0%" in progress_bar(0, 10)
    assert "100%" in progress_bar(10, 10)


@pytest.mark.parametrize(
    ("delta", "expected"),
    [(timedelta(days=5), 5), (timedelta(days=-1), 0), (timedelta(hours=1), 0)],
)
def test_days_left(delta: timedelta, expected: int) -> None:
    exp = datetime.now(timezone.utc) + delta
    assert days_left(exp) == expected


def test_days_left_none() -> None:
    assert days_left(None) == 0
