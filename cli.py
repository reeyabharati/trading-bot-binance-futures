#!/usr/bin/env python3
"""
CLI entry point for the simplified Binance Futures Testnet trading bot.

Examples:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
"""

import argparse
import os
import sys

from bot.client import FuturesTestnetClient
from bot.logging_config import setup_logging
from bot.orders import place_order

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, choices=["BUY", "SELL", "buy", "sell"], help="Order side")
    parser.add_argument(
        "--type", required=True, dest="order_type",
        choices=["MARKET", "LIMIT", "market", "limit"], help="Order type",
    )
    parser.add_argument("--quantity", required=True, type=float, help="Order quantity")
    parser.add_argument(
        "--price", required=False, type=float, default=None,
        help="Limit price (required for LIMIT orders, ignored for MARKET orders)",
    )
    parser.add_argument(
        "--api-key", default=os.environ.get("BINANCE_TESTNET_API_KEY"),
        help="API key (defaults to BINANCE_TESTNET_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret", default=os.environ.get("BINANCE_TESTNET_API_SECRET"),
        help="API secret (defaults to BINANCE_TESTNET_API_SECRET env var)",
    )
    parser.add_argument(
        "--base-url", default=DEFAULT_BASE_URL,
        help=f"API base URL (default: {DEFAULT_BASE_URL})",
    )
    parser.add_argument(
        "--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (file log always captures full detail)",
    )
    return parser


def print_summary(order_result) -> None:
    print("\n--- Order Request Summary ---")
    for key, value in order_result.request_summary.items():
        print(f"  {key}: {value}")

    if order_result.success:
        resp = order_result.response
        print("\n--- Order Response ---")
        print(f"  orderId:      {resp.get('orderId')}")
        print(f"  status:       {resp.get('status')}")
        print(f"  executedQty:  {resp.get('executedQty')}")
        print(f"  avgPrice:     {resp.get('avgPrice', 'N/A')}")
        print("\n✅ SUCCESS: order placed.\n")
    else:
        print(f"\n❌ FAILURE: {order_result.error}\n")


def main(argv=None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(args.log_level)

    if not args.api_key or not args.api_secret:
        print(
            "❌ Missing API credentials. Set BINANCE_TESTNET_API_KEY / "
            "BINANCE_TESTNET_API_SECRET env vars, or pass --api-key / --api-secret."
        )
        return 1

    try:
        client = FuturesTestnetClient(
            api_key=args.api_key, api_secret=args.api_secret, base_url=args.base_url
        )
    except ValueError as exc:
        print(f"❌ Configuration error: {exc}")
        return 1

    logger.info(
        "Submitting order request: symbol=%s side=%s type=%s qty=%s price=%s",
        args.symbol, args.side, args.order_type, args.quantity, args.price,
    )

    result = place_order(
        client,
        symbol=args.symbol,
        side=args.side,
        order_type=args.order_type,
        quantity=args.quantity,
        price=args.price,
    )

    print_summary(result)
    return 0 if result.success else 1


if __name__ == "__main__":
    sys.exit(main())
