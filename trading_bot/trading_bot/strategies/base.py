"""Base strategy interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

import pandas as pd


class Signal(Enum):
    STRONG_BUY = 2
    BUY = 1
    HOLD = 0
    SELL = -1
    STRONG_SELL = -2


@dataclass
class TradeSignal:
    symbol: str
    signal: Signal
    score: float  # -1.0 to 1.0
    price: float
    stop_loss: float | None = None
    take_profit: float | None = None
    confidence: float = 0.0  # 0.0 to 1.0
    reason: str = ""


class BaseStrategy(ABC):
    """Abstract base class for all trading strategies."""

    def __init__(self, config: dict):
        self.config = config
        self.strategy_config = config.get("strategy", {})

    @abstractmethod
    def analyze(self, symbol: str, df: pd.DataFrame) -> TradeSignal:
        """
        Analyze market data and generate a trading signal.

        Args:
            symbol: The ticker symbol
            df: DataFrame with OHLCV data

        Returns:
            TradeSignal with the recommendation
        """
        pass

    @abstractmethod
    def name(self) -> str:
        """Return the strategy name."""
        pass
