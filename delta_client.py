"""
Delta Exchange India — REST API Client
Handles authentication, signature generation, and all trading endpoints.
"""

import hashlib
import hmac
import json
import time
import requests
import config


class DeltaClient:
    """Full-featured REST client for Delta Exchange India v2 API."""

    def __init__(self):
        self.base_url = config.BASE_URL
        self.api_key = config.API_KEY
        self.api_secret = config.API_SECRET

    # ── Auth helpers ──────────────────────────────────────────

    def _generate_signature(self, message: str) -> str:
        secret = bytes(self.api_secret, "utf-8")
        msg = bytes(message, "utf-8")
        return hmac.new(secret, msg, hashlib.sha256).hexdigest()

    def _auth_headers(self, method: str, path: str,
                      query_string: str = "", payload: str = "") -> dict:
        timestamp = str(int(time.time()))
        signature_data = method + timestamp + path + query_string + payload
        signature = self._generate_signature(signature_data)
        return {
            "api-key": self.api_key,
            "timestamp": timestamp,
            "signature": signature,
            "User-Agent": "delta-hackathon-bot",
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str,
                 params: dict | None = None,
                 body: dict | None = None,
                 public: bool = False) -> dict:
        query_string = ""
        if params:
            query_string = "?" + "&".join(f"{k}={v}" for k, v in params.items())
        # Build full URL with query string so we don't double-encode
        url = f"{self.base_url}{path}{query_string}"
        payload = json.dumps(body) if body else ""
        if public:
            headers = {
                "User-Agent": "delta-hackathon-bot",
                "Accept": "application/json",
            }
        else:
            headers = self._auth_headers(method, path, query_string, payload)
        try:
            resp = requests.request(
                method, url,
                data=payload if payload else None,
                headers=headers,
                timeout=(5, 30),
            )
            resp.raise_for_status()
            return resp.json()
        except requests.exceptions.RequestException as exc:
            return {"success": False, "error": str(exc)}

    # ── Public endpoints ──────────────────────────────────────

    def get_products(self) -> dict:
        return self._request("GET", "/v2/products", public=True)

    def get_ticker(self, symbol: str) -> dict:
        return self._request("GET", f"/v2/tickers/{symbol}", public=True)

    def get_tickers(self) -> dict:
        return self._request("GET", "/v2/tickers", public=True)

    def get_orderbook(self, symbol: str) -> dict:
        return self._request("GET", f"/v2/l2orderbook/{symbol}", public=True)

    def get_candles(self, symbol: str, resolution: str = "5m",
                    start: int | None = None, end: int | None = None) -> dict:
        now = int(time.time())
        params = {
            "resolution": resolution,
            "symbol": symbol,
            "start": str(start or now - 86400),
            "end": str(end or now),
        }
        return self._request("GET", "/v2/history/candles", params=params, public=True)

    # ── Authenticated endpoints ───────────────────────────────

    def get_wallet(self) -> dict:
        return self._request("GET", "/v2/wallet/balances")

    def get_positions(self, product_id: int | None = None) -> dict:
        params = {"product_id": product_id} if product_id else None
        return self._request("GET", "/v2/positions/margined", params=params)

    def get_position(self, product_id: int) -> dict:
        return self._request("GET", "/v2/positions",
                             params={"product_id": product_id})

    def get_open_orders(self, product_id: int | None = None) -> dict:
        params = {}
        if product_id:
            params["product_id"] = product_id
        params["state"] = "open"
        return self._request("GET", "/v2/orders", params=params)

    def get_order_history(self, product_id: int | None = None,
                          page_size: int = 50) -> dict:
        params = {"page_size": page_size}
        if product_id:
            params["product_id"] = product_id
        return self._request("GET", "/v2/orders/history", params=params)

    def place_order(self, product_id: int, size: int, side: str,
                    order_type: str = "limit_order",
                    limit_price: str | None = None,
                    stop_price: str | None = None,
                    time_in_force: str = "gtc") -> dict:
        body = {
            "product_id": product_id,
            "size": size,
            "side": side,
            "order_type": order_type,
        }
        if limit_price:
            body["limit_price"] = limit_price
        if stop_price:
            body["stop_price"] = stop_price
        body["time_in_force"] = time_in_force
        return self._request("POST", "/v2/orders", body=body)

    def cancel_order(self, order_id: int, product_id: int) -> dict:
        body = {"id": order_id, "product_id": product_id}
        return self._request("DELETE", "/v2/orders", body=body)

    def cancel_all_orders(self, product_id: int) -> dict:
        body = {"product_id": product_id}
        return self._request("DELETE", "/v2/orders/all", body=body)

    def get_fills(self, product_id: int | None = None) -> dict:
        params = {}
        if product_id:
            params["product_id"] = product_id
        return self._request("GET", "/v2/fills", params=params)
