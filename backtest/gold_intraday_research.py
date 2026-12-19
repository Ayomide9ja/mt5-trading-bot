#!/usr/bin/env python3
"""Gold intraday model research: three predeclared families.

Question (Ayomide, 19 Dec 2026): can a single-pair (gold) bot plausibly
target 10-20% per month? This script tests three mechanical intraday
families on Dukascopy XAU/USD M15 bid data, development 2023-2026 and
untouched validation 2019-2022, and reports monthly R distribution so
the risk required for a 10%/month target can be judged honestly.

Models (fixed before running):
A London breakout: Asian range 00:00-06:45 UTC; first M15 close beyond
  the range during 07:00-09:45 enters next bar; stop 1.2xATR(14),
  target 1.5R; one trade/day; flat by 20:00 UTC.
B New York breakout: range 12:30-13:15 UTC; first close beyond it
  during 13:30-15:45 enters next bar; same stop/target; one/day.
C Intraday Donchian: M15 close beyond prior 20-bar high/low during
  07:00-18:00 UTC, only with EMA200 trend; stop 1.5xATR, target 1.5R;
  max 2 trades/day, no overlapping positions.

Fills: next-bar open entry, pessimistic intrabar (stop before target),
spread $0.35/oz charged in R. No martingale, no averaging down.
"""
import csv, math, os, statistics
from collections import defaultdict

SPREAD = 0.35
DATA = os.path.join(os.path.dirname(__file__), "data")

def load(name):
    rows = []
    with open(os.path.join(DATA, name)) as f:
        for r in csv.DictReader(f):
            rows.append({
                "date": r["date"], "time": r["time"],
                "o": float(r["open"]), "h": float(r["high"]),
                "l": float(r["low"]), "c": float(r["close"]),
            })
    return rows

def atr_series(rows, n=14):
    out = [None] * len(rows)
    trs = []
    for i, r in enumerate(rows):
        if i == 0:
            tr = r["h"] - r["l"]
        else:
            pc = rows[i - 1]["c"]
            tr = max(r["h"] - r["l"], abs(r["h"] - pc), abs(r["l"] - pc))
        trs.append(tr)
        if i >= n:
            out[i] = sum(trs[i - n + 1:i + 1]) / n
    return out

def ema_series(rows, n=200):
    out = [None] * len(rows)
    k = 2 / (n + 1)
    e = None
    for i, r in enumerate(rows):
        e = r["c"] if e is None else r["c"] * k + e * (1 - k)
        if i >= n:
            out[i] = e
    return out

def simulate(rows, i, direction, stop_dist, target_r=1.5):
    """Enter at open of bar i+1; return R or None."""
    if i + 1 >= len(rows) or stop_dist <= 0:
        return None
    entry = rows[i + 1]["o"]
    stop = entry - direction * stop_dist
    target = entry + direction * stop_dist * target_r
    cost_r = SPREAD / stop_dist
    for j in range(i + 1, len(rows)):
        r = rows[j]
        if r["date"] != rows[i]["date"] or r["time"] >= "20:00":
            # time exit at this bar open
            return direction * (r["o"] - entry) / stop_dist - cost_r
        if direction > 0:
            if r["l"] <= stop:
                return -1.0 - cost_r
            if r["h"] >= target:
                return target_r - cost_r
        else:
            if r["h"] >= stop:
                return -1.0 - cost_r
            if r["l"] <= target:
                return target_r - cost_r
    return None

def range_breakout(rows, atr, range_start, range_end, sig_start, sig_end):
    trades = []
    by_date = defaultdict(list)
    for i, r in enumerate(rows):
        by_date[r["date"]].append(i)
    for date, idxs in by_date.items():
        rng = [rows[i] for i in idxs if range_start <= rows[i]["time"] <= range_end]
        if len(rng) < 3:
            continue
        hi = max(r["h"] for r in rng)
        lo = min(r["l"] for r in rng)
        for i in idxs:
            r = rows[i]
            if not (sig_start <= r["time"] <= sig_end) or atr[i] is None:
                continue
            d = 1 if r["c"] > hi else (-1 if r["c"] < lo else 0)
            if d:
                res = simulate(rows, i, d, 1.2 * atr[i])
                if res is not None:
                    trades.append((date, res))
                break
    return trades

def donchian(rows, atr, ema):
    trades = []
    per_day = defaultdict(int)
    busy_until = -1
    for i in range(20, len(rows)):
        r = rows[i]
        if atr[i] is None or ema[i] is None:
            continue
        if not ("07:00" <= r["time"] <= "18:00"):
            continue
        if per_day[r["date"]] >= 2 or i <= busy_until:
            continue
        prior = rows[i - 20:i]
        hi = max(x["h"] for x in prior)
        lo = min(x["l"] for x in prior)
        d = 0
        if r["c"] > hi and r["c"] > ema[i]:
            d = 1
        elif r["c"] < lo and r["c"] < ema[i]:
            d = -1
        if not d:
            continue
        res = simulate(rows, i, d, 1.5 * atr[i])
        if res is None:
            continue
        trades.append((r["date"], res))
        per_day[r["date"]] += 1
        busy_until = i + 16  # crude overlap guard: 4h
    return trades

def report(name, trades):
    if not trades:
        print(f"{name}: no trades")
        return
    rs = [r for _, r in trades]
    wins = [r for r in rs if r > 0]
    losses = [r for r in rs if r < 0]
    pf = sum(wins) / abs(sum(losses)) if losses else float("inf")
    monthly = defaultdict(float)
    for date, r in trades:
        monthly[date[:7]] += r
    mvals = list(monthly.values())
    mean_m = statistics.mean(mvals)
    med_m = statistics.median(mvals)
    pos = sum(1 for m in mvals if m > 0) / len(mvals)
    worst = min(mvals)
    # max drawdown in R and longest losing streak
    eq = peak = dd = 0.0
    streak = max_streak = 0
    for r in rs:
        eq += r
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
        streak = streak + 1 if r < 0 else 0
        max_streak = max(max_streak, streak)
    req = f"{10/mean_m:.1f}% risk/trade" if mean_m > 0 else "impossible (negative expectancy)"
    print(f"{name}: {len(rs)} trades, win {len(wins)/len(rs):.1%}, PF {pf:.2f}, "
          f"exp {statistics.mean(rs):+.3f}R, total {sum(rs):+.1f}R, maxDD {dd:.1f}R, "
          f"max loss streak {max_streak}")
    print(f"   monthly R: mean {mean_m:+.2f}, median {med_m:+.2f}, worst {worst:+.2f}, "
          f"positive months {pos:.0%} of {len(mvals)}; risk needed for +10%/month at mean: {req}")

def main():
    for label, fname in [("DEV 2023-2026", "XAUUSD_M15_dukascopy_2023_2026.csv"),
                         ("VALIDATION 2019-2022", "XAUUSD_M15_dukascopy_2019_2022.csv")]:
        rows = load(fname)
        atr = atr_series(rows)
        ema = ema_series(rows)
        print(f"\n== {label} ({len(rows)} bars) ==")
        report("A London breakout", range_breakout(rows, atr, "00:00", "06:45", "07:00", "09:45"))
        report("B New York breakout", range_breakout(rows, atr, "12:30", "13:15", "13:30", "15:45"))
        report("C Intraday Donchian+EMA200", donchian(rows, atr, ema))

if __name__ == "__main__":
    main()
