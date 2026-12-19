#!/usr/bin/env python3
"""Profit-lock exit research on the gold+silver H4 trend entries.

Ayomide's spec (19 Dec 2026): lock profit once price moves +0.3%,
take profit at +0.5% or above, lock any profit above spread rather
than waiting for 2-3R. This tests that exit style against the frozen
baseline (2xATR stop, 10-bar channel exit, no TP) on identical entries.

Modes:
  baseline   frozen v3 exits
  be03_tp05  stop to breakeven+spread after +0.3% move; TP +0.5%
  lock03     after +0.3%, stop locked at +0.1%; TP +0.5%
  trail03    after +0.3%, trailing stop 0.2% behind peak; no TP cap
  anyprofit  stop to breakeven+spread after +0.1%; TP +0.5%

H4 bars, pessimistic intrabar order (stop checked before target;
lock activation from a bar's extreme applies from the next bar).
Spread charged in R. Gold+silver pooled, 2019-2022 and 2023-2026.
"""
import math, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from backtest import atr, load_bars
from trend_backtest import aggregate

MARKETS = [("XAUUSD", 0.35), ("XAGUSD", 0.03)]
PERIODS = ["2019_2022", "2023_2026"]
MODES = ["baseline", "be03_tp05", "lock03", "trail03", "anyprofit"]

def run(bars, spread, mode):
    h4 = aggregate(bars, 4)
    atrs = atr(h4, 14)
    trades = []
    i = 20
    while i < len(h4) - 1:
        if atrs[i] is None:
            i += 1; continue
        prior = h4[i-20:i]; bar = h4[i]
        side = 1 if bar.close > max(b.high for b in prior) else (-1 if bar.close < min(b.low for b in prior) else 0)
        if not side:
            i += 1; continue
        ei = i + 1
        entry = h4[ei].open
        risk = 2.0 * atrs[i]
        stop = entry - side * risk
        tp = None
        if mode in ("be03_tp05", "lock03", "anyprofit"):
            tp = entry * (1 + side * 0.005)
        peak = entry
        exit_price = exit_idx = None
        j = ei
        while j < len(h4):
            b = h4[j]
            # stop first (pessimistic)
            if (side == 1 and b.low <= stop) or (side == -1 and b.high >= stop):
                exit_price, exit_idx = stop, j; break
            if tp is not None and ((side == 1 and b.high >= tp) or (side == -1 and b.low <= tp)):
                exit_price, exit_idx = tp, j; break
            if mode == "baseline" and j >= 10:
                w = h4[j-10:j]
                if (side == 1 and b.close < min(x.low for x in w)) or (side == -1 and b.close > max(x.high for x in w)):
                    exit_idx = min(j + 1, len(h4) - 1)
                    exit_price = h4[exit_idx].open if j + 1 < len(h4) else b.close
                    break
            # update peak / locks from this bar, effective next bar
            fav = b.high if side == 1 else b.low
            if side * (fav - peak) > 0:
                peak = fav
            move_pct = side * (peak - entry) / entry * 100
            if mode == "be03_tp05" and move_pct >= 0.3:
                stop = max(stop, entry + spread) if side == 1 else min(stop, entry - spread)
            elif mode == "anyprofit" and move_pct >= 0.1:
                stop = max(stop, entry + spread) if side == 1 else min(stop, entry - spread)
            elif mode == "lock03" and move_pct >= 0.3:
                lock = entry * (1 + side * 0.001)
                stop = max(stop, lock) if side == 1 else min(stop, lock)
            elif mode == "trail03" and move_pct >= 0.3:
                trail = peak * (1 - side * 0.002)
                stop = max(stop, trail) if side == 1 else min(stop, trail)
            j += 1
        if exit_price is None:
            exit_price, exit_idx = h4[-1].close, len(h4) - 1
        r = side * (exit_price - entry) / risk - spread / risk
        trades.append(r)
        i = exit_idx + 1
    return trades

def summ(label, rs):
    wins = [r for r in rs if r > 0]; losses = [r for r in rs if r < 0]
    pf = sum(wins) / abs(sum(losses)) if losses else math.inf
    print(f"{label:34s} n={len(rs):4d} win={len(wins)/len(rs):5.1%} PF={pf:.2f} "
          f"exp={statistics.mean(rs):+.3f}R total={sum(rs):+7.1f}R avgWin={statistics.mean(wins) if wins else 0:+.2f}R "
          f"avgLoss={statistics.mean(losses) if losses else 0:+.2f}R")

def main():
    data = Path(__file__).parent / "data"
    for period in PERIODS:
        print(f"\n== {period} gold+silver pooled ==")
        for mode in MODES:
            rs = []
            for sym, spread in MARKETS:
                bars = load_bars(data / f"{sym}_M15_dukascopy_{period}.csv")
                rs += run(bars, spread, mode)
            summ(mode, rs)
    print("\n== combined 2019-2026 ==")
    for mode in MODES:
        rs = []
        for period in PERIODS:
            for sym, spread in MARKETS:
                bars = load_bars(data / f"{sym}_M15_dukascopy_{period}.csv")
                rs += run(bars, spread, mode)
        summ(mode, rs)

if __name__ == "__main__":
    main()
