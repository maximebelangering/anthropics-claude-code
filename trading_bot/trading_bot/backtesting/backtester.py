"""
Backtesting Engine

Simulates trading strategies on historical data
with realistic slippage and commission modeling.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime

import pandas as pd

from ..strategies.base import BaseStrategy, Signal

logger = logging.getLogger(__name__)


@dataclass
class BacktestTrade:
    symbol: str
    side: str
    entry_date: str
    entry_price: float
    exit_date: str = ""
    exit_price: float = 0.0
    qty: float = 0.0
    pnl: float = 0.0
    pnl_pct: float = 0.0
    exit_reason: str = ""


@dataclass
class BacktestResult:
    strategy_name: str
    symbol: str
    start_date: str
    end_date: str
    initial_capital: float
    final_capital: float
    total_return_pct: float
    annual_return_pct: float
    max_drawdown_pct: float
    sharpe_ratio: float
    win_rate: float
    total_trades: int
    profit_factor: float
    avg_trade_pnl: float
    trades: list[BacktestTrade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)
    dates: list[str] = field(default_factory=list)


class Backtester:
    """Backtesting engine for evaluating strategies on historical data."""

    def __init__(self, config: dict):
        self.config = config
        bt_config = config.get("backtesting", {})
        self.initial_capital = bt_config.get("initial_capital", 100000)
        self.commission = bt_config.get("commission", 0.0)
        self.slippage_pct = bt_config.get("slippage_pct", 0.001)

    def run(
        self,
        strategy: BaseStrategy,
        symbol: str,
        df: pd.DataFrame,
    ) -> BacktestResult:
        """
        Run a backtest for a single symbol.

        Args:
            strategy: The trading strategy to test
            symbol: The ticker symbol
            df: OHLCV DataFrame
        """
        capital = self.initial_capital
        position = None  # None = no position, dict = open position
        trades: list[BacktestTrade] = []
        equity_curve = [capital]
        dates = [str(df.iloc[0]["date"])]

        risk_config = self.config.get("risk", {})
        max_risk_pct = risk_config.get("max_portfolio_risk_pct", 0.025)
        max_position_pct = risk_config.get("max_position_pct", 0.08)

        lookback = 50  # minimum bars needed for indicators

        for i in range(lookback, len(df)):
            row = df.iloc[i]
            price = float(row["close"])
            date_str = str(row["date"])

            # Get signal from strategy using data up to current bar
            signal = strategy.analyze(symbol, df.iloc[: i + 1])

            # --- Check exit conditions for open position ---
            if position is not None:
                should_exit = False
                exit_reason = ""

                # Stop loss
                if position["stop_loss"] and price <= position["stop_loss"]:
                    should_exit = True
                    exit_reason = "Stop loss"
                # Take profit
                elif position["take_profit"] and price >= position["take_profit"]:
                    should_exit = True
                    exit_reason = "Take profit"
                # Strategy says sell
                elif signal.signal in (Signal.SELL, Signal.STRONG_SELL):
                    should_exit = True
                    exit_reason = "Strategy signal"
                # Trailing stop
                else:
                    trailing_pct = risk_config.get("stop_loss", {}).get(
                        "trailing_pct", 0.03
                    )
                    if price > position["highest"]:
                        position["highest"] = price
                    trailing_stop = position["highest"] * (1 - trailing_pct)
                    if price <= trailing_stop:
                        should_exit = True
                        exit_reason = "Trailing stop"

                if should_exit:
                    exit_price = price * (1 - self.slippage_pct)  # slippage
                    pnl = (exit_price - position["entry_price"]) * position["qty"]
                    pnl -= self.commission * 2  # entry + exit commission
                    capital += position["qty"] * exit_price
                    pnl_pct = (exit_price / position["entry_price"] - 1) * 100

                    trade = BacktestTrade(
                        symbol=symbol,
                        side="sell",
                        entry_date=position["entry_date"],
                        entry_price=position["entry_price"],
                        exit_date=date_str,
                        exit_price=exit_price,
                        qty=position["qty"],
                        pnl=pnl,
                        pnl_pct=pnl_pct,
                        exit_reason=exit_reason,
                    )
                    trades.append(trade)
                    position = None

            # --- Check entry conditions ---
            elif signal.signal in (Signal.BUY, Signal.STRONG_BUY):
                entry_price = price * (1 + self.slippage_pct)  # slippage

                if signal.stop_loss:
                    risk_per_share = abs(entry_price - signal.stop_loss)
                    if risk_per_share > 0:
                        risk_amount = capital * max_risk_pct
                        qty = risk_amount / risk_per_share
                        max_qty = (capital * max_position_pct) / entry_price
                        qty = min(qty, max_qty)
                    else:
                        qty = (capital * max_position_pct) / entry_price
                else:
                    qty = (capital * max_position_pct) / entry_price

                if qty > 0 and qty * entry_price <= capital:
                    capital -= qty * entry_price + self.commission
                    position = {
                        "entry_price": entry_price,
                        "entry_date": date_str,
                        "qty": qty,
                        "stop_loss": signal.stop_loss,
                        "take_profit": signal.take_profit,
                        "highest": entry_price,
                    }

            # Update equity curve
            current_equity = capital
            if position:
                current_equity += position["qty"] * price
            equity_curve.append(current_equity)
            dates.append(date_str)

        # Close any remaining position at the end
        if position is not None:
            final_price = float(df.iloc[-1]["close"])
            pnl = (final_price - position["entry_price"]) * position["qty"]
            capital += position["qty"] * final_price
            trades.append(
                BacktestTrade(
                    symbol=symbol,
                    side="sell",
                    entry_date=position["entry_date"],
                    entry_price=position["entry_price"],
                    exit_date=str(df.iloc[-1]["date"]),
                    exit_price=final_price,
                    qty=position["qty"],
                    pnl=pnl,
                    pnl_pct=(final_price / position["entry_price"] - 1) * 100,
                    exit_reason="End of backtest",
                )
            )

        # --- Compute metrics ---
        final_capital = equity_curve[-1]
        total_return = (final_capital / self.initial_capital - 1) * 100

        # Annualized return
        num_days = len(df) - lookback
        annual_return = ((final_capital / self.initial_capital) ** (252 / max(num_days, 1)) - 1) * 100

        # Max drawdown
        peak = equity_curve[0]
        max_dd = 0.0
        for eq in equity_curve:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak
            max_dd = max(max_dd, dd)

        # Sharpe ratio (simplified, annualized)
        if len(equity_curve) > 1:
            returns = pd.Series(equity_curve).pct_change().dropna()
            if returns.std() > 0:
                sharpe = (returns.mean() / returns.std()) * (252**0.5)
            else:
                sharpe = 0.0
        else:
            sharpe = 0.0

        # Win rate & profit factor
        pnls = [t.pnl for t in trades]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        win_rate = len(wins) / len(pnls) * 100 if pnls else 0
        profit_factor = (
            abs(sum(wins) / sum(losses)) if losses and sum(losses) != 0 else float("inf")
        )

        result = BacktestResult(
            strategy_name=strategy.name(),
            symbol=symbol,
            start_date=str(df.iloc[lookback]["date"]),
            end_date=str(df.iloc[-1]["date"]),
            initial_capital=self.initial_capital,
            final_capital=round(final_capital, 2),
            total_return_pct=round(total_return, 2),
            annual_return_pct=round(annual_return, 2),
            max_drawdown_pct=round(max_dd * 100, 2),
            sharpe_ratio=round(sharpe, 2),
            win_rate=round(win_rate, 2),
            total_trades=len(trades),
            profit_factor=round(profit_factor, 2),
            avg_trade_pnl=round(sum(pnls) / len(pnls), 2) if pnls else 0,
            trades=trades,
            equity_curve=equity_curve,
            dates=dates,
        )

        logger.info(
            "Backtest %s on %s: Return=%.1f%%, Sharpe=%.2f, MaxDD=%.1f%%, Trades=%d, WinRate=%.0f%%",
            strategy.name(),
            symbol,
            total_return,
            sharpe,
            max_dd * 100,
            len(trades),
            win_rate,
        )

        return result

    def run_multi_symbol(
        self,
        strategy: BaseStrategy,
        data: dict[str, pd.DataFrame],
    ) -> list[BacktestResult]:
        """Run backtest across multiple symbols."""
        results = []
        for symbol, df in data.items():
            if len(df) >= 50:
                result = self.run(strategy, symbol, df)
                results.append(result)
            else:
                logger.warning("Skipping %s: insufficient data (%d bars)", symbol, len(df))
        return results

    @staticmethod
    def summary(results: list[BacktestResult]) -> dict:
        """Generate a summary across multiple backtest results."""
        if not results:
            return {}

        total_capital = sum(r.initial_capital for r in results)
        total_final = sum(r.final_capital for r in results)

        return {
            "symbols_tested": len(results),
            "total_initial_capital": total_capital,
            "total_final_capital": round(total_final, 2),
            "overall_return_pct": round((total_final / total_capital - 1) * 100, 2),
            "avg_return_pct": round(
                sum(r.total_return_pct for r in results) / len(results), 2
            ),
            "avg_sharpe": round(sum(r.sharpe_ratio for r in results) / len(results), 2),
            "avg_max_drawdown": round(
                sum(r.max_drawdown_pct for r in results) / len(results), 2
            ),
            "total_trades": sum(r.total_trades for r in results),
            "avg_win_rate": round(sum(r.win_rate for r in results) / len(results), 2),
            "best_symbol": max(results, key=lambda r: r.total_return_pct).symbol,
            "worst_symbol": min(results, key=lambda r: r.total_return_pct).symbol,
        }
