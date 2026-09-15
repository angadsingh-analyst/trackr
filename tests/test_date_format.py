"""Cross-platform UI date formatting. Avoid POSIX-only strftime flags."""

from datetime import date, datetime

from trackr.state import _format_date, _format_datetime


def test_format_date_none():
    assert _format_date(None) == ""


def test_format_date_unpadded_and_padded_day():
    assert _format_date(datetime(2026, 9, 4)) == "4 Sep 2026"
    assert _format_date(datetime(2026, 9, 14)) == "14 Sep 2026"
    assert _format_date(date(2026, 9, 4)) == "4 Sep 2026"


def test_format_datetime_none():
    assert _format_datetime(None) == "—"


def test_format_datetime_12_hour_clock():
    assert _format_datetime(datetime(2026, 9, 4, 9, 5)) == "4 Sep 2026, 9:05 AM"
    assert _format_datetime(datetime(2026, 9, 4, 0, 5)) == "4 Sep 2026, 12:05 AM"
    assert _format_datetime(datetime(2026, 9, 4, 12, 5)) == "4 Sep 2026, 12:05 PM"
    assert _format_datetime(datetime(2026, 9, 4, 21, 5)) == "4 Sep 2026, 9:05 PM"
