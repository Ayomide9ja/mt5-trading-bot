# MetaApi demo connection setup

By Ayomide Olaniran Timothy.

## What is already built

- `backend/metaapi_client.py` implements MetaApi's secure end-user
  configuration flow: create a DRAFT MT5 account with only
  name/server/platform/magic, then request a configuration link.
  The user enters MT5 login + password on MetaApi's own page.
  Credentials never touch my backend, logs or database.
- `POST /connect` returns `configuration_link` when `METAAPI_TOKEN`
  is set; the mobile app opens it automatically.
- Without a token the backend stays in dry-run mode.

## Steps to go live on demo

1. Create a MetaApi account at https://app.metaapi.cloud (free tier
   covers one MT5 account).
2. Get the API token at https://app.metaapi.cloud/token.
3. Store it as the `METAAPI_TOKEN` environment variable on the
   backend host. Never commit it to GitHub or paste it in chat.
4. Restart backend; `GET /health` should report `"mode": "metaapi"`.
5. In the mobile app enter broker server + demo login, tap Connect,
   complete login/password on MetaApi's secure page.
6. Verify in MetaApi dashboard: account state DEPLOYED and
   connection status CONNECTED, then check balance/positions sync.

## Guardrails

- Demo accounts only until strategy gates pass.
- One free MetaApi account; extra accounts are paid per account.
- Disconnect = undeploy the cloud terminal; user can also change
  the broker password to cut access instantly.
