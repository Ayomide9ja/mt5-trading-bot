# Changelog

## ICT v2 research — 2026-12-19

- Built `backtest/ict_backtest.py`: mechanical ICT liquidity-sweep
  reversal model (kill zones, pool sweep, displacement/MSS, FVG midpoint
  entry, premium/discount, opposing-liquidity target ≥2R).
- Backtested 2023–2026 Dukascopy M15: EUR/USD 45 trades PF 0.69
  (-0.246R), GBP/USD 56 trades PF 1.04 (+0.028R, t=0.13), XAU/USD
  50 trades PF 0.69 (-0.219R). All ablations negative.
- Verdict: fails the gate, no EA built from it, no forward test.
  See `docs/ICT_V2_RESULTS.md`.

## Backtest report — 2026-12-19

- First real-data backtest (Dukascopy EUR/USD M15, 2023–2026, 98,805 bars):
  v1 fails decisively after spread (2,207 trades, profit factor 0.76,
  expectancy -0.137R; zero-spread expectancy ≈ 0, i.e. no gross edge).
- No forward/demo test has been run, and v1 should not be forward-tested
  as-is. See `docs/BACKTEST_RESULTS.md` for method, yearly breakdown,
  sensitivities, and what a v2 must fix.

## v1.00 — 2026-12-19

Initial demo-first release of KaiTrendPullback.

- MQL5 Expert Advisor: H1 EMA50/200 trend filter, M15 EMA20 pullback-reclaim
  entry, RSI confirmation, ATR-based stop/target, breakeven at +1R
- Risk controls: 0.5% default risk per trade, one open position, maximum
  3 trades/day, daily loss and consecutive-loss stops, spread/session filters
- Safety: `DemoOnly=true` by default, blocking live accounts
- EURUSD and XAUUSD M15 demo presets
- Offline Python backtester for MT5-exported M15 bars
- Backtest/demo-forward test plan and trade journal template

Status: Python backtester verified on synthetic data only. MQL5 compilation
and MT5 real-tick backtesting are still required before demo forward-testing.
