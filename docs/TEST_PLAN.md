# Test plan & go/no-go criteria

## Phase 0 — Compile check (day 1)
- [ ] EA compiles in MetaEditor with 0 errors
- [ ] Attaches to EURUSD M15 demo; init line appears in Experts tab
- [ ] `DemoOnly=true` confirmed; risk 0.5%; session hours adjusted to broker server time

## Phase 1 — Backtest (MT5 Strategy Tester, real ticks)
- EURUSD M15, 2–3 years, realistic spread/commission, defaults untouched
- Record: trades, win rate, profit factor, expectancy (R), max drawdown, longest loss streak
- Then split-sample: does it hold up in the most recent 6 months (out-of-sample
  in spirit), or was all the profit in one old regime?
- Stress test: double the spread; shift session by ±1h. A real edge degrades
  gracefully. A curve-fit collapses.

**Proceed to demo only if:** ≥100 trades, profit factor ≥1.25, max DD ≤12%
at 0.5% risk, and it is not carried by a handful of outlier trades.
**Otherwise:** redesign the entry or drop the strategy. No parameter-mining
until it "passes" — that's how accounts die.

## Phase 2 — Demo forward test (4–6 weeks minimum)
- One symbol (EURUSD), defaults, VPS or PC left on during session hours
- Journal every trade in `TRADE_JOURNAL.csv`: setup quality, spread at entry,
  slippage, whether rules were followed, result in R
- Weekly review with Kai: expectancy, drawdown, execution problems, news-event losses

**Proceed to consider small live only if:** ≥30 demo trades, expectancy >0
after costs, max DD within backtest expectations, no execution/risk-control
failures (oversized lots, duplicate trades, trading outside session).

## Phase 3 — Small live / prop evaluation (separate decision)
- Only with money whose loss would not hurt; risk stays 0.25–0.5%
- Prop firm rules (daily DD, consistency, news rules) checked against EA
  settings first — many firms restrict EAs; violating terms voids payouts
- Kill switch understood: remove EA / disable Algo Trading / close positions manually

## Automatic stop conditions (any phase)
- Daily loss limit hit repeatedly → pause and review, don't widen it
- Broker execution problems (requotes, huge slippage, spread blowouts)
- Strategy behavior differs from backtest (bug) → stop, fix, restart Phase 2 clock
