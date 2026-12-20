import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))
from strategy import Candle, Position, atr, breakout_signal
from risk import RiskGuard
from app import connect_account


def flat(n=25, price=100.0):
    return [Candle(price, price + 1, price - 1, price) for _ in range(n)]


def test_breakout_long_and_short():
    candles = flat()
    candles.append(Candle(100, 103, 100, 102))
    assert breakout_signal(candles) == 1
    candles = flat()
    candles.append(Candle(100, 100, 97, 98))
    assert breakout_signal(candles) == -1
    assert breakout_signal(flat()) == 0


def test_profit_lock_trails_and_tp():
    pos = Position.open(1, entry=100.0, atr_value=1.0)
    assert pos.stop == 98.0 and abs(pos.take_profit - 100.5) < 1e-9
    assert pos.update(100.3, spread=0.01) is None      # lock activates
    assert pos.stop >= 100.01                          # never below BE+spread
    assert pos.update(100.4, spread=0.01) is None
    assert pos.stop > 100.1                            # trailing up
    assert pos.update(100.5) == "tp"


def test_profit_lock_stops_out_locked_profit():
    pos = Position.open(1, entry=100.0, atr_value=1.0)
    pos.update(100.35, spread=0.01)
    locked = pos.stop
    assert locked > 100.0
    assert pos.update(locked) == "stop"                # exits in profit


def test_risk_halts():
    g = RiskGuard()
    g.update(10000, today=date(2026, 12, 20))
    assert g.can_trade()
    g.update(9490, today=date(2026, 12, 20))           # -5.1% day
    assert g.daily_halted and not g.can_trade()
    g.update(9490, today=date(2026, 12, 21))           # new day resets daily
    assert g.can_trade()
    g.update(7990, today=date(2026, 12, 21))           # -20.1% from peak
    assert g.max_halted and not g.can_trade()


def test_lot_size_and_skip_small_account():
    g = RiskGuard()
    # $10k, 0.5% = $50 risk; gold stop $20, tick 0.01 worth $1 -> 0.02 lots
    assert g.lot_size(10000, 20, 1.0, 0.01) == 0.02
    assert g.lot_size(100, 20, 1.0, 0.01) == 0.0       # too small, skip


def test_connect_demo_only_and_validation():
    sid, err = connect_account("ICMarketsSC-Demo", "12345678", "demo")
    assert sid and err is None
    sid, err = connect_account("ICMarketsSC-Live", "12345678", "live")
    assert sid is None and "Demo" in err
    sid, err = connect_account("", "abc", "demo")
    assert sid is None and err




def test_metaapi_secure_flow_never_sends_password():
    from metaapi_client import MetaApiClient
    calls = []
    def fake(method, path, body=None, headers=None):
        calls.append((method, path, body))
        if path == "/users/current/accounts":
            assert "password" not in body and "login" not in body
            assert body["platform"] == "mt5"
            return 201, {"id": "acct-1", "state": "DRAFT"}
        assert "configuration-link" in path
        return 200, {"configurationLink": "https://metaapi.cloud/configure-x"}
    client = MetaApiClient(token="test-token", transport=fake)
    out = client.connect_demo("ICMarketsSC-Demo")
    assert out["metaapi_account_id"] == "acct-1"
    assert out["configuration_link"].startswith("https://")
    assert len(calls) == 2


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("All mobile bot tests passed.")
