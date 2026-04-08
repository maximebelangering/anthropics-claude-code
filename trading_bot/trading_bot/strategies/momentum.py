"""
Momentum Strategy

Identifies assets with strong price momentum using
rate of change, RSI momentum, and volume breakouts.
"""

import logging

import pandas as pd

from .base import BaseStrategy, Signal, TradeSignal
from .indicators import compute_all_indicators

logger = logging.getLogger(__name__)


class MomentumStrategy(BaseStrategy):
    """Momentum-based trading strategy."""

    def name(self) -> str:
        return "momentum"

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

        # Rate of Change (10-period and 20-period)
        df["roc_10"] = df["close"].pct_change(periods=10) * 100
        df["roc_20"] = df["close"].pct_change(periods=20) * 100
        latest = df.iloc[-1]

        roc_10 = float(latest["roc_10"])
        roc_20 = float(latest["roc_20"])
        rsi = float(latest["rsi"])
        adx = float(latest["adx"])
        vol_ratio = float(latest["volume_ratio"])

        score = 0.0

        # Momentum direction
        if roc_10 > 3 and roc_20 > 5:
            score += 0.4
            reasons.append(f"Strong upward momentum (ROC10={roc_10:.1f}%)")
        elif roc_10 < -3 and roc_20 < -5:
            score -= 0.4
            reasons.append(f"Strong downward momentum (ROC10={roc_10:.1f}%)")
        elif roc_10 > 0:
            score += 0.15
        else:
            score -= 0.15

        # RSI momentum (50-70 = bullish zone, not overbought)
        if 50 < rsi < 70:
            score += 0.25
            reasons.append(f"RSI in bullish zone ({rsi:.0f})")
        elif 30 < rsi < 50:
            score -= 0.15
        elif rsi >= 70:
            score -= 0.2
            reasons.append(f"RSI overbought ({rsi:.0f})")
        elif rsi <= 30:
            score += 0.1  # potential reversal

        # Trend strength
        if adx > 25:
            score *= 1.3
            reasons.append(f"Strong trend (ADX={adx:.0f})")
        elif adx < 15:
            score *= 0.5

        # Volume breakout confirmation
        if vol_ratio > 1.5:
            if score > 0:
                score += 0.2
            else:
                score -= 0.2
            reasons.append(f"Volume breakout ({vol_ratio:.1f}x)")

        # EMA alignment (fast > slow = bullish)
        ema_cross = float(latest["ema_cross"])
        if ema_cross > 0 and score > 0:
            score += 0.15
            reasons.append("EMA aligned bullish")
        elif ema_cross < 0 and score < 0:
            score -= 0.15

        score = max(-1.0, min(1.0, score))

        # Signal determination
        if score >= 0.5:
            signal = Signal.STRONG_BUY if score >= 0.75 else Signal.BUY
        elif score <= -0.4:
            signal = Signal.STRONG_SELL if score <= -0.65 else Signal.SELL
        else:
            signal = Signal.HOLD

        # ATR-based stops
        atr = float(latest["atr"])
        if signal in (Signal.BUY, Signal.STRONG_BUY):
            stop_loss = price - atr * 2.0
            take_profit = price + atr * 3.5  # wider target for momentum
        elif signal in (Signal.SELL, Signal.STRONG_SELL):
            stop_loss = price + atr * 2.0
            take_profit = price - atr * 3.5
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
            reason=" | ".join(reasons) if reasons else "Neutral momentum",
        )
