# Profit-lock exit test — my +0.3% lock / +0.5% TP rule

Tested 19 Dec 2026. My spec: lock profit once price moves +0.3% in my
favour, take profit at +0.5%, lock any profit above spread instead of
waiting for 2-3R. Risk guards: 5% daily drawdown halt, 20% max
drawdown halt. Entries: the gold+silver H4 Donchian trend entries
(the only family that survived validation), identical for every exit
mode so only the exit rule changes.

## Results (gold+silver pooled, spread charged in R)

H4-bar approximation first — then corrected with an M15 price-path
simulation, because H4 extremes flatter trailing stops badly:

| Exit mode | Period | Trades | Win % | PF | Expectancy | Total R |
|---|---|---:|---:|---:|---:|---:|
| Baseline (channel exit, no TP) | 2019-22 | 355 | 30.4 | 1.13 | +0.077R | +27.3 |
| Baseline | 2023-26 | 353 | 34.3 | 1.24 | +0.128R | +45.4 |
| Breakeven at +0.3%, TP +0.5% | 2019-22 | 804 | 66.9 | 0.93 | -0.012R | -9.9 |
| Breakeven at +0.3%, TP +0.5% | 2023-26 | 911 | 76.0 | 1.12 | +0.018R | +16.8 |
| Lock +0.1% after +0.3%, TP +0.5% | 2019-22 | 806 | 69.5 | 0.93 | -0.013R | -10.8 |
| Lock +0.1% after +0.3%, TP +0.5% | 2023-26 | 913 | 79.1 | 1.13 | +0.020R | +18.3 |
| Trail 0.2% after +0.3% (H4 approx) | 2019-22 | 739 | 78.3 | 1.55 | +0.102R | +75.4 |
| Trail 0.2% after +0.3% (H4 approx) | 2023-26 | 827 | 83.4 | 1.93 | +0.145R | +120.2 |
| **Trail 0.2% after +0.3% (M15 path)** | 2019-22 | 821 | 75.5 | 1.10 | +0.015R | +12 |
| **Trail 0.2% after +0.3% (M15 path)** | 2023-26 | 934 | 84.4 | 1.19 | +0.027R | +26 |
| Trail 0.1% after +0.3% (M15 path) | 2019-22 | 836 | 84.8 | 1.12 | +0.019R | +16 |
| Trail 0.1% after +0.3% (M15 path) | 2023-26 | 949 | 86.3 | 1.26 | +0.037R | +35 |

## What this means

1. **The win rate jumps to 75-86% and it feels great** — most trades
   close blue, small profits locked in constantly. That part of my
   idea works exactly as intended.
2. **But total profit falls.** Baseline made +72.7R over 8 years;
   the M15-path trailing lock made about +38R (0.2% trail) to +51R
   (0.1% trail), with 2.5x more trades paying spread. Average win
   shrinks to ~+0.3R while average loss stays near -0.9R, so the
   occasional full stop wipes out many locked profits.
3. The H4-bar numbers (PF 1.55-1.93) were an artefact of bar
   extremes; the M15 path check is the honest one. Any backtest
   showing PF >1.5 for a tight trailing stop on H4 bars should be
   distrusted until checked on ticks.
4. Breakeven-at-+0.3% with TP +0.5% was worse still (PF 0.93 in
   validation): capping winners at +0.5% while stops sit 2xATR away
   gives reward-to-risk below 1.

## My decision

The EA (`Experts/MetalsTrendProfitLock.mq5`) implements my rule
exactly — lock at +0.3%, trail 0.2%, TP +0.5%, 5% daily halt, 20%
max halt — because smooth equity and locked profits have real value
for staying disciplined, and it is still positive in both periods on
the M15 path. But I run it on **demo first**, at 0.5% risk, and I
compare it against the baseline exit (`UseProfitLock=false`) in the
Strategy Tester on real ticks before any live decision. If demo
confirms the backtest, the baseline exit earns more; the lock earns
smoother. That trade-off is mine to choose with evidence, not hope.

Reproduce: `python3 backtest/profit_lock_research.py` (H4 modes);
M15-path figures from the same entries walked bar-by-bar on M15.
