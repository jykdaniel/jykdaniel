"""Schedule math: compute the next run time and whether a plan is due.

All functions are pure and timezone-naive; the caller decides which clock to
use (UTC is recommended). This keeps the scheduling logic trivial to test.
"""

from __future__ import annotations

import calendar
from datetime import datetime, timedelta

from .models import Frequency, InvestmentPlan


def _clamp_day(year: int, month: int, day: int) -> int:
    """Clamp ``day`` to the last valid day of the given month."""
    last = calendar.monthrange(year, month)[1]
    return min(day, last)


def _add_one_month(d: datetime) -> datetime:
    """Return the same wall-clock time one calendar month later."""
    month = d.month + 1
    year = d.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    day = _clamp_day(year, month, d.day)
    return d.replace(year=year, month=month, day=day)


def next_run_after(plan: InvestmentPlan, after: datetime) -> datetime:
    """Return the first scheduled run strictly after ``after``.

    The run time is normalized to midnight of the target day. ``start_date``,
    when set, acts as the earliest eligible day.
    """
    cursor = after.replace(hour=0, minute=0, second=0, microsecond=0)

    if plan.start_date is not None:
        start = datetime.combine(plan.start_date, datetime.min.time())
        if start > after:
            # First eligible run is the start date itself (or aligned forward).
            cursor = start - timedelta(days=1)

    if plan.frequency is Frequency.DAILY:
        candidate = cursor + timedelta(days=1)

    elif plan.frequency is Frequency.WEEKLY:
        # Advance to the next occurrence of plan.day_of_week.
        days_ahead = (plan.day_of_week - cursor.weekday()) % 7
        candidate = cursor + timedelta(days=days_ahead)
        if candidate <= after:
            candidate += timedelta(days=7)

    elif plan.frequency is Frequency.MONTHLY:
        candidate = _next_month_target(after, plan)
    else:  # pragma: no cover - defensive
        raise ValueError(f"unsupported frequency: {plan.frequency}")

    # Respect start_date as a hard lower bound.
    if plan.start_date is not None:
        start = datetime.combine(plan.start_date, datetime.min.time())
        while candidate < start:
            candidate = next_run_after(plan, candidate)
    return candidate


def _next_month_target(after: datetime, plan: InvestmentPlan) -> datetime:
    """Next monthly occurrence of plan.day_of_month strictly after ``after``.

    Normalized to midnight. The target day is clamped to each month's length so
    that e.g. day_of_month=31 maps to Feb 28/29.
    """
    target = _clamp_day(after.year, after.month, plan.day_of_month)
    candidate = after.replace(
        day=target, hour=0, minute=0, second=0, microsecond=0
    )
    if candidate > after:
        return candidate
    nxt = _add_one_month(after.replace(day=1))
    target = _clamp_day(nxt.year, nxt.month, plan.day_of_month)
    return nxt.replace(day=target, hour=0, minute=0, second=0, microsecond=0)


def is_due(plan: InvestmentPlan, now: datetime) -> bool:
    """Return True if ``plan`` should run at or before ``now``.

    A plan is due when its next scheduled run (computed from the last run, or
    from just before the start date for a brand-new plan) is at or before now.
    """
    if not plan.active:
        return False
    if plan.start_date is not None:
        start = datetime.combine(plan.start_date, datetime.min.time())
        if now < start:
            return False

    if plan.last_run is not None:
        reference = plan.last_run
    elif plan.start_date is not None:
        # Allow the very first run on/after the start date.
        reference = datetime.combine(plan.start_date, datetime.min.time()) - timedelta(seconds=1)
    else:
        # No history and no start date: due immediately.
        return True

    return next_run_after(plan, reference) <= now
