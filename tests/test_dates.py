import unittest
from datetime import date, datetime, timedelta, timezone

from agent.dates import (
    IST,
    add_working_days,
    first_working_day_of_next_month,
    is_sendable,
    next_sendable_date,
    parse_ts,
)


def ist(y, m, d, hh=0, mm=0):
    return datetime(y, m, d, hh, mm, tzinfo=IST)


class TestWorkingDays(unittest.TestCase):
    # Feb 2026: 1, 8, 15, 22 are Sundays; Mar 1 is a Sunday.

    def test_rule3_example_saturday_plus_1_is_monday(self):
        self.assertEqual(add_working_days(date(2026, 2, 7), 1), date(2026, 2, 9))

    def test_saturday_plus_3_is_wednesday(self):  # Part D1, L-508 FU2
        self.assertEqual(add_working_days(date(2026, 2, 14), 3), date(2026, 2, 18))

    def test_friday_plus_7_is_saturday_after_next(self):  # Part D1
        self.assertEqual(add_working_days(date(2026, 2, 6), 7), date(2026, 2, 14))

    def test_sunday_plus_1_is_monday(self):
        self.assertEqual(add_working_days(date(2026, 2, 8), 1), date(2026, 2, 9))

    def test_zero_days_is_same_date(self):
        self.assertEqual(add_working_days(date(2026, 2, 12), 0), date(2026, 2, 12))

    def test_negative_raises(self):
        with self.assertRaises(ValueError):
            add_working_days(date(2026, 2, 12), -1)

    def test_time_of_day_is_ignored(self):
        late = ist(2026, 2, 11, 23, 59)
        early = ist(2026, 2, 11, 0, 1)
        self.assertEqual(add_working_days(late, 1), add_working_days(early, 1))
        self.assertEqual(add_working_days(late, 1), date(2026, 2, 12))

    def test_schedule_dates_from_plan(self):
        # (start date, n, expected) taken from PLAN.md section 10
        cases = [
            (date(2026, 2, 5), 7, date(2026, 2, 13)),   # L-504 FU3
            (date(2026, 1, 31), 7, date(2026, 2, 9)),   # L-505 FU3
            (date(2026, 2, 9), 3, date(2026, 2, 12)),   # L-512/L-513 FU2
            (date(2026, 2, 9), 7, date(2026, 2, 17)),   # L-512/L-513 FU3
            (date(2026, 2, 11), 7, date(2026, 2, 19)),  # L-501/L-516 FU3
            (date(2026, 2, 10), 7, date(2026, 2, 18)),  # L-517 FU3
            (date(2026, 2, 14), 7, date(2026, 2, 23)),  # L-508 FU3, crosses 2 Sundays
            (date(2026, 3, 2), 1, date(2026, 3, 3)),    # L-514 FU1 after come-back
        ]
        for start, n, expected in cases:
            with self.subTest(start=start, n=n):
                self.assertEqual(add_working_days(start, n), expected)


class TestWorkingHours(unittest.TestCase):
    def test_hour_boundaries(self):
        self.assertFalse(is_sendable(ist(2026, 2, 12, 9, 59)))
        self.assertTrue(is_sendable(ist(2026, 2, 12, 10, 0)))
        self.assertTrue(is_sendable(ist(2026, 2, 12, 18, 59)))
        self.assertFalse(is_sendable(ist(2026, 2, 12, 19, 0)))
        self.assertFalse(is_sendable(ist(2026, 2, 12, 19, 1)))

    def test_sunday_never_sendable(self):
        self.assertFalse(is_sendable(ist(2026, 2, 15, 11, 0)))

    def test_the_three_runs_are_sendable(self):
        self.assertTrue(is_sendable(parse_ts("2026-02-12T11:00:00+05:30")))
        self.assertTrue(is_sendable(parse_ts("2026-02-16T11:00:00+05:30")))
        self.assertTrue(is_sendable(parse_ts("2026-03-02T10:30:00+05:30")))

    def test_other_timezone_is_converted_to_ist(self):
        utc = timezone.utc
        self.assertTrue(is_sendable(datetime(2026, 2, 12, 5, 30, tzinfo=utc)))  # 11:00 IST
        self.assertFalse(is_sendable(datetime(2026, 2, 12, 4, 0, tzinfo=utc)))  # 09:30 IST

    def test_naive_datetime_rejected(self):
        with self.assertRaises(ValueError):
            is_sendable(datetime(2026, 2, 12, 11, 0))


class TestNextSendableDate(unittest.TestCase):
    def test_inside_hours_is_today(self):
        self.assertEqual(next_sendable_date(ist(2026, 2, 12, 11, 0)), date(2026, 2, 12))

    def test_before_hours_is_today(self):
        self.assertEqual(next_sendable_date(ist(2026, 2, 12, 8, 0)), date(2026, 2, 12))

    def test_1930_is_next_working_day(self):  # Part D1
        self.assertEqual(next_sendable_date(ist(2026, 2, 12, 19, 30)), date(2026, 2, 13))

    def test_saturday_evening_is_monday(self):
        self.assertEqual(next_sendable_date(ist(2026, 2, 14, 19, 30)), date(2026, 2, 16))

    def test_sunday_is_monday(self):  # Part D1
        self.assertEqual(next_sendable_date(ist(2026, 2, 15, 11, 0)), date(2026, 2, 16))


class TestComeBackDate(unittest.TestCase):
    def test_february_message_gives_monday_2_march(self):  # L-514, Part D1
        self.assertEqual(first_working_day_of_next_month(date(2026, 2, 7)), date(2026, 3, 2))

    def test_month_starting_on_sunday(self):
        self.assertEqual(first_working_day_of_next_month(date(2026, 1, 20)), date(2026, 2, 2))

    def test_month_starting_on_working_day(self):
        self.assertEqual(first_working_day_of_next_month(date(2026, 3, 15)), date(2026, 4, 1))

    def test_december_rolls_into_next_year(self):
        self.assertEqual(first_working_day_of_next_month(date(2026, 12, 31)), date(2027, 1, 1))


class TestParseTs(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parse_ts("2026-02-12T11:00:00+05:30"), ist(2026, 2, 12, 11, 0))

    def test_impossible_date_raises(self):  # L-510
        with self.assertRaises(ValueError):
            parse_ts("2026-02-32T16:00:00+05:30")

    def test_missing_offset_raises(self):
        with self.assertRaises(ValueError):
            parse_ts("2026-02-12T11:00:00")

    def test_not_a_string_raises(self):
        with self.assertRaises(ValueError):
            parse_ts(None)


if __name__ == "__main__":
    unittest.main()
