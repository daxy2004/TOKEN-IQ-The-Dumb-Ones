"""
Omega Bot — Reversal Strategy (7-Layer Signal Stack)
Fades extremes in ranging markets. ALL 7 layers must agree.
Only trades when ADX < 25 (ranging / mean-reverting market).
"""

import indicators as ind
import config
from strategies.base_strategy import BaseStrategy, Signal


class OmegaReversal(BaseStrategy):
    """
    7-Layer Reversal Stack:
      1. Bollinger Band touch (price at extremes)
      2. RSI divergence (price vs momentum disagreement)
      3. Stochastic cross from extreme zone
      4. Hurst exponent < 0.5 (mean-reverting regime)
      5. Z-score statistical extreme (|Z| > 2)
      6. OBV divergence (volume vs price disagreement)
      7. ADX < 25 gate (ranging market only)
    Exit: CVaR stop + mean-reversion target (middle Bollinger band)
    """

    LAYER_NAMES = [
        "Bollinger", "RSI Diverg", "Stochastic",
        "Hurst Exp", "Z-Score", "OBV Diverg", "ADX Gate"
    ]

    def __init__(self):
        super().__init__("Omega · Reversal")
        self.adx_threshold = 25
        self.layers: list[dict] = []

    def calculate_indicators(self, candles: list[dict]) -> dict:
        closes = [float(c["close"]) for c in candles]
        n = len(closes)

        bb_upper, bb_mid, bb_lower = ind.bollinger_bands(closes)
        rsi_vals = ind.rsi(closes)
        rsi_div = ind.rsi_divergence(closes, rsi_vals)
        k_vals, d_vals = ind.stochastic(candles)
        hurst = ind.hurst_exponent(closes)
        z_vals = ind.z_score(closes)
        obv_vals = ind.obv(candles)
        obv_div = ind.obv_divergence(closes, obv_vals)
        adx_vals, _, _ = ind.adx(candles)
        atr_vals = ind.atr(candles)

        # Compute recent returns for CVaR
        returns = []
        for i in range(1, min(50, n)):
            ret = (closes[-i] - closes[-i - 1]) / closes[-i - 1] if closes[-i - 1] else 0
            returns.append(ret)
        cvar_val = ind.cvar(returns) if returns else 0.02

        self.indicators = {
            "bb_upper": round(bb_upper[-1], 2) if bb_upper else 0,
            "bb_mid": round(bb_mid[-1], 2) if bb_mid else 0,
            "bb_lower": round(bb_lower[-1], 2) if bb_lower else 0,
            "rsi": round(rsi_vals[-1], 2) if rsi_vals else 50,
            "rsi_divergence": rsi_div,
            "stoch_k": round(k_vals[-1], 2) if k_vals else 50,
            "stoch_d": round(d_vals[-1], 2) if d_vals else 50,
            "stoch_k_prev": round(k_vals[-2], 2) if len(k_vals) > 1 else 50,
            "stoch_d_prev": round(d_vals[-2], 2) if len(d_vals) > 1 else 50,
            "hurst": round(hurst, 4),
            "z_score": round(z_vals[-1], 4) if z_vals else 0,
            "obv_divergence": obv_div,
            "adx": round(adx_vals[-1], 2) if adx_vals else 0,
            "atr": round(atr_vals[-1], 2) if atr_vals else 0,
            "cvar": round(cvar_val, 6),
            "price": closes[-1] if closes else 0,
        }
        return self.indicators

    def generate_signal(self, candles: list[dict],
                        orderbook: dict | None = None) -> Signal:
        if len(candles) < 60:
            self.last_signal = Signal(Signal.HOLD, 0, "Not enough data (need 60+)")
            return self.last_signal

        ind_data = self.calculate_indicators(candles)
        price = ind_data["price"]

        # ── Evaluate 7 layers ─────────────────────────────────
        self.layers = []

        # Layer 1: Bollinger Band touch
        bb_bull = price <= ind_data["bb_lower"] and ind_data["bb_lower"] > 0
        bb_bear = price >= ind_data["bb_upper"] and ind_data["bb_upper"] > 0
        self.layers.append({
            "name": "Bollinger",
            "bull": bb_bull, "bear": bb_bear,
            "detail": f"L:{ind_data['bb_lower']} | P:{price} | U:{ind_data['bb_upper']}"
        })

        # Layer 2: RSI divergence
        rsi_div = ind_data["rsi_divergence"]
        rsi_bull = rsi_div == 1
        rsi_bear = rsi_div == -1
        self.layers.append({
            "name": "RSI Diverg",
            "bull": rsi_bull, "bear": rsi_bear,
            "detail": f"RSI={ind_data['rsi']} Div={'Bull' if rsi_bull else 'Bear' if rsi_bear else 'None'}"
        })

        # Layer 3: Stochastic cross from extreme
        k, d = ind_data["stoch_k"], ind_data["stoch_d"]
        kp, dp = ind_data["stoch_k_prev"], ind_data["stoch_d_prev"]
        stoch_bull = kp < dp and k > d and k < 30  # cross up from oversold
        stoch_bear = kp > dp and k < d and k > 70  # cross down from overbought
        self.layers.append({
            "name": "Stochastic",
            "bull": stoch_bull, "bear": stoch_bear,
            "detail": f"%K={k:.1f} %D={d:.1f}"
        })

        # Layer 4: Hurst exponent < 0.5 (mean-reverting)
        hurst_ok = ind_data["hurst"] < 0.5
        self.layers.append({
            "name": "Hurst Exp",
            "bull": hurst_ok, "bear": hurst_ok,
            "detail": f"H={ind_data['hurst']:.3f} {'✓ MR' if hurst_ok else '✗ Trend'}"
        })

        # Layer 5: Z-score extreme
        z = ind_data["z_score"]
        z_bull = z < -2.0
        z_bear = z > 2.0
        self.layers.append({
            "name": "Z-Score",
            "bull": z_bull, "bear": z_bear,
            "detail": f"Z={z:.2f}"
        })

        # Layer 6: OBV divergence
        obv_d = ind_data["obv_divergence"]
        obv_bull = obv_d == 1
        obv_bear = obv_d == -1
        self.layers.append({
            "name": "OBV Diverg",
            "bull": obv_bull, "bear": obv_bear,
            "detail": f"{'Bullish' if obv_bull else 'Bearish' if obv_bear else 'None'}"
        })

        # Layer 7: ADX < 25 gate (ranging only)
        adx_ok = ind_data["adx"] < self.adx_threshold
        self.layers.append({
            "name": "ADX Gate",
            "bull": adx_ok, "bear": adx_ok,
            "detail": f"ADX={ind_data['adx']:.1f} {'✓' if adx_ok else '✗'} (<{self.adx_threshold})"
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
                f"{mode_prefix}: {active_bull}/7 layers OVERSOLD — CVaR: {ind_data['cvar']:.4f}"
            )
        elif active_bear >= required_layers and active_bear > active_bull:
            strength = active_bear / 7
            mode_prefix = "DEMO" if config.DEMO_MODE else "STRICT"
            signal = Signal(
                Signal.SELL,
                strength,
                f"{mode_prefix}: {active_bear}/7 layers OVERBOUGHT — CVaR: {ind_data['cvar']:.4f}"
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
