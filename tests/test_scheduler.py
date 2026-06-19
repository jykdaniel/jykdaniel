import os
import tempfile
import unittest
from datetime import datetime, date

from investing.broker import SimulatedBroker
from investing.models import InvestmentPlan, Frequency
from investing.scheduler import Scheduler
from investing.store import PlanStore


class TestScheduler(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "state.json")
        self.store = PlanStore(self.db)
        self.broker = SimulatedBroker(base_prices={"VOO": 100.0}, seed=1)
        self.scheduler = Scheduler(self.store, self.broker)

    def test_run_due_executes_and_advances(self):
        plan = InvestmentPlan("VOO", 100, Frequency.DAILY)
        self.store.add_plan(plan)
        now = datetime(2026, 6, 19, 12, 0)

        executions = self.scheduler.run_due(now)
        self.assertEqual(len(executions), 1)
        self.assertEqual(executions[0].status, "filled")
        self.assertGreater(executions[0].quantity, 0)

        # last_run advanced and persisted -> not due again same day.
        reloaded = PlanStore(self.db).get_plan(plan.id)
        self.assertEqual(reloaded.last_run, now)
        self.assertEqual(len(self.scheduler.run_due(now)), 0)

    def test_failed_order_does_not_advance(self):
        broker = SimulatedBroker(base_prices={}, seed=2, fail_unknown=True)
        scheduler = Scheduler(self.store, broker)
        plan = InvestmentPlan("UNKNOWN", 100, Frequency.DAILY)
        self.store.add_plan(plan)
        now = datetime(2026, 6, 19, 12, 0)

        executions = scheduler.run_due(now)
        self.assertEqual(executions[0].status, "failed")
        self.assertIsNone(self.store.get_plan(plan.id).last_run)

    def test_paused_plan_skipped(self):
        plan = InvestmentPlan("VOO", 100, Frequency.DAILY, active=False)
        self.store.add_plan(plan)
        self.assertEqual(self.scheduler.run_due(datetime(2026, 6, 19)), [])

    def test_future_start_date_skipped(self):
        plan = InvestmentPlan("VOO", 100, Frequency.DAILY,
                              start_date=date(2026, 12, 1))
        self.store.add_plan(plan)
        self.assertEqual(self.scheduler.run_due(datetime(2026, 6, 19)), [])

    def test_history_recorded(self):
        plan = InvestmentPlan("VOO", 100, Frequency.DAILY)
        self.store.add_plan(plan)
        self.scheduler.run_due(datetime(2026, 6, 19, 12, 0))
        self.assertEqual(len(self.store.list_executions(plan.id)), 1)


if __name__ == "__main__":
    unittest.main()
