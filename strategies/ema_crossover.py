"""
EMA Crossover / Momentum Strategy
Buy when fast EMA crosses above slow EMA, sell on the opposite cross.
"""

import config
from strategies.base_strategy import BaseStrategy, Signal


class EMACrossover(BaseStrategy):
    """
    Exponential Moving Average crossover strategy.
    - Fast EMA crosses ABOVE slow EMA → BUY  (bullish momentum)
    - Fast EMA crosses BELOW slow EMA → SELL (bearish momentum)
    """

    def __init__(self):
        super().__init__("EMA Crossover")
        self.fast_period = config.EMA_FAST_PERIOD
        self.slow_period = config.EMA_SLOW_PERIOD

    # ── helpers ───────────────────────────────────────────────

    @staticmethod
    def _compute_ema(values: list[float], period: int) -> list[float]:
        """Compute EMA series from a list of values."""
        if not values:
            return []
        k = 2 / (period + 1)
        ema_series = [values[0]]
        for v in values[1:]:
            ema_series.append(v * k + ema_series[-1] * (1 - k))
        return ema_series

    # ── interface ─────────────────────────────────────────────

    def calculate_indicators(self, candles: list[dict]) -> dict:
        closes = [float(c["close"]) for c in candles]
        fast_ema = self._compute_ema(closes, self.fast_period)
        slow_ema = self._compute_ema(closes, self.slow_period)

        self.indicators = {
            "fast_ema": round(fast_ema[-1], 2) if fast_ema else 0,
            "slow_ema": round(slow_ema[-1], 2) if slow_ema else 0,
            "fast_ema_series": [round(v, 2) for v in fast_ema[-20:]],
            "slow_ema_series": [round(v, 2) for v in slow_ema[-20:]],
            "fast_period": self.fast_period,
            "slow_period": self.slow_period,
        }
        return self.indicators

    def generate_signal(self, candles: list[dict]) -> Signal:
        if len(candles) < self.slow_period + 2:
            self.last_signal = Signal(Signal.HOLD, 0.0, "Not enough data")
            return self.last_signal

        ind = self.calculate_indicators(candles)
        closes = [float(c["close"]) for c in candles]
        fast = self._compute_ema(closes, self.fast_period)
        slow = self._compute_ema(closes, self.slow_period)

        # Check for crossover in the last two periods
        prev_diff = fast[-2] - slow[-2]
        curr_diff = fast[-1] - slow[-1]

        if prev_diff <= 0 and curr_diff > 0:
            # Bullish crossover
            strength = min(abs(curr_diff) / slow[-1] * 100, 1.0)
            signal = Signal(
                Signal.BUY, strength,
                f"EMA{self.fast_period}({ind['fast_ema']}) crossed above "
                f"EMA{self.slow_period}({ind['slow_ema']}) → bullish"
            )
        elif prev_diff >= 0 and curr_diff < 0:
            # Bearish crossover
            strength = min(abs(curr_diff) / slow[-1] * 100, 1.0)
            signal = Signal(
                Signal.SELL, strength,
                f"EMA{self.fast_period}({ind['fast_ema']}) crossed below "
                f"EMA{self.slow_period}({ind['slow_ema']}) → bearish"
            )
        else:
            trend = "bullish" if curr_diff > 0 else "bearish"
            signal = Signal(
                Signal.HOLD, 0.0,
                f"No crossover — trend is {trend} "
                f"(fast={ind['fast_ema']}, slow={ind['slow_ema']})"
            )

        self.last_signal = signal
        return signal
