"""Alpaca broker integration for stocks, ETFs, and crypto."""

import logging
from datetime import datetime
from enum import Enum

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import (
    GetOrdersRequest,
    LimitOrderRequest,
    MarketOrderRequest,
    StopLossRequest,
    TakeProfitRequest,
    TrailingStopOrderRequest,
)
from alpaca.trading.enums import OrderSide, OrderType, TimeInForce, QueryOrderStatus

logger = logging.getLogger(__name__)


class AssetType(Enum):
    STOCK = "stock"
    ETF = "etf"
    CRYPTO = "crypto"


class AlpacaBroker:
    """Handles all interactions with the Alpaca trading API."""

    def __init__(self, config: dict):
        self.config = config
        api_key = config["alpaca"]["api_key"]
        secret_key = config["alpaca"]["secret_key"]
        paper = config["trading"]["mode"] == "paper"

        self.client = TradingClient(api_key, secret_key, paper=paper)
        logger.info("Alpaca broker initialized (mode: %s)", config["trading"]["mode"])

    def get_account(self) -> dict:
        """Get account information."""
        account = self.client.get_account()
        return {
            "equity": float(account.equity),
            "cash": float(account.cash),
            "buying_power": float(account.buying_power),
            "portfolio_value": float(account.portfolio_value),
            "daily_pnl": float(account.equity) - float(account.last_equity),
            "daily_pnl_pct": (
                (float(account.equity) - float(account.last_equity))
                / float(account.last_equity)
                * 100
                if float(account.last_equity) > 0
                else 0
            ),
        }

    def get_positions(self) -> list[dict]:
        """Get all open positions."""
        positions = self.client.get_all_positions()
        return [
            {
                "symbol": p.symbol,
                "qty": float(p.qty),
                "side": p.side,
                "market_value": float(p.market_value),
                "avg_entry": float(p.avg_entry_price),
                "current_price": float(p.current_price),
                "unrealized_pnl": float(p.unrealized_pl),
                "unrealized_pnl_pct": float(p.unrealized_plpc) * 100,
            }
            for p in positions
        ]

    def get_position(self, symbol: str) -> dict | None:
        """Get a specific position."""
        try:
            p = self.client.get_open_position(symbol)
            return {
                "symbol": p.symbol,
                "qty": float(p.qty),
                "side": p.side,
                "market_value": float(p.market_value),
                "avg_entry": float(p.avg_entry_price),
                "current_price": float(p.current_price),
                "unrealized_pnl": float(p.unrealized_pl),
                "unrealized_pnl_pct": float(p.unrealized_plpc) * 100,
            }
        except Exception:
            return None

    def submit_market_order(
        self,
        symbol: str,
        qty: float,
        side: str,
        asset_type: AssetType = AssetType.STOCK,
    ) -> dict:
        """Submit a market order."""
        tif = TimeInForce.GTC if asset_type == AssetType.CRYPTO else TimeInForce.DAY
        order_side = OrderSide.BUY if side == "buy" else OrderSide.SELL

        request = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=tif,
        )

        order = self.client.submit_order(request)
        logger.info("Market %s order submitted: %s x%.2f", side, symbol, qty)
        return self._format_order(order)

    def submit_limit_order(
        self,
        symbol: str,
        qty: float,
        side: str,
        limit_price: float,
        asset_type: AssetType = AssetType.STOCK,
    ) -> dict:
        """Submit a limit order."""
        tif = TimeInForce.GTC if asset_type == AssetType.CRYPTO else TimeInForce.DAY
        order_side = OrderSide.BUY if side == "buy" else OrderSide.SELL

        request = LimitOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=tif,
            limit_price=limit_price,
        )

        order = self.client.submit_order(request)
        logger.info(
            "Limit %s order submitted: %s x%.2f @ $%.2f",
            side,
            symbol,
            qty,
            limit_price,
        )
        return self._format_order(order)

    def submit_bracket_order(
        self,
        symbol: str,
        qty: float,
        side: str,
        take_profit_price: float,
        stop_loss_price: float,
        asset_type: AssetType = AssetType.STOCK,
    ) -> dict:
        """Submit a bracket order with take-profit and stop-loss."""
        tif = TimeInForce.GTC if asset_type == AssetType.CRYPTO else TimeInForce.DAY
        order_side = OrderSide.BUY if side == "buy" else OrderSide.SELL

        request = MarketOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=tif,
            order_class="bracket",
            take_profit=TakeProfitRequest(limit_price=take_profit_price),
            stop_loss=StopLossRequest(stop_price=stop_loss_price),
        )

        order = self.client.submit_order(request)
        logger.info(
            "Bracket %s order: %s x%.2f (TP: $%.2f, SL: $%.2f)",
            side,
            symbol,
            qty,
            take_profit_price,
            stop_loss_price,
        )
        return self._format_order(order)

    def submit_trailing_stop_order(
        self,
        symbol: str,
        qty: float,
        side: str,
        trail_percent: float,
        asset_type: AssetType = AssetType.STOCK,
    ) -> dict:
        """Submit a trailing stop order."""
        tif = TimeInForce.GTC if asset_type == AssetType.CRYPTO else TimeInForce.DAY
        order_side = OrderSide.BUY if side == "buy" else OrderSide.SELL

        request = TrailingStopOrderRequest(
            symbol=symbol,
            qty=qty,
            side=order_side,
            time_in_force=tif,
            trail_percent=trail_percent,
        )

        order = self.client.submit_order(request)
        logger.info(
            "Trailing stop %s order: %s x%.2f (trail: %.1f%%)",
            side,
            symbol,
            qty,
            trail_percent,
        )
        return self._format_order(order)

    def cancel_order(self, order_id: str) -> None:
        """Cancel a specific order."""
        self.client.cancel_order_by_id(order_id)
        logger.info("Order cancelled: %s", order_id)

    def cancel_all_orders(self) -> None:
        """Cancel all open orders."""
        self.client.cancel_orders()
        logger.info("All open orders cancelled")

    def get_open_orders(self) -> list[dict]:
        """Get all open orders."""
        request = GetOrdersRequest(status=QueryOrderStatus.OPEN)
        orders = self.client.get_orders(request)
        return [self._format_order(o) for o in orders]

    def close_position(self, symbol: str) -> dict | None:
        """Close an entire position."""
        try:
            order = self.client.close_position(symbol)
            logger.info("Position closed: %s", symbol)
            return self._format_order(order)
        except Exception as e:
            logger.error("Failed to close position %s: %s", symbol, e)
            return None

    def close_all_positions(self) -> None:
        """Close all open positions."""
        self.client.close_all_positions(cancel_orders=True)
        logger.info("All positions closed")

    @staticmethod
    def _format_order(order) -> dict:
        """Format an order object to a dict."""
        return {
            "id": str(order.id),
            "symbol": order.symbol,
            "side": str(order.side),
            "type": str(order.type),
            "qty": float(order.qty) if order.qty else 0,
            "filled_qty": float(order.filled_qty) if order.filled_qty else 0,
            "filled_avg_price": (
                float(order.filled_avg_price) if order.filled_avg_price else 0
            ),
            "status": str(order.status),
            "created_at": str(order.created_at),
        }
