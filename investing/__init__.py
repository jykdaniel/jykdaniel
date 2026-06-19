"""Automated investment scheduler.

A small, dependency-free toolkit for defining recurring investment plans
(dollar-cost averaging) and executing them automatically on schedule.
"""

from .models import Frequency, InvestmentPlan, Execution
from .schedule import next_run_after, is_due
from .broker import Broker, SimulatedBroker, OrderResult
from .store import PlanStore
from .scheduler import Scheduler

__all__ = [
    "Frequency",
    "InvestmentPlan",
    "Execution",
    "next_run_after",
    "is_due",
    "Broker",
    "SimulatedBroker",
    "OrderResult",
    "PlanStore",
    "Scheduler",
]

__version__ = "1.0.0"
