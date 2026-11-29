import unittest
from datetime import date

from app.schedule import add_interval, reminder_status, roll_next


class ScheduleTests(unittest.TestCase):
    def test_week_adds_seven_days_per_count(self) -> None:
        self.assertEqual(add_interval(date(2026, 4, 1), "week", 3, 1), date(2026, 4, 22))

    def test_month_end_keeps_anchor(self) -> None:
        first = add_interval(date(2026, 1, 31), "month", 1, 31)
        self.assertEqual(first, date(2026, 2, 28))
        self.assertEqual(add_interval(first, "month", 1, 31), date(2026, 3, 31))

    def test_leap_day_returns_in_the_next_leap_year(self) -> None:
        current = date(2024, 2, 29)
        current = add_interval(current, "year", 1, 29)
        self.assertEqual(current, date(2025, 2, 28))
        for _ in range(3):
            current = add_interval(current, "year", 1, 29)
        self.assertEqual(current, date(2028, 2, 29))

    def test_reminder_window_uses_lead_days(self) -> None:
        due = date(2026, 4, 30)
        self.assertEqual(reminder_status(date(2026, 4, 22), due, 7), "not_due")
        self.assertEqual(reminder_status(date(2026, 4, 23), due, 7), "upcoming")
        self.assertEqual(reminder_status(date(2026, 4, 30), due, 7), "upcoming")
        self.assertEqual(reminder_status(date(2026, 5, 1), due, 7), "overdue")

    def test_zero_lead_only_shows_on_the_due_date(self) -> None:
        due = date(2026, 4, 30)
        self.assertEqual(reminder_status(date(2026, 4, 29), due, 0), "not_due")
        self.assertEqual(reminder_status(due, due, 0), "upcoming")

    def test_on_time_completion_keeps_anchor(self) -> None:
        nxt, anchor = roll_next(date(2026, 1, 31), date(2026, 1, 31), "month", 1, 31)
        self.assertEqual((nxt, anchor), (date(2026, 2, 28), 31))
        nxt, anchor = roll_next(nxt, nxt, "month", 1, anchor)
        self.assertEqual((nxt, anchor), (date(2026, 3, 31), 31))

    def test_late_completion_starts_a_new_anchor(self) -> None:
        nxt, anchor = roll_next(date(2026, 2, 2), date(2026, 1, 31), "month", 1, 31)
        self.assertEqual((nxt, anchor), (date(2026, 3, 2), 2))


if __name__ == "__main__":
    unittest.main()
