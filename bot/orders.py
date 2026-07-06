"""
Order placement orchestration.

Sits between the CLI and the API client: validates input, calls the
client, and shapes a consistent result object regardless of whether
the order succeeded or failed.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from .client import BinanceAPIError, BinanceNetworkError, FuturesTestnetClient
from .validators import ValidationError, validate_order_params

logger = logging.getLogger("trading_bot.orders")


@dataclass
class OrderResult:
    success: bool
    request_summary: dict
    response: Optional[dict] = None
    error: Optional[str] = None


def place_order(client: FuturesTestnetClient, symbol: str, side: str, order_type: str,
                 quantity, price=None) -> OrderResult:
    """
    Validate inputs and place an order via the given client.

    Never raises for expected failure modes (validation, API, network errors) -
    those are captured in the returned OrderResult so the CLI can present a
    clean success/failure message either way.
    """
    try:
        clean = validate_order_params(symbol, side, order_type, quantity, price)
    except ValidationError as exc:
        logger.warning("Validation failed: %s", exc)
        return OrderResult(
            success=False,
            request_summary={
                "symbol": symbol, "side": side, "type": order_type,
                "quantity": quantity, "price": price,
            },
            error=f"Invalid input: {exc}",
        )

    request_summary = {
        "symbol": clean["symbol"],
        "side": clean["side"],
        "type": clean["type"],
        "quantity": clean["quantity"],
        "price": clean["price"],
    }

    try:
        response = client.place_order(
            symbol=clean["symbol"],
            side=clean["side"],
            order_type=clean["type"],
            quantity=clean["quantity"],
            price=clean["price"],
        )
    except BinanceAPIError as exc:
        logger.error("Order rejected by API: %s", exc)
        return OrderResult(success=False, request_summary=request_summary, error=str(exc))
    except BinanceNetworkError as exc:
        logger.error("Order failed due to network error: %s", exc)
        return OrderResult(success=False, request_summary=request_summary, error=str(exc))

    logger.info(
        "Order placed successfully: orderId=%s status=%s",
        response.get("orderId"), response.get("status"),
    )
    return OrderResult(success=True, request_summary=request_summary, response=response)
