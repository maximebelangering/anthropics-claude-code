"""
Trading Engine

The core orchestrator that connects all components:
broker, data, strategies, risk management, and notifications.
"""

import logging
import time
from datetime import datetime, timedelta

from .broker.alpaca_broker import AlpacaBroker, AssetType
from .data.market_data import MarketData
from .notifications.telegram_notifier import TelegramNotifier
from .risk.risk_manager import RiskManager
from .strategies.base import Signal
from .strategies.multi_indicator import MultiIndicatorStrategy
from .strategies.momentum import MomentumStrategy
from .strategies.mean_reversion import MeanReversionStrategy

logger = logging.getLogger(__name__)


class TradingEngine:
    """Main trading engine that orchestrates all components."""

    def __init__(self, config: dict):
        self.config = config
        self.broker = AlpacaBroker(config)
        self.data_manager = MarketData(config)
        self.risk_manager = RiskManager(config)
        self.notifier = TelegramNotifier(config)

        # Initialize strategies
        self.strategies = {
            "multi_indicator": MultiIndicatorStrategy(config),
            "momentum": MomentumStrategy(config),
            "mean_reversion": MeanReversionStrategy(config),
        }
        self.primary_strategy = self.strategies.get(
            config.get("strategy", {}).get("name", "multi_indicator"),
            self.strategies["multi_indicator"],
        )

        # Build watchlist
        watchlist = config.get("watchlist", {})
        self.symbols = {
            "stocks": watchlist.get("stocks", []),
            "etfs": watchlist.get("etfs", []),
            "crypto": watchlist.get("crypto", []),
        }
        self.all_symbols = (
            self.symbols["stocks"] + self.symbols["etfs"] + self.symbols["crypto"]
        )

        # State
        self._latest_signals: list[dict] = []
        self._running = False
        self._positions_tracking: dict[str, dict] = {}  # symbol -> tracking data

        logger.info(
            "Trading engine initialized: %d symbols, strategy=%s",
            len(self.all_symbols),
            self.primary_strategy.name(),
        )

    def start(self) -> None:
        """Start the trading engine."""
        self._running = True

        # Initial account update
        account = self.broker.get_account()
        self.risk_manager.update_equity(account["equity"])
        self.risk_manager.peak_equity = account["equity"]

        total_symbols = len(self.all_symbols)
        self.notifier.notify_startup(self.config["trading"]["mode"], total_symbols)

        logger.info(
            "Engine started — Equity: $%.2f, Mode: %s, Symbols: %d",
            account["equity"],
            self.config["trading"]["mode"],
            total_symbols,
        )

    def stop(self) -> None:
        """Stop the trading engine."""
        self._running = False
        logger.info("Engine stopped")

    def run_cycle(self) -> None:
        """Run one complete trading cycle: analyze -> decide -> execute."""
        if not self._running:
            return

        try:
            # 1. Update account info
            account = self.broker.get_account()
            self.risk_manager.update_equity(account["equity"])
            portfolio_value = account["portfolio_value"]

            # 2. Check if trading is allowed
            positions = self.broker.get_positions()
            allowed, reason = self.risk_manager.is_trading_allowed(len(positions))

            if not allowed:
                logger.warning("Trading not allowed: %s", reason)
                return

            # 3. Check existing positions for exits
            self._check_exits(positions)

            # 4. Analyze all symbols and generate signals
            signals = self._analyze_all()
            self._latest_signals = [
                {
                    "symbol": s.symbol,
                    "signal": s.signal.name,
                    "score": s.score,
                    "confidence": s.confidence,
                    "price": s.price,
                    "reason": s.reason,
                }
                for s in signals
            ]

            # 5. Execute on actionable signals
            current_symbols = {p["symbol"] for p in positions}
            for signal in signals:
                if signal.signal in (Signal.BUY, Signal.STRONG_BUY):
                    if signal.symbol in current_symbols:
                        continue  # Already have a position

                    self._execute_buy(signal, portfolio_value)

            logger.info(
                "Cycle complete — Positions: %d, Signals: %d actionable",
                len(positions),
                sum(
                    1
                    for s in signals
                    if s.signal in (Signal.BUY, Signal.STRONG_BUY, Signal.SELL, Signal.STRONG_SELL)
                ),
            )

        except Exception as e:
            logger.error("Error in trading cycle: %s", e, exc_info=True)
            self.notifier.notify_error(str(e))

    def _analyze_all(self):
        """Analyze all symbols with the primary strategy."""
        signals = []
        for symbol in self.all_symbols:
            try:
                df = self.data_manager.get_bars(symbol, "1D", 200)
                if df.empty:
                    continue

                signal = self.primary_strategy.analyze(symbol, df)

                # For moderate++ approach, also check momentum strategy
                # and require consensus for high-confidence trades
                if signal.signal in (Signal.BUY, Signal.STRONG_BUY):
                    momentum_signal = self.strategies["momentum"].analyze(symbol, df)
                    if momentum_signal.signal in (Signal.SELL, Signal.STRONG_SELL):
                        # Strategies disagree — downgrade confidence
                        signal.confidence *= 0.5
                        signal.reason += " | Momentum disagrees"

                signals.append(signal)

            except Exception as e:
                logger.error("Error analyzing %s: %s", symbol, e)

        # Sort by confidence (highest first)
        signals.sort(key=lambda s: s.confidence, reverse=True)
        return signals

    def _execute_buy(self, signal, portfolio_value: float) -> None:
        """Execute a buy order based on a signal."""
        if not signal.stop_loss or not signal.take_profit:
            logger.info("Skipping %s: no stop loss / take profit", signal.symbol)
            return

        # Calculate position size
        position_size = self.risk_manager.calculate_position_size(
            symbol=signal.symbol,
            entry_price=signal.price,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            portfolio_value=portfolio_value,
        )

        if not position_size:
            return

        # Determine asset type
        asset_type = self._get_asset_type(signal.symbol)

        try:
            # Use bracket order for automatic stop-loss and take-profit
            order = self.broker.submit_bracket_order(
                symbol=signal.symbol,
                qty=position_size.qty,
                side="buy",
                take_profit_price=round(signal.take_profit, 2),
                stop_loss_price=round(signal.stop_loss, 2),
                asset_type=asset_type,
            )

            # Track position
            self._positions_tracking[signal.symbol] = {
                "entry_price": signal.price,
                "stop_loss": signal.stop_loss,
                "take_profit": signal.take_profit,
                "highest_since_entry": signal.price,
            }

            # Notify
            self.notifier.notify_trade(
                symbol=signal.symbol,
                side="buy",
                qty=position_size.qty,
                price=signal.price,
                stop_loss=signal.stop_loss,
                take_profit=signal.take_profit,
                reason=signal.reason,
            )

            logger.info(
                "BUY %s: %.2f shares @ $%.2f (SL: $%.2f, TP: $%.2f) — %s",
                signal.symbol,
                position_size.qty,
                signal.price,
                signal.stop_loss,
                signal.take_profit,
                signal.reason,
            )

        except Exception as e:
            logger.error("Failed to execute buy for %s: %s", signal.symbol, e)
            self.notifier.notify_error(f"Buy failed for {signal.symbol}: {e}")

    def _check_exits(self, positions: list[dict]) -> None:
        """Check existing positions for exit conditions."""
        for pos in positions:
            symbol = pos["symbol"]
            current_price = pos["current_price"]
            tracking = self._positions_tracking.get(symbol)

            if not tracking:
                continue

            # Update highest price for trailing stop
            if current_price > tracking["highest_since_entry"]:
                tracking["highest_since_entry"] = current_price

            # Check strategy signal for exit
            try:
                df = self.data_manager.get_bars(symbol, "1D", 200)
                if not df.empty:
                    signal = self.primary_strategy.analyze(symbol, df)
                    if signal.signal in (Signal.SELL, Signal.STRONG_SELL):
                        self._execute_sell(symbol, pos, "Strategy signal: " + signal.reason)
                        continue
            except Exception:
                pass

            # Check trailing stop
            trailing_pct = (
                self.config.get("risk", {})
                .get("stop_loss", {})
                .get("trailing_pct", 0.03)
            )
            should_exit, reason = self.risk_manager.should_exit_position(
                symbol=symbol,
                entry_price=tracking["entry_price"],
                current_price=current_price,
                stop_loss=tracking["stop_loss"],
                take_profit=tracking["take_profit"],
                trailing_pct=trailing_pct,
                highest_since_entry=tracking["highest_since_entry"],
            )

            if should_exit:
                self._execute_sell(symbol, pos, reason)

    def _execute_sell(self, symbol: str, position: dict, reason: str) -> None:
        """Execute a sell / close position."""
        try:
            order = self.broker.close_position(symbol)
            if order:
                pnl = position["unrealized_pnl"]
                tracking = self._positions_tracking.pop(symbol, {})

                self.risk_manager.log_trade({
                    "symbol": symbol,
                    "side": "sell",
                    "qty": position["qty"],
                    "entry_price": tracking.get("entry_price", position["avg_entry"]),
                    "exit_price": position["current_price"],
                    "pnl": pnl,
                    "reason": reason,
                })

                self.notifier.notify_exit(
                    symbol=symbol,
                    qty=position["qty"],
                    entry_price=tracking.get("entry_price", position["avg_entry"]),
                    exit_price=position["current_price"],
                    pnl=pnl,
                    reason=reason,
                )

                logger.info("SELL %s: PnL=$%.2f — %s", symbol, pnl, reason)

        except Exception as e:
            logger.error("Failed to sell %s: %s", symbol, e)

    def _get_asset_type(self, symbol: str) -> AssetType:
        """Determine asset type from symbol."""
        if symbol in self.symbols["crypto"]:
            return AssetType.CRYPTO
        if symbol in self.symbols["etfs"]:
            return AssetType.ETF
        return AssetType.STOCK

    def get_latest_signals(self) -> list[dict]:
        """Return the latest signals for the dashboard."""
        return self._latest_signals

    def send_daily_summary(self) -> None:
        """Send daily performance summary via Telegram."""
        stats = self.risk_manager.get_stats()
        self.notifier.notify_daily_summary(stats)
