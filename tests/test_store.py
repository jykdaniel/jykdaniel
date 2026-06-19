import os
import tempfile
import unittest
from datetime import datetime, date

from investing.models import InvestmentPlan, Frequency, Execution
from investing.store import PlanStore


class TestStore(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "state.json")

    def test_roundtrip_plan(self):
        store = PlanStore(self.db)
        plan = InvestmentPlan("VOO", 100, Frequency.MONTHLY, day_of_month=15,
                              start_date=date(2026, 1, 1))
        store.add_plan(plan)

        reloaded = PlanStore(self.db).get_plan(plan.id)
        self.assertIsNotNone(reloaded)
        self.assertEqual(reloaded.symbol, "VOO")
        self.assertEqual(reloaded.frequency, Frequency.MONTHLY)
        self.assertEqual(reloaded.day_of_month, 15)
        self.assertEqual(reloaded.start_date, date(2026, 1, 1))

    def test_remove_and_update(self):
        store = PlanStore(self.db)
        plan = InvestmentPlan("BTC", 50, Frequency.WEEKLY)
        store.add_plan(plan)
        plan.active = False
        store.update_plan(plan)
        self.assertFalse(PlanStore(self.db).get_plan(plan.id).active)
        self.assertTrue(store.remove_plan(plan.id))
        self.assertIsNone(PlanStore(self.db).get_plan(plan.id))

    def test_execution_roundtrip(self):
        store = PlanStore(self.db)
        store.record_execution(Execution(
            plan_id="abc", symbol="VOO", amount=100, currency="USD",
            timestamp=datetime(2026, 6, 19, 12, 0), status="filled",
            price=100.0, quantity=1.0, order_id="x1"))
        executions = PlanStore(self.db).list_executions("abc")
        self.assertEqual(len(executions), 1)
        self.assertEqual(executions[0].quantity, 1.0)

    def test_validation_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            InvestmentPlan("VOO", -5, Frequency.DAILY)
        with self.assertRaises(ValueError):
            InvestmentPlan("", 5, Frequency.DAILY)


if __name__ == "__main__":
    unittest.main()
