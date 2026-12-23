"""Shared pytest fixtures for Alingsasenergi integration tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> Any:
    """Load a JSON fixture file by name (without .json extension)."""
    path = FIXTURES_DIR / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Spot price fixtures
# ---------------------------------------------------------------------------


def _make_spotprice_entry(
    date_utc: str,
    value: float,
    is_preliminary: bool = False,
) -> dict[str, Any]:
    """Build one item in the fore.energy spot prices list."""
    return {
        "date": date_utc,
        "value": value,
        "isPreliminary": is_preliminary,
    }


@pytest.fixture
def spot_price_response_normal() -> list[dict[str, Any]]:
    """A realistic fore.energy response with four hourly price buckets."""
    return [
        _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
        _make_spotprice_entry("2026-03-28T11:00:00", 1.1),
        _make_spotprice_entry("2026-03-28T12:00:00", 1.2),
        _make_spotprice_entry("2026-03-28T13:00:00", 1.3),
    ]


@pytest.fixture
def spot_price_response_empty() -> list[dict[str, Any]]:
    """fore.energy response with no price entries."""
    return []


@pytest.fixture
def spot_price_response_day_boundary() -> list[dict[str, Any]]:
    """Prices straddling midnight UTC (23:00 and 00:00 the next day)."""
    return [
        _make_spotprice_entry("2026-03-28T23:00:00", 0.50),
        _make_spotprice_entry("2026-03-29T00:00:00", 0.60),
    ]


@pytest.fixture
def spot_price_response_stale() -> list[dict[str, Any]]:
    """All prices are from the past -- none match 'now'."""
    return [
        _make_spotprice_entry("2020-01-01T00:00:00", 0.80),
        _make_spotprice_entry("2020-01-01T01:00:00", 0.85),
    ]


# ---------------------------------------------------------------------------
# Fee / consumption fixtures
# ---------------------------------------------------------------------------


def _make_fee_data(series: list[dict[str, Any]]) -> dict[str, Any]:
    """Wrap a list of series dicts into the GetConsumption fee response shape."""
    return {
        "DetailedConsumptionChart": {
            "SeriesList": series,
        }
    }


def _make_series(series_id: str, data_points: list[tuple[str, float]]) -> dict[str, Any]:
    """Build one series entry. data_points is list of (dateInterval, y) tuples."""
    return {
        "id": series_id,
        "data": [{"dateInterval": d, "y": v} for d, v in data_points],
    }


@pytest.fixture
def fee_data_typical() -> dict[str, Any]:
    """Fee data with three series, each covering one month."""
    return _make_fee_data(
        [
            _make_series(
                "ConsumptionFee",
                [
                    ("2026-02-01", 150.50),
                    ("2026-02-15", 200.00),
                ],
            ),
            _make_series(
                "PowerFee",
                [
                    ("2026-02-01", 80.00),
                ],
            ),
            _make_series(
                "VAT",
                [
                    ("2026-02-01", 57.625),
                ],
            ),
        ]
    )


@pytest.fixture
def fee_data_multi_month() -> dict[str, Any]:
    """Fee data spanning two calendar months."""
    return _make_fee_data(
        [
            _make_series(
                "ConsumptionFee",
                [
                    ("2026-01-20", 100.0),
                    ("2026-02-05", 200.0),
                ],
            ),
        ]
    )


@pytest.fixture
def fee_data_empty() -> dict[str, Any]:
    """Fee response with no series."""
    return _make_fee_data([])


@pytest.fixture
def fee_data_no_y() -> dict[str, Any]:
    """Fee response where some data points have no 'y' key."""
    return _make_fee_data(
        [
            _make_series(
                "ConsumptionFee",
                [("2026-02-01", 100.0)],
            )
        ]
    )


# ---------------------------------------------------------------------------
# Config entry / config data fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def config_entry_data_bankid() -> dict[str, Any]:
    return {
        "personnummer": "199001011234",
        "auth_method": "bankid",
        "customer_code": "123456",
        "customer_id": "cust-abc",
        "sub_user_id": "",
        "session_cookies": {},
    }


@pytest.fixture
def config_entry_data_password() -> dict[str, Any]:
    return {
        "personnummer": "199001011234",
        "auth_method": "password",
        "password": "secret",
        "session_cookies": {},
    }
