"""
Configuration for Delta Exchange Algorithmic Trading Bot
"""

import os

# ──────────────────────────────────────────────
# Delta Exchange API Credentials
# ──────────────────────────────────────────────
API_KEY = os.getenv("DELTA_API_KEY", "")
API_SECRET = os.getenv("DELTA_API_SECRET", "")
BASE_URL = "https://api.india.delta.exchange"
WS_URL = "wss://socket.india.delta.exchange"

# ──────────────────────────────────────────────
# Trading Parameters
# ──────────────────────────────────────────────
SYMBOL = "BTCUSD"
PRODUCT_ID = 27              # BTCUSD perpetual on India
ORDER_SIZE = 1               # contracts per order
LOOP_INTERVAL_SECONDS = 10   # main loop tick rate

# ──────────────────────────────────────────────
# RSI Mean Reversion Strategy
# ──────────────────────────────────────────────
RSI_PERIOD = 14
RSI_OVERSOLD = 30            # buy signal threshold
RSI_OVERBOUGHT = 70          # sell signal threshold
RSI_CANDLE_RESOLUTION = "5m"

# ──────────────────────────────────────────────
# EMA Crossover Strategy
# ──────────────────────────────────────────────
EMA_FAST_PERIOD = 9
EMA_SLOW_PERIOD = 21
EMA_CANDLE_RESOLUTION = "5m"

# ──────────────────────────────────────────────
# Risk Management
# ──────────────────────────────────────────────
MAX_POSITION_SIZE = 10       # max contracts open at once
MAX_OPEN_ORDERS = 5
STOP_LOSS_PCT = 2.0          # 2 % stop loss
TAKE_PROFIT_PCT = 4.0        # 4 % take profit
MAX_DRAWDOWN_PCT = 10.0      # halt if equity drops 10 %
RISK_PER_TRADE_PCT = 2.0     # risk 2 % of portfolio per trade

# ──────────────────────────────────────────────
# Strategy Trigger Mode
# ──────────────────────────────────────────────
# DEMO_MODE=True: fire when at least DEMO_MIN_LAYERS agree
# DEMO_MODE=False: require all 7 layers to agree
DEMO_MODE = True
DEMO_MIN_LAYERS = 2

# ──────────────────────────────────────────────
# Server / Dashboard
# ──────────────────────────────────────────────
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8000
