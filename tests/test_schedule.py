import unittest
from datetime import datetime, date

from investing.models import InvestmentPlan, Frequency
from investing.schedule import next_run_after, is_due


class TestNextRun(unittest.TestCase):
    def test_daily(self):
        plan = InvestmentPlan("VOO", 10, Frequency.DAILY)
        now = datetime(2026, 6, 19, 14, 0)
        self.assertEqual(next_run_after(plan, now), datetime(2026, 6, 20))

    def test_weekly_advances_to_target_weekday(self):
        # 2026-06-19 is a Friday (weekday 4). Target Monday (0).
        plan = InvestmentPlan("VOO", 10, Frequency.WEEKLY, day_of_week=0)
        now = datetime(2026, 6, 19, 14, 0)
        nxt = next_run_after(plan, now)
        self.assertEqual(nxt.weekday(), 0)
        self.assertEqual(nxt, datetime(2026, 6, 22))

    def test_weekly_same_weekday_jumps_a_week(self):
        # Friday target, currently Friday -> next Friday, not today.
        plan = InvestmentPlan("VOO", 10, Frequency.WEEKLY, day_of_week=4)
        now = datetime(2026, 6, 19, 14, 0)
        self.assertEqual(next_run_after(plan, now), datetime(2026, 6, 26))

    def test_monthly_same_month_future_day(self):
        plan = InvestmentPlan("BTC", 50, Frequency.MONTHLY, day_of_month=25)
        now = datetime(2026, 6, 19, 14, 0)
        self.assertEqual(next_run_after(plan, now), datetime(2026, 6, 25))

    def test_monthly_rolls_to_next_month(self):
        plan = InvestmentPlan("BTC", 50, Frequency.MONTHLY, day_of_month=1)
        now = datetime(2026, 6, 19, 14, 0)
        self.assertEqual(next_run_after(plan, now), datetime(2026, 7, 1))

    def test_monthly_clamps_to_short_month(self):
        # Day 31 in February clamps to Feb 28 (2026 not a leap year).
        plan = InvestmentPlan("BTC", 50, Frequency.MONTHLY, day_of_month=31)
        now = datetime(2026, 2, 1, 0, 0)
        self.assertEqual(next_run_after(plan, now), datetime(2026, 2, 28))

    def test_start_date_is_lower_bound(self):
        plan = InvestmentPlan("VOO", 10, Frequency.DAILY,
                              start_date=date(2026, 7, 1))
        now = datetime(2026, 6, 19, 14, 0)
        self.assertGreaterEqual(next_run_after(plan, now).date(), date(2026, 7, 1))


class TestIsDue(unittest.TestCase):
    def test_new_plan_no_start_is_due(self):
        plan = InvestmentPlan("VOO", 10, Frequency.DAILY)
        self.assertTrue(is_due(plan, datetime(2026, 6, 19, 14, 0)))

    def test_inactive_never_due(self):
        plan = InvestmentPlan("VOO", 10, Frequency.DAILY, active=False)
        self.assertFalse(is_due(plan, datetime(2026, 6, 19, 14, 0)))

    def test_not_due_before_start_date(self):
        plan = InvestmentPlan("VOO", 10, Frequency.DAILY,
                              start_date=date(2026, 7, 1))
        self.assertFalse(is_due(plan, datetime(2026, 6, 19)))
        self.assertTrue(is_due(plan, datetime(2026, 7, 1)))

    def test_not_due_again_same_day_after_run(self):
        plan = InvestmentPlan("VOO", 10, Frequency.DAILY)
        plan.last_run = datetime(2026, 6, 19, 9, 0)
        self.assertFalse(is_due(plan, datetime(2026, 6, 19, 23, 0)))
        self.assertTrue(is_due(plan, datetime(2026, 6, 20, 1, 0)))


if __name__ == "__main__":
    unittest.main()
