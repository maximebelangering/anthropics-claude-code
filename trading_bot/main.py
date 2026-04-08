#!/usr/bin/env python3
"""
Trading Bot — Main Entry Point

Usage:
    python main.py                  # Run the bot (paper mode)
    python main.py --live           # Run in live mode (real money!)
    python main.py --backtest       # Run backtests only
    python main.py --dashboard-only # Launch dashboard without trading
"""

import argparse
import logging
import os
import signal
import sys
import threading
import time
from datetime import datetime

from trading_bot.config import load_config
from trading_bot.engine import TradingEngine
from trading_bot.backtesting.backtester import Backtester
from trading_bot.data.market_data import MarketData
from trading_bot.strategies.multi_indicator import MultiIndicatorStrategy
from trading_bot.strategies.momentum import MomentumStrategy
from trading_bot.strategies.mean_reversion import MeanReversionStrategy
from trading_bot.dashboard.app import create_app


def setup_logging(config: dict) -> None:
    """Configure logging."""
    log_config = config.get("logging", {})
    log_level = getattr(logging, log_config.get("level", "INFO").upper(), logging.INFO)

    log_dir = os.path.dirname(log_config.get("file", "logs/trading_bot.log"))
    os.makedirs(log_dir, exist_ok=True)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_config.get("file", "logs/trading_bot.log")),
        ],
    )


def run_backtest(config: dict) -> None:
    """Run backtests on all symbols with all strategies."""
    logger = logging.getLogger(__name__)
    logger.info("=" * 60)
    logger.info("BACKTESTING MODE")
    logger.info("=" * 60)

    data_manager = MarketData(config)
    backtester = Backtester(config)

    strategies = {
        "multi_indicator": MultiIndicatorStrategy(config),
        "momentum": MomentumStrategy(config),
        "mean_reversion": MeanReversionStrategy(config),
    }

    bt_config = config.get("backtesting", {})
    days = (
        datetime.strptime(bt_config.get("end_date", "2025-12-31"), "%Y-%m-%d")
        - datetime.strptime(bt_config.get("start_date", "2024-01-01"), "%Y-%m-%d")
    ).days

    watchlist = config.get("watchlist", {})
    all_symbols = (
        watchlist.get("stocks", [])
        + watchlist.get("etfs", [])
        + watchlist.get("crypto", [])
    )

    # Fetch data
    logger.info("Fetching data for %d symbols (%d days)...", len(all_symbols), days)
    data = data_manager.get_multiple_bars(all_symbols, "1D", days)
    logger.info("Data fetched for %d symbols", len(data))

    # Run backtests per strategy
    for name, strategy in strategies.items():
        logger.info("\n%s Strategy: %s %s", "=" * 20, name.upper(), "=" * 20)
        results = backtester.run_multi_symbol(strategy, data)
        summary = Backtester.summary(results)

        if summary:
            logger.info("\n--- SUMMARY: %s ---", name.upper())
            for key, val in summary.items():
                logger.info("  %s: %s", key, val)

            # Print per-symbol results
            logger.info("\nPer-symbol results:")
            for r in sorted(results, key=lambda x: x.total_return_pct, reverse=True):
                logger.info(
                    "  %s: Return=%.1f%%, Sharpe=%.2f, MaxDD=%.1f%%, Trades=%d, WinRate=%.0f%%",
                    r.symbol.ljust(8),
                    r.total_return_pct,
                    r.sharpe_ratio,
                    r.max_drawdown_pct,
                    r.total_trades,
                    r.win_rate,
                )

    logger.info("\nBacktesting complete!")


def run_trading(config: dict, with_dashboard: bool = True) -> None:
    """Run the live/paper trading bot."""
    logger = logging.getLogger(__name__)
    engine = TradingEngine(config)
    engine.start()

    # Start dashboard in a separate thread
    if with_dashboard:
        dashboard_config = config.get("dashboard", {})
        app = create_app(engine)
        app.config["SECRET_KEY"] = dashboard_config.get("secret_key", "dev")

        dash_thread = threading.Thread(
            target=lambda: app.run(
                host=dashboard_config.get("host", "0.0.0.0"),
                port=dashboard_config.get("port", 5000),
                debug=False,
                use_reloader=False,
            ),
            daemon=True,
        )
        dash_thread.start()
        logger.info(
            "Dashboard running at http://localhost:%d",
            dashboard_config.get("port", 5000),
        )

    # Graceful shutdown
    def shutdown(signum, frame):
        logger.info("Shutting down...")
        engine.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    # Main trading loop
    cycle_interval = 300  # 5 minutes between cycles
    logger.info(
        "Trading loop started (interval: %ds). Press Ctrl+C to stop.", cycle_interval
    )

    last_daily_summary = None

    while True:
        try:
            now = datetime.now()

            # Run trading cycle
            engine.run_cycle()

            # Send daily summary at 4:30 PM ET (after market close)
            if now.hour == 16 and now.minute >= 30:
                today = now.date()
                if last_daily_summary != today:
                    engine.send_daily_summary()
                    engine.risk_manager.reset_daily()
                    last_daily_summary = today

            # Clear data cache periodically
            if now.minute == 0:
                engine.data_manager.clear_cache()

            time.sleep(cycle_interval)

        except KeyboardInterrupt:
            break
        except Exception as e:
            logger.error("Error in main loop: %s", e, exc_info=True)
            time.sleep(60)  # Wait a minute before retrying

    engine.stop()


def run_dashboard_only(config: dict) -> None:
    """Run only the dashboard without trading."""
    logger = logging.getLogger(__name__)
    engine = TradingEngine(config)

    app = create_app(engine)
    dashboard_config = config.get("dashboard", {})

    logger.info(
        "Dashboard-only mode at http://localhost:%d",
        dashboard_config.get("port", 5000),
    )

    app.run(
        host=dashboard_config.get("host", "0.0.0.0"),
        port=dashboard_config.get("port", 5000),
        debug=True,
    )


def main():
    parser = argparse.ArgumentParser(description="Trading Bot")
    parser.add_argument("--config", type=str, help="Path to config.yaml")
    parser.add_argument("--live", action="store_true", help="Run in LIVE mode (real money!)")
    parser.add_argument("--backtest", action="store_true", help="Run backtests only")
    parser.add_argument("--dashboard-only", action="store_true", help="Run dashboard only")
    parser.add_argument("--no-dashboard", action="store_true", help="Disable web dashboard")

    args = parser.parse_args()
    config = load_config(args.config)

    # Override mode if --live flag
    if args.live:
        config["trading"]["mode"] = "live"
        print("\n" + "!" * 60)
        print("  WARNING: LIVE TRADING MODE — REAL MONEY AT RISK!")
        print("!" * 60)
        confirm = input("\nType 'YES' to confirm: ")
        if confirm != "YES":
            print("Aborted.")
            sys.exit(0)

    setup_logging(config)
    logger = logging.getLogger(__name__)

    logger.info("Trading Bot v1.0.0")
    logger.info("Mode: %s", config["trading"]["mode"].upper())

    if args.backtest:
        run_backtest(config)
    elif args.dashboard_only:
        run_dashboard_only(config)
    else:
        run_trading(config, with_dashboard=not args.no_dashboard)


if __name__ == "__main__":
    main()
