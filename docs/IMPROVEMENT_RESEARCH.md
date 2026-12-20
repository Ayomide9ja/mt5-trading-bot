# Metals trend improvement study — three variants beat baseline in both periods

I'm **Ayomide Olaniran Timothy**. While my live/demo connection is
paused until January 2027, I ran a disciplined improvement study on
my gold+silver H4 Donchian trend bot (baseline pooled PF 1.18,
below my 1.25 gate). Code: `backtest/improvement_research.py`.
No live or demo trading, no charges — backtest only. Nothing here
promises profit.

## Predeclared variants (fixed before running, 20 Dec 2026)

Baseline: H4 Donchian 20/10, 2.0×ATR(14) stop, both directions,
gold+silver pooled, spread charged in R (XAU $0.35, XAG $0.03),
one position per metal, entry next H4 open, channel exit next open.
Each variant changes exactly one thing:

- `entry15` / `entry30` — entry channel 15 / 30 bars
- `exit8` / `exit15` — exit channel 8 / 15 bars
- `stop1.5` / `stop2.5` / `stop3.0` — ATR stop multiple
- `long-only` — shorts disabled
- `daily-ema50` — long only above prior completed day's EMA50
  close, short only below it (no lookahead)
- `vol-above-median` — trade only when H4 ATR/close exceeds its
  prior-250-bar median
- `breakeven-1r` — stop to entry after +1R favourable close
- `chandelier-3atr` — trailing stop 3×ATR(entry) behind the
  extreme high/low since entry, updated at bar close, plus the
  normal channel exit
- `correlation-cap` — portfolio rule on baseline trades: skip a
  trade if the other metal already holds an open same-direction
  position

**Improvement rule, set in advance:** a variant counts only if its
PF beats baseline in BOTH 2019–2022 and 2023–2026 with ≥100 pooled
trades in each period. Neighbouring parameter values are read as a
plateau-vs-spike check. Data: Dukascopy M15 bid bars, same files as
the v3 studies (not committed). Max DD is peak-to-trough of the
cumulative-R curve in exit order; at 0.5% risk/trade, 20R ≈ 10%.

## Results (gold+silver pooled, after spread)

| Variant | Period | Trades | Win % | PF | Exp R | Total R | Max DD (R) | Max loss streak | t | Beats base PF |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| baseline | 2019-2022 | 355 | 30.4 | 1.13 | +0.077 | +27.3 | 28.7 | 10 | 0.63 | — |
| baseline | 2023-2026 | 353 | 34.3 | 1.24 | +0.128 | +45.4 | 23.3 | 12 | 1.27 | — |
| entry15 | 2019-2022 | 387 | 29.5 | 1.08 | +0.047 | +18.3 | 31.2 | 16 | 0.41 | no |
| entry15 | 2023-2026 | 375 | 36.3 | 1.33 | +0.173 | +64.7 | 17.4 | 12 | 1.75 | yes |
| entry30 | 2019-2022 | 307 | 31.6 | 1.12 | +0.071 | +21.7 | 27.3 | 14 | 0.52 | no |
| entry30 | 2023-2026 | 307 | 36.2 | 1.33 | +0.172 | +52.9 | 19.8 | 16 | 1.57 | yes |
| exit8 | 2019-2022 | 374 | 31.3 | 1.18 | +0.103 | +38.4 | 26.4 | 12 | 0.87 | yes |
| exit8 | 2023-2026 | 381 | 35.4 | 1.21 | +0.105 | +39.9 | 18.7 | 22 | 1.26 | no |
| exit15 | 2019-2022 | 308 | 30.2 | 1.06 | +0.037 | +11.4 | 41.2 | 11 | 0.26 | no |
| exit15 | 2023-2026 | 304 | 31.6 | 1.29 | +0.181 | +55.0 | 20.1 | 18 | 1.39 | yes |
| stop1.5 | 2019-2022 | 383 | 27.7 | 1.14 | +0.099 | +37.8 | 38.2 | 15 | 0.67 | yes |
| stop1.5 | 2023-2026 | 386 | 30.1 | 1.22 | +0.145 | +55.9 | 38.5 | 13 | 1.19 | no |
| stop2.5 | 2019-2022 | 341 | 32.0 | 1.09 | +0.043 | +14.6 | 23.6 | 10 | 0.42 | no |
| stop2.5 | 2023-2026 | 337 | 35.3 | 1.22 | +0.103 | +34.8 | 20.6 | 12 | 1.19 | no |
| stop3.0 | 2019-2022 | 329 | 33.1 | 1.11 | +0.046 | +15.1 | 19.3 | 12 | 0.52 | no |
| stop3.0 | 2023-2026 | 325 | 36.6 | 1.25 | +0.099 | +32.1 | 16.9 | 11 | 1.31 | yes |
| long-only | 2019-2022 | 212 | 27.8 | 1.16 | +0.096 | +20.4 | 42.1 | 18 | 0.52 | yes |
| long-only | 2023-2026 | 197 | 37.1 | 1.64 | +0.325 | +64.1 | 12.7 | 9 | 2.07 | yes |
| daily-ema50 | 2019-2022 | 277 | 30.7 | 1.25 | +0.142 | +39.3 | 18.1 | 13 | 0.94 | yes |
| daily-ema50 | 2023-2026 | 269 | 35.7 | 1.38 | +0.204 | +54.9 | 22.4 | 12 | 1.64 | yes |
| vol-above-median | 2019-2022 | 217 | 34.1 | 1.13 | +0.069 | +15.0 | 17.7 | 13 | 0.55 | no |
| vol-above-median | 2023-2026 | 224 | 34.8 | 1.38 | +0.195 | +43.8 | 14.2 | 11 | 1.56 | yes |
| breakeven-1r | 2019-2022 | 364 | 27.7 | 1.15 | +0.083 | +30.3 | 28.8 | 15 | 0.70 | yes |
| breakeven-1r | 2023-2026 | 365 | 28.8 | 1.23 | +0.115 | +41.8 | 18.2 | 12 | 1.19 | no |
| chandelier-3atr | 2019-2022 | 403 | 34.2 | 1.15 | +0.076 | +30.8 | 18.0 | 15 | 0.95 | yes |
| chandelier-3atr | 2023-2026 | 405 | 39.0 | 1.33 | +0.154 | +62.3 | 13.3 | 12 | 1.96 | yes |
| correlation-cap | 2019-2022 | 215 | 30.7 | 1.06 | +0.037 | +8.0 | 19.9 | 13 | 0.27 | no |
| correlation-cap | 2023-2026 | 208 | 34.1 | 1.18 | +0.097 | +20.1 | 15.9 | 10 | 0.80 | no |

Baseline replicated exactly (355/353 trades, PF 1.13/1.24,
+72.7R combined), so the engine matches the earlier studies.

## What improved, and how much to trust it

Three variants pass the both-periods rule:

1. **`daily-ema50` — the cleanest improvement.** PF 1.25 / 1.38
   (baseline 1.13 / 1.24), total +94.2R vs +72.7R, fewer trades
   (546 vs 708), max DD 18.1R / 22.4R vs 28.7R / 23.3R. It is the
   only variant at or above my PF 1.25 gate in both periods.
   Per metal it is positive everywhere (XAU 1.11/1.40, XAG
   1.40/1.36) and yearly R is positive in 6 of 8 years (2022
   −9.3R the clear loser). Filtering breakouts against the daily
   trend is also economically sensible, not a magic number.
2. **`chandelier-3atr` — smoother, more total, still sub-gate in
   validation.** PF 1.15 / 1.33, +93.1R total, max DD roughly
   halved in dev (13.3R) and cut in validation (18.0R), win rate
   up to 34–39%. Unlike my tight profit-lock, a wide 3×ATR trail
   lets winners run while trimming give-back. Caveat: H4-bar
   trailing checks are optimistic versus ticks; the stop only
   updates at bar close and is checked intrabar after that, which
   limits but does not remove the flattery. Real-tick test decides.
3. **`long-only` — passes the rule, trust it least.** PF 1.16 /
   1.64 and +84.5R, but 2023–2026 was a historic metals bull
   market; validation max DD ballooned to 42.1R with an 18-trade
   losing streak and 2021/2022 lost −16.9R/−14.7R. This is mostly
   "metals went up", not a discovered edge. I will not drop shorts
   on this evidence.

Everything else failed the both-periods rule. Parameter neighbours
(entry 15/20/30, exit 8/10/15, stop 1.5–3.0) flip sign between
periods — no plateau, so no parameter change is justified; 20/10
and 2×ATR stay. The correlation cap cut drawdown but also cut PF
in both periods: overlapping gold+silver trades were apparently
carrying expectancy, not just correlated risk (though position
sizing should still respect that overlap). Breakeven-at-1R and the
volatility filter each helped one period only.

## Overfitting honesty

- 13 variants were tested; with that many tries, ~3 "improvements"
  can arise partly by selection. The both-periods + ≥100-trade
  rule and predeclared list reduce, not eliminate, that risk.
- No variant reaches t≈2 in both periods (best: daily-ema50
  t=0.94/1.64; chandelier t=0.95/1.96). This is a stronger lead,
  still not proof.
- Stacking daily-ema50 + chandelier is **untested**. Combining
  winners after seeing results is exactly how overfitting happens,
  so the combination gets its own predeclared test before any use,
  judged by the same both-periods rule.
- Swap/overnight financing and slippage are still not modelled;
  spread is. H4 trend trades hold for days, so swap on silver in
  particular could matter at real broker rates.

## Decision for January 2027

1. Predeclare and run one combination test (daily-ema50 +
   chandelier-3atr) plus a swap-cost sensitivity, same rules.
2. Whichever single configuration survives goes into the
   real-tick Strategy Tester matrix (`docs/REAL_TICK_TEST_PLAN.md`)
   alongside baseline — PF > 1.05 on both metals to proceed.
3. Demo forward test only after that, 0.5% risk, ≥30 trades.
   No live money on backtest evidence alone, and no return target
   is promised by any number in this document.

Reproduce: `python3 backtest/improvement_research.py`
