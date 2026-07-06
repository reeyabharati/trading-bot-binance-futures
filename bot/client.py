"""
Thin wrapper around the Binance Futures Testnet (USDT-M) REST API.

Uses direct REST calls via `requests` rather than python-binance so the
signing logic is explicit and there are no extra dependency surprises.
Only the endpoints needed for this task are implemented.

Docs: https://binance-docs.github.io/apidocs/testnet/en/
"""

import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"
RECV_WINDOW_MS = 5000
REQUEST_TIMEOUT_S = 10


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code, code, message):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code} (HTTP {status_code}): {message}")


class BinanceNetworkError(Exception):
    """Raised when a request fails due to connectivity/timeout issues."""


class FuturesTestnetClient:
    """Minimal client for Binance USDT-M Futures Testnet order endpoints."""

    def __init__(self, api_key: str, api_secret: str, base_url: str = DEFAULT_BASE_URL):
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must be provided.")
        self.api_key = api_key
        self.api_secret = api_secret.encode()
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    # -- internals ---------------------------------------------------

    def _sign(self, params: dict) -> str:
        query_string = urlencode(params)
        return hmac.new(self.api_secret, query_string.encode(), hashlib.sha256).hexdigest()

    def _signed_request(self, method: str, path: str, params: dict) -> dict:
        params = dict(params)
        params["timestamp"] = int(time.time() * 1000)
        params["recvWindow"] = RECV_WINDOW_MS
        params["signature"] = self._sign(params)

        url = f"{self.base_url}{path}"
        # Log the outgoing request (never log the secret; API key is a header,
        # excluded from params, but we mask it anyway for defense in depth).
        logger.debug("REQUEST %s %s params=%s", method, url, {k: v for k, v in params.items() if k != "signature"})

        try:
            response = self.session.request(method, url, params=params, timeout=REQUEST_TIMEOUT_S)
        except requests.exceptions.RequestException as exc:
            logger.error("NETWORK ERROR on %s %s: %s", method, url, exc)
            raise BinanceNetworkError(f"Network error calling {path}: {exc}") from exc

        logger.debug("RESPONSE %s %s -> HTTP %s: %s", method, url, response.status_code, response.text)

        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        if response.status_code != 200:
            code = data.get("code", "UNKNOWN")
            message = data.get("msg", str(data))
            logger.error("API ERROR on %s %s -> %s", method, url, message)
            raise BinanceAPIError(response.status_code, code, message)

        return data

    # -- public endpoints ---------------------------------------------

    def place_order(self, symbol: str, side: str, order_type: str, quantity: float, price=None) -> dict:
        """
        Place a MARKET or LIMIT order on USDT-M Futures.

        For LIMIT orders, timeInForce defaults to GTC as required by the API.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }
        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = "GTC"

        logger.info("Placing %s %s order: symbol=%s qty=%s price=%s", order_type, side, symbol, quantity, price)
        return self._signed_request("POST", "/fapi/v1/order", params)

    def get_order(self, symbol: str, order_id: int) -> dict:
        """Query an order's current status by orderId."""
        params = {"symbol": symbol, "orderId": order_id}
        return self._signed_request("GET", "/fapi/v1/order", params)

    def ping(self) -> dict:
        """Unsigned connectivity check (not used for orders, useful for diagnostics)."""
        url = f"{self.base_url}/fapi/v1/ping"
        try:
            response = self.session.get(url, timeout=REQUEST_TIMEOUT_S)
            response.raise_for_status()
            return {}
        except requests.exceptions.RequestException as exc:
            raise BinanceNetworkError(f"Network error pinging API: {exc}") from exc
