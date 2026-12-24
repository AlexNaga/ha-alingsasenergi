"""Tests for AlingsasenergiSpotPriceCoordinator._parse_spot_data().

All tests call the static method directly -- no HA instance needed.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pytest

from custom_components.alingsasenergi import AlingsasenergiSpotPriceCoordinator
from tests.conftest import _make_spotprice_entry

parse = AlingsasenergiSpotPriceCoordinator._parse_spot_data

STOCKHOLM = ZoneInfo("Europe/Stockholm")


def _response(*entries):
    """Build a fore.energy response list."""
    return list(entries)


def _parse_at(data, now_local: datetime):
    """Run parse with a fixed clock and Stockholm as the local timezone."""
    fake_now = now_local.astimezone(UTC)
    with patch("custom_components.alingsasenergi.datetime") as mock_dt:
        mock_dt.now.return_value = fake_now
        mock_dt.fromisoformat = datetime.fromisoformat
        with patch("custom_components.alingsasenergi.dt_util.DEFAULT_TIME_ZONE", STOCKHOLM):
            return parse(data)


class TestEmptyData:
    def test_empty_list(self) -> None:
        result = parse([])
        assert result["current_price"] is None
        assert result["prices"] == []
        assert result["region"] == "SE3"

    def test_non_list_returns_defaults(self) -> None:
        result = parse({})
        assert result["current_price"] is None
        assert result["prices"] == []

    def test_entry_missing_date_is_skipped(self) -> None:
        result = parse([{"value": 1.0, "isPreliminary": False}])
        assert result["prices"] == []
        assert result["current_price"] is None

    def test_entry_missing_value_is_skipped(self) -> None:
        result = parse([{"date": "2026-03-28T10:00:00", "isPreliminary": False}])
        assert result["prices"] == []
        assert result["current_price"] is None

    def test_entry_invalid_timestamp_is_skipped(self) -> None:
        result = parse([_make_spotprice_entry("not-a-date", 0.5)])
        assert result["prices"] == []


class TestPriceParsing:
    def test_value_in_sek_per_kwh(self) -> None:
        result = _parse_at(
            _response(_make_spotprice_entry("2026-03-28T10:00:00", 1.0)),
            datetime(2026, 3, 28, 10, 30, tzinfo=STOCKHOLM),
        )
        assert len(result["prices"]) == 1
        price = result["prices"][0]
        assert price["price_sek"] == pytest.approx(1.0, abs=1e-4)
        assert price["price_ore"] == pytest.approx(100.0, abs=1e-2)

    def test_fractional_price_rounded_to_four_decimals(self) -> None:
        result = _parse_at(
            _response(_make_spotprice_entry("2026-03-28T10:00:00", 0.52235)),
            datetime(2026, 3, 28, 10, 30, tzinfo=STOCKHOLM),
        )
        price = result["prices"][0]
        assert price["price_sek"] == pytest.approx(0.5224, abs=1e-4)

    def test_prices_sorted_ascending(self) -> None:
        result = _parse_at(
            _response(
                _make_spotprice_entry("2026-03-28T12:00:00", 1.3),
                _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
                _make_spotprice_entry("2026-03-28T11:00:00", 1.2),
            ),
            datetime(2026, 3, 28, 10, 30, tzinfo=STOCKHOLM),
        )
        starts = [p["start"] for p in result["prices"]]
        assert starts == sorted(starts)

    def test_naive_timestamp_interpreted_as_stockholm_local(self) -> None:
        result = _parse_at(
            _response(_make_spotprice_entry("2026-03-28T10:00:00", 1.0)),
            datetime(2026, 3, 28, 10, 30, tzinfo=STOCKHOLM),
        )
        dt = result["prices"][0]["start"]
        assert dt.tzinfo is not None
        assert dt == datetime(2026, 3, 28, 9, 0, tzinfo=UTC)

    def test_explicit_offset_timestamp_preserved(self) -> None:
        result = parse(_response(_make_spotprice_entry("2026-03-28T10:00:00+01:00", 1.0)))
        assert result["prices"][0]["start"] == datetime(2026, 3, 28, 9, 0, tzinfo=UTC)


class TestCurrentPriceSelection:
    def test_current_price_matches_active_bucket(self) -> None:
        data = _response(
            _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
            _make_spotprice_entry("2026-03-28T11:00:00", 1.1),
            _make_spotprice_entry("2026-03-28T12:00:00", 1.2),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 11, 30, tzinfo=STOCKHOLM))
        assert result["current_price"] == pytest.approx(1.1, abs=1e-4)

    def test_current_price_first_bucket(self) -> None:
        data = _response(
            _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
            _make_spotprice_entry("2026-03-28T11:00:00", 2.0),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 10, 0, tzinfo=STOCKHOLM))
        assert result["current_price"] == pytest.approx(1.0, abs=1e-4)

    def test_current_price_last_bucket_no_next_start(self) -> None:
        data = _response(
            _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
            _make_spotprice_entry("2026-03-28T11:00:00", 2.0),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 11, 30, tzinfo=STOCKHOLM))
        assert result["current_price"] == pytest.approx(2.0, abs=1e-4)

    def test_stale_data_no_future_bucket(self) -> None:
        data = _response(
            _make_spotprice_entry("2020-01-01T00:00:00", 0.8),
            _make_spotprice_entry("2020-01-01T01:00:00", 0.85),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 10, 0, tzinfo=STOCKHOLM))
        assert result["current_price"] == pytest.approx(0.85, abs=1e-4)
        assert result["stale"] is True

    def test_day_boundary_correct_bucket(self) -> None:
        data = _response(
            _make_spotprice_entry("2026-03-28T23:00:00", 0.5),
            _make_spotprice_entry("2026-03-29T00:00:00", 0.6),
        )
        before_midnight = _parse_at(data, datetime(2026, 3, 28, 23, 30, tzinfo=STOCKHOLM))
        assert before_midnight["current_price"] == pytest.approx(0.5, abs=1e-4)
        after_midnight = _parse_at(data, datetime(2026, 3, 29, 0, 30, tzinfo=STOCKHOLM))
        assert after_midnight["current_price"] == pytest.approx(0.6, abs=1e-4)

    def test_before_all_buckets_returns_none(self) -> None:
        data = _response(
            _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
            _make_spotprice_entry("2026-03-28T11:00:00", 1.1),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 9, 59, 59, tzinfo=STOCKHOLM))
        assert result["current_price"] is None


class TestStaleFlag:
    def test_stale_false_for_current_data(self) -> None:
        data = _response(
            _make_spotprice_entry("2026-03-28T10:00:00", 1.0),
            _make_spotprice_entry("2026-03-28T11:00:00", 1.1),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 10, 30, tzinfo=STOCKHOLM))
        assert result["stale"] is False

    def test_stale_false_when_no_prices(self) -> None:
        result = parse([])
        assert result["stale"] is False

    def test_stale_true_when_all_prices_in_past(self) -> None:
        data = _response(
            _make_spotprice_entry("2020-06-01T12:00:00", 0.5),
            _make_spotprice_entry("2020-06-01T13:00:00", 0.55),
        )
        result = _parse_at(data, datetime(2026, 3, 28, 10, 0, tzinfo=STOCKHOLM))
        assert result["stale"] is True
        assert result["current_price"] == pytest.approx(0.55, abs=1e-4)
