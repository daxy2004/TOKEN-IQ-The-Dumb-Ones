"""
Meta Engine — Governs both Alpha & Omega bots from above.
5 meta-layers: Regime Detection, Volatility Adaptation,
Correlation Guard, Funding Rate Override, Capital Allocator.
"""

import indicators as ind


class MetaEngine:
    """
    Sits above both bots and manages:
    1. Market regime classification
    2. Volatility-adjusted sizing
    3. Correlation guard (block same-direction signals)
    4. Funding rate override
    5. Dynamic capital allocation
    """

    REGIME_TRENDING = "TRENDING"
    REGIME_RANGING = "RANGING"
    REGIME_VOLATILE = "VOLATILE"

    def __init__(self):
        self.regime = self.REGIME_RANGING
        self.adx_value: float = 0.0
        self.hurst_value: float = 0.5
        self.volatility_scalar: float = 1.0
        self.alpha_weight: float = 0.5
        self.omega_weight: float = 0.5
        self.correlation_blocked: bool = False
        self.funding_override: str | None = None
        self.base_atr: float = 0.0

    def update(self, candles: list[dict], funding_rate: float = 0.0):
        """Run all 5 meta-layers on current market data."""
        if len(candles) < 60:
            return

        closes = [float(c["close"]) for c in candles]

        # ── Layer 1: Regime Detection ─────────────────────────
        adx_vals, _, _ = ind.adx(candles)
        self.adx_value = adx_vals[-1] if adx_vals else 0
        self.hurst_value = ind.hurst_exponent(closes)
        atr_vals = ind.atr(candles)
        self.base_atr = atr_vals[-1] if atr_vals else 0

        # Classify regime
        if self.adx_value > 25 and self.hurst_value > 0.55:
            self.regime = self.REGIME_TRENDING
        elif self.adx_value < 20 and self.hurst_value < 0.45:
            self.regime = self.REGIME_RANGING
        else:
            # Check volatility
            recent_returns = []
            for i in range(1, min(20, len(closes))):
                ret = abs(closes[-i] - closes[-i - 1]) / closes[-i - 1]
                recent_returns.append(ret)
            avg_vol = sum(recent_returns) / len(recent_returns) if recent_returns else 0
            if avg_vol > 0.02:  # > 2% average per-bar move
                self.regime = self.REGIME_VOLATILE
            elif self.adx_value > 25:
                self.regime = self.REGIME_TRENDING
            else:
                self.regime = self.REGIME_RANGING

        # ── Layer 2: Volatility Adaptation ────────────────────
        # Scale position sizes inversely to ATR
        if self.base_atr > 0:
            # Normalize: if ATR is high, reduce size
            price = closes[-1]
            atr_pct = (self.base_atr / price) * 100 if price else 1
            # Default sizing at 0.5% ATR, scale down if higher
            self.volatility_scalar = max(0.25, min(1.0, 0.5 / max(atr_pct, 0.1)))
        else:
            self.volatility_scalar = 1.0

        # ── Layer 3: Funding Rate Override ────────────────────
        self.funding_override = None
        if abs(funding_rate) > 0.001:  # > 0.1% funding
            # Extreme positive → favor shorts, extreme negative → favor longs
            if funding_rate > 0.001:
                self.funding_override = "sell"
            elif funding_rate < -0.001:
                self.funding_override = "buy"

        # ── Layer 5: Capital Allocation ───────────────────────
        if self.regime == self.REGIME_TRENDING:
            self.alpha_weight = 0.70
            self.omega_weight = 0.30
        elif self.regime == self.REGIME_RANGING:
            self.alpha_weight = 0.30
            self.omega_weight = 0.70
        else:  # VOLATILE
            self.alpha_weight = 0.40
            self.omega_weight = 0.60

    def check_correlation_guard(self, alpha_action: str, omega_action: str) -> dict:
        """
        Layer 4: If both bots signal the same direction, block the weaker one.
        Returns dict with 'alpha_allowed', 'omega_allowed', 'reason'.
        """
        self.correlation_blocked = False

        if alpha_action == omega_action and alpha_action in ("buy", "sell"):
            self.correlation_blocked = True
            # In trending, Alpha is stronger; in ranging, Omega is stronger
            if self.regime == self.REGIME_TRENDING:
                return {
                    "alpha_allowed": True,
                    "omega_allowed": False,
                    "reason": f"Correlation guard: both {alpha_action} → Omega blocked (trending)"
                }
            else:
                return {
                    "alpha_allowed": False,
                    "omega_allowed": True,
                    "reason": f"Correlation guard: both {alpha_action} → Alpha blocked (ranging)"
                }

        return {"alpha_allowed": True, "omega_allowed": True, "reason": "No correlation conflict"}

    def get_state(self) -> dict:
        return {
            "regime": self.regime,
            "adx": round(self.adx_value, 2),
            "hurst": round(self.hurst_value, 4),
            "volatility_scalar": round(self.volatility_scalar, 3),
            "alpha_weight": self.alpha_weight,
            "omega_weight": self.omega_weight,
            "correlation_blocked": self.correlation_blocked,
            "funding_override": self.funding_override,
            "base_atr": round(self.base_atr, 2),
        }
