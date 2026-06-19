"""Command-line interface for the automated investment scheduler.

Examples
--------
    # Create a plan: $100 into VOO every Monday
    python -m investing add --symbol VOO --amount 100 --frequency weekly --day-of-week 0

    # Create a plan: $50 into BTC on the 1st of each month
    python -m investing add --symbol BTC --amount 50 --frequency monthly --day-of-month 1

    python -m investing list                 # show plans
    python -m investing run                  # execute everything due right now
    python -m investing loop --interval 3600 # keep running, checking hourly
    python -m investing history              # show execution log
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, date

from .broker import SimulatedBroker
from .models import Frequency, InvestmentPlan
from .scheduler import Scheduler
from .schedule import is_due, next_run_after
from .store import PlanStore

DEFAULT_DB = "investments.json"


def _store(args) -> PlanStore:
    return PlanStore(args.db)


def _scheduler(args) -> Scheduler:
    return Scheduler(_store(args), SimulatedBroker())


def cmd_add(args) -> int:
    store = _store(args)
    plan = InvestmentPlan(
        symbol=args.symbol.upper(),
        amount=args.amount,
        frequency=Frequency(args.frequency),
        currency=args.currency.upper(),
        day_of_week=args.day_of_week,
        day_of_month=args.day_of_month,
        start_date=date.fromisoformat(args.start_date) if args.start_date else None,
        name=args.name or "",
    )
    store.add_plan(plan)
    print(f"Added plan {plan.id}: {plan.name}")
    upcoming = next_run_after(plan, datetime.utcnow())
    print(f"Next scheduled run: {upcoming.date().isoformat()}")
    return 0


def cmd_list(args) -> int:
    store = _store(args)
    plans = store.list_plans()
    if not plans:
        print("No investment plans yet. Add one with `add`.")
        return 0
    now = datetime.utcnow()
    print(f"{'ID':<10}{'NAME':<34}{'FREQ':<9}{'AMOUNT':<14}{'NEXT RUN':<12}{'ACTIVE'}")
    for p in plans:
        nxt = next_run_after(p, p.last_run or now)
        print(f"{p.id:<10}{p.name[:32]:<34}{p.frequency.value:<9}"
              f"{f'{p.amount:g} {p.currency}':<14}{nxt.date().isoformat():<12}"
              f"{'yes' if p.active else 'no'}")
    return 0


def cmd_remove(args) -> int:
    store = _store(args)
    if store.remove_plan(args.id):
        print(f"Removed plan {args.id}")
        return 0
    print(f"No plan with id {args.id}", file=sys.stderr)
    return 1


def _set_active(args, active: bool) -> int:
    store = _store(args)
    plan = store.get_plan(args.id)
    if not plan:
        print(f"No plan with id {args.id}", file=sys.stderr)
        return 1
    plan.active = active
    store.update_plan(plan)
    print(f"Plan {args.id} {'enabled' if active else 'paused'}")
    return 0


def cmd_pause(args) -> int:
    return _set_active(args, False)


def cmd_resume(args) -> int:
    return _set_active(args, True)


def _print_executions(executions) -> None:
    for e in executions:
        if e.status == "filled":
            print(f"  [{e.status}] {e.symbol}: {e.amount:g} {e.currency} "
                  f"@ {e.price} -> {e.quantity} (order {e.order_id})")
        else:
            print(f"  [{e.status}] {e.symbol}: {e.detail}")


def cmd_run(args) -> int:
    scheduler = _scheduler(args)
    now = datetime.utcnow()
    due = scheduler.due_plans(now)
    if not due:
        print("Nothing due right now.")
        return 0
    print(f"Executing {len(due)} due plan(s)...")
    executions = scheduler.run_due(now)
    _print_executions(executions)
    return 0 if all(e.status == "filled" for e in executions) else 1


def cmd_loop(args) -> int:
    scheduler = _scheduler(args)
    print(f"Scheduler running. Checking every {args.interval}s. Ctrl-C to stop.")
    try:
        while True:
            now = datetime.utcnow()
            executions = scheduler.run_due(now)
            if executions:
                print(f"[{now.isoformat(timespec='seconds')}] ran "
                      f"{len(executions)} plan(s):")
                _print_executions(executions)
            if args.once:
                break
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


def cmd_history(args) -> int:
    store = _store(args)
    executions = store.list_executions(args.id)
    if not executions:
        print("No executions recorded yet.")
        return 0
    for e in sorted(executions, key=lambda x: x.timestamp):
        ts = e.timestamp.isoformat(timespec="seconds")
        line = f"{ts}  [{e.status}]  {e.symbol}  {e.amount:g} {e.currency}"
        if e.status == "filled":
            line += f"  @ {e.price}  qty {e.quantity}"
        else:
            line += f"  ({e.detail})"
        print(line)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="investing",
        description="Automated investment scheduler (dollar-cost averaging).",
    )
    parser.add_argument("--db", default=DEFAULT_DB,
                        help=f"path to the state file (default: {DEFAULT_DB})")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="create a recurring investment plan")
    p_add.add_argument("--symbol", required=True, help="ticker/asset, e.g. VOO")
    p_add.add_argument("--amount", type=float, required=True, help="cash per run")
    p_add.add_argument("--frequency", required=True,
                       choices=[f.value for f in Frequency])
    p_add.add_argument("--currency", default="USD")
    p_add.add_argument("--day-of-week", type=int, default=0,
                       help="weekly plans: 0=Mon .. 6=Sun")
    p_add.add_argument("--day-of-month", type=int, default=1,
                       help="monthly plans: 1..31")
    p_add.add_argument("--start-date", help="earliest run date (YYYY-MM-DD)")
    p_add.add_argument("--name", help="optional label")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="list plans")
    p_list.set_defaults(func=cmd_list)

    p_rm = sub.add_parser("remove", help="delete a plan")
    p_rm.add_argument("id")
    p_rm.set_defaults(func=cmd_remove)

    p_pause = sub.add_parser("pause", help="pause a plan")
    p_pause.add_argument("id")
    p_pause.set_defaults(func=cmd_pause)

    p_resume = sub.add_parser("resume", help="resume a paused plan")
    p_resume.add_argument("id")
    p_resume.set_defaults(func=cmd_resume)

    p_run = sub.add_parser("run", help="execute all plans due now, once")
    p_run.set_defaults(func=cmd_run)

    p_loop = sub.add_parser("loop", help="run continuously on an interval")
    p_loop.add_argument("--interval", type=int, default=3600,
                        help="seconds between checks (default 3600)")
    p_loop.add_argument("--once", action="store_true",
                        help="check a single time and exit")
    p_loop.set_defaults(func=cmd_loop)

    p_hist = sub.add_parser("history", help="show execution log")
    p_hist.add_argument("id", nargs="?", help="optional plan id filter")
    p_hist.set_defaults(func=cmd_history)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
