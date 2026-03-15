"""
Alpha Bot — Momentum Strategy (7-Layer Signal Stack)
Rides trending markets. ALL 7 layers must agree for a trade.
Only trades when ADX > 25 (trending market).
"""

import indicators as ind
import config
from strategies.base_strategy import BaseStrategy, Signal


class AlphaMomentum(BaseStrategy):
    """
    7-Layer Momentum Stack:
      1. EMA Stack (8/21/55) alignment
      2. VWAP confirmation
      3. MACD histogram accelerating
      4. Volume surge (> 1.5× average)
      5. Order book imbalance
      6. Supertrend direction
      7. ADX > 25 gate
    Exit: ATR trailing stop (2× ATR)
    """

    LAYER_NAMES = [
        "EMA Stack", "VWAP", "MACD Accel",
        "Volume Surge", "OB Imbalance", "Supertrend", "ADX Gate"
    ]

    def __init__(self):
        super().__init__("Alpha · Momentum")
        self.adx_threshold = 25
        self.layers: list[dict] = []

    def calculate_indicators(self, candles: list[dict],
                             orderbook: dict | None = None) -> dict:
        closes = [float(c["close"]) for c in candles]
        n = len(closes)

        ema8 = ind.ema(closes, 8)
        ema21 = ind.ema(closes, 21)
        ema55 = ind.ema(closes, 55)
        vwap_vals = ind.vwap(candles)
        macd_line, signal_line, histogram = ind.macd(closes)
        st_vals, st_dir = ind.supertrend(candles)
        adx_vals, plus_di, minus_di = ind.adx(candles)
        atr_vals = ind.atr(candles)
        vol_surge = ind.volume_surge(candles)

        # Order book imbalance
        bid_ratio, ask_ratio = 0.5, 0.5
        if orderbook:
            bid_ratio, ask_ratio = ind.orderbook_imbalance(orderbook)

        self.indicators = {
            "ema8": round(ema8[-1], 2) if ema8 else 0,
            "ema21": round(ema21[-1], 2) if ema21 else 0,
            "ema55": round(ema55[-1], 2) if ema55 else 0,
            "vwap": round(vwap_vals[-1], 2) if vwap_vals else 0,
            "macd": round(macd_line[-1], 2) if macd_line else 0,
            "macd_signal": round(signal_line[-1], 2) if signal_line else 0,
            "macd_hist": round(histogram[-1], 4) if histogram else 0,
            "macd_hist_prev": round(histogram[-2], 4) if len(histogram) > 1 else 0,
            "supertrend": round(st_vals[-1], 2) if st_vals else 0,
            "supertrend_dir": st_dir[-1] if st_dir else 0,
            "adx": round(adx_vals[-1], 2) if adx_vals else 0,
            "plus_di": round(plus_di[-1], 2) if plus_di else 0,
            "minus_di": round(minus_di[-1], 2) if minus_di else 0,
            "atr": round(atr_vals[-1], 2) if atr_vals else 0,
            "volume_surge": vol_surge,
            "bid_ratio": round(bid_ratio, 3),
            "ask_ratio": round(ask_ratio, 3),
            "price": closes[-1] if closes else 0,
        }
        return self.indicators

    def generate_signal(self, candles: list[dict],
                        orderbook: dict | None = None) -> Signal:
        if len(candles) < 60:
            self.last_signal = Signal(Signal.HOLD, 0, "Not enough data (need 60+)")
            return self.last_signal

        ind_data = self.calculate_indicators(candles, orderbook)
        price = ind_data["price"]

        # ── Evaluate 7 layers ─────────────────────────────────
        self.layers = []

        # Layer 1: EMA Stack alignment
        ema_bull = ind_data["ema8"] > ind_data["ema21"] > ind_data["ema55"]
        ema_bear = ind_data["ema8"] < ind_data["ema21"] < ind_data["ema55"]
        self.layers.append({
            "name": "EMA Stack",
            "bull": ema_bull, "bear": ema_bear,
            "detail": f"{ind_data['ema8']}/{ind_data['ema21']}/{ind_data['ema55']}"
        })

        # Layer 2: VWAP confirmation
        vwap_bull = price > ind_data["vwap"]
        vwap_bear = price < ind_data["vwap"]
        self.layers.append({
            "name": "VWAP",
            "bull": vwap_bull, "bear": vwap_bear,
            "detail": f"Price {'>' if vwap_bull else '<'} {ind_data['vwap']}"
        })

        # Layer 3: MACD histogram accelerating
        hist = ind_data["macd_hist"]
        hist_prev = ind_data["macd_hist_prev"]
        macd_bull = hist > 0 and hist > hist_prev
        macd_bear = hist < 0 and hist < hist_prev
        self.layers.append({
            "name": "MACD Accel",
            "bull": macd_bull, "bear": macd_bear,
            "detail": f"Hist: {hist:.4f} (prev: {hist_prev:.4f})"
        })

        # Layer 4: Volume surge
        vol_ok = ind_data["volume_surge"]
        self.layers.append({
            "name": "Volume Surge",
            "bull": vol_ok, "bear": vol_ok,
            "detail": f"Surge: {'YES' if vol_ok else 'NO'}"
        })

        # Layer 5: Order book imbalance
        ob_bull = ind_data["bid_ratio"] > 0.6
        ob_bear = ind_data["ask_ratio"] > 0.6
        self.layers.append({
            "name": "OB Imbalance",
            "bull": ob_bull, "bear": ob_bear,
            "detail": f"Bid: {ind_data['bid_ratio']:.1%} / Ask: {ind_data['ask_ratio']:.1%}"
        })

        # Layer 6: Supertrend
        st_bull = ind_data["supertrend_dir"] == 1
        st_bear = ind_data["supertrend_dir"] == -1
        self.layers.append({
            "name": "Supertrend",
            "bull": st_bull, "bear": st_bear,
            "detail": f"{'Bullish' if st_bull else 'Bearish'} @ {ind_data['supertrend']}"
        })

        # Layer 7: ADX gate (must be > 25)
        adx_ok = ind_data["adx"] > self.adx_threshold
        self.layers.append({
            "name": "ADX Gate",
            "bull": adx_ok, "bear": adx_ok,
            "detail": f"ADX: {ind_data['adx']:.1f} {'✓' if adx_ok else '✗'} (>{self.adx_threshold})"
        })

        # ── Aggregate ─────────────────────────────────────────
        active_bull = sum(1 for l in self.layers if l["bull"])
        active_bear = sum(1 for l in self.layers if l["bear"])

        required_layers = max(1, min(7, config.DEMO_MIN_LAYERS)) if config.DEMO_MODE else 7

        if active_bull >= required_layers and active_bull > active_bear:
            strength = active_bull / 7
            mode_prefix = "DEMO" if config.DEMO_MODE else "STRICT"
            signal = Signal(
                Signal.BUY,
                strength,
                f"{mode_prefix}: {active_bull}/7 layers BULLISH — ADX={ind_data['adx']:.1f}"
            )
        elif active_bear >= required_layers and active_bear > active_bull:
            strength = active_bear / 7
            mode_prefix = "DEMO" if config.DEMO_MODE else "STRICT"
            signal = Signal(
                Signal.SELL,
                strength,
                f"{mode_prefix}: {active_bear}/7 layers BEARISH — ADX={ind_data['adx']:.1f}"
            )
        else:
            signal = Signal(Signal.HOLD, 0,
                            f"Layers: {active_bull}/7 bull, {active_bear}/7 bear (need {required_layers})")

        self.last_signal = signal
        return signal

    def get_state(self) -> dict:
        base = super().get_state()
        base["layers"] = self.layers
        base["layer_names"] = self.LAYER_NAMES
        return base
