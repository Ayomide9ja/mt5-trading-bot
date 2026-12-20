"""MetaApi cloud client for Ayomide's MT5 Mobile Connect.

Uses MetaApi's secure end-user configuration flow: we create a DRAFT
account with only name/server/platform/magic (no login, no password),
then request a configuration link. The user enters MT5 login and
password on MetaApi's own page; credentials never touch this backend.
Docs: https://metaapi.cloud/docs/provisioning/api/account/createAccount/
"""
import json
import os
import secrets
import urllib.request

BASE = "https://mt-provisioning-api-v1.agiliumtrade.agiliumtrade.ai"
MAGIC = 20261219


class MetaApiError(Exception):
    pass


class MetaApiClient:
    def __init__(self, token=None, transport=None):
        self.token = token or os.environ.get("METAAPI_TOKEN", "")
        self.transport = transport or self._http

    @property
    def configured(self):
        return bool(self.token)

    def _http(self, method, path, body=None, headers=None):
        req = urllib.request.Request(
            BASE + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Content-Type": "application/json",
                     "Accept": "application/json",
                     "auth-token": self.token, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                payload = json.loads(e.read() or b"{}")
            except Exception:
                payload = {}
            raise MetaApiError(payload.get("message") or f"MetaApi HTTP {e.code}")

    def create_draft_account(self, server, name="Ayomide MT5 Mobile Connect"):
        """Create DRAFT account without credentials; user configures securely."""
        status, data = self.transport(
            "POST", "/users/current/accounts",
            {"name": name, "server": server, "platform": "mt5",
             "magic": MAGIC, "type": "cloud-g2"},
            {"transaction-id": secrets.token_hex(16)})
        if status not in (200, 201, 202) or "id" not in data:
            raise MetaApiError(data.get("message", "account creation failed"))
        return data["id"], data.get("state", "DRAFT")

    def configuration_link(self, account_id, ttl_days=3):
        status, data = self.transport(
            "PUT", f"/users/current/accounts/{account_id}/configuration-link"
                   f"?ttlInDays={ttl_days}")
        if status != 200 or "configurationLink" not in data:
            raise MetaApiError(data.get("message", "configuration link failed"))
        return data["configurationLink"]

    def get_account(self, account_id):
        status, data = self.transport(
            "GET", f"/users/current/accounts/{account_id}")
        if status != 200:
            raise MetaApiError(data.get("message", "account lookup failed"))
        return data

    def undeploy(self, account_id):
        status, data = self.transport(
            "POST", f"/users/current/accounts/{account_id}/undeploy")
        return status in (200, 204)

    def connect_demo(self, server):
        """Full secure flow: draft account + user configuration link."""
        account_id, state = self.create_draft_account(server)
        link = self.configuration_link(account_id)
        return {"metaapi_account_id": account_id, "state": state,
                "configuration_link": link}
