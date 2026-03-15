"""
RSI Mean Reversion Strategy
Buy when RSI drops below oversold threshold, sell when it rises above overbought.
"""

import config
from strategies.base_strategy import BaseStrategy, Signal


class RSIMeanReversion(BaseStrategy):
    """
    Relative Strength Index (RSI) based mean-reversion strategy.
    - RSI < oversold  → BUY  (price likely to bounce up)
    - RSI > overbought → SELL (price likely to pull back)
    """

    def __init__(self):
        super().__init__("RSI Mean Reversion")
        self.period = config.RSI_PERIOD
        self.oversold = config.RSI_OVERSOLD
        self.overbought = config.RSI_OVERBOUGHT

    # ── helpers ───────────────────────────────────────────────

    @staticmethod
    def _compute_rsi(closes: list[float], period: int = 14) -> list[float]:
        """Return a list of RSI values (one per candle, NaN until enough data)."""
        rsi_values: list[float] = []
        if len(closes) < period + 1:
            return [50.0] * len(closes)  # neutral when not enough data

        deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
        gains = [max(d, 0) for d in deltas]
        losses = [-min(d, 0) for d in deltas]

        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period

        # pad initial values
        rsi_values = [50.0] * period

        for i in range(period, len(deltas)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period

            if avg_loss == 0:
                rsi_values.append(100.0)
            else:
                rs = avg_gain / avg_loss
                rsi_values.append(100 - (100 / (1 + rs)))

        return rsi_values

    # ── interface ─────────────────────────────────────────────

    def calculate_indicators(self, candles: list[dict]) -> dict:
        closes = [float(c["close"]) for c in candles]
        rsi_series = self._compute_rsi(closes, self.period)
        current_rsi = rsi_series[-1] if rsi_series else 50.0

        self.indicators = {
            "rsi": round(current_rsi, 2),
            "rsi_series": [round(r, 2) for r in rsi_series[-20:]],
            "period": self.period,
            "oversold": self.oversold,
            "overbought": self.overbought,
        }
        return self.indicators

    def generate_signal(self, candles: list[dict]) -> Signal:
        ind = self.calculate_indicators(candles)
        rsi = ind["rsi"]

        if rsi < self.oversold:
            strength = (self.oversold - rsi) / self.oversold
            signal = Signal(Signal.BUY, strength,
                            f"RSI={rsi} < {self.oversold} → oversold, buy signal")
        elif rsi > self.overbought:
            strength = (rsi - self.overbought) / (100 - self.overbought)
            signal = Signal(Signal.SELL, strength,
                            f"RSI={rsi} > {self.overbought} → overbought, sell signal")
        else:
            signal = Signal(Signal.HOLD, 0.0,
                            f"RSI={rsi} — neutral zone")

        self.last_signal = signal
        return signal
