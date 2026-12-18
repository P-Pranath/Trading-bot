"""Minimal Kite v3 transport. Fixed host, verified TLS, no redirects or retries."""

import json
from datetime import datetime
from http.client import HTTPSConnection
from urllib.parse import urlencode

from ..market_data.validation import DataUnavailable


class KiteHTTP:
    def __init__(self, key: str, token: str):
        self._authorization = f"token {key}:{token}"

    def _request(self, method, path, body=None):
        conn = HTTPSConnection("api.kite.trade", timeout=5)
        try:
            headers = {"X-Kite-Version": "3", "Authorization": self._authorization}
            if body is not None:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            conn.request(method, path, body=body, headers=headers)
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError("broker rejected request")
            payload = json.loads(response.read(65536))
            if payload["status"] != "success" or not isinstance(payload["data"], dict):
                raise ValueError("invalid response")
            return payload["data"]
        except Exception:
            # Never propagate raw headers, request bodies or broker error text.
            raise DataUnavailable("Kite request failed") from None
        finally:
            conn.close()

    def quote(self, instrument):
        result = self._request("GET", "/quote?" + urlencode({"i": instrument}))
        try:
            for field in ("timestamp", "last_trade_time"):
                result[instrument][field] = datetime.strptime(
                    result[instrument][field], "%Y-%m-%d %H:%M:%S"
                )
        except (KeyError, TypeError, ValueError):
            raise DataUnavailable("invalid Kite timestamp") from None
        return result

    def place_order(self, *, variety, **params):
        if variety != "regular":
            raise ValueError("only regular orders are supported")
        try:
            data = self._request("POST", "/orders/regular", urlencode(params))
        except DataUnavailable:
            raise RuntimeError(
                "Order status unknown. Check the broker order book before retrying."
            ) from None
        order_id = data.get("order_id")
        if not isinstance(order_id, str) or not order_id.strip():
            raise RuntimeError(
                "Missing order ID. Check the broker order book before retrying."
            )
        return order_id
