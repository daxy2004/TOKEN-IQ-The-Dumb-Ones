"""
Technical Indicators Library
All pure-math indicator functions for Alpha & Omega bots.
"""

import math


# ═══════════════════════════════════════════════════════════════
#  TREND INDICATORS
# ═══════════════════════════════════════════════════════════════

def ema(values: list[float], period: int) -> list[float]:
    """Exponential Moving Average."""
    if not values:
        return []
    k = 2 / (period + 1)
    result = [values[0]]
    for v in values[1:]:
        result.append(v * k + result[-1] * (1 - k))
    return result


def vwap(candles: list[dict]) -> list[float]:
    """Volume-Weighted Average Price (cumulative)."""
    cum_tp_vol = 0.0
    cum_vol = 0.0
    result = []
    for c in candles:
        tp = (float(c["high"]) + float(c["low"]) + float(c["close"])) / 3
        vol = float(c.get("volume", 1))
        cum_tp_vol += tp * vol
        cum_vol += vol
        result.append(cum_tp_vol / cum_vol if cum_vol else tp)
    return result


def macd(closes: list[float], fast: int = 12, slow: int = 26, signal: int = 9):
    """MACD: returns (macd_line, signal_line, histogram)."""
    fast_ema = ema(closes, fast)
    slow_ema = ema(closes, slow)
    macd_line = [f - s for f, s in zip(fast_ema, slow_ema)]
    signal_line = ema(macd_line, signal)
    histogram = [m - s for m, s in zip(macd_line, signal_line)]
    return macd_line, signal_line, histogram


def supertrend(candles: list[dict], period: int = 10, multiplier: float = 3.0):
    """Supertrend indicator. Returns (supertrend_values, directions: 1=bull, -1=bear)."""
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    closes = [float(c["close"]) for c in candles]
    atr_vals = atr(candles, period)

    st = [0.0] * len(candles)
    direction = [1] * len(candles)
    upper_band = [0.0] * len(candles)
    lower_band = [0.0] * len(candles)

    for i in range(period, len(candles)):
        hl2 = (highs[i] + lows[i]) / 2
        upper_band[i] = hl2 + multiplier * atr_vals[i]
        lower_band[i] = hl2 - multiplier * atr_vals[i]

        if i > period:
            if closes[i - 1] > upper_band[i - 1]:
                lower_band[i] = max(lower_band[i], lower_band[i - 1])
            if closes[i - 1] < lower_band[i - 1]:
                upper_band[i] = min(upper_band[i], upper_band[i - 1])

            if st[i - 1] == upper_band[i - 1] and closes[i] <= upper_band[i]:
                st[i] = upper_band[i]
                direction[i] = -1
            elif st[i - 1] == upper_band[i - 1] and closes[i] > upper_band[i]:
                st[i] = lower_band[i]
                direction[i] = 1
            elif st[i - 1] == lower_band[i - 1] and closes[i] >= lower_band[i]:
                st[i] = lower_band[i]
                direction[i] = 1
            elif st[i - 1] == lower_band[i - 1] and closes[i] < lower_band[i]:
                st[i] = upper_band[i]
                direction[i] = -1
            else:
                st[i] = st[i - 1]
                direction[i] = direction[i - 1]
        else:
            st[i] = lower_band[i]
            direction[i] = 1

    return st, direction


def adx(candles: list[dict], period: int = 14):
    """ADX with +DI and -DI. Returns (adx_values, plus_di, minus_di)."""
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    closes = [float(c["close"]) for c in candles]
    n = len(candles)

    if n < period + 1:
        return [0.0] * n, [0.0] * n, [0.0] * n

    tr_list = [0.0]
    plus_dm = [0.0]
    minus_dm = [0.0]

    for i in range(1, n):
        h = highs[i] - highs[i - 1]
        l = lows[i - 1] - lows[i]
        plus_dm.append(max(h, 0) if h > l else 0)
        minus_dm.append(max(l, 0) if l > h else 0)
        tr_list.append(max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1])
        ))

    # Smooth using Wilder's method
    def wilder_smooth(data, p):
        smoothed = [0.0] * len(data)
        smoothed[p] = sum(data[1:p + 1])
        for i in range(p + 1, len(data)):
            smoothed[i] = smoothed[i - 1] - smoothed[i - 1] / p + data[i]
        return smoothed

    atr_s = wilder_smooth(tr_list, period)
    plus_dm_s = wilder_smooth(plus_dm, period)
    minus_dm_s = wilder_smooth(minus_dm, period)

    plus_di_arr = [0.0] * n
    minus_di_arr = [0.0] * n
    dx = [0.0] * n

    for i in range(period, n):
        if atr_s[i] != 0:
            plus_di_arr[i] = 100 * plus_dm_s[i] / atr_s[i]
            minus_di_arr[i] = 100 * minus_dm_s[i] / atr_s[i]
        di_sum = plus_di_arr[i] + minus_di_arr[i]
        dx[i] = 100 * abs(plus_di_arr[i] - minus_di_arr[i]) / di_sum if di_sum else 0

    adx_arr = [0.0] * n
    if n > 2 * period:
        adx_arr[2 * period] = sum(dx[period:2 * period + 1]) / (period + 1)
        for i in range(2 * period + 1, n):
            adx_arr[i] = (adx_arr[i - 1] * (period - 1) + dx[i]) / period

    return adx_arr, plus_di_arr, minus_di_arr


# ═══════════════════════════════════════════════════════════════
#  VOLATILITY INDICATORS
# ═══════════════════════════════════════════════════════════════

def atr(candles: list[dict], period: int = 14) -> list[float]:
    """Average True Range."""
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    closes = [float(c["close"]) for c in candles]
    n = len(candles)
    tr = [highs[0] - lows[0]]
    for i in range(1, n):
        tr.append(max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1])
        ))
    atr_vals = [0.0] * n
    if n >= period:
        atr_vals[period - 1] = sum(tr[:period]) / period
        for i in range(period, n):
            atr_vals[i] = (atr_vals[i - 1] * (period - 1) + tr[i]) / period
    return atr_vals


def bollinger_bands(closes: list[float], period: int = 20, std_dev: float = 2.0):
    """Bollinger Bands. Returns (upper, middle, lower)."""
    n = len(closes)
    upper = [0.0] * n
    middle = [0.0] * n
    lower = [0.0] * n

    for i in range(period - 1, n):
        window = closes[i - period + 1:i + 1]
        mean = sum(window) / period
        variance = sum((x - mean) ** 2 for x in window) / period
        std = math.sqrt(variance)
        middle[i] = mean
        upper[i] = mean + std_dev * std
        lower[i] = mean - std_dev * std

    return upper, middle, lower


def hurst_exponent(closes: list[float], max_lag: int = 20) -> float:
    """
    Hurst exponent via R/S analysis.
    H < 0.5 → mean-reverting, H = 0.5 → random walk, H > 0.5 → trending.
    """
    if len(closes) < max_lag + 10:
        return 0.5  # not enough data

    lags = range(2, min(max_lag + 1, len(closes) // 2))
    rs_values = []
    lag_values = []

    for lag in lags:
        rs_list = []
        for start in range(0, len(closes) - lag, lag):
            segment = closes[start:start + lag]
            if len(segment) < 2:
                continue
            returns = [segment[i] - segment[i - 1] for i in range(1, len(segment))]
            mean_ret = sum(returns) / len(returns) if returns else 0
            deviations = [r - mean_ret for r in returns]
            cum_dev = []
            s = 0
            for d in deviations:
                s += d
                cum_dev.append(s)
            if not cum_dev:
                continue
            r = max(cum_dev) - min(cum_dev)
            std = math.sqrt(sum(d ** 2 for d in deviations) / len(deviations)) if deviations else 1
            if std > 0:
                rs_list.append(r / std)
        if rs_list:
            rs_values.append(math.log(sum(rs_list) / len(rs_list)))
            lag_values.append(math.log(lag))

    if len(lag_values) < 2:
        return 0.5

    # Linear regression slope = Hurst exponent
    n = len(lag_values)
    sum_x = sum(lag_values)
    sum_y = sum(rs_values)
    sum_xy = sum(x * y for x, y in zip(lag_values, rs_values))
    sum_x2 = sum(x ** 2 for x in lag_values)
    denom = n * sum_x2 - sum_x ** 2
    if denom == 0:
        return 0.5
    return (n * sum_xy - sum_x * sum_y) / denom


# ═══════════════════════════════════════════════════════════════
#  MEAN REVERSION INDICATORS
# ═══════════════════════════════════════════════════════════════

def rsi(closes: list[float], period: int = 14) -> list[float]:
    """RSI using Wilder's smoothing."""
    n = len(closes)
    if n == 0:
        return []
    if n < period + 1:
        return [50.0] * n

    deltas = [closes[i] - closes[i - 1] for i in range(1, n)]
    gains = [max(d, 0) for d in deltas]
    losses = [-min(d, 0) for d in deltas]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    rsi_vals = [50.0] * n

    # First computable RSI aligns to closes[period].
    if avg_loss == 0:
        rsi_vals[period] = 100.0
    else:
        rs = avg_gain / avg_loss
        rsi_vals[period] = 100 - 100 / (1 + rs)

    for i in range(period, len(deltas)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rsi_vals[i + 1] = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi_vals[i + 1] = 100 - 100 / (1 + rs)

    return rsi_vals


def rsi_divergence(closes: list[float], rsi_vals: list[float], lookback: int = 10):
    """
    Detect RSI divergence.
    Returns: 1 = bullish divergence, -1 = bearish divergence, 0 = none
    """
    n = len(closes)
    if n < lookback + 2 or len(rsi_vals) < n:
        return 0

    recent = closes[-lookback:]
    recent_rsi = rsi_vals[-lookback:]

    # Bullish: price making lower lows, RSI making higher lows
    price_ll = recent[-1] < min(recent[:-1])
    rsi_hl = recent_rsi[-1] > min(recent_rsi[:-1])
    if price_ll and rsi_hl:
        return 1

    # Bearish: price making higher highs, RSI making lower highs
    price_hh = recent[-1] > max(recent[:-1])
    rsi_lh = recent_rsi[-1] < max(recent_rsi[:-1])
    if price_hh and rsi_lh:
        return -1

    return 0


def stochastic(candles: list[dict], k_period: int = 14, d_period: int = 3):
    """Stochastic %K and %D."""
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    closes = [float(c["close"]) for c in candles]
    n = len(candles)

    k_vals = [50.0] * n
    for i in range(k_period - 1, n):
        h = max(highs[i - k_period + 1:i + 1])
        l = min(lows[i - k_period + 1:i + 1])
        if h - l > 0:
            k_vals[i] = 100 * (closes[i] - l) / (h - l)
        else:
            k_vals[i] = 50.0

    # %D = SMA of %K
    d_vals = [50.0] * n
    for i in range(k_period + d_period - 2, n):
        d_vals[i] = sum(k_vals[i - d_period + 1:i + 1]) / d_period

    return k_vals, d_vals


def z_score(closes: list[float], period: int = 20) -> list[float]:
    """Z-score: how many std deviations from mean."""
    n = len(closes)
    z = [0.0] * n
    for i in range(period - 1, n):
        window = closes[i - period + 1:i + 1]
        mean = sum(window) / period
        variance = sum((x - mean) ** 2 for x in window) / period
        std = math.sqrt(variance) if variance > 0 else 1
        z[i] = (closes[i] - mean) / std
    return z


# ═══════════════════════════════════════════════════════════════
#  VOLUME INDICATORS
# ═══════════════════════════════════════════════════════════════

def obv(candles: list[dict]) -> list[float]:
    """On-Balance Volume."""
    closes = [float(c["close"]) for c in candles]
    volumes = [float(c.get("volume", 0)) for c in candles]
    obv_vals = [volumes[0]]
    for i in range(1, len(candles)):
        if closes[i] > closes[i - 1]:
            obv_vals.append(obv_vals[-1] + volumes[i])
        elif closes[i] < closes[i - 1]:
            obv_vals.append(obv_vals[-1] - volumes[i])
        else:
            obv_vals.append(obv_vals[-1])
    return obv_vals


def obv_divergence(closes: list[float], obv_vals: list[float], lookback: int = 10) -> int:
    """OBV divergence. 1=bullish, -1=bearish, 0=none."""
    n = len(closes)
    if n < lookback + 2 or len(obv_vals) < n:
        return 0

    recent_price = closes[-lookback:]
    recent_obv = obv_vals[-lookback:]

    # Bullish: price lower, OBV higher
    if recent_price[-1] < recent_price[0] and recent_obv[-1] > recent_obv[0]:
        return 1
    # Bearish: price higher, OBV lower
    if recent_price[-1] > recent_price[0] and recent_obv[-1] < recent_obv[0]:
        return -1
    return 0


def volume_surge(candles: list[dict], period: int = 20, threshold: float = 1.5) -> bool:
    """True if current volume > threshold × average volume."""
    if len(candles) < period + 1:
        return False
    volumes = [float(c.get("volume", 0)) for c in candles]
    avg_vol = sum(volumes[-period - 1:-1]) / period
    return volumes[-1] > threshold * avg_vol if avg_vol > 0 else False


def orderbook_imbalance(orderbook: dict) -> tuple[float, float]:
    """
    Compute bid/ask imbalance from L2 orderbook.
    Returns (bid_ratio, ask_ratio) each 0-1.
    """
    buy = orderbook.get("buy", [])
    sell = orderbook.get("sell", [])

    bid_depth = sum(float(o.get("size", 0)) for o in buy[:10])
    ask_depth = sum(float(o.get("size", 0)) for o in sell[:10])
    total = bid_depth + ask_depth

    if total == 0:
        return 0.5, 0.5
    return bid_depth / total, ask_depth / total


# ═══════════════════════════════════════════════════════════════
#  RISK MATH
# ═══════════════════════════════════════════════════════════════

def kelly_criterion(wins: int, losses: int, avg_win: float, avg_loss: float,
                    fraction: float = 0.25) -> float:
    """
    Kelly Criterion: f* = (W*R - L) / R
    Returns fraction of capital to risk (with fractional Kelly for safety).
    """
    total = wins + losses
    if total < 5 or avg_loss == 0:
        return 0.02  # default 2% until enough data

    win_rate = wins / total
    loss_rate = 1 - win_rate
    r = avg_win / avg_loss  # win/loss ratio

    kelly = (win_rate * r - loss_rate) / r
    kelly = max(0.005, min(kelly * fraction, 0.10))  # cap at 10%
    return kelly


def cvar(returns: list[float], confidence: float = 0.95) -> float:
    """
    Conditional Value at Risk (Expected Shortfall).
    Average loss in the worst (1-confidence) tail.
    """
    if len(returns) < 10:
        return 0.02  # default

    sorted_returns = sorted(returns)
    cutoff = int(len(sorted_returns) * (1 - confidence))
    if cutoff < 1:
        cutoff = 1
    tail = sorted_returns[:cutoff]
    return abs(sum(tail) / len(tail)) if tail else 0.02


def atr_trailing_stop(entry_price: float, highest_since_entry: float,
                      atr_value: float, multiplier: float = 2.0,
                      side: str = "buy") -> float:
    """ATR trailing stop price."""
    if side == "buy":
        return highest_since_entry - multiplier * atr_value
    else:
        return highest_since_entry + multiplier * atr_value
