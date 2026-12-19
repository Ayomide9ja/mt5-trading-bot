# ICT v2 research — liquidity-sweep reversal model

Built and backtested 19 Dec 2026 at Ayomide's request, after v1
(KaiTrendPullback) failed its backtest. Code: `backtest/ict_backtest.py`.

## Verdict

**This ICT model also fails the gate. No EA was built from it and it must
not be demo forward-tested or traded as-is.** It loses far less than v1
because it trades rarely, but rare and negative is still negative, and the
trade count is too small to prove anything either way. Criteria from the
test plan (≥100 trades, profit factor ≥1.25 after costs, positive across
years) are not met on any instrument.

This tests one mechanical translation of ICT concepts, defined below
before running. It does not prove or disprove discretionary ICT trading,
which by construction cannot be backtested without exact rules.

## Model definition (predeclared)

1. Kill zones only, UTC with DST approximated: London 07:00–10:00,
   New York 13:00–16:00.
2. Liquidity pools: previous day high/low plus Asian range (00:00–07:00)
   for London; previous day high/low plus London range (07:00–13:00)
   for New York.
3. Sweep: a kill-zone M15 bar trades through a pool and closes back inside.
4. Displacement + market structure shift within 8 bars: candle body
   ≥0.7×ATR closing through the prior 4 bars' extreme, creating a fair
   value gap (FVG) of at least 0.1×ATR.
5. Limit entry at the FVG midpoint, valid 8 bars; sells only in premium,
   buys only in discount versus the previous day's range midpoint.
6. Stop beyond the sweep extreme plus buffer; risk distance must be
   0.4–3.0×ATR. Target: nearest opposing liquidity pool at least 2R away,
   capped at 3.5R; skip the trade if no such pool exists.
7. Max one filled trade per session, two per day, max two setups tried
   per session. Time exit 20:00 UTC. No breakeven move, no partials.
8. Pessimistic intrabar fills (worse outcome when entry/stop/target are
   touched in the same bar). Spread charged as spread/risk in R.

## Data

Dukascopy M15 bid candles, 2023-01-01 to 2026-12-17 UTC, downloaded
19 Dec 2026. EUR/USD 98,805 bars (spread 1.2 pips), GBP/USD 98,789 bars
(1.5 pips), XAU/USD 93,733 bars ($0.35 spread). Raw data not committed;
re-download to reproduce. Bar data, not ticks; kill-zone times approximate
DST; Dukascopy prices are not any specific broker's prices.

## Primary results

| Instrument | Trades | Win rate | Profit factor | Expectancy | Total R |
|---|---:|---:|---:|---:|---:|
| EUR/USD | 45 | 26.7% | 0.69 | -0.246R (t=-1.09) | -11.1R |
| GBP/USD | 56 | 33.9% | 1.04 | +0.028R (t=+0.13) | +1.6R |
| XAU/USD | 50 | 30.0% | 0.69 | -0.219R (t=-1.14) | -10.9R |
| **Combined** | **151** | — | — | **≈-0.135R** | **-20.4R** |

EUR/USD at 0.5% risk: $10,000 → $9,449 (-5.5%, max drawdown 9.2%) —
compare v1's -78.6%. Trading rarely limited the damage; it did not create
an edge. GBP/USD's small profit is statistically indistinguishable from
zero (t=0.13) and was carried by 2026 (+6.7R) after three losing years.
EUR/USD also lost in 2023–2025 and only won in 2026. At zero spread
EUR/USD expectancy was still negative (-0.095R, PF 0.86), so costs are
not the main problem; the entries themselves show no gross edge here.

## Funnel (EUR/USD): where setups die

2,726 candidate sweeps → 321 with displacement/MSS/FVG → 151 orders after
premium, risk-distance and 2R-target filters → 45 fills. About 70% of
limit orders never filled within 2 hours: price often does not retrace to
the FVG midpoint, or retraces only after the move is over. The filled
subset is adversely selected — the trades that come back to entry are
disproportionately the ones that keep going through it.

## Exploratory ablations (EUR/USD, not for selecting a "best" variant)

| Variant | Trades | PF | Expectancy |
|---|---:|---:|---:|
| Primary | 45 | 0.69 | -0.246R |
| No premium/discount filter | 56 | 0.63 | -0.290R |
| FVG near-edge entry | 38 | 0.46 | -0.470R |
| Fixed 2R target | 55 | 0.65 | -0.261R |
| Fixed 1.5R target | 55 | 0.70 | -0.197R |
| Previous-day directional bias added | 17 | 0.46 | -0.471R |
| London only / New York only | 25 / 20 | 0.67 / 0.71 | -0.293R / -0.188R |

Every variant is negative. Daily-bias filtering also failed on GBP/USD
(11 trades, PF 0.74) and was flat on XAU/USD (19 trades, PF 1.00).
Picking the least-bad row after seeing all rows would be overfitting;
none of these is promoted.

## What would have to change for a v3

- A genuinely different, predeclared hypothesis — not parameter tweaks to
  this one. Candidates: lower-timeframe (M1/M5) FVG entries as ICT is
  usually taught, a higher-timeframe draw-on-liquidity bias defined
  mechanically, or a different model family entirely (e.g. session
  breakout, volatility expansion, trend following on H4/D1).
- Untouched validation data (e.g. 2019–2022) held back until rules are
  frozen, so a promising result is not just the sample that inspired it.
- Enough trades to judge: at ~11–14 trades/year/instrument, even a real
  edge would take years to distinguish from luck, and demo forward
  testing 30 trades would take over two years. Frequency matters.
