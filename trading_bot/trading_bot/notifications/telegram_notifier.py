"""
Telegram Notification System

Sends trade alerts, daily summaries, and error notifications.
"""

import asyncio
import logging
from datetime import datetime

from telegram import Bot
from telegram.constants import ParseMode

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Sends notifications via Telegram bot."""

    def __init__(self, config: dict):
        self.config = config
        tg = config.get("telegram", {})
        self.bot_token = tg.get("bot_token", "")
        self.chat_id = tg.get("chat_id", "")
        self.enabled = config.get("notifications", {}).get("telegram", {}).get("enabled", True)

        if self.enabled and self.bot_token:
            self.bot = Bot(token=self.bot_token)
        else:
            self.bot = None
            if self.enabled:
                logger.warning("Telegram bot token not set, notifications disabled")

    def _send(self, message: str) -> None:
        """Send a message via Telegram."""
        if not self.bot or not self.chat_id:
            logger.debug("Telegram not configured, message: %s", message[:100])
            return

        try:
            asyncio.get_event_loop().run_until_complete(
                self.bot.send_message(
                    chat_id=self.chat_id,
                    text=message,
                    parse_mode=ParseMode.HTML,
                )
            )
        except RuntimeError:
            # No event loop running, create one
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(
                    self.bot.send_message(
                        chat_id=self.chat_id,
                        text=message,
                        parse_mode=ParseMode.HTML,
                    )
                )
            finally:
                loop.close()
        except Exception as e:
            logger.error("Failed to send Telegram message: %s", e)

    def notify_trade(
        self,
        symbol: str,
        side: str,
        qty: float,
        price: float,
        stop_loss: float | None = None,
        take_profit: float | None = None,
        reason: str = "",
    ) -> None:
        """Send a trade notification."""
        emoji = "🟢" if side == "buy" else "🔴"
        msg = (
            f"{emoji} <b>Trade Executed</b>\n\n"
            f"<b>Symbol:</b> {symbol}\n"
            f"<b>Side:</b> {side.upper()}\n"
            f"<b>Qty:</b> {qty:.2f}\n"
            f"<b>Price:</b> ${price:.2f}\n"
            f"<b>Value:</b> ${qty * price:,.2f}\n"
        )

        if stop_loss:
            msg += f"<b>Stop Loss:</b> ${stop_loss:.2f}\n"
        if take_profit:
            msg += f"<b>Take Profit:</b> ${take_profit:.2f}\n"
        if reason:
            msg += f"\n<i>{reason}</i>"

        self._send(msg)

    def notify_exit(
        self,
        symbol: str,
        qty: float,
        entry_price: float,
        exit_price: float,
        pnl: float,
        reason: str = "",
    ) -> None:
        """Send a position exit notification."""
        emoji = "✅" if pnl >= 0 else "❌"
        pnl_pct = (exit_price / entry_price - 1) * 100

        msg = (
            f"{emoji} <b>Position Closed</b>\n\n"
            f"<b>Symbol:</b> {symbol}\n"
            f"<b>Qty:</b> {qty:.2f}\n"
            f"<b>Entry:</b> ${entry_price:.2f}\n"
            f"<b>Exit:</b> ${exit_price:.2f}\n"
            f"<b>P&L:</b> ${pnl:+,.2f} ({pnl_pct:+.1f}%)\n"
        )

        if reason:
            msg += f"\n<i>Reason: {reason}</i>"

        self._send(msg)

    def notify_daily_summary(self, stats: dict) -> None:
        """Send daily performance summary."""
        msg = (
            f"📊 <b>Daily Summary</b> — {datetime.now().strftime('%Y-%m-%d')}\n\n"
            f"<b>Total Trades:</b> {stats.get('total_trades', 0)}\n"
            f"<b>Win Rate:</b> {stats.get('win_rate', 0):.0f}%\n"
            f"<b>Daily P&L:</b> ${stats.get('daily_pnl', 0):+,.2f}\n"
            f"<b>Total P&L:</b> ${stats.get('total_pnl', 0):+,.2f}\n"
            f"<b>Drawdown:</b> {stats.get('current_drawdown', 0):.1f}%\n"
            f"<b>Profit Factor:</b> {stats.get('profit_factor', 0):.2f}\n"
        )

        if stats.get("trading_halted"):
            msg += "\n⚠️ <b>Trading is currently HALTED</b>"

        self._send(msg)

    def notify_error(self, error: str) -> None:
        """Send an error notification."""
        msg = f"🚨 <b>Bot Error</b>\n\n<code>{error}</code>"
        self._send(msg)

    def notify_drawdown_warning(self, drawdown_pct: float, limit_pct: float) -> None:
        """Send a drawdown warning."""
        msg = (
            f"⚠️ <b>Drawdown Warning</b>\n\n"
            f"Current drawdown: <b>{drawdown_pct:.1f}%</b>\n"
            f"Limit: <b>{limit_pct:.1f}%</b>\n\n"
            f"Trading will halt at {limit_pct:.0f}% drawdown."
        )
        self._send(msg)

    def notify_startup(self, mode: str, symbols: int) -> None:
        """Send bot startup notification."""
        msg = (
            f"🤖 <b>Trading Bot Started</b>\n\n"
            f"<b>Mode:</b> {mode.upper()}\n"
            f"<b>Symbols:</b> {symbols}\n"
            f"<b>Time:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        self._send(msg)
