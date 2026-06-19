"""Broker abstraction.

The scheduler talks to brokers only through the :class:`Broker` interface, so a
real integration (Alpaca, Interactive Brokers, a crypto exchange, ...) can be
dropped in without touching the scheduling logic. A :class:`SimulatedBroker` is
provided so the whole system is runnable end-to-end with no external account.
"""

from __future__ import annotations

import random
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class OrderResult:
    """Outcome of a market buy order."""

    success: bool
    symbol: str
    amount: float
    currency: str
    price: Optional[float] = None
    quantity: Optional[float] = None
    order_id: Optional[str] = None
    detail: str = ""


class Broker(ABC):
    """Minimal brokerage interface needed to place recurring buys."""

    @abstractmethod
    def buy(self, symbol: str, amount: float, currency: str = "USD") -> OrderResult:
        """Place a notional (cash-amount) market buy and return the result."""

    def name(self) -> str:
        return type(self).__name__


class SimulatedBroker(Broker):
    """A deterministic-ish paper broker for local runs and tests.

    Prices are pseudo-random walks seeded per symbol so repeated runs behave
    plausibly. Pass ``seed`` for fully reproducible behavior (used by tests).
    """

    def __init__(self, base_prices: Optional[Dict[str, float]] = None,
                 seed: Optional[int] = None, fail_unknown: bool = False):
        self._prices: Dict[str, float] = dict(base_prices or {})
        self._rng = random.Random(seed)
        self._fail_unknown = fail_unknown

    def _price_for(self, symbol: str) -> Optional[float]:
        if symbol in self._prices:
            # Random walk +/- 1.5%.
            drift = 1.0 + self._rng.uniform(-0.015, 0.015)
            self._prices[symbol] = round(self._prices[symbol] * drift, 4)
            return self._prices[symbol]
        if self._fail_unknown:
            return None
        # Seed an unknown symbol with a plausible price and remember it.
        price = round(self._rng.uniform(20, 500), 2)
        self._prices[symbol] = price
        return price

    def buy(self, symbol: str, amount: float, currency: str = "USD") -> OrderResult:
        if amount <= 0:
            return OrderResult(False, symbol, amount, currency,
                               detail="amount must be positive")
        price = self._price_for(symbol)
        if price is None or price <= 0:
            return OrderResult(False, symbol, amount, currency,
                               detail=f"no price available for {symbol}")
        quantity = round(amount / price, 6)
        return OrderResult(
            success=True,
            symbol=symbol,
            amount=amount,
            currency=currency,
            price=price,
            quantity=quantity,
            order_id=uuid.uuid4().hex[:12],
            detail="filled (simulated)",
        )
