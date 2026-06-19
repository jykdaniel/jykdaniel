"""JSON-file persistence for plans and execution history.

Deliberately simple and human-readable so state can be inspected, edited, or
version-controlled. Swap this out for a real database behind the same methods if
you outgrow a single file.
"""

from __future__ import annotations

import json
import os
import tempfile
from typing import List, Optional

from .models import InvestmentPlan, Execution


class PlanStore:
    def __init__(self, path: str):
        self.path = path
        self._plans: List[InvestmentPlan] = []
        self._executions: List[Execution] = []
        self.load()

    # --- persistence -----------------------------------------------------------
    def load(self) -> None:
        if not os.path.exists(self.path):
            self._plans = []
            self._executions = []
            return
        with open(self.path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self._plans = [InvestmentPlan.from_dict(p) for p in data.get("plans", [])]
        self._executions = [Execution.from_dict(e) for e in data.get("executions", [])]

    def save(self) -> None:
        data = {
            "plans": [p.to_dict() for p in self._plans],
            "executions": [e.to_dict() for e in self._executions],
        }
        os.makedirs(os.path.dirname(os.path.abspath(self.path)) or ".", exist_ok=True)
        # Atomic write so a crash mid-save can't corrupt the file.
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(self.path)) or ".")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    # --- plans -----------------------------------------------------------------
    def add_plan(self, plan: InvestmentPlan) -> InvestmentPlan:
        self._plans.append(plan)
        self.save()
        return plan

    def remove_plan(self, plan_id: str) -> bool:
        before = len(self._plans)
        self._plans = [p for p in self._plans if p.id != plan_id]
        changed = len(self._plans) != before
        if changed:
            self.save()
        return changed

    def get_plan(self, plan_id: str) -> Optional[InvestmentPlan]:
        return next((p for p in self._plans if p.id == plan_id), None)

    def list_plans(self) -> List[InvestmentPlan]:
        return list(self._plans)

    def update_plan(self, plan: InvestmentPlan) -> None:
        for i, p in enumerate(self._plans):
            if p.id == plan.id:
                self._plans[i] = plan
                self.save()
                return
        raise KeyError(f"plan not found: {plan.id}")

    # --- executions ------------------------------------------------------------
    def record_execution(self, execution: Execution) -> None:
        self._executions.append(execution)
        self.save()

    def list_executions(self, plan_id: Optional[str] = None) -> List[Execution]:
        if plan_id is None:
            return list(self._executions)
        return [e for e in self._executions if e.plan_id == plan_id]
