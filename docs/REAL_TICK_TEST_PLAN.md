# Real-tick Strategy Tester plan — MetalsTrendProfitLock

By Ayomide Olaniran Timothy. Chosen 20 Dec 2026 before any $10,000
demo forward test: prove the EA on my broker's own tick history first.

## Before starting

1. Download `Experts/MetalsTrendProfitLock.mq5` from this repo into
   MT5 → File → Open Data Folder → `MQL5/Experts/`.
2. Open it in MetaEditor, press **F7**. It must compile with
   **0 errors**. Send any error text back for fixing; do not test an
   EA that compiled with warnings you do not understand.
3. In MT5 press **F3** (Global Variables) and delete any
   `MTPL_peakEquity_*` / `MTPL_peak_*` entries before **each** run,
   so a previous run's peak equity cannot trigger the 20% halt in
   the next run.

## Tester settings (Ctrl+R)

- Expert: `MetalsTrendProfitLock`
- Symbol: `XAUUSD`, then repeat with `XAGUSD` (use my broker's exact
  symbol names if they have suffixes, e.g. `XAUUSDm`)
- Timeframe: **H4**
- Model: **Every tick based on real ticks**
- Date range: **2023.01.01 – 2026.12.18** (or the longest real-tick
  history my broker provides; note the actual range used)
- Deposit: **10,000 USD**, leverage as on my demo account
- Optimization: **Disabled** — no curve-fitting
- Visual mode: off (faster); on only to inspect a specific trade

If the EA refuses to start in the tester with the DemoOnly message,
set `DemoOnly=false` **in the tester inputs only**. Never on a live
chart.

## The four runs

| Run | Symbol | Preset |
|---|---|---|
| 1 | XAUUSD | `presets/XAUUSD_H4_profitlock_demo.set` (my profit lock) |
| 2 | XAUUSD | `presets/XAUUSD_H4_baseline_demo.set` (baseline channel exit) |
| 3 | XAGUSD | `presets/XAGUSD_H4_profitlock_demo.set` |
| 4 | XAGUSD | `presets/XAGUSD_H4_baseline_demo.set` |

Load the preset in the tester's Inputs tab (Load button). Change
nothing else between runs.

## Record for each run

From the tester Report tab (right-click → Save as Report, send the
file back): net profit, profit factor, total trades, win %,
maximal drawdown ($ and %), largest profit/loss, average win/loss,
max consecutive losses, and whether the 5% daily or 20% max halt
ever triggered (Journal tab).

## Pass/fail gate

- Compare against my Dukascopy backtest: baseline PF ~1.18 pooled,
  profit lock PF ~1.10–1.19 with 75–86% win rate.
- **Pass to $10k demo forward test** if real-tick PF stays above
  1.05 on both metals for at least one exit mode and drawdown stays
  inside my 20% limit at 0.5% risk.
- **Fail / redesign** if PF drops below 1.0 on my broker's ticks —
  that means spread/slippage/swap ate the edge, and demo time would
  only confirm it slowly.
- Either way, no live money until the demo forward test also passes
  (4–6 weeks, 30+ trades).
