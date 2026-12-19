#!/usr/bin/env python3
"""
v3 research: H4 Donchian trend-following (breakout) model.

A deliberately different family from v1 (EMA pullback), ICT v2
(liquidity-sweep reversal) and grid/martingale: classic trend following.
Hypothesis, predeclared before running: markets trend often enough that
buying H4 breakouts of the prior 20-bar high (selling 20-bar lows),
with an ATR hard stop and a 10-bar channel exit, has positive expectancy
after spread across instruments and across untouched validation years.

Rules (primary):
  - Aggregate M15 bars to H4 (UTC buckets 00/04/08/12/16/20).
  - Signal: H4 close above highest high of prior 20 H4 bars (long) or
    below lowest low of prior 20 (short). Enter next H4 bar open.
  - Hard stop: 2.0 x ATR(14) H4 from entry, checked intrabar.
  - Exit: H4 close beyond opposite 10-bar channel, exit next bar open.
    No take-profit; winners run.
  - One position at a time. No re-entry on the exit bar.
  - Spread charged as spread/risk_distance in R. Risk 0.5%/trade for
    the equity illustration.

Usage:
  python3 trend_backtest.py data/EURUSD_M15_dukascopy_2023_2026.csv --spread 0.00012
  python3 trend_backtest.py data/XAUUSD_M15_dukascopy_2023_2026.csv --spread 0.35
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from backtest import Bar, atr, load_bars  # noqa: E402


def aggregate(bars: list[Bar], hours: int = 4) -> list[Bar]:
    buckets: dict[datetime, list[Bar]] = {}
    order: list[datetime] = []
    for bar in bars:
        bucket = bar.time.replace(
            hour=(bar.time.hour // hours) * hours, minute=0, second=0)
        if bucket not in buckets:
            buckets[bucket] = []
            order.append(bucket)
        buckets[bucket].append(bar)
    out = []
    for bucket in sorted(order):
        group = buckets[bucket]
        out.append(Bar(time=bucket, open=group[0].open,
                       high=max(b.high for b in group),
                       low=min(b.low for b in group),
                       close=group[-1].close))
    return out


@dataclass
class TrendTrade:
    entry_time: datetime
    exit_time: datetime
    side: str
    entry: float
    exit: float
    r_multiple: float
    equity_after: float
    exit_reason: str


def run_trend(bars: list[Bar], *, spread: float, entry_channel: int = 20,
              exit_channel: int = 10, stop_atr: float = 2.0,
              risk_percent: float = 0.5,
              start_equity: float = 10_000.0) -> list[TrendTrade]:
    h4 = aggregate(bars, 4)
    atrs = atr(h4, 14)
    trades: list[TrendTrade] = []
    equity = start_equity
    i = max(entry_channel, exit_channel, 15)
    while i < len(h4) - 1:
        if atrs[i] is None:
            i += 1
            continue
        prior = h4[i - entry_channel:i]
        bar = h4[i]
        side = 0
        if bar.close > max(b.high for b in prior):
            side = 1
        elif bar.close < min(b.low for b in prior):
            side = -1
        if side == 0:
            i += 1
            continue

        entry_idx = i + 1
        entry = h4[entry_idx].open
        risk = stop_atr * atrs[i]
        stop = entry - side * risk
        exit_price = None
        exit_idx = None
        reason = ""
        j = entry_idx
        while j < len(h4):
            b = h4[j]
            # Hard stop intrabar first (pessimistic).
            if (side == 1 and b.low <= stop) or (side == -1 and b.high >= stop):
                exit_price, exit_idx, reason = stop, j, "stop"
                break
            # Channel exit on close, filled next bar open.
            if j >= exit_channel:
                window = h4[j - exit_channel:j]
                if side == 1 and b.close < min(x.low for x in window):
                    if j + 1 < len(h4):
                        exit_price, exit_idx, reason = h4[j + 1].open, j + 1, "channel"
                    else:
                        exit_price, exit_idx, reason = b.close, j, "channel"
                    break
                if side == -1 and b.close > max(x.high for x in window):
                    if j + 1 < len(h4):
                        exit_price, exit_idx, reason = h4[j + 1].open, j + 1, "channel"
                    else:
                        exit_price, exit_idx, reason = b.close, j, "channel"
                    break
            j += 1
        if exit_price is None:
            exit_price, exit_idx, reason = h4[-1].close, len(h4) - 1, "end"
        gross_r = side * (exit_price - entry) / risk
        net_r = gross_r - spread / risk
        equity *= 1.0 + (risk_percent / 100.0) * net_r
        trades.append(TrendTrade(
            entry_time=h4[entry_idx].time, exit_time=h4[exit_idx].time,
            side="long" if side == 1 else "short", entry=entry,
            exit=exit_price, r_multiple=net_r, equity_after=equity,
            exit_reason=reason))
        i = exit_idx + 1
    return trades


def summarize(label: str, trades: list[TrendTrade]) -> None:
    if not trades:
        print(f"{label}: no trades")
        return
    wins = [t for t in trades if t.r_multiple > 0]
    losses = [t for t in trades if t.r_multiple < 0]
    gw = sum(t.r_multiple for t in wins)
    gl = abs(sum(t.r_multiple for t in losses))
    pf = gw / gl if gl else math.inf
    rs = [t.r_multiple for t in trades]
    exp = statistics.mean(rs)
    sd = statistics.stdev(rs) if len(rs) > 1 else 0.0
    tstat = exp / (sd / math.sqrt(len(rs))) if sd else 0.0
    streak = max_streak = 0
    for t in trades:
        streak = streak + 1 if t.r_multiple < 0 else 0
        max_streak = max(max_streak, streak)
    print(f"{label}: trades={len(trades)} win={len(wins)/len(trades)*100:.1f}% "
          f"PF={pf:.2f} exp={exp:+.3f}R t={tstat:.2f} totalR={sum(rs):+.1f} "
          f"maxLossStreak={max_streak} best={max(rs):+.1f}R worst={min(rs):+.1f}R")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--spread", type=float, required=True)
    parser.add_argument("--entry-channel", type=int, default=20)
    parser.add_argument("--exit-channel", type=int, default=10)
    parser.add_argument("--stop-atr", type=float, default=2.0)
    parser.add_argument("--risk-percent", type=float, default=0.5)
    args = parser.parse_args()

    bars = load_bars(args.csv)
    trades = run_trend(bars, spread=args.spread,
                       entry_channel=args.entry_channel,
                       exit_channel=args.exit_channel,
                       stop_atr=args.stop_atr,
                       risk_percent=args.risk_percent)
    print(f"bars={len(bars)} {bars[0].time} -> {bars[-1].time} (UTC) "
          f"entryCh={args.entry_channel} exitCh={args.exit_channel} "
          f"stopATR={args.stop_atr} spread={args.spread}")
    summarize("ALL", trades)
    for year in sorted({t.entry_time.year for t in trades}):
        summarize(f"  {year}", [t for t in trades if t.entry_time.year == year])
    for side in ("long", "short"):
        summarize(f"  {side}", [t for t in trades if t.side == side])
    if trades:
        start = 10_000.0
        final = trades[-1].equity_after
        peak, max_dd = start, 0.0
        for t in trades:
            peak = max(peak, t.equity_after)
            max_dd = max(max_dd, (peak - t.equity_after) / peak * 100)
        print(f"equity {start:,.0f} -> {final:,.0f} ({(final/start-1)*100:+.2f}%) "
              f"maxDD {max_dd:.2f}% at {args.risk_percent}% risk/trade")


if __name__ == "__main__":
    main()
