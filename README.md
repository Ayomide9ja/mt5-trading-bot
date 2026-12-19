# KaiTrendPullback — MT5 demo-first trading bot (v1)

Built 19 Dec 2026 for Ayomide, from scratch, **demo first**.

> No bot trades perfectly. This one's job is narrower and honest: test whether
> a simple, rules-based trend-pullback strategy has a positive expectancy after
> spread, with risk capped tightly enough that being wrong is survivable.
> If the evidence says no edge, we kill it or redesign it — we don't fund it.

## What's in here

| File | What it is |
|---|---|
| `Experts/KaiTrendPullback.mq5` | The MT5 Expert Advisor (MQL5 source) |
| `presets/EURUSD_M15_demo.set` | Starting inputs for EURUSD |
| `presets/XAUUSD_M15_demo.set` | Starting inputs for Gold (only after EURUSD behaves) |
| `backtest/backtest.py` | Offline approximation for MT5-exported M15 CSV data |
| `docs/STRATEGY.md` | Deep dive: why each filter exists, the maths, known weaknesses |
| `docs/BACKTEST_RESULTS.md` | First real-data backtest (2023–2026): v1 fails, do not forward-test as-is |
| `backtest/ict_backtest.py` | ICT v2 research: liquidity-sweep + MSS + FVG reversal model |
| `docs/ICT_V2_RESULTS.md` | ICT v2 backtest (EUR/GBP/XAU 2023–2026): also fails the gate, no EA built |
| `backtest/grid_martingale_sim.py` | Risk simulation of viral "$20 to $1,000" grid/martingale gold bots |
| `docs/GRID_MARTINGALE_SIM.md` | 1,001 fresh $20 starts on gold: 98.6–100% blow-up, claim is survivorship |
| `backtest/trend_backtest.py` | v3 research: H4 Donchian trend-following breakout model |
| `docs/V3_TREND_RESULTS.md` | Trend following: FX negative, gold positive dev+validation but below gate |
| `docs/TRADEWITHKENE_AUDIT.md` | Telegram signal channel audit: claimed 60–90% win rate vs ~52–54% in own summaries |
| `docs/GOLD_INTRADAY_10PCT_MONTH.md` | 10–20%/month target: three gold intraday models all negative; required-R arithmetic |
| `docs/TEST_PLAN.md` | Backtest → demo forward-test → go/no-go criteria |
| `docs/TRADE_JOURNAL.csv` | Journal template for grading every demo trade |

## Strategy in one paragraph

On H1, EMA50 vs EMA200 (with a minimum separation of 0.2× ATR) defines the
trend; flat/choppy markets are skipped. On M15, the bot waits for a pullback
that touches EMA20, then a closed candle reclaiming EMA20 in the trend
direction with RSI confirming (50–72 long / 28–50 short). Stop is 1.5× ATR,
target 2.25× ATR (1.5R), stop moves to breakeven at +1R. It trades only in
the London/New York session window (broker server time), only when spread is
acceptable, max 1 position, max 3 trades/day, stops for the day after 2
consecutive losses or a 2% realized daily loss. Default risk is **0.5% of
equity per trade**. No martingale, no grid, no doubling down.

**Safety default:** `DemoOnly=true` — the EA refuses to run on a live account.
Changing that is a deliberate decision we make together, after evidence.

## Install on MT5 (demo)

1. Open MT5 → **File → Open Data Folder** → `MQL5/Experts/`.
2. Copy `KaiTrendPullback.mq5` there.
3. Open it in **MetaEditor** and press **F7** to compile. Fix/report any
   compile errors back to Kai — do not trade an EA that compiled with warnings
   you don't understand.
4. In MT5, open a **demo** account, open **EURUSD M15**, drag the EA onto the
   chart, load `presets/EURUSD_M15_demo.set` in the Inputs tab.
5. Tick **Allow Algo Trading**, enable the **Algo Trading** toolbar button,
   and confirm the smiley/Algo icon shows it is running.
6. Check the **Experts/Journal** tabs for the initialization line. It prints
   every signal, lot size, and broker retcode.

Important: session hours are **broker server time**, not Lagos time. Check
your broker's server offset (Market Watch clock vs WAT) and adjust
`SessionStartHour/SessionEndHour` so the window really covers London + New York.

## Before demo: backtest properly

MT5 **Strategy Tester** (Ctrl+R):
- Symbol EURUSD, timeframe M15, model **Every tick based on real ticks**
- At least 2–3 years if your broker provides the history
- Spread: current/realistic, not zero. Commission on if your account type has it.
- Run it **as-is first**. Do not optimize yet — an optimized backtest is
  usually just a curve-fit to noise.

Offline cross-check with exported bars:
```bash
python3 backtest/backtest.py EURUSD_M15.csv --spread 0.00012
python3 backtest/backtest.py --self-test   # synthetic data, code check only
```

## Rules we agreed by building it this way

- Demo until the criteria in `docs/TEST_PLAN.md` are met. No exceptions for
  "it's been winning this week."
- Never share MT5/broker passwords with Kai (or anyone). Kai writes and
  reviews the bot; Ayomide attaches it and controls the account.
- Any parameter change gets logged with a reason and re-tested out-of-sample.
- If it loses on demo, that's the system working — it cost us nothing to learn.
