# Ayomide's MT5 Mobile Connect

I'm **Ayomide Olaniran Timothy**. This is my mobile-first way to connect
an MT5 account to my gold/silver trend bot from a phone — no PC left
running, no Expert Advisor to install by hand.

## How it works

The MT5 mobile app cannot run Expert Advisors. So the bot does not run
on the phone; it runs in the cloud, and the phone is the remote control:

```
Phone (this web app)
  -> Connect: broker server + MT5 login (demo first)
  -> Cloud backend (my strategy + risk guards)
  -> MetaApi cloud terminal (holds the broker connection)
  -> Broker MT5 server
```

1. User opens the mobile web app and enters broker server name and
   MT5 login. The trading password is entered only on the cloud
   provider's secure page — **my backend never receives, stores or
   logs broker passwords.**
2. The cloud terminal connects to the broker and syncs balance,
   positions and prices.
3. My strategy engine (H4 Donchian trend on gold/silver, +0.3%
   profit lock, +0.5% TP) watches for signals and places trades
   through the cloud API.
4. My risk guards run server-side per account: 0.5% risk per trade,
   5% daily drawdown halt, 20% max drawdown halt, one position per
   symbol, kill switch in the app.
5. User watches equity, positions and bot status on the phone and
   can pause or disconnect at any time. Disconnecting revokes the
   cloud terminal; the broker password can be changed at the broker
   to cut access instantly.

## Safety rules (non-negotiable)

- **Demo accounts only** until the strategy passes its real-tick and
  demo forward-test gates (see `../docs/REAL_TICK_TEST_PLAN.md`).
  The backend rejects live-account connections in this version.
- No broker password ever touches my servers, logs or database.
  Connection uses the cloud provider's secure credential flow or a
  per-account access token the user can revoke.
- Every account is isolated: separate cloud terminal, separate risk
  state, separate kill switch. One user's halt never affects another.
- No profit promises. The strategy's honest backtest record is in
  `../docs/` — PF ~1.18 pooled, below my 1.25 gate, demo only.

## What's here

| Path | What it is |
|---|---|
| `frontend/index.html` | Mobile web app: connect form, dashboard, kill switch |
| `backend/metaapi_client.py` | MetaApi secure configuration-link client |
| `docs/METAAPI_SETUP.md` | MetaApi account/token setup steps |
| `backend/app.py` | Backend API (stdlib only): health, connect, status, pause |
| `backend/strategy.py` | My trend + profit-lock logic in Python |
| `backend/risk.py` | Per-account drawdown guards and position sizing |
| `tests/test_mobile_bot.py` | Unit tests for strategy and risk rules |

## Run the prototype

```bash
python3 backend/app.py            # serves API + frontend on :8080
python3 -m pytest tests/ -q       # or: python3 tests/test_mobile_bot.py
```

Open `http://localhost:8080` on a phone browser. Connecting a real
demo account requires a MetaApi account and token in the
`METAAPI_TOKEN` environment variable; without it the backend runs in
dry-run mode and simulates the connection so the flow can be tested
without credentials.

## Roadmap

1. Dry-run prototype (this version): UI, API, strategy, risk guards.
2. MetaApi demo connection end-to-end with my own demo account.
3. Real-tick + demo forward-test gates for the strategy.
4. Only then: invite-only beta, still demo-first, with clear risk
   disclosure. Live accounts require legal/regulatory review first —
   handling other people's trading credentials and placing trades on
   their accounts is a regulated activity in many jurisdictions.
