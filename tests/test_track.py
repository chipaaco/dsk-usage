import unittest
from datetime import datetime
from decimal import Decimal

from dsk_usage.track import format_money, update_today


class TrackTests(unittest.TestCase):
    def test_observed_balance_drops_accumulate(self) -> None:
        now = datetime(2026, 12, 28, 11, 0)
        spent, state = update_today(None, "USD", Decimal("10.00"), now)
        self.assertEqual(spent, Decimal("0"))
        spent, state = update_today(state, "USD", Decimal("9.75"), now)
        self.assertEqual(spent, Decimal("0.25"))
        spent, state = update_today(state, "USD", Decimal("9.50"), now)
        self.assertEqual(spent, Decimal("0.50"))
        self.assertEqual(state["spent_today"], "0.50")

    def test_top_up_is_ignored(self) -> None:
        now = datetime(2026, 12, 28, 11, 0)
        _, state = update_today(None, "USD", Decimal("10.00"), now)
        _, state = update_today(state, "USD", Decimal("9.50"), now)
        spent, state = update_today(state, "USD", Decimal("20.00"), now)
        self.assertEqual(spent, Decimal("0.50"))
        spent, state = update_today(state, "USD", Decimal("19.80"), now)
        self.assertEqual(spent, Decimal("0.70"))

    def test_day_and_currency_reset(self) -> None:
        day_one = datetime(2026, 12, 28, 23, 0)
        day_two = datetime(2026, 12, 29, 0, 5)
        _, state = update_today(None, "CNY", Decimal("100.00"), day_one)
        _, state = update_today(state, "CNY", Decimal("90.00"), day_one)
        spent, state = update_today(state, "CNY", Decimal("80.00"), day_two)
        self.assertEqual(spent, Decimal("0"))
        spent, state = update_today(state, "USD", Decimal("50.00"), day_two)
        self.assertEqual(spent, Decimal("0"))

    def test_money_formatting(self) -> None:
        self.assertEqual(format_money(Decimal("1234.5"), "USD"), "$1,234.50")
        self.assertEqual(format_money(Decimal("0.000123"), "USD"), "$0.000123")
        self.assertEqual(format_money(Decimal("12.3"), "CNY"), "¥12.30")
        self.assertEqual(format_money(Decimal("1.00"), "EUR"), "EUR 1.00")


if __name__ == "__main__":
    unittest.main()
