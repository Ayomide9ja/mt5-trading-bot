#!/usr/bin/env python3
"""
ICT v2 research backtester: liquidity-sweep reversal model.

This is a mechanical translation of one ICT-style model, written so the
rules can be tested without hindsight. It is NOT proof that "ICT works";
it tests exactly these rules on exactly this data.

Primary model (predeclared before running):
  1. Kill zones only (UTC, DST approximated): London 07:00-10:00,
     New York 13:00-16:00.
  2. Liquidity pools: previous day high/low plus Asian range (00:00-07:00)
     for London; previous day high/low plus London range (07:00-13:00)
     for New York.
  3. Sweep: a kill-zone bar trades through a pool but closes back inside.
  4. Displacement + market structure shift within 8 bars: a strong candle
     (body >= 0.7x ATR) closing through the prior 4 bars' extreme, creating
     a fair value gap (FVG).
  5. Limit entry at the FVG midpoint (consequent encroachment), valid
     8 bars. Sells only in premium, buys only in discount, measured
     against the previous day's range midpoint.
  6. Stop beyond the sweep extreme (+ buffer). Target: nearest opposing
     liquidity pool at least 2R away, capped at 3.5R. Skip if none.
  7. Max one filled trade per session, two per day. Time exit 20:00 UTC.
  8. Pessimistic intrabar assumptions: if stop and entry/target are both
     touched in one bar, the worse outcome is assumed. Spread is charged
     as spread/risk_distance in R on every trade.

Usage:
  python3 ict_backtest.py data/EURUSD_M15_dukascopy_2023_2026.csv
  python3 ict_backtest.py data/...csv --spread 0 --no-premium-filter
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from backtest import Bar, atr, load_bars  # noqa: E402

SESSIONS = {
    "london": (time(7, 0), time(10, 0)),
    "newyork": (time(13, 0), time(16, 0)),
}
TIME_EXIT = time(20, 0)


@dataclass
class ICTTrade:
    entry_time: object
    exit_time: object
    side: str
    session: str
    pool: str
    entry: float
    stop: float
    target: float
    exit: float
    gross_r: float
    r_multiple: float
    equity_after: float


def summarize(label: str, trades: list[ICTTrade]) -> None:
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
    print(
        f"{label}: trades={len(trades)} win={len(wins)/len(trades)*100:.1f}% "
        f"PF={pf:.2f} exp={exp:+.3f}R t={tstat:.2f} totalR={sum(rs):+.1f} "
        f"maxLossStreak={max_streak}"
    )


def run_ict(
    bars: list[Bar],
    spread: float = 0.00012,
    risk_percent: float = 0.5,
    start_equity: float = 10_000.0,
    premium_filter: bool = True,
    fixed_target_r: float | None = None,
    entry_mode: str = "mid",  # mid = FVG midpoint, edge = near edge of FVG
    sessions: tuple[str, ...] = ("london", "newyork"),
    daily_bias: bool = False,  # exploratory: only trade with prev-day direction
) -> tuple[list[ICTTrade], dict[str, int]]:
    atrs = atr(bars, 14)
    by_day: dict[date, list[int]] = defaultdict(list)
    for idx, bar in enumerate(bars):
        by_day[bar.time.date()].append(idx)
    days = sorted(by_day)

    funnel = defaultdict(int)
    trades: list[ICTTrade] = []
    equity = start_equity

    for day_pos, day in enumerate(days):
        if day_pos == 0:
            continue
        prev_idx = by_day[days[day_pos - 1]]
        pdh = max(bars[i].high for i in prev_idx)
        pdl = min(bars[i].low for i in prev_idx)
        pd_mid = (pdh + pdl) / 2.0
        pd_bullish = bars[prev_idx[-1]].close > bars[prev_idx[0]].open
        today_idx = by_day[day]

        def range_hl(start: time, end: time):
            sel = [i for i in today_idx if start <= bars[i].time.time() < end]
            if not sel:
                return None
            return max(bars[i].high for i in sel), min(bars[i].low for i in sel)

        asian = range_hl(time(0, 0), time(7, 0))
        london_range = range_hl(time(7, 0), time(13, 0))
        fills_today = 0

        for session in sessions:
            if fills_today >= 2:
                break
            s_start, s_end = SESSIONS[session]
            if session == "london":
                pools = [("PDH", pdh, "sell"), ("PDL", pdl, "buy")]
                if asian:
                    pools += [("AsianH", asian[0], "sell"), ("AsianL", asian[1], "buy")]
            else:
                pools = [("PDH", pdh, "sell"), ("PDL", pdl, "buy")]
                if london_range:
                    pools += [("LondonH", london_range[0], "sell"),
                              ("LondonL", london_range[1], "buy")]
            opposing = {
                "sell": [pdl] + ([asian[1]] if session == "london" and asian else
                                  [london_range[1]] if london_range else []),
                "buy": [pdh] + ([asian[0]] if session == "london" and asian else
                                [london_range[0]] if london_range else []),
            }

            session_idx = [i for i in today_idx
                           if s_start <= bars[i].time.time() < s_end]
            setups_tried = 0
            filled = False
            for i in session_idx:
                if filled or setups_tried >= 2 or atrs[i] is None:
                    break
                bar = bars[i]
                swept = []
                for name, level, side in pools:
                    if side == "sell" and bar.high > level and bar.close < level:
                        swept.append((name, level, side, bar.high))
                    if side == "buy" and bar.low < level and bar.close > level:
                        swept.append((name, level, side, bar.low))
                if len(swept) != 1:
                    continue
                pool_name, level, side, extreme = swept[0]
                funnel["sweeps"] += 1
                setups_tried += 1

                # Displacement + MSS + FVG within the next 8 bars, still
                # inside the kill zone.
                setup = None
                for j in range(i + 1, min(i + 9, len(bars))):
                    b = bars[j]
                    if b.time.date() != day or b.time.time() >= s_end:
                        break
                    if atrs[j] is None or j < 4:
                        continue
                    body = abs(b.close - b.open)
                    if body < 0.7 * atrs[j]:
                        continue
                    if side == "sell":
                        structure = min(bars[k].low for k in range(j - 4, j))
                        fvg_top, fvg_bottom = bars[j - 2].low, b.high
                        if (b.close < b.open and b.close < structure
                                and b.close < level and fvg_top > fvg_bottom
                                and fvg_top - fvg_bottom >= 0.1 * atrs[j]):
                            setup = (j, fvg_top, fvg_bottom)
                            break
                    else:
                        structure = max(bars[k].high for k in range(j - 4, j))
                        fvg_top, fvg_bottom = b.low, bars[j - 2].high
                        if (b.close > b.open and b.close > structure
                                and b.close > level and fvg_top > fvg_bottom
                                and fvg_top - fvg_bottom >= 0.1 * atrs[j]):
                            setup = (j, fvg_top, fvg_bottom)
                            break
                if setup is None:
                    continue
                funnel["mss_fvg"] += 1
                j, fvg_top, fvg_bottom = setup
                if entry_mode == "mid":
                    entry = (fvg_top + fvg_bottom) / 2.0
                else:  # near edge: first touch of the gap
                    entry = fvg_top if side == "sell" else fvg_bottom

                if daily_bias and ((side == "buy") != pd_bullish):
                    funnel["bias_filtered"] += 1
                    continue
                if premium_filter:
                    if side == "sell" and entry <= pd_mid:
                        funnel["premium_filtered"] += 1
                        continue
                    if side == "buy" and entry >= pd_mid:
                        funnel["premium_filtered"] += 1
                        continue

                buffer = max(0.0002, 0.1 * atrs[j])
                stop = extreme + buffer if side == "sell" else extreme - buffer
                risk = abs(entry - stop)
                if risk < 0.4 * atrs[j] or risk > 3.0 * atrs[j]:
                    funnel["risk_filtered"] += 1
                    continue

                if fixed_target_r:
                    target = (entry - fixed_target_r * risk if side == "sell"
                              else entry + fixed_target_r * risk)
                else:
                    candidates = []
                    for opp in opposing[side]:
                        dist = (entry - opp) if side == "sell" else (opp - entry)
                        if dist >= 2.0 * risk:
                            candidates.append((dist, opp))
                    if not candidates:
                        funnel["no_2r_target"] += 1
                        continue
                    dist, opp = min(candidates)
                    capped = min(dist, 3.5 * risk)
                    target = entry - capped if side == "sell" else entry + capped
                funnel["orders"] += 1

                # Limit order valid 8 bars after the MSS bar.
                fill_idx = None
                for k in range(j + 1, min(j + 9, len(bars))):
                    b = bars[k]
                    if b.time.date() != day:
                        break
                    if side == "sell":
                        if b.high >= stop:
                            funnel["cancelled_stop_first"] += 1
                            break
                        if b.high >= entry:
                            fill_idx = k
                            break
                    else:
                        if b.low <= stop:
                            funnel["cancelled_stop_first"] += 1
                            break
                        if b.low <= entry:
                            fill_idx = k
                            break
                if fill_idx is None:
                    funnel["unfilled"] += 1
                    continue
                funnel["fills"] += 1
                filled = True
                fills_today += 1

                exit_price = None
                exit_idx = fill_idx
                for k in range(fill_idx + 1, len(bars)):
                    b = bars[k]
                    if b.time.date() != day or b.time.time() >= TIME_EXIT:
                        exit_price = bars[k - 1].close
                        exit_idx = k - 1
                        break
                    if side == "sell":
                        if b.high >= stop:
                            exit_price, exit_idx = stop, k
                            break
                        if b.low <= target:
                            exit_price, exit_idx = target, k
                            break
                    else:
                        if b.low <= stop:
                            exit_price, exit_idx = stop, k
                            break
                        if b.high >= target:
                            exit_price, exit_idx = target, k
                            break
                if exit_price is None:
                    exit_price = bars[-1].close
                    exit_idx = len(bars) - 1

                gross_r = ((entry - exit_price) / risk if side == "sell"
                           else (exit_price - entry) / risk)
                net_r = gross_r - spread / risk
                equity *= 1.0 + (risk_percent / 100.0) * net_r
                trades.append(ICTTrade(
                    entry_time=bars[fill_idx].time,
                    exit_time=bars[exit_idx].time,
                    side=side, session=session, pool=pool_name,
                    entry=entry, stop=stop, target=target, exit=exit_price,
                    gross_r=gross_r, r_multiple=net_r, equity_after=equity,
                ))
    return trades, dict(funnel)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--spread", type=float, default=0.00012)
    parser.add_argument("--risk-percent", type=float, default=0.5)
    parser.add_argument("--no-premium-filter", action="store_true")
    parser.add_argument("--fixed-target-r", type=float, default=None)
    parser.add_argument("--entry", choices=("mid", "edge"), default="mid")
    parser.add_argument("--sessions", default="london,newyork")
    parser.add_argument("--daily-bias", action="store_true")
    args = parser.parse_args()

    bars = load_bars(args.csv)
    trades, funnel = run_ict(
        bars, spread=args.spread, risk_percent=args.risk_percent,
        premium_filter=not args.no_premium_filter,
        fixed_target_r=args.fixed_target_r, entry_mode=args.entry,
        sessions=tuple(s.strip() for s in args.sessions.split(",")),
        daily_bias=args.daily_bias,
    )
    print(f"bars={len(bars)} {bars[0].time} -> {bars[-1].time} (UTC)")
    print(f"funnel: {funnel}")
    summarize("ALL", trades)
    for year in sorted({t.entry_time.year for t in trades}):
        summarize(f"  {year}", [t for t in trades if t.entry_time.year == year])
    for session in ("london", "newyork"):
        summarize(f"  {session}", [t for t in trades if t.session == session])
    for side in ("long", "short", "buy", "sell"):
        sel = [t for t in trades if t.side == side]
        if sel:
            summarize(f"  {side}", sel)
    if trades:
        start = 10_000.0
        final = trades[-1].equity_after
        peak, max_dd = start, 0.0
        for t in trades:
            peak = max(peak, t.equity_after)
            max_dd = max(max_dd, (peak - t.equity_after) / peak * 100)
        print(f"equity {start:,.0f} -> {final:,.0f} "
              f"({(final/start-1)*100:+.2f}%) maxDD {max_dd:.2f}% "
              f"at {args.risk_percent}% risk/trade")
    print("Bar backtest only, pessimistic fills. Not a substitute for MT5 "
          "real-tick testing, then demo forward-testing.")


if __name__ == "__main__":
    main()
