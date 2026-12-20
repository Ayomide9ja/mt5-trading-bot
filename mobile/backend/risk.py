"""Per-account risk guards: Ayomide's 5% daily / 20% max drawdown halts."""
from dataclasses import dataclass, field
from datetime import date


@dataclass
class RiskGuard:
    risk_percent: float = 0.5
    daily_drawdown_pct: float = 5.0
    max_drawdown_pct: float = 20.0
    day_start_equity: float = 0.0
    peak_equity: float = 0.0
    day: date = field(default_factory=date.today)
    daily_halted: bool = False
    max_halted: bool = False
    paused: bool = False          # user kill switch

    def update(self, equity, today=None):
        today = today or date.today()
        if today != self.day:
            self.day = today
            self.day_start_equity = equity
            self.daily_halted = False
        if self.day_start_equity == 0:
            self.day_start_equity = equity
        self.peak_equity = max(self.peak_equity, equity)
        if equity <= self.day_start_equity * (1 - self.daily_drawdown_pct / 100):
            self.daily_halted = True
        if self.peak_equity and equity <= self.peak_equity * (1 - self.max_drawdown_pct / 100):
            self.max_halted = True
        return self.can_trade()

    def can_trade(self):
        return not (self.paused or self.daily_halted or self.max_halted)

    def lot_size(self, equity, stop_distance, tick_value, tick_size,
                 min_lot=0.01, max_lot=50.0, lot_step=0.01):
        """Lots so a stop-out loses risk_percent of equity. 0 = skip trade."""
        if stop_distance <= 0 or tick_value <= 0 or tick_size <= 0:
            return 0.0
        loss_per_lot = stop_distance / tick_size * tick_value
        lots = (equity * self.risk_percent / 100.0) / loss_per_lot
        lots = int(lots / lot_step) * lot_step
        if lots < min_lot:
            return 0.0
        return round(min(lots, max_lot), 2)
