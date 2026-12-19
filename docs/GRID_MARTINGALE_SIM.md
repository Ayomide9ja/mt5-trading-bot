# Grid/martingale "$20 to $1,000" simulation

Run 19 Dec 2026 after Ayomide asked about viral bots that claim to trade
$20 to $1,000 in a day by taking small profits and increasing lot sizes.
Code: `backtest/grid_martingale_sim.py`. This is a risk illustration,
not a strategy and not an EA. Nothing here should be traded.

## Verdict

**The claim is a survivorship story.** Across 1,001 fresh $20 starts on
real gold data, the aggressive video-style settings reached $1,000
**zero times** and blew up **100%** of the time, usually the same day.
Even the gentlest settings tested reached $1,000 only 1.3% of the time
while blowing up 98.6% of the time, for a mean final value of $13.41
per $20 attempt. The videos show the 1-in-100 account. They do not show
the other 99 deposits.

## Model

Mechanics copied from the viral style: mean-reversion basket entry,
small basket take-profit (1–2% of balance), **no stop loss**, add a
position every grid step ($1–$5 of gold price) against the basket with
lot multiplier 1.2–2.0, base lot scaling up as balance grows, max
12 positions per basket. Spread $0.35/oz charged per position,
leverage 1:500, stop-out at equity ≤50% of margin. 0.01 lot = 1 oz.

Method: fresh $20 account starting 08:00 UTC every weekday,
2023-01-02 to 2026-11-17 (1,001 starts with a full 30-day horizon),
Dukascopy XAU/USD M5 bid bars (281,178 bars, downloaded 19 Dec 2026;
raw data not committed). Run up to 30 calendar days or until $1,000 /
blow-up. Intrabar order is adverse-extreme first (adds and stop-out
before take-profit), which is pessimistic; tick data would change
individual paths but not a 98–100% blow-up rate.

## Results

| Settings (step / multiplier / TP / lot scaling) | Reached $1,000 | Blew up | Median days to blow | Median max balance | Best max |
|---|---:|---:|---:|---:|---:|
| $2 / 1.5 / 2% / 0.01 per $20 (video-style) | 0.0% | 100% | 0.1 | $23.50 | $369 |
| $3 / 1.3 / 2% / 0.01 per $20 | 0.0% | 100% | 0.1 | $25.00 | $286 |
| $5 / 1.3 / 2% / 0.01 per $20 | 0.0% | 100% | 0.2 | $27.06 | $433 |
| $2 / 2.0 / 2% / 0.01 per $20 | 0.0% | 100% | 0.1 | $23.00 | $94 |
| $5 / 1.3 / 2% / 0.01 per $100 (gentler) | 1.3% | 98.6% | 0.2 | $27.06 | $1,014 |
| $5 / 1.3 / 2% / 0.01 per $500 (gentlest) | 1.2% | 98.6% | 0.2 | $27.06 | $1,014 |
| $3 / 1.3 / 1% / 0.01 per $200 | 0.4% | 99.3% | 0.2 | $25.00 | $1,009 |

Day-1 detail for the video-style settings: median account peaked at
$23.50 on day one; the single best day-one peak in four years was $280.
Nobody reached $1,000 in a day. Only 1.7% of accounts ever touched $100.

## Why it always dies

1. **$20 is smaller than gold's normal movement.** Even the minimum
   0.01 lot (1 oz) loses $1 per $1 move. A routine $15–$20 adverse
   excursion — unremarkable for gold — wipes the account, and the grid
   adds bigger positions on the way down, accelerating it.
2. **Small TP + no SL = negative skew.** Baskets win ~$0.50 at a time
   (median 8–15 winning baskets before death) and lose $20 at once.
   High win rate, negative expectancy.
3. **Lot scaling compounds the tail, not just the profit.** Scaling
   base lot per $20 of balance meant a $100 account traded 0.05 base
   lots and died to the same move that a $20 account died to. Gentler
   scaling only changed 100% blow-up to 98.6%.
4. **It is not HFT.** Nothing here needs speed; it needs price to
   retrace before margin ends. Retail MT5 latency is irrelevant to the
   outcome — the maths is the problem, not execution.

## The honest version of the idea

Compounding lot size with balance is fine *if* each trade risks a small
fixed fraction of equity, has a stop, and the entry has a proven edge.
That is the opposite of this style on all three counts. Our own v1 and
ICT v2 failed their backtests honestly; this style fails harder and
faster, and its failures are hidden by the people selling it.
