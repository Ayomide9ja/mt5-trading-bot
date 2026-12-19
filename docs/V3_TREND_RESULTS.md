# v3 research — H4 Donchian trend following

Researched 19 Dec 2026 at Ayomide's request for a different model family
after v1 (EMA pullback), ICT v2 (liquidity-sweep reversal) and the
grid/martingale simulation all failed. Code: `backtest/trend_backtest.py`.

## Verdict

**First candidate that is not dead — but still below the gate.**
Trend following loses on EUR/USD and GBP/USD in both periods. On gold
it is positive in the development period (2023–2026, PF 1.21) *and* in
untouched validation years (2019–2022, PF 1.10), 358 trades combined,
PF 1.15, +0.086R/trade. That is below our PF ≥1.25 gate and the
t-statistic is only 0.79, so this is a lead, not a proven edge.
No EA or demo forward test yet. The honest next step is more evidence:
more instruments/markets for the same frozen rules, or a demo EA only
if Ayomide accepts it as an experiment, not as a proven system.

## Hypothesis and rules (predeclared before running)

Markets trend often enough that H4 Donchian breakouts with an ATR stop
and channel exit have positive expectancy after spread, across
instruments and across validation years not used to design the model.

- Aggregate M15 to H4 (UTC buckets). Signal: H4 close above prior
  20-bar high (long) or below prior 20-bar low (short); enter next
  H4 bar open.
- Hard stop 2.0×ATR(14) H4, checked intrabar. Exit on H4 close beyond
  opposite 10-bar channel, filled next bar open. No take-profit.
- One position at a time, no re-entry on the exit bar.
- Spread charged in R: EUR/USD 1.2 pips, GBP/USD 1.5 pips,
  XAU/USD $0.35. Equity illustration at 0.5% risk/trade.

Data: Dukascopy M15 bid bars. Development 2023-01-01–2026-12-17;
validation 2019-01-01–2022-12-30, downloaded after the rules were
frozen and not used for any parameter choice. Raw data not committed.

## Results

| Instrument | Period | Trades | Win rate | PF | Expectancy | Total R |
|---|---|---:|---:|---:|---:|---:|
| EUR/USD | 2023–2026 dev | 192 | 30.7% | 0.78 | -0.132R | -25.4R |
| EUR/USD | 2019–2022 validation | 197 | 31.0% | 0.93 | -0.036R | -7.2R |
| GBP/USD | 2023–2026 dev | 198 | 28.3% | 0.78 | -0.140R | -27.6R |
| GBP/USD | 2019–2022 validation | 194 | 35.6% | 1.01 | +0.008R | +1.5R |
| XAU/USD | 2023–2026 dev | 178 | 32.0% | 1.21 | +0.114R | +20.2R |
| XAU/USD | 2019–2022 validation | 180 | 29.4% | 1.10 | +0.058R | +10.5R |
| **XAU/USD combined** | **2019–2026** | **358** | **30.7%** | **1.15** | **+0.086R (t=0.79)** | **+30.7R** |
| EUR/USD combined | 2019–2026 | 389 | 30.8% | 0.85 | -0.084R | -32.6R |
| GBP/USD combined | 2019–2026 | 392 | 31.9% | 0.88 | -0.067R | -26.2R |

Gold yearly detail: positive 2019, 2020, 2021, 2023, 2024, 2025, 2026;
negative only 2022 (-5.8R). Best trade +19.4R (2020), worst -1.1R —
the classic trend-following shape: ~31% win rate, losses capped near
-1R, occasional large winners. Max losing streak 17 trades, which at
0.5% risk is roughly an 8% drawdown from streak alone; simulated gold
equity max drawdown was 6.7% (dev) and 7.9% (validation).

Direction split is a warning: gold dev longs PF 1.91 (+39.5R) vs shorts
PF 0.64 (-19.3R) — 2023–2026 was a gold bull market. In validation,
longs PF 1.15 and shorts PF 1.02, both mildly positive, which is more
reassuring but still not strong.

## Sensitivity (exploratory, not for parameter picking)

Gold stayed positive in dev for 10/5 and 40/20 channels and 1.5/3.0 ATR
stops (PF 1.21–1.54). In validation, 10/5 (PF 1.08), 1.5 ATR stop
(PF 1.18), 3.0 ATR stop (PF 1.11) and double spread (PF 1.06) stayed
positive, but 40/20 flipped negative (PF 0.85). EUR/USD was negative
under every variant tested. Robustness is partial, not clean.

## What this does and does not prove

- It does **not** prove a gold trend edge: t=0.79 over 358 trades is
  consistent with luck, and gold's 2019–2026 secular uptrend flatters
  any long-biased breakout system.
- It does show the family behaves as theory predicts (capped losses,
  fat right tail, survives spread easily because it trades ~45×/year)
  and it is the first model here to be positive out-of-sample.
- Selecting gold *because* it won, after testing three instruments,
  is a mild form of selection bias. The cure is testing the identical
  frozen rules on more markets (silver, oil, indices, other FX) and
  seeing whether the family, not just gold, carries expectancy.

## Recommended next steps, in order

1. Same frozen rules on additional Dukascopy instruments
   (XAG/USD, WTI, US500, USD/JPY, AUD/USD) 2019–2026. If the family
   is positive across markets, build a multi-market demo EA.
2. If only gold works, treat it as unproven and keep researching
   rather than forcing an EA.
3. Any EA remains demo-only, 0.5% risk, with the 17-trade losing
   streak disclosed up front so it is not switched off at the bottom.
