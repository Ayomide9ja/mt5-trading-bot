# Changelog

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
