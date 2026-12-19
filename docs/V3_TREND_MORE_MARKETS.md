# v3 trend rules on more markets — silver supports gold, FX does not

Date: 19 Dec 2026. Follow-up to `docs/V3_TREND_RESULTS.md`.

## Question

Gold was the only positive market in the first v3 test (EUR/USD and
GBP/USD were negative in both periods). Was that selection bias —
picking the winner out of three — or does the frozen rule set work on
other markets it had never seen?

## Method

Identical frozen rules, no parameter changes: H4 Donchian 20-bar
breakout entry (next bar open), 2.0×ATR(14) hard stop, 10-bar channel
exit, no take-profit, one position at a time, spread charged in R.

New markets, Dukascopy M15 bid bars, same two periods as before
(validation 2019–2022, development 2023–2026):

- XAG/USD (silver), spread $0.03 — 94,573 + 93,731 bars
- USD/JPY, spread 1.5 pips — 99,818 + 98,800 bars
- AUD/USD, spread 1.5 pips — 99,816 + 98,795 bars

Downloaded data is not committed (size/licensing); re-download from
Dukascopy to reproduce with `backtest/trend_backtest.py`.

## Results

| Market | Period | Trades | Win % | PF | Expectancy | Total R |
|---|---|---:|---:|---:|---:|---:|
| XAG/USD | 2019–2022 | 175 | 31.4 | 1.16 | +0.096R | +16.8 |
| XAG/USD | 2023–2026 | 175 | 36.6 | 1.27 | +0.144R | +25.1 |
| USD/JPY | 2019–2022 | 192 | 35.4 | 1.05 | +0.028R | +5.4 |
| USD/JPY | 2023–2026 | 176 | 35.8 | 0.98 | −0.010R | −1.8 |
| AUD/USD | 2019–2022 | 219 | 30.1 | 0.71 | −0.171R | −37.5 |
| AUD/USD | 2023–2026 | 194 | 30.4 | 0.67 | −0.192R | −37.3 |

Combined 2019–2026, all six markets tested so far:

| Market | Trades | Win % | PF | Expectancy | t | Total R |
|---|---:|---:|---:|---:|---:|---:|
| XAG/USD | 350 | 34.0 | 1.21 | +0.120R | 1.03 | +42.0 |
| XAU/USD | 358 | 30.7 | 1.15 | +0.086R | 0.79 | +30.7 |
| USD/JPY | 368 | 35.6 | 1.02 | +0.010R | 0.12 | +3.6 |
| GBP/USD | 392 | 31.9 | 0.88 | −0.067R | −0.92 | −26.2 |
| EUR/USD | 389 | 30.8 | 0.85 | −0.084R | −1.16 | −32.6 |
| AUD/USD | 413 | 30.3 | 0.69 | −0.181R | −2.88 | −74.8 |

Pooled portfolios (equal R risk per trade):

- **Gold + silver: 708 trades, PF 1.18, +0.103R/trade, t=1.29, +72.7R**
- Gold + silver + USD/JPY: 1,076 trades, PF 1.13, +0.071R, t=1.19
- All six markets: 2,270 trades, PF 0.96, −0.025R — the FX pairs drag
  the portfolio under water.
- FX only (EUR, GBP, JPY, AUD): PF 0.85, −130R. Trend breakout on
  these FX pairs, at this timeframe and cost, is a losing family.

## Interpretation

1. **Silver independently confirms gold.** A market the rules had never
   seen, positive in both periods, PF 1.27 in 2023–2026 — the only
   market/period so far to clear the PF 1.25 gate. That weakens the
   "gold was a lucky pick" concern, but gold and silver are correlated
   (both precious metals, both in a bull market), so this is partial
   confirmation, not a fully independent one.
2. **The edge, if real, is a metals edge, not a universal trend edge.**
   Four FX pairs pooled lose money with statistical confidence
   (AUD/USD alone t=−2.88). Do not run this EA on FX.
3. **Still not proven.** Gold+silver pooled t=1.29 is suggestive, not
   conclusive (t≈2 is the usual bar), and pooled PF 1.18 is below the
   1.25 gate. Max losing streaks were 10 (silver) and 17 (gold), so
   drawdowns will feel terrible even if the edge is real.
4. Return math is unchanged: ~+0.10R/trade × ~88 trades/year across
   both metals ≈ +9R/year. At 0.5% risk/trade that is ~4.5%/year
   before slippage/swap — close to a 5%/year target in expectation,
   with equity drawdowns plausibly 10–15% along the way. Not a
   guarantee; an expectation with wide variance.

## Decision gate

- No live trading. The pooled metals result justifies, at most, a
  **demo forward test** of a gold+silver trend EA with the frozen
  rules, fixed 0.5% risk, judged after ≥30 trades / 4–6 weeks minimum
  (realistically 3+ months at ~7 trades/month across both metals).
- Before building it, one more cheap check is available: oil and a
  stock index (e.g. US30) under the same frozen rules, to see whether
  non-metal trending markets agree. If they also fail, the honest
  label is "precious-metals trend system", sized accordingly.
