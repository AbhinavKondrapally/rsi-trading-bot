import signal
import sys
import time
import logging
from datetime import datetime, timedelta

import pandas as pd
import alpaca_trade_api as tradeapi

import config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

api = tradeapi.REST(
    config.ALPACA_API_KEY,
    config.ALPACA_SECRET_KEY,
    config.BASE_URL,
    api_version="v2",
)


def calculate_rsi(prices: pd.Series, period: int = config.RSI_PERIOD) -> pd.Series:
    delta = prices.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def get_historical_bars(symbol: str) -> pd.DataFrame:
    end = datetime.now()
    start = end - timedelta(days=5)
    bars = api.get_bars(
        symbol,
        config.BAR_TIMEFRAME,
        start=start.strftime("%Y-%m-%d"),
        end=end.strftime("%Y-%m-%d"),
        limit=config.LOOKBACK_BARS,
    ).df
    return bars


def get_current_position(symbol: str):
    try:
        position = api.get_position(symbol)
        return int(position.qty)
    except tradeapi.rest.APIError:
        return 0


def check_signal(symbol: str) -> str:
    bars = get_historical_bars(symbol)
    if bars.empty or len(bars) < config.RSI_PERIOD + 1:
        log.warning(f"{symbol}: Not enough data to calculate RSI")
        return "hold"

    rsi = calculate_rsi(bars["close"])
    current_rsi = rsi.iloc[-1]
    log.info(f"{symbol}: RSI = {current_rsi:.2f}")

    if current_rsi < config.RSI_OVERSOLD:
        return "buy"
    elif current_rsi > config.RSI_OVERBOUGHT:
        return "sell"
    return "hold"


def execute_trade(symbol: str, side: str):
    current_price = float(api.get_latest_trade(symbol).price)
    qty = max(1, int(config.POSITION_SIZE / current_price))
    position_qty = get_current_position(symbol)

    if side == "buy" and position_qty > 0:
        log.info(f"{symbol}: Already holding {position_qty} shares, skipping buy")
        return
    if side == "sell" and position_qty <= 0:
        log.info(f"{symbol}: No position to sell, skipping")
        return

    if side == "sell":
        qty = position_qty

    try:
        order = api.submit_order(
            symbol=symbol,
            qty=qty,
            side=side,
            type="market",
            time_in_force="day",
        )
        log.info(f"{symbol}: {side.upper()} order submitted — {qty} shares (order {order.id})")
    except tradeapi.rest.APIError as e:
        log.error(f"{symbol}: Order failed — {e}")


def check_market_open() -> bool:
    clock = api.get_clock()
    if not clock.is_open:
        next_open = clock.next_open.strftime("%Y-%m-%d %H:%M:%S %Z")
        log.info(f"Market is closed. Next open: {next_open}")
        return False
    return True


def run():
    log.info("=" * 50)
    log.info("RSI Trading Bot — Paper Trading Mode")
    log.info(f"Symbols: {', '.join(config.SYMBOLS)}")
    log.info(f"RSI Period: {config.RSI_PERIOD} | Oversold: {config.RSI_OVERSOLD} | Overbought: {config.RSI_OVERBOUGHT}")
    log.info(f"Position size: ${config.POSITION_SIZE}")
    log.info("=" * 50)

    account = api.get_account()
    log.info(f"Account equity: ${float(account.equity):,.2f} | Cash: ${float(account.cash):,.2f}")

    while True:
        try:
            if not check_market_open():
                log.info(f"Sleeping {config.LOOP_INTERVAL}s...")
                time.sleep(config.LOOP_INTERVAL)
                continue

            for symbol in config.SYMBOLS:
                signal = check_signal(symbol)
                if signal in ("buy", "sell"):
                    execute_trade(symbol, signal)

            log.info(f"Cycle complete. Sleeping {config.LOOP_INTERVAL}s...")
            time.sleep(config.LOOP_INTERVAL)

        except Exception as e:
            log.error(f"Error in main loop: {e}")
            time.sleep(config.LOOP_INTERVAL)


def shutdown(signum, frame):
    log.info("Shutting down gracefully...")
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    if not config.ALPACA_API_KEY or not config.ALPACA_SECRET_KEY:
        log.error("Missing API keys. Copy .env.example to .env and fill in your Alpaca keys.")
        sys.exit(1)

    run()
