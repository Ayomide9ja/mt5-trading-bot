# Can a gold bot make 10-20% per month?

Researched 19 Dec 2026 at Ayomide's request. Short answer: **no
evidence supports it, and the arithmetic shows why.** 10%/month
compounds to +214%/year; 20%/month to +792%/year. At 2% risk per
trade (already aggressive), that requires **+5R to +10R every month,
consistently**. Our best surviving candidate, H4 gold trend, averages
about +0.32R/month. The gap is roughly 15-30x.

## Test: three gold intraday families

`backtest/gold_intraday_research.py`, Dukascopy XAU/USD M15,
development 2023-2026 and validation 2019-2022, next-bar entry,
pessimistic fills, $0.35 spread charged in R, flat by 20:00 UTC.

| Model | Period | Trades | Win | PF | Expectancy | Monthly R (mean) |
|---|---|---:|---:|---:|---:|---:|
| A London range breakout | 2023-26 | 569 | 40.4% | 0.85 | -0.100R | -1.18 |
| A London range breakout | 2019-22 | 675 | 35.0% | 0.59 | -0.316R | -4.45 |
| B New York range breakout | 2023-26 | 928 | 43.1% | 0.96 | -0.021R | -0.41 |
| B New York range breakout | 2019-22 | 914 | 43.5% | 0.93 | -0.039R | -0.75 |
| C Intraday Donchian + EMA200 | 2023-26 | 1,516 | 39.2% | 0.83 | -0.105R | -3.32 |
| C Intraday Donchian + EMA200 | 2019-22 | 1,579 | 37.5% | 0.70 | -0.200R | -6.57 |

All three lose money after spread in both periods. Higher frequency
on one pair mostly means paying spread more often; it does not create
edge. This matches earlier results: v1 pullback, ICT v2 and
grid/martingale all failed on the same data.

## What 10-20%/month would actually require

Monthly return = monthly R x risk per trade. To average +10%/month:

- At 1% risk: +10R/month. With a strong +0.15R/trade edge (better
  than anything we have found), that is ~67 trades/month.
- At 2% risk: +5R/month, ~33 trades/month at +0.15R. But monthly
  standard deviation would be roughly 7-8R, i.e. +/-15% swings,
  losing months about one in four or five, and drawdowns of 30-50%
  are expected, not exceptional.
- At 5% risk: +2R/month, but a normal 10-trade losing streak
  (seen in every model above) costs about 40% of the account, and
  the 17-trade streak from gold trend would cost ~58%.

Anyone showing 10-20% months is either (a) risking enough that a
normal losing streak wipes out many months of gains, (b) showing
selected months/accounts, or (c) running martingale/grid, which our
1,001-start simulation showed blows up 98.6-100% of the time.

## Honest options

1. **Aggressive experiment, eyes open:** gold trend EA on demo at
   1-2% risk. Expected return if the edge is real: roughly
   +4-8%/year with 15-30% drawdowns. Not 10%/month.
2. **Multi-market trend portfolio:** same frozen rules across gold,
   silver, oil, indices and JPY pairs to raise monthly R and smooth
   returns; still a single-digit to low-double-digit annual target.
3. **Keep researching intraday edges** with predeclared rules and
   untouched validation, accepting most will fail like A/B/C above.

No bot in this repo is approved for live trading.
