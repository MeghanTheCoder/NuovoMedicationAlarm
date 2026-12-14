import unittest
from datetime import datetime, time, timedelta, timezone
from queue import Queue
from nuovoalarm.services.scheduler import AlarmScheduler

class SchedulerTests(unittest.TestCase):
    def test_next_occurrence_uses_today_if_future(self):
        now = datetime(2026, 1, 1, 7, 0, tzinfo=timezone.utc)
        self.assertEqual(AlarmScheduler.next_occurrence(time(8, 0), now),
                         datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc))

    def test_next_occurrence_uses_tomorrow_if_equal_or_past(self):
        now = datetime(2026, 1, 1, 8, 0, tzinfo=timezone.utc)
        self.assertEqual(AlarmScheduler.next_occurrence(time(8, 0), now),
                         datetime(2026, 1, 2, 8, 0, tzinfo=timezone.utc))

    def test_daily_repeats_tomorrow_when_time_has_passed(self):
        now = datetime(2026, 1, 1, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(AlarmScheduler.next_occurrence(time(8, 0), now, "daily"),
                         datetime(2026, 1, 2, 8, 0, tzinfo=timezone.utc))

    def test_weekdays_skips_weekend(self):
        # Friday after the selected time: next weekday is Monday.
        now = datetime(2026, 1, 2, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(AlarmScheduler.next_occurrence(time(8, 0), now, "weekdays"),
                         datetime(2026, 1, 5, 8, 0, tzinfo=timezone.utc))

    def test_weekends_selects_saturday(self):
        now = datetime(2026, 1, 2, 9, 0, tzinfo=timezone.utc)
        self.assertEqual(AlarmScheduler.next_occurrence(time(8, 0), now, "weekends"),
                         datetime(2026, 1, 3, 8, 0, tzinfo=timezone.utc))

    def test_selected_days_uses_next_selected_weekday(self):
        now = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)  # Monday
        self.assertEqual(AlarmScheduler.next_occurrence(time(8, 0), now, "selected", (2, 4)),
                         datetime(2026, 1, 7, 8, 0, tzinfo=timezone.utc))

    def test_selected_days_requires_a_day(self):
        now = datetime(2026, 1, 5, 7, 0, tzinfo=timezone.utc)
        with self.assertRaises(ValueError):
            AlarmScheduler.next_occurrence(time(8, 0), now, "selected", ())

if __name__ == '__main__':
    unittest.main()
