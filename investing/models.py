"""Core data models for the investment scheduler."""

from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from typing import Optional


class Frequency(str, enum.Enum):
    """How often a plan invests."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


@dataclass
class InvestmentPlan:
    """A recurring instruction to invest a fixed amount into an asset.

    Attributes:
        symbol: Ticker / asset identifier to buy (e.g. "VOO", "BTC").
        amount: Cash amount to invest on each run, in ``currency``.
        frequency: How often the plan runs.
        currency: ISO currency code of ``amount``.
        day_of_week: For WEEKLY plans, 0=Monday .. 6=Sunday. Defaults to Monday.
        day_of_month: For MONTHLY plans, 1..31 (clamped to the last day of
            short months). Defaults to the 1st.
        start_date: First date the plan is eligible to run.
        active: Whether the plan should be considered by the scheduler.
        last_run: Timestamp of the most recent successful execution.
        id: Stable unique identifier.
        name: Human-friendly label.
    """

    symbol: str
    amount: float
    frequency: Frequency
    currency: str = "USD"
    day_of_week: int = 0
    day_of_month: int = 1
    start_date: Optional[date] = None
    active: bool = True
    last_run: Optional[datetime] = None
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.frequency, str):
            self.frequency = Frequency(self.frequency)
        if self.amount <= 0:
            raise ValueError("amount must be positive")
        if not self.symbol:
            raise ValueError("symbol is required")
        if not 0 <= self.day_of_week <= 6:
            raise ValueError("day_of_week must be 0..6")
        if not 1 <= self.day_of_month <= 31:
            raise ValueError("day_of_month must be 1..31")
        if not self.name:
            self.name = f"{self.symbol} {self.frequency} {self.amount:g}{self.currency}"

    # --- serialization helpers -------------------------------------------------
    def to_dict(self) -> dict:
        d = asdict(self)
        d["frequency"] = self.frequency.value
        d["start_date"] = self.start_date.isoformat() if self.start_date else None
        d["last_run"] = self.last_run.isoformat() if self.last_run else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "InvestmentPlan":
        d = dict(d)
        if d.get("start_date"):
            d["start_date"] = date.fromisoformat(d["start_date"])
        if d.get("last_run"):
            d["last_run"] = datetime.fromisoformat(d["last_run"])
        return cls(**d)


@dataclass
class Execution:
    """A record of one attempted investment run."""

    plan_id: str
    symbol: str
    amount: float
    currency: str
    timestamp: datetime
    status: str  # "filled" | "failed" | "skipped"
    price: Optional[float] = None
    quantity: Optional[float] = None
    order_id: Optional[str] = None
    detail: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["timestamp"] = self.timestamp.isoformat()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Execution":
        d = dict(d)
        d["timestamp"] = datetime.fromisoformat(d["timestamp"])
        return cls(**d)
