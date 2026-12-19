#!/usr/bin/env python3
"""
Offline approximation of KaiTrendPullback for MT5-exported M15 bars.

Purpose: sanity-check the idea and expose overfitting before MT5 Strategy
Tester / demo forward-testing. This is NOT a substitute for MT5's
"Every tick based on real ticks" tester: bar backtests cannot know the
intrabar path, so if SL and TP are both touched in one bar we assume SL
was hit first (pessimistic).

CSV input: MT5 export or generic CSV/TSV with date/time/open/high/low/close.
Examples:
  python3 backtest.py EURUSD_M15.csv --spread 0.00012
  python3 backtest.py XAUUSD_M15.csv --spread 0.25 --risk-percent 0.5
  python3 backtest.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import math
import random
import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class Bar:
    time: datetime
    open: float
    high: float
    low: float
    close: float


@dataclass
class Trade:
    entry_time: datetime
    exit_time: datetime
    side: str
    entry: float
    exit: float
    r_multiple: float
    equity_after: float


def parse_time(date_s: str, time_s: str = "") -> datetime:
    raw = f"{date_s.strip()} {time_s.strip()}".strip()
    for fmt in (
        "%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%m/%d/%Y %H:%M",
        "%Y.%m.%d", "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            pass
    return datetime.fromisoformat(raw)


def load_bars(path: Path) -> list[Bar]:
    text = path.read_text(encoding="utf-8-sig", errors="ignore").splitlines()
    if not text:
        raise ValueError("empty file")
    sample = "\n".join(text[:5])
    delimiter = "\t" if sample.count("\t") >= sample.count(",") else ","
    if sample.count(";") > sample.count(delimiter):
        delimiter = ";"

    reader = csv.DictReader(text, delimiter=delimiter)
    if not reader.fieldnames:
        raise ValueError("missing header row")
    fields = {f.strip().strip("<>").lower(): f for f in reader.fieldnames}

    def col(row, *names):
        for name in names:
            if name in fields:
                return row[fields[name]]
        raise ValueError(f"missing column, tried {names}; found {reader.fieldnames}")

    bars: list[Bar] = []
    for row in reader:
        try:
            date_s = col(row, "date", "datetime", "time")
            time_s = ""
            if "time" in fields and fields["time"] != fields.get("date"):
                time_s = row[fields["time"]]
            bars.append(Bar(
                time=parse_time(str(date_s), str(time_s)),
                open=float(col(row, "open")),
                high=float(col(row, "high")),
                low=float(col(row, "low")),
                close=float(col(row, "close")),
            ))
        except (TypeError, ValueError):
            continue
    bars.sort(key=lambda b: b.time)
    if len(bars) < 300:
        raise ValueError(f"need at least 300 M15 bars, got {len(bars)}")
    return bars


def ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out
    k = 2.0 / (period + 1.0)
    seed = sum(values[:period]) / period
    out[period - 1] = seed
    prev = seed
    for i in range(period, len(values)):
        prev = values[i] * k + prev * (1.0 - k)
        out[i] = prev
    return out


def atr(bars: list[Bar], period: int = 14) -> list[float | None]:
    out: list[float | None] = [None] * len(bars)
    if len(bars) <= period:
        return out
    trs = []
    for i in range(1, len(bars)):
        trs.append(max(
            bars[i].high - bars[i].low,
            abs(bars[i].high - bars[i - 1].close),
            abs(bars[i].low - bars[i - 1].close),
        ))
    prev = sum(trs[:period]) / period
    out[period] = prev
    for i in range(period + 1, len(bars)):
        prev = (prev * (period - 1) + trs[i - 1]) / period
        out[i] = prev
    return out


def rsi(closes: list[float], period: int = 14) -> list[float | None]:
    out: list[float | None] = [None] * len(closes)
    if len(closes) <= period:
        return out
    gains, losses = [], []
    for i in range(1, period + 1):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    avg_gain, avg_loss = sum(gains) / period, sum(losses) / period
    out[period] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    for i in range(period + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(d, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-d, 0.0)) / period
        out[i] = 100.0 if avg_loss == 0 else 100 - 100 / (1 + avg_gain / avg_loss)
    return out


def hourly(bars: list[Bar]) -> list[Bar]:
    groups: dict[datetime, list[Bar]] = {}
    for b in bars:
        key = b.time.replace(minute=0, second=0, microsecond=0)
        groups.setdefault(key, []).append(b)
    return [
        Bar(t, g[0].open, max(x.high for x in g),
            min(x.low for x in g), g[-1].close)
        for t, g in sorted(groups.items())
    ]


def run_backtest(
    bars: list[Bar], *, spread: float, risk_percent: float,
    start_equity: float, session_start: int, session_end: int,
    max_trades_day: int = 3, daily_loss_percent: float = 2.0,
    max_consecutive_losses: int = 2,
) -> tuple[list[Trade], list[float]]:
    closes = [b.close for b in bars]
    pull_ema = ema(closes, 20)
    rsi_v = rsi(closes, 14)
    atr_v = atr(bars, 14)

    h1 = hourly(bars)
    h1_closes = [b.close for b in h1]
    h1_fast, h1_slow, h1_atr = ema(h1_closes, 50), ema(h1_closes, 200), atr(h1, 14)
    h1_index = {b.time: i for i, b in enumerate(h1)}

    equity = start_equity
    equity_curve = [equity]
    trades: list[Trade] = []

    i = 1
    trades_today = 0
    realized_today = 0.0
    loss_streak = 0
    current_day = None

    while i < len(bars) - 1:
        bar, prev = bars[i], bars[i - 1]
        if bar.time.date() != current_day:
            current_day = bar.time.date()
            trades_today = 0
            realized_today = 0.0
            loss_streak = 0

        # Signal is evaluated on closed bar i; entry is next bar open.
        signal = None
        hour_key = bar.time.replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
        hi = h1_index.get(hour_key)
        if (
            hi is not None and h1_fast[hi] is not None and h1_slow[hi] is not None
            and h1_atr[hi] and pull_ema[i] is not None and pull_ema[i - 1] is not None
            and rsi_v[i] is not None and rsi_v[i - 1] is not None and atr_v[i]
            and session_start <= bars[i + 1].time.hour < session_end
            and bars[i + 1].time.weekday() < 5
            and not (bars[i + 1].time.weekday() == 4 and bars[i + 1].time.hour >= 18)
            and trades_today < max_trades_day
            and loss_streak < max_consecutive_losses
            and realized_today > -equity * daily_loss_percent / 100.0
            and bar.high - bar.low <= 2.5 * atr_v[i]
        ):
            trend_up = h1_fast[hi] > h1_slow[hi] and (h1_fast[hi] - h1_slow[hi]) > 0.20 * h1_atr[hi]
            trend_down = h1_fast[hi] < h1_slow[hi] and (h1_slow[hi] - h1_fast[hi]) > 0.20 * h1_atr[hi]
            if (trend_up and prev.low <= pull_ema[i - 1] and bar.close > pull_ema[i]
                    and bar.close > bar.open and 50 < rsi_v[i] < 72 and rsi_v[i] > rsi_v[i - 1]):
                signal = "long"
            elif (trend_down and prev.high >= pull_ema[i - 1] and bar.close < pull_ema[i]
                    and bar.close < bar.open and 28 < rsi_v[i] < 50 and rsi_v[i] < rsi_v[i - 1]):
                signal = "short"

        if signal is None:
            i += 1
            continue

        entry_bar = bars[i + 1]
        atr_now = atr_v[i]
        stop_dist, target_dist = 1.5 * atr_now, 2.25 * atr_now
        if signal == "long":
            entry = entry_bar.open + spread
            sl, tp = entry - stop_dist, entry + target_dist
        else:
            entry = entry_bar.open - spread
            sl, tp = entry + stop_dist, entry - target_dist

        risk_money = equity * risk_percent / 100.0
        exit_price, exit_time, r_mult = None, None, None
        breakeven_armed = False
        j = i + 1
        while j < len(bars):
            b = bars[j]
            if signal == "long":
                if b.low <= sl:  # pessimistic: SL before TP within a bar
                    exit_price, exit_time = sl, b.time
                    r_mult = (sl - entry) / stop_dist
                    break
                if b.high >= tp:
                    exit_price, exit_time = tp, b.time
                    r_mult = (tp - entry) / stop_dist
                    break
                if not breakeven_armed and b.high - entry >= stop_dist:
                    sl, breakeven_armed = entry, True
            else:
                if b.high >= sl:
                    exit_price, exit_time = sl, b.time
                    r_mult = (entry - sl) / stop_dist
                    break
                if b.low <= tp:
                    exit_price, exit_time = tp, b.time
                    r_mult = (entry - tp) / stop_dist
                    break
                if not breakeven_armed and entry - b.low >= stop_dist:
                    sl, breakeven_armed = entry, True
            j += 1

        if exit_price is None:
            break

        pnl = r_mult * risk_money
        equity += pnl
        equity_curve.append(equity)
        trades.append(Trade(entry_bar.time, exit_time, signal, entry,
                            exit_price, r_mult, equity))
        trades_today += 1
        realized_today += pnl
        loss_streak = loss_streak + 1 if pnl < 0 else 0
        i = max(j + 1, i + 2)

    return trades, equity_curve


def report(trades: list[Trade], curve: list[float], start: float) -> str:
    if not trades:
        return "No trades generated. Check data length, spread, and session hours."
    wins = [t for t in trades if t.r_multiple > 0]
    losses = [t for t in trades if t.r_multiple < 0]
    gross_win = sum(t.r_multiple for t in wins)
    gross_loss = abs(sum(t.r_multiple for t in losses))
    pf = gross_win / gross_loss if gross_loss else math.inf
    peak, max_dd = curve[0], 0.0
    for value in curve:
        peak = max(peak, value)
        max_dd = max(max_dd, (peak - value) / peak * 100 if peak else 0)
    rs = [t.r_multiple for t in trades]
    expectancy = statistics.mean(rs)
    # Rough t-stat: is mean R distinguishable from zero?
    t_stat = (expectancy / (statistics.stdev(rs) / math.sqrt(len(rs)))
              if len(rs) > 1 and statistics.stdev(rs) > 0 else 0.0)
    return "\n".join([
        f"Trades:            {len(trades)}  ({trades[0].entry_time} -> {trades[-1].exit_time})",
        f"Win rate:          {len(wins) / len(trades) * 100:.1f}%",
        f"Profit factor (R): {pf:.2f}",
        f"Expectancy:        {expectancy:+.3f}R per trade  (t-stat {t_stat:.2f})",
        f"Total R:           {sum(rs):+.2f}R",
        f"Equity:            {start:,.2f} -> {curve[-1]:,.2f} "
        f"({(curve[-1] / start - 1) * 100:+.2f}%)",
        f"Max drawdown:      {max_dd:.2f}% (closed-trade equity curve)",
        "",
        "Read this honestly: <100 trades or t-stat <2 is not evidence of an edge.",
        "Bar backtest only. Confirm in MT5 Strategy Tester (real ticks), then demo forward-test.",
    ])


def synthetic_bars(n: int = 20000, seed: int = 7) -> list[Bar]:
    """Trending/random-walk mix purely to verify the code runs end-to-end."""
    rng = random.Random(seed)
    bars, price = [], 1.1000
    t = datetime(2024, 1, 1, 0, 0)
    for i in range(n):
        drift = 0.00008 * math.sin(i / 900.0)
        open_ = price
        close = open_ + drift + rng.gauss(0, 0.00045)
        high = max(open_, close) + abs(rng.gauss(0, 0.00018))
        low = min(open_, close) - abs(rng.gauss(0, 0.00018))
        bars.append(Bar(t, open_, high, low, close))
        price, t = close, t + timedelta(minutes=15)
        if t.weekday() >= 5:
            t += timedelta(days=7 - t.weekday())
            t = t.replace(hour=0, minute=0)
    return bars


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", nargs="?", help="MT5-exported M15 CSV/TSV")
    ap.add_argument("--spread", type=float, default=0.00012,
                    help="Spread in price units (EURUSD ~0.00012, XAUUSD ~0.25)")
    ap.add_argument("--risk-percent", type=float, default=0.5)
    ap.add_argument("--equity", type=float, default=10000.0)
    ap.add_argument("--session-start", type=int, default=8,
                    help="Broker server hour, inclusive")
    ap.add_argument("--session-end", type=int, default=20,
                    help="Broker server hour, exclusive")
    ap.add_argument("--self-test", action="store_true",
                    help="Run on synthetic data to verify the code (not a performance claim)")
    args = ap.parse_args()

    if args.self_test:
        print("SELF-TEST on synthetic data — verifies code paths only.\n")
        bars = synthetic_bars()
    elif args.csv:
        bars = load_bars(Path(args.csv))
    else:
        ap.error("give a CSV file or --self-test")

    trades, curve = run_backtest(
        bars, spread=args.spread, risk_percent=args.risk_percent,
        start_equity=args.equity, session_start=args.session_start,
        session_end=args.session_end,
    )
    print(report(trades, curve, args.equity))


if __name__ == "__main__":
    main()
