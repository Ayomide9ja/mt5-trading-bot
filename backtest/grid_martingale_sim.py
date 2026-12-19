#!/usr/bin/env python3
"""
Simulation of the "$20 to $1,000" grid/martingale gold bot style.

This is a risk illustration, NOT a trading strategy and NOT an EA.
It models the mechanics seen in viral videos:
  - small basket take-profit, no stop loss
  - add positions every grid step against the position (averaging down)
  - lot size multiplies on each add (martingale)
  - base lot scales up as balance grows (compounding)
  - start $20, ask: how often does it reach $1,000 before blowing up?

Method: start a fresh $20 account at 08:00 UTC on every weekday in the
data, run up to 30 calendar days on M5 gold bars, count outcomes.
Intrabar order is adverse-extreme first (adds/stop-out before take-profit),
which is pessimistic; spread is charged per position. Leverage 1:500,
stop-out when equity <= 50% of required margin. 0.01 lot gold = 1 oz.

Usage:
  python3 grid_martingale_sim.py data/XAUUSD_M5_dukascopy_2023_2026.csv
  python3 grid_martingale_sim.py data/...csv --step 1 --multiplier 2
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from backtest import Bar, load_bars  # noqa: E402


@dataclass
class Outcome:
    start: object
    result: str  # target | blow | timeout
    days: float
    final_balance: float
    max_balance: float
    baskets: int
    max_positions: int
    day1_max_balance: float


def simulate_one(bars: list[Bar], start_idx: int, *,
                 start_balance: float = 20.0, target_balance: float = 1000.0,
                 horizon_days: int = 30, step: float = 2.0,
                 multiplier: float = 1.5, tp_percent: float = 2.0,
                 spread: float = 0.35, leverage: float = 500.0,
                 max_positions: int = 12,
                 lot_per_balance: float = 20.0) -> Outcome:
    balance = start_balance
    max_balance = balance
    day1_max = balance
    baskets = 0
    max_pos_seen = 0
    start_time = bars[start_idx].time
    i = start_idx

    while i < len(bars):
        bar = bars[i]
        elapsed_days = (bar.time - start_time).total_seconds() / 86400.0
        if elapsed_days > horizon_days:
            return Outcome(start_time, "timeout", elapsed_days, balance,
                           max_balance, baskets, max_pos_seen, day1_max)
        if balance >= target_balance:
            return Outcome(start_time, "target", elapsed_days, balance,
                           max_balance, baskets, max_pos_seen, day1_max)

        # New basket: mean-reversion direction vs the last hour.
        lookback = bars[max(0, i - 12)].close
        side = -1 if bar.open > lookback else 1  # sell strength, buy weakness
        base_oz = min(50.0, max(1.0, math.floor(balance / lot_per_balance)))
        tp_usd = max(0.50, balance * tp_percent / 100.0)
        positions: list[tuple[float, float]] = [(bar.open, base_oz)]
        baskets += 1
        basket_closed = False

        while i < len(bars) and not basket_closed:
            bar = bars[i]
            elapsed_days = (bar.time - start_time).total_seconds() / 86400.0
            if elapsed_days > horizon_days:
                break
            adverse = bar.low if side == 1 else bar.high
            favourable = bar.high if side == 1 else bar.low

            # 1) Adverse extreme: grid adds, then stop-out check.
            while len(positions) < max_positions:
                last_entry = positions[-1][0]
                level = last_entry - step if side == 1 else last_entry + step
                crossed = adverse <= level if side == 1 else adverse >= level
                if not crossed:
                    break
                oz = base_oz * (multiplier ** len(positions))
                oz = min(200.0, round(oz))  # round to 0.01 lot, cap 2.00 lot
                if oz < 1:
                    oz = 1.0
                positions.append((level, oz))
            max_pos_seen = max(max_pos_seen, len(positions))

            def floating(price: float) -> float:
                return sum(side * (price - entry) * oz - spread * oz
                           for entry, oz in positions)

            total_oz = sum(oz for _, oz in positions)
            margin = total_oz * adverse / leverage
            equity_adverse = balance + floating(adverse)
            if equity_adverse <= 0.5 * margin or equity_adverse <= 0:
                return Outcome(start_time, "blow", elapsed_days, 0.0,
                               max_balance, baskets, max_pos_seen, day1_max)

            # 2) Favourable extreme: basket take-profit.
            if floating(favourable) >= tp_usd:
                # Close at the price where TP is exactly reached is complex
                # with mixed entries; credit tp_usd (conservative, ignores
                # overshoot beyond the target).
                balance += tp_usd
                basket_closed = True
                max_balance = max(max_balance, balance)
                if elapsed_days <= 1.0:
                    day1_max = max(day1_max, balance)
                i += 1
                break

            # 3) Still open at bar close: check equity there too.
            equity_close = balance + floating(bar.close)
            margin_close = total_oz * bar.close / leverage
            if equity_close <= 0.5 * margin_close or equity_close <= 0:
                return Outcome(start_time, "blow", elapsed_days, 0.0,
                               max_balance, baskets, max_pos_seen, day1_max)
            i += 1

        if not basket_closed:
            # Horizon reached with an open basket: mark to market.
            if i < len(bars):
                price = bars[min(i, len(bars) - 1)].close
                balance += sum(side * (price - e) * oz - spread * oz
                               for e, oz in positions)
            elapsed_days = (bars[min(i, len(bars) - 1)].time
                            - start_time).total_seconds() / 86400.0
            result = "target" if balance >= target_balance else (
                "blow" if balance <= 0 else "timeout")
            return Outcome(start_time, result, elapsed_days, max(balance, 0.0),
                           max_balance, baskets, max_pos_seen, day1_max)

    return Outcome(start_time, "timeout", horizon_days, balance,
                   max_balance, baskets, max_pos_seen, day1_max)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--step", type=float, default=2.0,
                        help="grid step in USD of gold price")
    parser.add_argument("--multiplier", type=float, default=1.5)
    parser.add_argument("--tp-percent", type=float, default=2.0)
    parser.add_argument("--spread", type=float, default=0.35)
    parser.add_argument("--horizon-days", type=int, default=30)
    parser.add_argument("--lot-per-balance", type=float, default=20.0,
                        help="balance per 0.01 base lot; larger = gentler scaling")
    args = parser.parse_args()

    bars = load_bars(args.csv)
    starts = [i for i, b in enumerate(bars)
              if b.time.hour == 8 and b.time.minute == 0
              and b.time.weekday() < 5]
    # Keep only starts with a full horizon available.
    last_time = bars[-1].time
    starts = [i for i in starts
              if (last_time - bars[i].time).days >= args.horizon_days]
    print(f"bars={len(bars)} {bars[0].time} -> {bars[-1].time} (UTC)")
    print(f"starts={len(starts)} step=${args.step} multiplier={args.multiplier} "
          f"tp={args.tp_percent}%/basket spread=${args.spread} "
          f"horizon={args.horizon_days}d start=$20 target=$1000")

    outcomes = [simulate_one(bars, i, step=args.step,
                             multiplier=args.multiplier,
                             tp_percent=args.tp_percent, spread=args.spread,
                             horizon_days=args.horizon_days,
                             lot_per_balance=args.lot_per_balance)
                for i in starts]
    for result in ("target", "blow", "timeout"):
        sel = [o for o in outcomes if o.result == result]
        print(f"{result}: {len(sel)} ({len(sel)/len(outcomes)*100:.1f}%)")
    blows = [o for o in outcomes if o.result == "blow"]
    if blows:
        print(f"days to blow: median {statistics.median(o.days for o in blows):.1f}, "
              f"fastest {min(o.days for o in blows):.2f}")
    print(f"max balance reached: median ${statistics.median(o.max_balance for o in outcomes):.2f}, "
          f"90th pct ${sorted(o.max_balance for o in outcomes)[int(0.9*len(outcomes))]:.2f}, "
          f"best ${max(o.max_balance for o in outcomes):.2f}")
    print(f"reached $100 at any point: "
          f"{sum(1 for o in outcomes if o.max_balance >= 100)} "
          f"({sum(1 for o in outcomes if o.max_balance >= 100)/len(outcomes)*100:.1f}%)")
    print(f"day-1 max balance: median ${statistics.median(o.day1_max_balance for o in outcomes):.2f}, "
          f"best ${max(o.day1_max_balance for o in outcomes):.2f}")
    print(f"baskets per run: median {statistics.median(o.baskets for o in outcomes):.0f}; "
          f"max positions in a basket: median {statistics.median(o.max_positions for o in outcomes):.0f}, "
          f"worst {max(o.max_positions for o in outcomes)}")
    # Expected value if you repeated this with fresh $20 deposits,
    # withdrawing at $1,000 and stopping at blow/timeout balance.
    finals = [1000.0 if o.result == "target" else o.final_balance
              for o in outcomes]
    print(f"mean final value per $20 attempt: ${statistics.mean(finals):.2f} "
          f"(median ${statistics.median(finals):.2f})")


if __name__ == "__main__":
    main()
