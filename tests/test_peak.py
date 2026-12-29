import unittest
from datetime import datetime, timedelta, timezone

from dsk_usage.peak import (
    format_duration,
    is_peak,
    next_change,
    offpeak_line,
    offpeak_ranges,
    peak_line,
)

UTC = timezone.utc
ART = timezone(timedelta(hours=-3))


class PeakTests(unittest.TestCase):
    def test_weekday_peak_windows(self) -> None:
        day = (2026, 12, 28)  # Monday
        self.assertTrue(is_peak(datetime(*day, 1, 0, tzinfo=UTC)))
        self.assertTrue(is_peak(datetime(*day, 3, 59, tzinfo=UTC)))
        self.assertFalse(is_peak(datetime(*day, 4, 0, tzinfo=UTC)))
        self.assertFalse(is_peak(datetime(*day, 5, 59, tzinfo=UTC)))
        self.assertTrue(is_peak(datetime(*day, 6, 0, tzinfo=UTC)))
        self.assertTrue(is_peak(datetime(*day, 9, 59, tzinfo=UTC)))
        self.assertFalse(is_peak(datetime(*day, 10, 0, tzinfo=UTC)))

    def test_weekends_and_local_timezone(self) -> None:
        # Saturday and Sunday UTC are off-peak even inside the UTC windows.
        self.assertFalse(is_peak(datetime(2026, 12, 26, 2, 0, tzinfo=UTC)))
        self.assertFalse(is_peak(datetime(2026, 12, 27, 7, 0, tzinfo=UTC)))
        # Monday 00:30 ART is Monday 03:30 UTC: peak.
        self.assertTrue(is_peak(datetime(2026, 12, 28, 0, 30, tzinfo=ART)))
        # Sunday 23:00 ART is Monday 02:00 UTC: peak.
        self.assertTrue(is_peak(datetime(2026, 12, 27, 23, 0, tzinfo=ART)))
        # Friday and Saturday nights in ART are Saturday and Sunday UTC: off-peak.
        self.assertFalse(is_peak(datetime(2026, 12, 25, 23, 0, tzinfo=ART)))
        self.assertFalse(is_peak(datetime(2026, 12, 26, 23, 0, tzinfo=ART)))

    def test_chinese_public_holidays(self) -> None:
        # National Day 2026 (Thursday) and New Year 2027 (Friday).
        self.assertFalse(is_peak(datetime(2026, 10, 1, 2, 0, tzinfo=UTC)))
        self.assertFalse(is_peak(datetime(2026, 10, 7, 7, 0, tzinfo=UTC)))
        self.assertFalse(is_peak(datetime(2027, 1, 1, 2, 0, tzinfo=UTC)))
        # First normal weekday after the holiday is peak again.
        self.assertTrue(is_peak(datetime(2026, 10, 8, 2, 0, tzinfo=UTC)))
        self.assertTrue(is_peak(datetime(2027, 1, 4, 2, 0, tzinfo=UTC)))

    def test_next_change(self) -> None:
        # Monday afternoon UTC: next peak is Tuesday 01:00 UTC.
        change, after_peak = next_change(datetime(2026, 12, 28, 14, 14, tzinfo=UTC))
        self.assertEqual(change, datetime(2026, 12, 29, 1, 0, tzinfo=UTC))
        self.assertTrue(after_peak)

        # First peak window ends at 04:00 UTC.
        change, after_peak = next_change(datetime(2026, 12, 28, 2, 30, tzinfo=UTC))
        self.assertEqual(change, datetime(2026, 12, 28, 4, 0, tzinfo=UTC))
        self.assertFalse(after_peak)

        # Gap 04:00-06:00 UTC: next peak starts at 06:00 UTC.
        change, after_peak = next_change(datetime(2026, 12, 28, 4, 30, tzinfo=UTC))
        self.assertEqual(change, datetime(2026, 12, 28, 6, 0, tzinfo=UTC))
        self.assertTrue(after_peak)

        # Friday after 10:00 UTC: next peak is Monday 01:00 UTC.
        change, after_peak = next_change(datetime(2026, 12, 25, 10, 0, tzinfo=UTC))
        self.assertEqual(change, datetime(2026, 12, 28, 1, 0, tzinfo=UTC))
        self.assertTrue(after_peak)

        # National Day 2026: next peak is Thursday 2026-10-08 01:00 UTC.
        change, after_peak = next_change(datetime(2026, 9, 30, 11, 0, tzinfo=UTC))
        self.assertEqual(change, datetime(2026, 10, 8, 1, 0, tzinfo=UTC))
        self.assertTrue(after_peak)

        # New Year 2027 (Friday): next peak is Monday 2027-01-04 01:00 UTC.
        change, _ = next_change(datetime(2027, 1, 1, 2, 0, tzinfo=UTC))
        self.assertEqual(change, datetime(2027, 1, 4, 1, 0, tzinfo=UTC))

    def test_peak_line_and_duration(self) -> None:
        self.assertEqual(format_duration(timedelta(hours=2, minutes=5)), "2h 5m")
        self.assertEqual(format_duration(timedelta(hours=8)), "8h")
        self.assertEqual(format_duration(timedelta(seconds=30)), "1m")
        self.assertEqual(
            peak_line(datetime(2026, 12, 28, 11, 14, tzinfo=ART)),
            "off-peak (01-03; 07-22), peak in 10h 46m",
        )
        self.assertEqual(
            peak_line(datetime(2026, 12, 29, 4, 0, tzinfo=ART)),
            "peak, off-peak (01-03; 07-22) in 3h",
        )

    def test_offpeak_ranges(self) -> None:
        # Tuesday in ART: local peak is 00-01, 03-07 and 22-24.
        tuesday = datetime(2026, 12, 29, 12, 0, tzinfo=ART)
        self.assertEqual(offpeak_ranges(tuesday), [("01", "03"), ("07", "22")])
        self.assertEqual(offpeak_line(tuesday), "(01-03; 07-22)")

        # Friday night in ART is already Saturday UTC: off-peak until midnight.
        friday = datetime(2026, 12, 25, 12, 0, tzinfo=ART)
        self.assertEqual(offpeak_ranges(friday), [("01", "03"), ("07", "24")])

        # Weekends are off-peak all day.
        saturday = datetime(2026, 12, 26, 12, 0, tzinfo=ART)
        self.assertEqual(offpeak_ranges(saturday), [("00", "24")])

        # Sunday is off-peak until the Monday UTC peak starts at 22:00 ART.
        sunday = datetime(2026, 12, 27, 12, 0, tzinfo=ART)
        self.assertEqual(offpeak_ranges(sunday), [("00", "22")])

        # Sept 30 2026 is followed by a Chinese holiday in UTC, so 22-24 is off-peak.
        eve = datetime(2026, 9, 30, 12, 0, tzinfo=ART)
        self.assertEqual(offpeak_ranges(eve), [("01", "03"), ("07", "24")])

        # Half-hour offsets keep minutes when they are not :00.
        ist = timezone(timedelta(hours=5, minutes=30))
        india = datetime(2026, 12, 29, 12, 0, tzinfo=ist)
        self.assertEqual(
            offpeak_ranges(india),
            [("00", "06:30"), ("09:30", "11:30"), ("15:30", "24")],
        )


if __name__ == "__main__":
    unittest.main()
