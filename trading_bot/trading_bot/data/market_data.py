"""Market data fetching and management."""

import logging
from datetime import datetime, timedelta

import pandas as pd
import yfinance as yf
from alpaca.data.historical import StockHistoricalDataClient, CryptoHistoricalDataClient
from alpaca.data.requests import (
    StockBarsRequest,
    StockLatestQuoteRequest,
    CryptoBarsRequest,
)
from alpaca.data.timeframe import TimeFrame

logger = logging.getLogger(__name__)


class MarketData:
    """Fetches and manages market data from Alpaca and Yahoo Finance."""

    def __init__(self, config: dict):
        self.config = config
        api_key = config["alpaca"]["api_key"]
        secret_key = config["alpaca"]["secret_key"]

        self.stock_client = StockHistoricalDataClient(api_key, secret_key)
        self.crypto_client = CryptoHistoricalDataClient(api_key, secret_key)
        self._cache: dict[str, pd.DataFrame] = {}

    def get_bars(
        self,
        symbol: str,
        timeframe: str = "1D",
        days: int = 200,
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """
        Get historical bar data for a symbol.

        Args:
            symbol: Ticker symbol (e.g., 'AAPL', 'BTC/USD')
            timeframe: '1Min', '5Min', '15Min', '1H', '1D'
            days: Number of days of history
            use_cache: Whether to use cached data
        """
        cache_key = f"{symbol}_{timeframe}_{days}"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        tf_map = {
            "1Min": TimeFrame.Minute,
            "5Min": TimeFrame(5, "Min"),
            "15Min": TimeFrame(15, "Min"),
            "1H": TimeFrame.Hour,
            "1D": TimeFrame.Day,
        }
        tf = tf_map.get(timeframe, TimeFrame.Day)
        start = datetime.now() - timedelta(days=days)

        try:
            if self._is_crypto(symbol):
                request = CryptoBarsRequest(
                    symbol_or_symbols=symbol,
                    timeframe=tf,
                    start=start,
                )
                bars = self.crypto_client.get_crypto_bars(request)
            else:
                request = StockBarsRequest(
                    symbol_or_symbols=symbol,
                    timeframe=tf,
                    start=start,
                )
                bars = self.stock_client.get_stock_bars(request)

            df = bars.df
            if isinstance(df.index, pd.MultiIndex):
                df = df.droplevel(0)

            df = df.reset_index()
            df.columns = [c.lower() for c in df.columns]
            df = df.rename(columns={"timestamp": "date"})
            df = df.sort_values("date").reset_index(drop=True)

            self._cache[cache_key] = df
            logger.debug("Fetched %d bars for %s", len(df), symbol)
            return df

        except Exception as e:
            logger.warning("Alpaca data failed for %s, falling back to yfinance: %s", symbol, e)
            return self._get_bars_yfinance(symbol, timeframe, days)

    def _get_bars_yfinance(
        self, symbol: str, timeframe: str, days: int
    ) -> pd.DataFrame:
        """Fallback to Yahoo Finance for historical data."""
        yf_interval_map = {
            "1Min": "1m",
            "5Min": "5m",
            "15Min": "15m",
            "1H": "1h",
            "1D": "1d",
        }
        interval = yf_interval_map.get(timeframe, "1d")

        # yfinance has different max periods for intraday
        if interval in ("1m", "5m", "15m"):
            days = min(days, 7)
        elif interval == "1h":
            days = min(days, 730)

        ticker = yf.Ticker(symbol.replace("/", "-"))
        df = ticker.history(period=f"{days}d", interval=interval)

        if df.empty:
            logger.error("No data available for %s", symbol)
            return pd.DataFrame()

        df = df.reset_index()
        df.columns = [c.lower() for c in df.columns]
        if "date" not in df.columns and "datetime" in df.columns:
            df = df.rename(columns={"datetime": "date"})

        df = df[["date", "open", "high", "low", "close", "volume"]].copy()
        return df

    def get_latest_price(self, symbol: str) -> float | None:
        """Get the latest price for a symbol."""
        try:
            if self._is_crypto(symbol):
                bars = self.get_bars(symbol, "1D", 5, use_cache=False)
                if not bars.empty:
                    return float(bars.iloc[-1]["close"])
                return None

            request = StockLatestQuoteRequest(symbol_or_symbols=symbol)
            quotes = self.stock_client.get_stock_latest_quote(request)
            quote = quotes[symbol]
            # Use midpoint of bid/ask, or ask if no bid
            if quote.bid_price and quote.ask_price:
                return (float(quote.bid_price) + float(quote.ask_price)) / 2
            return float(quote.ask_price) if quote.ask_price else None

        except Exception as e:
            logger.error("Failed to get latest price for %s: %s", symbol, e)
            return None

    def get_multiple_bars(
        self, symbols: list[str], timeframe: str = "1D", days: int = 200
    ) -> dict[str, pd.DataFrame]:
        """Get bars for multiple symbols."""
        result = {}
        for symbol in symbols:
            df = self.get_bars(symbol, timeframe, days)
            if not df.empty:
                result[symbol] = df
        return result

    def clear_cache(self) -> None:
        """Clear the data cache."""
        self._cache.clear()

    @staticmethod
    def _is_crypto(symbol: str) -> bool:
        """Check if a symbol is crypto."""
        return "/" in symbol
