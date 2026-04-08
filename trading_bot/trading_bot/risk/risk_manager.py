"""
Risk Manager

Enforces position sizing, stop-losses, daily loss limits,
max drawdown protection, and portfolio-level risk controls.
"""

import logging
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class PositionSize:
    symbol: str
    qty: float
    dollar_amount: float
    risk_amount: float
    stop_loss: float
    take_profit: float


class RiskManager:
    """Manages all risk controls for the trading bot."""

    def __init__(self, config: dict):
        self.config = config
        risk = config.get("risk", {})

        self.max_position_pct = risk.get("max_position_pct", 0.08)
        self.max_risk_pct = risk.get("max_portfolio_risk_pct", 0.025)
        self.max_positions = risk.get("max_concurrent_positions", 10)
        self.max_daily_loss_pct = risk.get("max_daily_loss_pct", 0.05)
        self.max_drawdown_pct = risk.get("max_drawdown_pct", 0.15)

        # Tracking
        self.daily_pnl = 0.0
        self.peak_equity = 0.0
        self.current_equity = 0.0
        self.trade_log: list[dict] = []
        self._trading_halted = False
        self._halt_reason = ""

    def update_equity(self, equity: float) -> None:
        """Update current equity and track peak for drawdown."""
        self.current_equity = equity
        if equity > self.peak_equity:
            self.peak_equity = equity

    def is_trading_allowed(self, current_positions: int) -> tuple[bool, str]:
        """Check if trading is currently allowed."""
        if self._trading_halted:
            return False, f"Trading halted: {self._halt_reason}"

        # Daily loss check
        if self.current_equity > 0:
            daily_loss_pct = abs(self.daily_pnl) / self.current_equity
            if self.daily_pnl < 0 and daily_loss_pct >= self.max_daily_loss_pct:
                self._trading_halted = True
                self._halt_reason = (
                    f"Daily loss limit reached ({daily_loss_pct:.1%})"
                )
                logger.warning("RISK: %s", self._halt_reason)
                return False, self._halt_reason

        # Max drawdown check
        if self.peak_equity > 0:
            drawdown = (self.peak_equity - self.current_equity) / self.peak_equity
            if drawdown >= self.max_drawdown_pct:
                self._trading_halted = True
                self._halt_reason = f"Max drawdown reached ({drawdown:.1%})"
                logger.warning("RISK: %s", self._halt_reason)
                return False, self._halt_reason

        # Max positions check
        if current_positions >= self.max_positions:
            return False, f"Max positions reached ({current_positions}/{self.max_positions})"

        return True, "OK"

    def calculate_position_size(
        self,
        symbol: str,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        portfolio_value: float,
    ) -> PositionSize | None:
        """
        Calculate optimal position size based on risk parameters.

        Uses the risk-per-trade method:
        - Risk amount = portfolio_value * max_risk_pct
        - Position size = risk_amount / (entry_price - stop_loss)
        - Capped at max_position_pct of portfolio
        """
        if entry_price <= 0 or stop_loss <= 0:
            logger.error("Invalid prices for %s: entry=%.2f, sl=%.2f", symbol, entry_price, stop_loss)
            return None

        # Max dollar amount per position
        max_position_dollars = portfolio_value * self.max_position_pct

        # Risk per share
        risk_per_share = abs(entry_price - stop_loss)
        if risk_per_share < 0.01:
            logger.warning("Stop loss too close for %s, skipping", symbol)
            return None

        # Risk-based position size
        risk_amount = portfolio_value * self.max_risk_pct
        qty_by_risk = risk_amount / risk_per_share

        # Cap by max position size
        qty_by_position = max_position_dollars / entry_price

        # Take the smaller of the two
        qty = min(qty_by_risk, qty_by_position)

        # Floor to reasonable quantity
        if entry_price > 100:
            qty = int(qty)  # whole shares for expensive stocks
        else:
            qty = round(qty, 2)  # allow fractional for cheaper

        if qty <= 0:
            logger.info("Position size too small for %s, skipping", symbol)
            return None

        dollar_amount = qty * entry_price
        actual_risk = qty * risk_per_share

        logger.info(
            "Position size for %s: %.2f shares ($%.2f), risk $%.2f (%.1f%%)",
            symbol,
            qty,
            dollar_amount,
            actual_risk,
            actual_risk / portfolio_value * 100,
        )

        return PositionSize(
            symbol=symbol,
            qty=qty,
            dollar_amount=dollar_amount,
            risk_amount=actual_risk,
            stop_loss=stop_loss,
            take_profit=take_profit,
        )

    def should_exit_position(
        self,
        symbol: str,
        entry_price: float,
        current_price: float,
        stop_loss: float,
        take_profit: float,
        trailing_pct: float | None = None,
        highest_since_entry: float | None = None,
    ) -> tuple[bool, str]:
        """Check if a position should be exited."""
        # Stop loss hit
        if current_price <= stop_loss:
            return True, f"Stop loss hit (${stop_loss:.2f})"

        # Take profit hit
        if current_price >= take_profit:
            return True, f"Take profit hit (${take_profit:.2f})"

        # Trailing stop
        if trailing_pct and highest_since_entry:
            trailing_stop = highest_since_entry * (1 - trailing_pct)
            if current_price <= trailing_stop:
                return True, f"Trailing stop hit (${trailing_stop:.2f})"

        return False, ""

    def log_trade(self, trade: dict) -> None:
        """Log a completed trade."""
        trade["timestamp"] = datetime.now().isoformat()
        self.trade_log.append(trade)

        pnl = trade.get("pnl", 0)
        self.daily_pnl += pnl

        logger.info(
            "Trade logged: %s %s %.2f @ $%.2f -> $%.2f (PnL: $%.2f)",
            trade.get("side", ""),
            trade.get("symbol", ""),
            trade.get("qty", 0),
            trade.get("entry_price", 0),
            trade.get("exit_price", 0),
            pnl,
        )

    def reset_daily(self) -> None:
        """Reset daily counters (call at market open)."""
        self.daily_pnl = 0.0
        self._trading_halted = False
        self._halt_reason = ""
        logger.info("Daily risk counters reset")

    def get_stats(self) -> dict:
        """Get risk management statistics."""
        if not self.trade_log:
            return {"total_trades": 0}

        pnls = [t.get("pnl", 0) for t in self.trade_log]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]

        drawdown = 0.0
        if self.peak_equity > 0:
            drawdown = (self.peak_equity - self.current_equity) / self.peak_equity

        return {
            "total_trades": len(self.trade_log),
            "winning_trades": len(wins),
            "losing_trades": len(losses),
            "win_rate": len(wins) / len(pnls) * 100 if pnls else 0,
            "total_pnl": sum(pnls),
            "avg_win": sum(wins) / len(wins) if wins else 0,
            "avg_loss": sum(losses) / len(losses) if losses else 0,
            "profit_factor": (
                abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else float("inf")
            ),
            "current_drawdown": drawdown * 100,
            "max_drawdown_limit": self.max_drawdown_pct * 100,
            "daily_pnl": self.daily_pnl,
            "trading_halted": self._trading_halted,
        }
