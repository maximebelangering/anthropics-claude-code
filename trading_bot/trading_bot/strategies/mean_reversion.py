"""
Mean Reversion Strategy

Identifies overbought/oversold conditions where price
is likely to revert to its mean (moving average).
Best in range-bound or low-ADX environments.
"""

import logging

import pandas as pd

from .base import BaseStrategy, Signal, TradeSignal
from .indicators import compute_all_indicators

logger = logging.getLogger(__name__)


class MeanReversionStrategy(BaseStrategy):
    """Mean reversion trading strategy for range-bound markets."""

    def name(self) -> str:
        return "mean_reversion"

    def analyze(self, symbol: str, df: pd.DataFrame) -> TradeSignal:
        if len(df) < 50:
            return TradeSignal(
                symbol=symbol,
                signal=Signal.HOLD,
                score=0.0,
                price=float(df.iloc[-1]["close"]) if len(df) > 0 else 0,
                reason="Insufficient data",
            )

        df = compute_all_indicators(df, self.config)
        latest = df.iloc[-1]
        price = float(latest["close"])
        reasons = []
        score = 0.0

        # Z-score: how many standard deviations from 20-period mean
        df["sma_20"] = df["close"].rolling(20).mean()
        df["std_20"] = df["close"].rolling(20).std()
        df["zscore"] = (df["close"] - df["sma_20"]) / df["std_20"]
        latest = df.iloc[-1]

        zscore = float(latest["zscore"])
        rsi = float(latest["rsi"])
        bb_pband = float(latest["bb_pband"])
        adx = float(latest["adx"])
        stoch_k = float(latest["stoch_k"])
        stoch_d = float(latest["stoch_d"])

        # This strategy works best in low-trend environments
        if adx > 30:
            return TradeSignal(
                symbol=symbol,
                signal=Signal.HOLD,
                score=0.0,
                price=price,
                reason=f"Trend too strong for mean reversion (ADX={adx:.0f})",
            )

        # Z-score signals
        if zscore < -2.0:
            score += 0.5
            reasons.append(f"Extreme oversold (Z={zscore:.2f})")
        elif zscore < -1.5:
            score += 0.3
            reasons.append(f"Oversold (Z={zscore:.2f})")
        elif zscore > 2.0:
            score -= 0.5
            reasons.append(f"Extreme overbought (Z={zscore:.2f})")
        elif zscore > 1.5:
            score -= 0.3
            reasons.append(f"Overbought (Z={zscore:.2f})")

        # Bollinger Band position
        if bb_pband <= 0.05:
            score += 0.25
            reasons.append("At lower Bollinger Band")
        elif bb_pband >= 0.95:
            score -= 0.25
            reasons.append("At upper Bollinger Band")

        # RSI extremes
        if rsi <= 25:
            score += 0.2
            reasons.append(f"RSI deeply oversold ({rsi:.0f})")
        elif rsi >= 75:
            score -= 0.2
            reasons.append(f"RSI deeply overbought ({rsi:.0f})")

        # Stochastic confirmation
        if stoch_k < 20 and stoch_d < 20:
            score += 0.15
            reasons.append("Stochastic oversold")
        elif stoch_k > 80 and stoch_d > 80:
            score -= 0.15
            reasons.append("Stochastic overbought")

        # Stochastic crossover (reversal signal)
        if stoch_k > stoch_d and stoch_k < 30:
            score += 0.1
            reasons.append("Stochastic bullish crossover")
        elif stoch_k < stoch_d and stoch_k > 70:
            score -= 0.1
            reasons.append("Stochastic bearish crossover")

        score = max(-1.0, min(1.0, score))

        # Signal determination
        if score >= 0.5:
            signal = Signal.STRONG_BUY if score >= 0.75 else Signal.BUY
        elif score <= -0.4:
            signal = Signal.STRONG_SELL if score <= -0.65 else Signal.SELL
        else:
            signal = Signal.HOLD

        # Mean reversion targets: revert to SMA
        sma_20 = float(latest["sma_20"])
        atr = float(latest["atr"])

        if signal in (Signal.BUY, Signal.STRONG_BUY):
            stop_loss = price - atr * 1.5  # tighter stop for MR
            take_profit = sma_20  # target is the mean
        elif signal in (Signal.SELL, Signal.STRONG_SELL):
            stop_loss = price + atr * 1.5
            take_profit = sma_20
        else:
            stop_loss = None
            take_profit = None

        return TradeSignal(
            symbol=symbol,
            signal=signal,
            score=score,
            price=price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            confidence=min(1.0, abs(score)),
            reason=" | ".join(reasons) if reasons else "Near mean, no signal",
        )
