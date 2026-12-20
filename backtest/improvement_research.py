#!/usr/bin/env python3
"""
Metals trend improvement study — Ayomide Olaniran Timothy.

Predeclared variants (fixed before running, 20 Dec 2026). Baseline:
H4 Donchian 20/10, 2.0xATR(14) stop, both directions, gold+silver
pooled, spread charged in R (XAU $0.35, XAG $0.03). Each variant
changes ONE thing from baseline:

  entry15 / entry30     entry channel 15 / 30 bars
  exit8 / exit15        exit channel 8 / 15 bars
  stop1.5/2.5/3.0       ATR stop multiple
  long-only             shorts disabled
  daily-ema50           long only above prior-day EMA50 close,
                        short only below it
  vol-above-median      trade only when H4 ATR/close is above its
                        prior-250-bar median
  breakeven-1r          stop moves to entry after +1R favourable
                        close (checked from next bar)
  chandelier-3atr       trailing stop 3xATR(entry) behind extreme
                        high/low since entry, updated at bar close,
                        in addition to channel exit
  correlation-cap       portfolio rule: skip a trade if the other
                        metal already has an open same-direction
                        position (applied to baseline trades)

Evaluation: each variant separately on 2019-2022 (validation) and
2023-2026 (development), pooled gold+silver. A variant counts as an
improvement ONLY if PF beats baseline in BOTH periods with >=100
pooled trades in each. Neighbouring parameter values are read as a
plateau/spike check, never cherry-picked singly.

No profit is promised by any result here. Demo/real-tick gates in
docs/REAL_TICK_TEST_PLAN.md still apply before any forward test.

Usage: python3 backtest/improvement_research.py
"""
from __future__ import annotations

import math
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from backtest import Bar, atr, ema, load_bars  # noqa: E402
from trend_backtest import aggregate  # noqa: E402

DATA = Path(__file__).parent / "data"
MARKETS = {"XAUUSD": 0.35, "XAGUSD": 0.03}
PERIODS = {"2019-2022": "2019_2022", "2023-2026": "2023_2026"}


@dataclass
class Trade:
    symbol: str
    entry_time: object
    exit_time: object
    side: int
    r: float


@dataclass
class Variant:
    name: str
    entry_ch: int = 20
    exit_ch: int = 10
    stop_atr: float = 2.0
    long_only: bool = False
    daily_ema: bool = False
    vol_filter: bool = False
    breakeven_1r: bool = False
    chandelier_atr: float = 0.0


VARIANTS = [
    Variant("baseline"),
    Variant("entry15", entry_ch=15),
    Variant("entry30", entry_ch=30),
    Variant("exit8", exit_ch=8),
    Variant("exit15", exit_ch=15),
    Variant("stop1.5", stop_atr=1.5),
    Variant("stop2.5", stop_atr=2.5),
    Variant("stop3.0", stop_atr=3.0),
    Variant("long-only", long_only=True),
    Variant("daily-ema50", daily_ema=True),
    Variant("vol-above-median", vol_filter=True),
    Variant("breakeven-1r", breakeven_1r=True),
    Variant("chandelier-3atr", chandelier_atr=3.0),
]


def daily_ema_map(m15: list[Bar]) -> dict:
    """date -> EMA50 of daily closes up to and including that date."""
    daily = aggregate(m15, 24)
    emas = ema([b.close for b in daily], 50)
    return {b.time.date(): e for b, e in zip(daily, emas)}


def run_variant(m15: list[Bar], symbol: str, spread: float,
                v: Variant) -> list[Trade]:
    h4 = aggregate(m15, 4)
    atrs = atr(h4, 14)
    ema_by_date = daily_ema_map(m15) if v.daily_ema else {}
    atr_pct = [(a / b.close if a else None) for a, b in zip(atrs, h4)]
    trades: list[Trade] = []
    i = max(v.entry_ch, v.exit_ch, 15, 251 if v.vol_filter else 15)
    while i < len(h4) - 1:
        if atrs[i] is None:
            i += 1
            continue
        prior = h4[i - v.entry_ch:i]
        bar = h4[i]
        side = 0
        if bar.close > max(b.high for b in prior):
            side = 1
        elif bar.close < min(b.low for b in prior) and not v.long_only:
            side = -1
        if side == 0:
            i += 1
            continue
        if v.daily_ema:
            # prior completed day's EMA50 (no lookahead)
            prev_dates = [d for d in ema_by_date if d < bar.time.date()]
            e = ema_by_date[max(prev_dates)] if prev_dates else None
            if e is None or (side == 1 and bar.close <= e) or \
                    (side == -1 and bar.close >= e):
                i += 1
                continue
        if v.vol_filter:
            window = [x for x in atr_pct[i - 250:i] if x is not None]
            if len(window) < 200 or atr_pct[i] is None or \
                    atr_pct[i] <= statistics.median(window):
                i += 1
                continue
        entry_idx = i + 1
        entry = h4[entry_idx].open
        risk = v.stop_atr * atrs[i]
        stop = entry - side * risk
        extreme = entry
        be_done = False
        exit_price = exit_idx = None
        j = entry_idx
        while j < len(h4):
            b = h4[j]
            if (side == 1 and b.low <= stop) or \
                    (side == -1 and b.high >= stop):
                exit_price, exit_idx = stop, j
                break
            if j >= v.exit_ch:
                window = h4[j - v.exit_ch:j]
                if side == 1 and b.close < min(x.low for x in window):
                    exit_idx = min(j + 1, len(h4) - 1)
                    exit_price = h4[exit_idx].open if j + 1 < len(h4) else b.close
                    break
                if side == -1 and b.close > max(x.high for x in window):
                    exit_idx = min(j + 1, len(h4) - 1)
                    exit_price = h4[exit_idx].open if j + 1 < len(h4) else b.close
                    break
            # End-of-bar stop management (applies from next bar).
            extreme = max(extreme, b.high) if side == 1 else min(extreme, b.low)
            if v.breakeven_1r and not be_done and \
                    side * (b.close - entry) >= risk:
                stop = max(stop, entry) if side == 1 else min(stop, entry)
                be_done = True
            if v.chandelier_atr:
                trail = extreme - side * v.chandelier_atr * atrs[i]
                stop = max(stop, trail) if side == 1 else min(stop, trail)
            j += 1
        if exit_price is None:
            exit_price, exit_idx = h4[-1].close, len(h4) - 1
        net_r = side * (exit_price - entry) / risk - spread / risk
        trades.append(Trade(symbol, h4[entry_idx].time,
                            h4[exit_idx].time, side, net_r))
        i = exit_idx + 1
    return trades


def correlation_cap(trades: list[Trade]) -> list[Trade]:
    """Skip trade if other metal has open same-direction position."""
    kept: list[Trade] = []
    for t in sorted(trades, key=lambda x: x.entry_time):
        clash = any(k.symbol != t.symbol and k.side == t.side and
                    k.entry_time <= t.entry_time < k.exit_time
                    for k in kept)
        if not clash:
            kept.append(t)
    return kept


def metrics(trades: list[Trade]) -> dict:
    trades = sorted(trades, key=lambda t: t.exit_time)
    rs = [t.r for t in trades]
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r < 0]
    pf = sum(wins) / abs(sum(losses)) if losses else math.inf
    cum = peak = max_dd = 0.0
    streak = max_streak = 0
    for r in rs:
        cum += r
        peak = max(peak, cum)
        max_dd = max(max_dd, peak - cum)
        streak = streak + 1 if r < 0 else 0
        max_streak = max(max_streak, streak)
    sd = statistics.stdev(rs) if len(rs) > 1 else 0.0
    exp = statistics.mean(rs) if rs else 0.0
    return {"n": len(rs), "win": len(wins) / len(rs) * 100 if rs else 0,
            "pf": pf, "exp": exp, "total": sum(rs), "dd_r": max_dd,
            "streak": max_streak,
            "t": exp / (sd / math.sqrt(len(rs))) if sd else 0.0}


def main() -> None:
    cache = {}
    for period, suffix in PERIODS.items():
        for symbol in MARKETS:
            path = DATA / f"{symbol}_M15_dukascopy_{suffix}.csv"
            cache[(period, symbol)] = load_bars(path)
    results: dict[str, dict[str, dict]] = {}
    for v in VARIANTS:
        results[v.name] = {}
        for period in PERIODS:
            pooled: list[Trade] = []
            for symbol, spread in MARKETS.items():
                pooled += run_variant(cache[(period, symbol)], symbol,
                                      spread, v)
            results[v.name][period] = metrics(pooled)
            if v.name == "baseline":
                results.setdefault("correlation-cap", {})[period] = \
                    metrics(correlation_cap(pooled))
    base = results["baseline"]
    print("| Variant | Period | Trades | Win % | PF | Exp R | Total R | "
          "Max DD (R) | Max loss streak | t | Beats base PF |")
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    order = [v.name for v in VARIANTS] + ["correlation-cap"]
    for name in order:
        for period in PERIODS:
            m = results[name][period]
            beats = "—" if name == "baseline" else (
                "yes" if m["pf"] > base[period]["pf"] and m["n"] >= 100
                else "no")
            print(f"| {name} | {period} | {m['n']} | {m['win']:.1f} | "
                  f"{m['pf']:.2f} | {m['exp']:+.3f} | {m['total']:+.1f} | "
                  f"{m['dd_r']:.1f} | {m['streak']} | {m['t']:.2f} | {beats} |")
    print()
    for name in order[1:]:
        both = all(results[name][p]["pf"] > base[p]["pf"] and
                   results[name][p]["n"] >= 100 for p in PERIODS)
        print(f"{name}: {'IMPROVEMENT (both periods)' if both else 'not an improvement'}")


if __name__ == "__main__":
    main()
