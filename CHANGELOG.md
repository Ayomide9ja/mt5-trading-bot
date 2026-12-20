# Changelog

## Improvement study — 2026-12-20

- Ayomide paused live/demo connection until January 2027 and asked
  to keep backtesting and improving the bot. Ran a predeclared
  13-variant study (`backtest/improvement_research.py`,
  `docs/IMPROVEMENT_RESEARCH.md`): baseline replicated (PF
  1.13/1.24 by period); daily-EMA50 filter (PF 1.25/1.38, +94.2R),
  chandelier 3xATR trail (PF 1.15/1.33, +93.1R, lower DD) and
  long-only (PF 1.16/1.64, bull-market caveat) beat baseline in
  both periods; channel/stop neighbours showed no plateau;
  correlation cap and breakeven-1R failed. Combination test and
  real-tick gate still required; no profit promised.

## Ownership and admin monitoring — 2026-12-20

- Ayomide asked about backend access, ownership in his name,
  monitoring, future paid service, and whether the bot trades on
  the website. Added `mobile/docs/OWNERSHIP_AND_MONITORING.md`
  (concept, hosting/domain/secrets in his name, paid-service
  roadmap), token-protected `GET /admin` dashboard, Dockerfile
  and `.env.example` for deployment under his accounts.

## MetaApi secure connection — 2026-12-20

- Ayomide chose MetaApi demo setup next. Implemented
  `mobile/backend/metaapi_client.py`: DRAFT account + secure
  configuration link flow (credentials entered on MetaApi page,
  never on my backend), wired into `POST /connect` and the mobile
  app; setup guide in `mobile/docs/METAAPI_SETUP.md`. Tests pass
  including a mock-transport test asserting no password/login is
  sent. Live connection pending MetaApi account + token.

## MT5 Mobile Connect prototype — 2026-12-20

- Ayomide asked for a bot people can connect to MT5 from a mobile
  phone by entering their login. MT5 mobile cannot run EAs, so the
  bot runs in the cloud (MetaApi terminal) and the phone is the
  remote control. Built `mobile/`: mobile web app, backend API,
  Python strategy/risk port, tests (all passing, dry-run connect
  verified). Demo-only; backend never receives broker passwords.

## Real-tick test plan — 2026-12-20

- Ayomide chose real-tick Strategy Tester runs before a $10,000 demo
  forward test ($10k to $50k target shown unrealistic: 5x needs
  ~200R at 2% risk vs ~9R/year backtested). Added
  `docs/REAL_TICK_TEST_PLAN.md` and baseline-exit presets for
  XAUUSD/XAGUSD; four-run matrix with pass/fail gate.

## MetalsTrendProfitLock EA + personalized README — 2026-12-19

- Built `Experts/MetalsTrendProfitLock.mq5` to Ayomide's spec: gold/
  silver H4 Donchian entries, profit lock at +0.3% (trail 0.2%),
  TP +0.5%, 5% daily drawdown halt, 20% max drawdown halt, 0.5%
  risk, DemoOnly. Presets for XAUUSD/XAGUSD.
- Profit-lock exit test: win rate 75–86% and smoother equity, but
  M15-path total +38R (0.2% trail) vs baseline +72.7R over 8 years;
  H4-bar PF 1.55–1.93 was a bar-extreme artefact. See
  `docs/PROFIT_LOCK_RESULTS.md`.
- README rewritten in Ayomide's voice as author.

## v3 trend on more markets — 2026-12-19

- Frozen H4 Donchian rules on silver, USD/JPY, AUD/USD: silver
  positive both periods (PF 1.16 / 1.27), USD/JPY flat, AUD/USD
  PF 0.71 / 0.67. Gold+silver pooled PF 1.18, +0.103R, t=1.29 —
  suggestive, below gate. FX pooled PF 0.85; do not run on FX.
- See `docs/V3_TREND_MORE_MARKETS.md`.

## Gold intraday 10%/month research — 2026-12-19

- Tested three predeclared gold intraday families (London breakout,
  New York breakout, intraday Donchian+EMA200) on 2023–2026 and
  2019–2022: all negative after spread in both periods.
- 10%/month needs +5R/month at 2% risk; best candidate averages
  ~+0.32R/month. See `docs/GOLD_INTRADAY_10PCT_MONTH.md`.

## TradeWithKene channel audit — 2026-12-19

- Audited public Telegram channel t.me/Tradewithkene at Ayomide's
  request: sampled windows across 2026, full detail 10–18 Dec, all
  weekly summaries found by search.
- Channel's own summaries: 86-trade sample, 45W/39L/2 flat = 52–54%
  win rate, contradicting 60–90% claims; pip totals inflated by
  summing across 2–3 positions; arithmetic errors and upward
  revisions found. Discretionary gold/JPY scalping, no codable method.
- See `docs/TRADEWITHKENE_AUDIT.md`.

## v3 trend-following research — 2026-12-19

- H4 Donchian breakout model (20-bar entry, 10-bar exit, 2xATR stop),
  rules predeclared, tested on 2023–2026 dev and untouched 2019–2022
  validation data for EUR/USD, GBP/USD, XAU/USD.
- FX negative in both periods. Gold positive in both (dev PF 1.21,
  validation PF 1.10; combined 358 trades PF 1.15, +0.086R, t=0.79) —
  first candidate not dead, still below the PF 1.25 gate.
- No EA/demo yet. Next: same frozen rules on more markets.
  See `docs/V3_TREND_RESULTS.md`.

## Grid/martingale simulation — 2026-12-19

- Simulated viral "$20 to $1,000" grid/martingale gold bot style on
  Dukascopy XAU/USD M5 2023–2026: 1,001 fresh $20 starts, 30-day horizon.
- Video-style settings: 0% reached $1,000, 100% blew up, median 0.1 days
  to blow. Gentlest settings: 1.3% reached $1,000, 98.6% blew up.
- See `docs/GRID_MARTINGALE_SIM.md`. Risk illustration only, not an EA.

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
