"""Technical indicators calculator using the `ta` library."""

import pandas as pd
import ta


def compute_all_indicators(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    """
    Compute all technical indicators on an OHLCV DataFrame.
    Returns a copy of the DataFrame with indicator columns added.
    """
    df = df.copy()
    ind = config.get("strategy", {}).get("indicators", {})

    # --- RSI ---
    rsi_period = ind.get("rsi", {}).get("period", 14)
    df["rsi"] = ta.momentum.RSIIndicator(close=df["close"], window=rsi_period).rsi()

    # --- MACD ---
    macd_fast = ind.get("macd", {}).get("fast", 12)
    macd_slow = ind.get("macd", {}).get("slow", 26)
    macd_signal = ind.get("macd", {}).get("signal", 9)
    macd = ta.trend.MACD(
        close=df["close"],
        window_slow=macd_slow,
        window_fast=macd_fast,
        window_sign=macd_signal,
    )
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    df["macd_histogram"] = macd.macd_diff()

    # --- Bollinger Bands ---
    bb_period = ind.get("bollinger", {}).get("period", 20)
    bb_std = ind.get("bollinger", {}).get("std_dev", 2.0)
    bb = ta.volatility.BollingerBands(
        close=df["close"], window=bb_period, window_dev=bb_std
    )
    df["bb_upper"] = bb.bollinger_hband()
    df["bb_middle"] = bb.bollinger_mavg()
    df["bb_lower"] = bb.bollinger_lband()
    df["bb_pband"] = bb.bollinger_pband()  # % position within bands

    # --- EMA Crossover ---
    ema_fast = ind.get("ema", {}).get("fast", 9)
    ema_slow = ind.get("ema", {}).get("slow", 21)
    df["ema_fast"] = ta.trend.EMAIndicator(close=df["close"], window=ema_fast).ema_indicator()
    df["ema_slow"] = ta.trend.EMAIndicator(close=df["close"], window=ema_slow).ema_indicator()
    df["ema_cross"] = df["ema_fast"] - df["ema_slow"]

    # --- Volume ---
    vol_period = ind.get("volume", {}).get("period", 20)
    df["volume_sma"] = df["volume"].rolling(window=vol_period).mean()
    df["volume_ratio"] = df["volume"] / df["volume_sma"]

    # --- ATR (for risk management) ---
    df["atr"] = ta.volatility.AverageTrueRange(
        high=df["high"], low=df["low"], close=df["close"], window=14
    ).average_true_range()

    # --- ADX (trend strength) ---
    adx = ta.trend.ADXIndicator(
        high=df["high"], low=df["low"], close=df["close"], window=14
    )
    df["adx"] = adx.adx()
    df["adx_pos"] = adx.adx_pos()
    df["adx_neg"] = adx.adx_neg()

    # --- Stochastic Oscillator ---
    stoch = ta.momentum.StochasticOscillator(
        high=df["high"], low=df["low"], close=df["close"], window=14, smooth_window=3
    )
    df["stoch_k"] = stoch.stoch()
    df["stoch_d"] = stoch.stoch_signal()

    # --- VWAP (intraday) ---
    if "vwap" not in df.columns:
        df["vwap"] = (df["volume"] * (df["high"] + df["low"] + df["close"]) / 3).cumsum() / df["volume"].cumsum()

    return df
