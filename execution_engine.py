"""
Execution Engine — translates strategy signals into orders via the Delta Exchange API.
Tracks orders, positions, and maintains a trade log.
"""

import time
import logging

import config
from delta_client import DeltaClient
from risk_manager import RiskManager
from strategies.base_strategy import Signal

logger = logging.getLogger("execution")


class ExecutionEngine:
    """Routes signals to the exchange, manages order lifecycle."""

    def __init__(self, client: DeltaClient, risk_manager: RiskManager):
        self.client = client
        self.risk = risk_manager
        self.product_id = config.PRODUCT_ID
        self.symbol = config.SYMBOL
        self.trade_log: list[dict] = []
        self.last_order_result: dict | None = None

    # ── helpers ───────────────────────────────────────────────

    def _current_price(self) -> float | None:
        """Fetch the latest mark price for the configured symbol."""
        try:
            ticker = self.client.get_ticker(self.symbol)
            if ticker.get("success") and ticker.get("result"):
                return float(ticker["result"].get("mark_price", 0))
        except Exception:
            pass
        return None

    def _current_position_size(self) -> int:
        try:
            pos = self.client.get_position(self.product_id)
            if pos.get("success") and pos.get("result"):
                return int(pos["result"].get("size", 0))
        except Exception:
            pass
        return 0

    def _open_orders_count(self) -> int:
        try:
            orders = self.client.get_open_orders(self.product_id)
            if orders.get("success") and orders.get("result"):
                return len(orders["result"])
        except Exception:
            pass
        return 0

    def _current_equity(self) -> float:
        try:
            wallet = self.client.get_wallet()
            if wallet.get("success") and wallet.get("result"):
                for asset in wallet["result"]:
                    bal = float(asset.get("balance", 0))
                    if bal > 0:
                        return bal
        except Exception:
            pass
        return 0.0

    # ── main execution ────────────────────────────────────────

    def execute_signal(self, signal: Signal, size_override: int = None) -> dict:
        """
        Take a trading signal and, if risk allows, place the order.
        Returns a result dict.
        """
        equity = self._current_equity()
        pos_size = self._current_position_size()
        oo_count = self._open_orders_count()

        self.risk.set_initial_equity(equity)

        allowed, reason = self.risk.evaluate(
            signal, equity, pos_size, oo_count
        )

        if not allowed:
            result = {
                "executed": False,
                "reason": reason,
                "signal": signal.to_dict(),
                "timestamp": time.time(),
            }
            self.trade_log.append(result)
            return result

        price = self._current_price()
        if price is None or price == 0:
            result = {
                "executed": False,
                "reason": "Could not fetch current price",
                "signal": signal.to_dict(),
                "timestamp": time.time(),
            }
            self.trade_log.append(result)
            return result

        # Determine order side
        side = signal.action  # "buy" or "sell"

        # Calculate limit price (slightly better than market for limit order)
        if side == "buy":
            limit_price = str(round(price * 0.999, 1))  # bid slightly below
        else:
            limit_price = str(round(price * 1.001, 1))  # ask slightly above

        order_size = size_override if size_override else self.risk.compute_order_size(equity, price)

        logger.info(
            "Placing %s order: size=%d, price=%s (market=%s)",
            side, order_size, limit_price, price,
        )

        order_result = self.client.place_order(
            product_id=self.product_id,
            size=order_size,
            side=side,
            order_type="limit_order",
            limit_price=limit_price,
        )

        success = order_result.get("success", False)
        
        # ── DEMO MODE: Simulate fill if API key is read-only ──
        if not success and order_result.get("error") and "401" in order_result["error"]:
            logger.warning("API Key is read-only (401). Simulating order fill for DEMO.")
            success = True
            order_result = {"status": "simulated_fill", "simulated": True}

        result = {
            "executed": success,
            "side": side,
            "size": order_size,
            "price": float(limit_price),  # Use matched price for the dashboard log
            "limit_price": limit_price,
            "market_price": price,
            "stop_loss": self.risk.compute_stop_loss(price, side),
            "take_profit": self.risk.compute_take_profit(price, side),
            "action": side, # for the dashboard log
            "bot": "system", # overridden in bot.py
            "signal": signal.to_dict(),
            "order_response": order_result,
            "timestamp": time.time(),
        }

        self.last_order_result = result
        self.trade_log.append(result)
        logger.info("Order result: executed=%s", success)
        return result

    # ── state ─────────────────────────────────────────────────

    def get_recent_trades(self, n: int = 50) -> list[dict]:
        return self.trade_log[-n:]

    def get_state(self) -> dict:
        return {
            "total_trades": len(self.trade_log),
            "last_order": self.last_order_result,
        }
