# Ownership, backend access and monitoring

By Ayomide Olaniran Timothy. This product is mine: my GitHub, my
MetaApi account, my hosting, my domain, my payment account. Kai
builds and operates it with me; nothing is registered in anyone
else's name.

## The concept (what trades where)

The website does **not** trade. It is only the remote control.

```
1. Website/app (phone)     user connects account, sees dashboard,
                           pause/disconnect buttons
2. My backend (cloud)      the brain: strategy signals, risk guards,
                           per-user state, admin monitoring
3. MetaApi cloud terminal  the hands: holds the broker connection,
                           sends orders to the broker
4. Broker MT5 server       executes trades on the user's account
```

- User enters MT5 login/password only on MetaApi's secure page.
- My backend decides *whether* to trade (signal + risk guards).
- MetaApi places the order at the broker with my magic number.
- User can pause in the app, disconnect (undeploys the terminal),
  or change their broker password to cut access instantly.

## Why Ayomide cannot open the backend yet

The prototype currently runs locally in dry-run mode; it is not
hosted on a public URL. To make it mine and reachable:

1. **Hosting account in my name** — Render, Railway, a VPS, or my
   own AWS account. Backend deploys from my GitHub repo
   (`Ayomide9ja/mt5-trading-bot`, `mobile/` folder, Dockerfile
   included).
2. **Secrets in the host's environment settings** (never GitHub):
   `METAAPI_TOKEN`, `ADMIN_TOKEN` (my dashboard password).
3. **Domain in my name** — e.g. `app.tricsmall.com` pointing at the
   host, HTTPS automatic.
4. **Admin dashboard** — `GET /admin` with my `ADMIN_TOKEN` shows
   every connected account, status, equity, halts and pause state.
   Only I hold that token.
5. **Logs/monitoring** — host log viewer + uptime check on
   `GET /health`; alert me if health fails or an account halts.

## Making it a paid service later

Build order, each step only after the previous gate passes:

1. Demo beta (invite-only, free): prove connection + strategy gates.
2. User accounts: email login, per-user dashboard, terms of service
   and risk disclosure acceptance.
3. Billing in my name: Paystack (Nigeria) and/or Stripe;
   subscription must cover MetaApi per-account cost + margin.
4. Plan limits: accounts per user, symbols, risk settings locked
   to safe defaults.
5. Legal/regulatory review before any live-money public launch:
   placing trades on other people's accounts can require licensing
   depending on jurisdiction and marketing claims. No profit
   guarantees, ever.
6. Support + status page, audit log of every order the bot places.

## Ownership checklist

- [x] GitHub repo under Ayomide9ja
- [x] MetaApi account under olaniranayomide5@gmail.com
- [ ] Hosting account in my name + backend deployed
- [ ] `METAAPI_TOKEN` + `ADMIN_TOKEN` set in host env
- [ ] Domain/subdomain in my name with HTTPS
- [ ] Admin dashboard verified with my token
- [ ] Billing account (Paystack/Stripe) in my name — paid phase
