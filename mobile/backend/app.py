#!/usr/bin/env python3
"""Ayomide's MT5 Mobile Connect backend (prototype, stdlib only).

Security model: this backend NEVER receives or stores broker
passwords. A connect request carries only broker server + MT5 login;
the password step happens on the cloud provider's secure page
(MetaApi) or via a revocable per-account token. Demo accounts only
in this version. Without METAAPI_TOKEN set, connections are dry-run
simulations so the mobile flow can be tested without credentials.
"""
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from risk import RiskGuard
from metaapi_client import MetaApiClient, MetaApiError

FRONTEND = Path(__file__).parent.parent / "frontend" / "index.html"
ACCOUNTS = {}   # session_id -> account state (prototype: in-memory)


def connect_account(server, login, account_type):
    if account_type != "demo":
        return None, "Demo accounts only until the strategy passes its gates."
    if not server or not str(login).isdigit():
        return None, "Enter the exact broker server name and numeric MT5 login."
    session_id = secrets.token_urlsafe(16)
    client = MetaApiClient()
    extra = {}
    if client.configured:
        try:
            extra = client.connect_demo(server)
        except MetaApiError as e:
            return None, f"MetaApi: {e}"
        status = "awaiting-secure-configuration"
    else:
        status = "dry-run-connected"
    ACCOUNTS[session_id] = {
        "server": server, "login": str(login), "type": account_type,
        "status": status, "guard": RiskGuard(), "equity": 10000.0,
        "positions": [], **extra,
    }
    return session_id, None


class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = FRONTEND.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path == "/health":
            self._json(200, {"ok": True, "service": "mt5-mobile-connect",
                             "mode": "dry-run" if not os.environ.get("METAAPI_TOKEN") else "metaapi"})
        elif self.path == "/admin":
            # Ayomide's monitoring dashboard; requires his ADMIN_TOKEN.
            token = os.environ.get("ADMIN_TOKEN", "")
            if not token or self.headers.get("X-Admin-Token") != token:
                return self._json(401, {"error": "admin token required"})
            rows = [{"server": a["server"], "login": a["login"],
                     "status": a["status"], "equity": a["equity"],
                     "positions": len(a["positions"]),
                     "can_trade": a["guard"].can_trade(),
                     "paused": a["guard"].paused,
                     "daily_halted": a["guard"].daily_halted,
                     "max_halted": a["guard"].max_halted,
                     "metaapi_account_id": a.get("metaapi_account_id")}
                    for a in ACCOUNTS.values()]
            self._json(200, {"owner": "Ayomide Olaniran Timothy",
                             "accounts": len(rows), "rows": rows})
        elif self.path.startswith("/status/"):
            acct = ACCOUNTS.get(self.path.split("/", 2)[2])
            if not acct:
                return self._json(404, {"error": "unknown session"})
            g = acct["guard"]
            self._json(200, {"status": acct["status"], "server": acct["server"],
                             "login": acct["login"], "equity": acct["equity"],
                             "positions": acct["positions"],
                             "can_trade": g.can_trade(), "paused": g.paused,
                             "daily_halted": g.daily_halted,
                             "max_halted": g.max_halted})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json(400, {"error": "invalid JSON"})
        if "password" in data:
            return self._json(400, {"error": "Never send your broker password here. "
                                     "It belongs only on the provider's secure page."})
        if self.path == "/connect":
            session_id, err = connect_account(
                str(data.get("server", "")).strip(),
                data.get("login", ""), data.get("account_type", "demo"))
            if err:
                return self._json(400, {"error": err})
            acct = ACCOUNTS[session_id]
            return self._json(200, {"session_id": session_id,
                                    "status": acct["status"],
                                    "configuration_link": acct.get("configuration_link"),
                                    "next": "Open the secure configuration link and enter "
                                            "your MT5 login and password there."})
        if self.path in ("/pause", "/resume", "/disconnect"):
            acct = ACCOUNTS.get(data.get("session_id", ""))
            if not acct:
                return self._json(404, {"error": "unknown session"})
            if self.path == "/disconnect":
                del ACCOUNTS[data["session_id"]]
                return self._json(200, {"status": "disconnected"})
            acct["guard"].paused = (self.path == "/pause")
            return self._json(200, {"paused": acct["guard"].paused})
        self._json(404, {"error": "not found"})

    def log_message(self, fmt, *args):   # never log request bodies/credentials
        print("%s %s" % (self.command, self.path))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"MT5 Mobile Connect by Ayomide Olaniran Timothy on :{port} "
          f"({'dry-run' if not os.environ.get('METAAPI_TOKEN') else 'MetaApi'} mode)")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
