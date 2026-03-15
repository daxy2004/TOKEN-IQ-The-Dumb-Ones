"""
Abstract base class for all trading strategies.
"""

from abc import ABC, abstractmethod


class Signal:
    """Represents a trading signal."""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"

    def __init__(self, action: str, strength: float = 0.0, reason: str = ""):
        self.action = action      # buy / sell / hold
        self.strength = strength  # 0.0 – 1.0 confidence
        self.reason = reason

    def to_dict(self) -> dict:
        return {
            "action": self.action,
            "strength": round(self.strength, 4),
            "reason": self.reason,
        }


class BaseStrategy(ABC):
    """Every strategy must implement these methods."""

    def __init__(self, name: str):
        self.name = name
        self.last_signal: Signal | None = None
        self.indicators: dict = {}

    @abstractmethod
    def calculate_indicators(self, candles: list[dict]) -> dict:
        """Compute indicators from OHLC candles. Return indicator dict."""
        ...

    @abstractmethod
    def generate_signal(self, candles: list[dict]) -> Signal:
        """Analyse candles and return a Signal (BUY / SELL / HOLD)."""
        ...

    def get_state(self) -> dict:
        """Return serialisable state for the dashboard."""
        return {
            "name": self.name,
            "indicators": self.indicators,
            "last_signal": self.last_signal.to_dict() if self.last_signal else None,
        }
