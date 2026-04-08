"""
Multi-Indicator Composite Strategy (Moderate++)

Combines RSI, MACD, Bollinger Bands, EMA crossover, and volume
into a weighted composite score to generate trading signals.
"""

import logging

import pandas as pd

from .base import BaseStrategy, Signal, TradeSignal
from .indicators import compute_all_indicators

logger = logging.getLogger(__name__)


class MultiIndicatorStrategy(BaseStrategy):
    """
    Moderate++ strategy using weighted composite scoring.

    Each indicator produces a score between -1 and +1.
    The final score is a weighted sum. Trades are triggered
    when the composite score exceeds configurable thresholds.
    """

    def name(self) -> str:
        return "multi_indicator"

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
        prev = df.iloc[-2]
        price = float(latest["close"])
        weights = self.strategy_config.get("weights", {})
        ind_config = self.strategy_config.get("indicators", {})

        scores = {}
        reasons = []

        # --- RSI Score ---
        rsi = float(latest["rsi"])
        overbought = ind_config.get("rsi", {}).get("overbought", 70)
        oversold = ind_config.get("rsi", {}).get("oversold", 30)

        if rsi <= oversold:
            scores["rsi"] = 1.0
            reasons.append(f"RSI oversold ({rsi:.0f})")
        elif rsi >= overbought:
            scores["rsi"] = -1.0
            reasons.append(f"RSI overbought ({rsi:.0f})")
        elif rsi < 50:
            scores["rsi"] = (50 - rsi) / (50 - oversold) * 0.5
        else:
            scores["rsi"] = -(rsi - 50) / (overbought - 50) * 0.5

        # --- MACD Score ---
        macd_hist = float(latest["macd_histogram"])
        prev_hist = float(prev["macd_histogram"])

        if macd_hist > 0 and prev_hist <= 0:
            scores["macd"] = 1.0
            reasons.append("MACD bullish crossover")
        elif macd_hist < 0 and prev_hist >= 0:
            scores["macd"] = -1.0
            reasons.append("MACD bearish crossover")
        elif macd_hist > 0:
            scores["macd"] = min(0.7, macd_hist / (abs(float(latest["macd"])) + 1e-10))
        else:
            scores["macd"] = max(-0.7, macd_hist / (abs(float(latest["macd"])) + 1e-10))

        # --- Bollinger Bands Score ---
        bb_pband = float(latest["bb_pband"])

        if bb_pband <= 0:
            scores["bollinger"] = 1.0
            reasons.append("Price below lower Bollinger Band")
        elif bb_pband >= 1:
            scores["bollinger"] = -1.0
            reasons.append("Price above upper Bollinger Band")
        else:
            scores["bollinger"] = 1.0 - 2.0 * bb_pband  # linear: 0->1, 0.5->0, 1->-1

        # --- EMA Crossover Score ---
        ema_cross = float(latest["ema_cross"])
        prev_cross = float(prev["ema_cross"])

        if ema_cross > 0 and prev_cross <= 0:
            scores["ema_crossover"] = 1.0
            reasons.append("EMA bullish crossover")
        elif ema_cross < 0 and prev_cross >= 0:
            scores["ema_crossover"] = -1.0
            reasons.append("EMA bearish crossover")
        elif ema_cross > 0:
            scores["ema_crossover"] = 0.5
        else:
            scores["ema_crossover"] = -0.5

        # --- Volume Confirmation ---
        vol_ratio = float(latest["volume_ratio"])
        vol_threshold = ind_config.get("volume", {}).get("threshold", 1.5)

        if vol_ratio >= vol_threshold:
            # High volume confirms the direction of the other signals
            avg_other = sum(
                scores[k] * weights.get(k, 0.2) for k in scores
            ) / max(sum(weights.get(k, 0.2) for k in scores), 1e-10)
            scores["volume"] = 0.8 if avg_other > 0 else -0.8
            reasons.append(f"High volume ({vol_ratio:.1f}x avg)")
        else:
            scores["volume"] = 0.0

        # --- ADX Trend Strength Modifier ---
        adx = float(latest["adx"])
        trend_multiplier = 1.0
        if adx > 25:
            trend_multiplier = 1.2  # Strong trend, amplify signals
            reasons.append(f"Strong trend (ADX={adx:.0f})")
        elif adx < 15:
            trend_multiplier = 0.7  # Weak trend, dampen signals

        # --- Compute Weighted Composite Score ---
        composite = 0.0
        for key, score in scores.items():
            w = weights.get(key, 0.2)
            composite += score * w

        composite *= trend_multiplier
        composite = max(-1.0, min(1.0, composite))

        # --- Determine Signal ---
        buy_threshold = self.strategy_config.get("buy_threshold", 0.60)
        sell_threshold = self.strategy_config.get("sell_threshold", -0.40)

        if composite >= buy_threshold:
            signal = Signal.STRONG_BUY if composite >= 0.80 else Signal.BUY
        elif composite <= sell_threshold:
            signal = Signal.STRONG_SELL if composite <= -0.70 else Signal.SELL
        else:
            signal = Signal.HOLD

        # --- Calculate Stop Loss & Take Profit using ATR ---
        atr = float(latest["atr"])
        risk_config = self.config.get("risk", {})
        sl_mult = risk_config.get("stop_loss", {}).get("atr_multiplier", 2.0)
        tp_mult = risk_config.get("take_profit", {}).get("atr_multiplier", 3.0)

        if signal in (Signal.BUY, Signal.STRONG_BUY):
            stop_loss = price - atr * sl_mult
            take_profit = price + atr * tp_mult
        elif signal in (Signal.SELL, Signal.STRONG_SELL):
            stop_loss = price + atr * sl_mult
            take_profit = price - atr * tp_mult
        else:
            stop_loss = None
            take_profit = None

        confidence = min(1.0, abs(composite))

        return TradeSignal(
            symbol=symbol,
            signal=signal,
            score=composite,
            price=price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            confidence=confidence,
            reason=" | ".join(reasons) if reasons else "No significant signals",
        )
