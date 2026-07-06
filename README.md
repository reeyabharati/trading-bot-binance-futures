# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small CLI application that places MARKET and LIMIT orders on Binance
Futures Testnet, with structured code, logging, and error handling.

## Project structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # Signed REST calls to Binance Futures Testnet
    orders.py         # Validates input, calls client, shapes results
    validators.py      # Input validation rules (symbol/side/type/qty/price)
    logging_config.py  # Rotating file logger + console logger
  cli.py               # argparse CLI entry point
  logs/
    trading_bot.log     # Created at runtime
  README.md
  requirements.txt
```

`cli.py` only handles argument parsing and printing. All order logic lives
in `bot/`, so it can be reused by a different frontend (e.g. a future GUI)
without changes.

## Setup

1. **Create a Binance Futures Testnet account** at
   https://testnet.binancefuture.com and log in with a GitHub account.
2. **Generate API credentials** from the testnet dashboard (API Key /
   Secret Key section). Fund your testnet USDT-M wallet using the built-in
   faucet if needed.
3. **Install Python 3.9+** and the one dependency this project needs:

   ```bash
   cd trading_bot
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

4. **Set your API credentials** as environment variables (preferred, keeps
   secrets out of shell history):

   ```bash
   export BINANCE_TESTNET_API_KEY="your_key_here"
   export BINANCE_TESTNET_API_SECRET="your_secret_here"
   ```

   Alternatively pass `--api-key` / `--api-secret` directly on the command
   line (not recommended for shared machines).

## Usage

```bash
# Market order
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

# Limit order
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
```

### Arguments

| Flag | Required | Notes |
|---|---|---|
| `--symbol` | yes | e.g. `BTCUSDT` |
| `--side` | yes | `BUY` or `SELL` |
| `--type` | yes | `MARKET` or `LIMIT` |
| `--quantity` | yes | must be > 0 |
| `--price` | only for LIMIT | must be > 0 |
| `--base-url` | no | defaults to the testnet URL |
| `--log-level` | no | console verbosity; file log is always detailed |

### Sample output

```
--- Order Request Summary ---
  symbol: BTCUSDT
  side: BUY
  type: MARKET
  quantity: 0.01
  price: None

--- Order Response ---
  orderId:      123456789
  status:       FILLED
  executedQty:  0.010
  avgPrice:     64123.50

✅ SUCCESS: order placed.
```

On failure (bad input, rejected order, or network issue) the app prints a
clear `❌ FAILURE: <reason>` message and exits with a non-zero status code,
so it can be scripted safely.

## Logging

All requests, responses, and errors are written to `logs/trading_bot.log`
(rotating, 2 MB per file, 5 backups kept). The console only shows
high-level progress and outcomes to avoid noise; run with `--log-level
DEBUG` if you want request/response detail on screen too.

## Error handling

Three failure categories are handled distinctly, each producing a clean
message instead of a stack trace:

- **Invalid input** — caught in `bot/validators.py` before any network
  call is made (e.g. missing price for a LIMIT order, non-numeric
  quantity, bad symbol format).
- **API errors** — Binance returns a non-200 response (e.g. insufficient
  testnet balance, invalid symbol, filter violations). Raised as
  `BinanceAPIError` and surfaced with Binance's own error message.
- **Network errors** — timeouts, DNS failures, connection resets. Raised
  as `BinanceNetworkError`.

## Assumptions

- This targets **USDT-M Futures** only (`/fapi/v1/order`), not Coin-M or
  Spot.
- LIMIT orders use `timeInForce=GTC` (good-till-cancelled); no CLI flag
  was added for other TIF values since it wasn't in scope.
- Only MARKET and SELL/BUY LIMIT orders are implemented per the core
  requirements; no position-side or leverage management is included.
- Credentials are read from environment variables by default for basic
  secret hygiene; the app never logs the API secret.
- Direct REST calls (via `requests`) were used instead of `python-binance`
  to keep the signing logic explicit and the dependency footprint minimal.

## Bonus

Enhanced CLI UX: input is normalized (case-insensitive `--side`/`--type`),
validation errors point to exactly what's wrong before any API call is
attempted, and output is grouped into a clear "request summary" vs.
"response" section with a final ✅/❌ verdict line.
