# KaiTrendPullback strategy — deep dive

## The idea in one sentence

Trade only in the direction of the established H1 trend, enter on an M15
pullback that shows buyers/sellers stepping back in, risk a fixed small
fraction of equity, and let a 1.5R target do the work. Everything else in
the EA is a filter to avoid bad conditions or a cap to survive being wrong.

## Why trend-pullback?

Markets spend long periods ranging, then trend. Chasing breakouts means
buying after the move (worse price, wider stop). Fading trends (counter-trend
mean reversion) wins often and loses catastrophically. Trend-pullback is the
middle path: the higher timeframe decides *direction*, the lower timeframe
gives a *discounted entry* when price briefly retraces against that direction
and then resumes.

## The five layers

### 1. Direction — H1 EMA50 vs EMA200
- EMA50 above EMA200 = uptrend, only longs considered. Below = only shorts.
- The gap between them must exceed 0.2× H1 ATR. If the EMAs are tangled
  together, the market is ranging and the bot stands aside. Most retail EA
  losses come from trend systems trading chop; this filter is the main defense.
- EMAs are lagging by design. That is acceptable here: we are not trying to
  catch tops/bottoms, only to be on the right side of an established move.

### 2. Entry trigger — M15 EMA20 pullback reclaim
A long requires, on closed M15 bars:
- the previous bar's low touched/dipped to EMA20 (the pullback), and
- the latest closed bar closed back above EMA20 and above its own open
  (buyers resumed), in an H1 uptrend.
Shorts mirror this. Signals are evaluated once per new M15 bar using closed
bars only, so the EA cannot repaint or react to intrabar noise.

### 3. Momentum confirmation — RSI(14)
- Longs: RSI between 50 and 72 and rising. Above 50 confirms momentum is
  with the trade; below 72 avoids buying an already-exhausted move.
- Shorts: RSI between 28 and 50 and falling.
RSI is not used as an overbought/oversold reversal signal here — it is a
"momentum agrees, but not stretched" check.

### 4. Volatility-based exits — ATR(14)
- Stop loss: 1.5× M15 ATR. Target: 2.25× ATR, i.e. 1.5R.
- ATR sizing means stops widen in volatile conditions and tighten in quiet
  ones, instead of a fixed pip stop that is wrong in both regimes.
- At +1R the stop moves to breakeven (+small buffer). This converts some
  would-be winners that reverse into scratches. Trade-off: some trades that
  would have recovered after dipping back to entry get stopped at breakeven.
  Whether that trade-off is net positive is an empirical question for the
  backtest, not an assumption.
- Abnormal candles (range > 2.5× ATR, e.g. a news spike) are skipped.

### 5. Risk and session controls
- Risk 0.5% of equity per trade, lot size computed from stop distance and
  tick value. If the calculated lot is below the broker minimum, the trade
  is skipped rather than over-risked.
- Max 1 open position, max 3 trades/day, stop for the day after 2
  consecutive losses or 2% realized daily loss.
- Session filter (default 08:00–20:00 broker server time, no new trades
  Friday after 18:00) keeps it in London/New York liquidity and out of
  thin overnight/weekend-gap conditions. Adjust to your broker's server offset.
- Spread filter: no entry when spread exceeds the configured points cap.
- No martingale, no grid, no averaging down. Losses are taken at the stop.

## The maths that has to work

At 1.5R reward, ignoring breakeven moves and costs, break-even win rate is
1 / (1 + 1.5) = 40%. So the strategy does not need to win most trades; it
needs to win meaningfully more than ~40% (after spread/commission/slippage)
at full target, or produce an equivalent mix of wins, breakeven scratches,
and losses with positive expectancy per trade in R.

Worked example (illustrative numbers, not a forecast):
- Demo equity $1,000, risk 0.5% = $5 per trade (1R = $5).
- EURUSD M15 ATR = 0.00080 (8 pips). Stop = 12 pips, target = 18 pips.
- A full win = +$7.50, a full loss = -$5.00, a breakeven exit ≈ $0.
- Ten trades at 4 wins / 4 losses / 2 breakeven = +$30 - $20 = +$10 before costs.
  The same ten trades at 3 wins / 5 losses / 2 breakeven = -$2.50. The edge,
  if any, lives in that difference — which is why we need 100+ backtest trades
  and 30+ demo trades before believing anything.

## Known weaknesses (what v1 does not do)

- No economic-calendar/news filter. The abnormal-candle and spread filters
  blunt news spikes but do not avoid scheduled releases (CPI, NFP, rate decisions).
- EMA trend detection is late at major reversals; the first pullback after a
  genuine trend change can still be taken in the old direction.
- The pullback definition is deliberately crude (touch EMA20, reclaim it).
  It does not read market structure, support/resistance, or liquidity.
- One symbol, one position: no portfolio-level diversification or correlation control.
- Session hours depend on broker server time; wrong offset = trading the wrong session.

## How we will judge it

See `TEST_PLAN.md`. In short: MT5 real-tick backtest over 2–3 years with
realistic spread, defaults untouched, then split-sample and spread-stress
checks, then 4–6 weeks of demo forward-testing with every trade journaled.
Proceed only on evidence: ≥100 backtest trades, profit factor ≥1.25,
max drawdown ≤12% at 0.5% risk, and positive demo expectancy after costs.
Parameter changes require a logged reason and out-of-sample re-testing;
optimizing until the backtest looks good is curve-fitting, not research.
