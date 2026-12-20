"""Ayomide's metals trend + profit-lock strategy, Python port.

Same rules as Experts/MetalsTrendProfitLock.mq5:
- H4 Donchian 20-bar breakout entry, 2xATR(14) initial stop.
- Profit lock: after +0.3% favourable move, stop trails 0.2% behind
  the peak, never below breakeven + spread.
- Take profit at +0.5%.
"""
from dataclasses import dataclass


@dataclass
class Candle:
    open: float
    high: float
    low: float
    close: float


def atr(candles, period=14):
    if len(candles) < period + 1:
        return None
    trs = []
    for i in range(1, len(candles)):
        c, p = candles[i], candles[i - 1]
        trs.append(max(c.high - c.low, abs(c.high - p.close), abs(c.low - p.close)))
    return sum(trs[-period:]) / period


def breakout_signal(candles, channel=20):
    """Return +1 long, -1 short, 0 none, from the last closed H4 candle."""
    if len(candles) < channel + 1:
        return 0
    prior = candles[-channel - 1:-1]
    last = candles[-1]
    if last.close > max(c.high for c in prior):
        return 1
    if last.close < min(c.low for c in prior):
        return -1
    return 0


@dataclass
class Position:
    side: int            # +1 long, -1 short
    entry: float
    stop: float
    take_profit: float
    peak: float
    symbol: str = "XAUUSD"

    @classmethod
    def open(cls, side, entry, atr_value, symbol="XAUUSD",
             stop_atr=2.0, tp_pct=0.5):
        return cls(side=side, entry=entry,
                   stop=entry - side * stop_atr * atr_value,
                   take_profit=entry * (1 + side * tp_pct / 100.0),
                   peak=entry, symbol=symbol)

    def update(self, price, spread=0.0, lock_activation_pct=0.3,
               trail_pct=0.2):
        """Advance peak/lock with a new price. Returns 'tp', 'stop' or None."""
        if self.side == 1:
            self.peak = max(self.peak, price)
            if price >= self.take_profit:
                return "tp"
            if price <= self.stop:
                return "stop"
            move_pct = (self.peak - self.entry) / self.entry * 100
            if move_pct >= lock_activation_pct - 1e-9:
                lock = max(self.peak * (1 - trail_pct / 100.0),
                           self.entry + spread)
                self.stop = max(self.stop, lock)
        else:
            self.peak = min(self.peak, price)
            if price <= self.take_profit:
                return "tp"
            if price >= self.stop:
                return "stop"
            move_pct = (self.entry - self.peak) / self.entry * 100
            if move_pct >= lock_activation_pct - 1e-9:
                lock = min(self.peak * (1 + trail_pct / 100.0),
                           self.entry - spread)
                self.stop = min(self.stop, lock)
        return None
