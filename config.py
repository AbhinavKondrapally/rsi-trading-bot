import os
from dotenv import load_dotenv

load_dotenv()

# Alpaca API
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY")
BASE_URL = "https://paper-api.alpaca.markets"

# RSI parameters
RSI_PERIOD = 14
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

# Trading parameters
SYMBOLS = [
    "GCT", "VOO", "MSFT", "ACHR", "SOFI", "QBTS", "BBAI", "AMZN",
    "SPY", "PLTR", "SOUN", "GOOGL", "RR", "INTC", "IONQ", "IREN",
    "PANW", "OKLO", "QS", "SHOP", "TSM", "UNH", "DDOG", "IBIT",
    "RIVN", "TSLA", "NKE", "MU", "AMD", "RDDT", "NVDA", "BLK",
    "VTI", "META", "GOOG", "NFLX", "AAPL", "GUSH", "SBUX", "UCO",
    "PATH", "CPNG", "JETS", "GPRO", "ETON", "OPK",
]
POSITION_SIZE = 1000  # dollars per trade
BAR_TIMEFRAME = "5Min"
LOOKBACK_BARS = 50  # number of bars to fetch for RSI calculation
LOOP_INTERVAL = 60  # seconds between each check cycle
