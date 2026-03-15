"""
Risk Manager — enforces position limits, stop-loss, take-profit, and drawdown protection.
"""

import config
from strategies.base_strategy import Signal


class RiskManager:
    """
    Guards the bot against excessive risk.
    Checks every signal before it reaches the execution engine.
    """

    def __init__(self):
        self.max_position_size = config.MAX_POSITION_SIZE
        self.max_open_orders = config.MAX_OPEN_ORDERS
        self.stop_loss_pct = config.STOP_LOSS_PCT
        self.take_profit_pct = config.TAKE_PROFIT_PCT
        self.max_drawdown_pct = config.MAX_DRAWDOWN_PCT
        self.risk_per_trade_pct = config.RISK_PER_TRADE_PCT

        self.initial_equity: float | None = None
        self.halted = False
        self.halt_reason = ""
        self.trade_log: list[dict] = []

    # ── Core checks ───────────────────────────────────────────

    def set_initial_equity(self, equity: float):
        if self.initial_equity is None:
            self.initial_equity = equity

    def check_drawdown(self, current_equity: float) -> bool:
        """Return True if drawdown limit breached → trading should stop."""
        if self.initial_equity is None or self.initial_equity == 0:
            return False
        drawdown = ((self.initial_equity - current_equity) /
                    self.initial_equity) * 100
        if drawdown >= self.max_drawdown_pct:
            self.halted = True
            self.halt_reason = (
                f"Max drawdown breached: {drawdown:.2f}% >= "
                f"{self.max_drawdown_pct}%"
            )
            return True
        return False

    def check_position_limit(self, current_size: int) -> bool:
        """Return True if position limit NOT breached (safe to trade)."""
        return abs(current_size) < self.max_position_size

    def check_open_orders_limit(self, open_orders_count: int) -> bool:
        """Return True if open-orders limit NOT breached."""
        return open_orders_count < self.max_open_orders

    def compute_order_size(self, equity: float, price: float) -> int:
        """Compute order size based on risk-per-trade percentage."""
        risk_amount = equity * (self.risk_per_trade_pct / 100)
        stop_distance = price * (self.stop_loss_pct / 100)
        if stop_distance == 0:
            return config.ORDER_SIZE
        size = int(risk_amount / stop_distance)
        return max(1, min(size, self.max_position_size))

    def compute_stop_loss(self, entry_price: float, side: str) -> float:
        """Return stop-loss price."""
        if side == "buy":
            return entry_price * (1 - self.stop_loss_pct / 100)
        return entry_price * (1 + self.stop_loss_pct / 100)

    def compute_take_profit(self, entry_price: float, side: str) -> float:
        """Return take-profit price."""
        if side == "buy":
            return entry_price * (1 + self.take_profit_pct / 100)
        return entry_price * (1 - self.take_profit_pct / 100)

    # ── Gate: should we allow this signal through? ────────────

    def evaluate(self, signal: Signal, current_equity: float,
                 current_position_size: int,
                 open_orders_count: int) -> tuple[bool, str]:
        """
        Returns (allowed: bool, reason: str).
        """
        if self.halted:
            return False, f"Trading halted: {self.halt_reason}"

        if self.check_drawdown(current_equity):
            return False, self.halt_reason

        if signal.action == Signal.HOLD:
            return False, "Signal is HOLD — no action"

        if not self.check_position_limit(current_position_size):
            return False, (
                f"Position limit reached: {current_position_size} >= "
                f"{self.max_position_size}"
            )

        if not self.check_open_orders_limit(open_orders_count):
            return False, (
                f"Open-orders limit reached: {open_orders_count} >= "
                f"{self.max_open_orders}"
            )

        return True, "Risk check passed"

    # ── State for dashboard ───────────────────────────────────

    def get_state(self) -> dict:
        drawdown = 0.0
        if self.initial_equity and self.initial_equity > 0:
            drawdown = 0.0  # will be updated externally
        return {
            "halted": self.halted,
            "halt_reason": self.halt_reason,
            "max_position_size": self.max_position_size,
            "max_open_orders": self.max_open_orders,
            "stop_loss_pct": self.stop_loss_pct,
            "take_profit_pct": self.take_profit_pct,
            "max_drawdown_pct": self.max_drawdown_pct,
            "risk_per_trade_pct": self.risk_per_trade_pct,
            "initial_equity": self.initial_equity,
        }
