# Backtest results — KaiTrendPullback v1

Run 19 Dec 2026, after Ayomide asked whether backtesting/forward testing had
been done. Short answer at that point: **no real-data backtest and no forward
test had been done** — only a synthetic-data self-test of the Python code.
This document records the first real-data backtest, run the same night.

## Verdict

**v1 fails. Do not forward-test it on demo as-is, and do not trade it live.**
The strategy has approximately zero gross edge before costs, and spread
turns it decisively negative in every year tested. This is the testing
process working as intended: we learned this on historical data for free.

## Data and method

- Source: Dukascopy Bank public historical feed, EUR/USD M15 bid candles,
  downloaded 19 Dec 2026 via `dukascopy-python`.
- Range: 2023-01-01 to 2026-12-17 UTC, 98,805 M15 bars. Raw data is not
  committed to this repo (size/licensing); re-download to reproduce.
- Engine: `backtest/backtest.py`, the offline approximation of the EA.
  Signal on closed bar, entry at next bar open, pessimistic intrabar
  assumption (stop before target if both are touched in one bar),
  breakeven move at +1R, max 3 trades/day, 2-loss daily stop, 0.5% risk.
- Session: 06:00–18:00 UTC, approximating the EA's 08:00–20:00 broker
  server window for a GMT+2 broker (London/New York liquidity).
- Spread: 1.2 pips (0.00012) main run; 0, 0.5 and 2.4 pip sensitivities.
- Limitations: bar data, not ticks; no commission/slippage beyond spread;
  Dukascopy prices are not Ayomide's broker's prices; the Python model is
  an approximation of the MQL5 EA, not the EA itself. An MT5 Strategy
  Tester real-tick run could differ in detail, but a gap this large is not
  explained by modelling detail.

## Results (1.2 pip spread)

| Period | Trades | Win rate | Profit factor | Expectancy | Total R |
|---|---:|---:|---:|---:|---:|
| 2023 | 560 | 30.0% | 0.80 | -0.111R | -62.0R |
| 2024 | 573 | 26.4% | 0.65 | -0.212R | -121.5R |
| 2025 | 548 | 30.8% | 0.84 | -0.089R | -48.5R |
| 2026 (to 17 Dec) | 526 | 29.3% | 0.77 | -0.133R | -70.0R |
| **2023–2026** | **2,207** | **29.1%** | **0.76** | **-0.137R (t = -5.85)** | **-302.0R** |

At 0.5% risk per trade, the simulated $10,000 equity fell to $2,136
(-78.6%, max drawdown 78.9%). Longs and shorts both lost. The most recent
period (2025–2026, the closest thing to out-of-sample here) also lost:
1,074 trades, profit factor 0.80, expectancy -0.110R.

## Sensitivities

| Variant | Trades | Win rate | Profit factor | Expectancy |
|---|---:|---:|---:|---:|
| Zero spread | 2,235 | 33.3% | 1.00 | -0.001R |
| 0.5 pip spread | 2,220 | 31.8% | 0.90 | -0.055R |
| 1.2 pip spread (main) | 2,207 | 29.1% | 0.76 | -0.137R |
| 2.4 pip spread (stress) | 2,157 | 24.3% | 0.56 | -0.285R |
| Session 08:00–20:00 UTC, 1.2 pip | 1,997 | 29.9% | 0.80 | -0.109R |
| All hours, 1.2 pip | 2,549 | 27.6% | 0.70 | -0.182R |

The zero-spread line is the diagnosis: **the entry rules themselves carry
no measurable edge** (expectancy ≈ 0 over 2,235 trades). Trading ~2.2 times
a day then pays spread on a coin flip, which compounds into a large loss.
No session tweak rescues it.

## Forward testing status

**None.** No demo forward test has been run, and v1 should not get one in
its current form. Forward testing a strategy that fails this clearly on
four years of data would only spend weeks confirming the backtest.

## What a v2 must fix

1. **Trade far less, with a stronger reason.** ~550 trades/year on one pair
   is churn. A v2 needs a materially stronger trend/quality filter
   (e.g. higher-timeframe alignment, ADX/trend-strength, pullback depth,
   market-structure confirmation) targeting perhaps 50–150 trades/year.
2. **Prove gross edge first.** Any v2 must show positive expectancy at
   zero spread *and* survive realistic spread with margin, across years,
   before demo. Target from the test plan: profit factor ≥1.25 after costs.
3. **Avoid overfitting.** Few parameters, walk-forward/split-sample checks,
   and no optimizing on the full sample then reporting the same sample.
4. Only after a v2 passes backtest criteria does the 4–6 week /
   ≥30-trade demo forward test in `TEST_PLAN.md` begin.
