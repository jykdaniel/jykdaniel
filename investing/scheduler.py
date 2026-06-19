"""The engine that runs due investment plans.

Designed to be invoked periodically (cron, systemd timer, a cloud scheduler, or
the ``loop`` command of this CLI). Each ``run_due`` call is idempotent for a
given day: a plan that already ran will not run again until its next scheduled
slot, because ``last_run`` advances and is persisted.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from .broker import Broker
from .models import Execution, InvestmentPlan
from .schedule import is_due
from .store import PlanStore


class Scheduler:
    def __init__(self, store: PlanStore, broker: Broker):
        self.store = store
        self.broker = broker

    def due_plans(self, now: Optional[datetime] = None) -> List[InvestmentPlan]:
        now = now or datetime.utcnow()
        return [p for p in self.store.list_plans() if is_due(p, now)]

    def execute_plan(self, plan: InvestmentPlan,
                     now: Optional[datetime] = None) -> Execution:
        """Place the order for a single plan and persist the outcome."""
        now = now or datetime.utcnow()
        result = self.broker.buy(plan.symbol, plan.amount, plan.currency)
        execution = Execution(
            plan_id=plan.id,
            symbol=plan.symbol,
            amount=plan.amount,
            currency=plan.currency,
            timestamp=now,
            status="filled" if result.success else "failed",
            price=result.price,
            quantity=result.quantity,
            order_id=result.order_id,
            detail=result.detail,
        )
        self.store.record_execution(execution)
        if result.success:
            # Advance the schedule only on success so failures retry next tick.
            plan.last_run = now
            self.store.update_plan(plan)
        return execution

    def run_due(self, now: Optional[datetime] = None) -> List[Execution]:
        """Execute every plan that is currently due. Returns the executions."""
        now = now or datetime.utcnow()
        executions: List[Execution] = []
        for plan in self.due_plans(now):
            executions.append(self.execute_plan(plan, now))
        return executions
