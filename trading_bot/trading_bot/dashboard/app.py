"""
Web Dashboard - Flask application

Real-time monitoring of portfolio, positions, signals, and backtest results.
"""

import json
import logging
from datetime import datetime

from flask import Flask, render_template, jsonify, request

logger = logging.getLogger(__name__)


def create_app(bot_instance=None):
    """Create and configure the Flask dashboard application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["SECRET_KEY"] = "trading-bot-dashboard"

    # Store bot reference for data access
    app.bot = bot_instance

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/api/account")
    def api_account():
        if not app.bot:
            return jsonify({"error": "Bot not running"})
        try:
            account = app.bot.broker.get_account()
            return jsonify(account)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route("/api/positions")
    def api_positions():
        if not app.bot:
            return jsonify([])
        try:
            positions = app.bot.broker.get_positions()
            return jsonify(positions)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route("/api/orders")
    def api_orders():
        if not app.bot:
            return jsonify([])
        try:
            orders = app.bot.broker.get_open_orders()
            return jsonify(orders)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route("/api/signals")
    def api_signals():
        if not app.bot:
            return jsonify([])
        try:
            signals = app.bot.get_latest_signals()
            return jsonify(signals)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route("/api/risk")
    def api_risk():
        if not app.bot:
            return jsonify({})
        try:
            stats = app.bot.risk_manager.get_stats()
            return jsonify(stats)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route("/api/trades")
    def api_trades():
        if not app.bot:
            return jsonify([])
        try:
            trades = app.bot.risk_manager.trade_log[-50:]  # Last 50 trades
            return jsonify(trades)
        except Exception as e:
            return jsonify({"error": str(e)})

    @app.route("/api/backtest", methods=["POST"])
    def api_backtest():
        if not app.bot:
            return jsonify({"error": "Bot not running"})
        try:
            data = request.get_json()
            symbol = data.get("symbol", "SPY")
            days = data.get("days", 365)

            from ..backtesting.backtester import Backtester
            from ..strategies.multi_indicator import MultiIndicatorStrategy

            bt = Backtester(app.bot.config)
            strategy = MultiIndicatorStrategy(app.bot.config)
            df = app.bot.data_manager.get_bars(symbol, "1D", days, use_cache=False)

            if df.empty:
                return jsonify({"error": f"No data for {symbol}"})

            result = bt.run(strategy, symbol, df)
            return jsonify({
                "strategy": result.strategy_name,
                "symbol": result.symbol,
                "total_return_pct": result.total_return_pct,
                "annual_return_pct": result.annual_return_pct,
                "sharpe_ratio": result.sharpe_ratio,
                "max_drawdown_pct": result.max_drawdown_pct,
                "win_rate": result.win_rate,
                "total_trades": result.total_trades,
                "profit_factor": result.profit_factor,
                "equity_curve": result.equity_curve,
                "dates": result.dates,
            })
        except Exception as e:
            logger.error("Backtest error: %s", e)
            return jsonify({"error": str(e)})

    return app
