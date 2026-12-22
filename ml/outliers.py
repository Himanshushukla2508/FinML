"""
outliers.py  -  everything that deals with "strange" numbers.

Real market data has bad values: a wrong price for one day, a volume spike, a stock that
crashes 30% in a day. A few extreme numbers can confuse a model, so we handle them in 2 places:

  1. clean_prices()      removes obviously BROKEN rows in the raw price table.
  2. fit_limits() / apply_limits()   "winsorizing": cuts every feature at the 1st and 99th
                         percentile. The limits are measured on TRAINING data only.

Winsorizing means: a value above the 99th percentile is replaced by the 99th percentile value.
The row is kept, only the extreme number is pulled back.
"""
import numpy as np
import pandas as pd

import config


def clean_prices(px: pd.DataFrame, jump: float = config.BAD_TICK_JUMP):
    """
    Clean one stock's price table (Open/High/Low/Close/Volume, indexed by date).
    Returns (clean_table, number_of_bad_rows_removed).
    """
    px = px.copy()

    # 1) rows without a usable closing price are useless
    px = px[px["Close"].notna() & (px["Close"] > 0)]

    # 2) volume can never be negative or missing
    px["Volume"] = px["Volume"].fillna(0).clip(lower=0)

    # 3) High must be the highest and Low the lowest of the day
    px["High"] = px[["Open", "High", "Low", "Close"]].max(axis=1)
    px["Low"] = px[["Open", "High", "Low", "Close"]].min(axis=1)

    # 4) "bad tick": the price jumps by more than 40% in one day, but the NEXT day it is back near
    #    where it was the day before. A real crash stays down, a data error does not.
    close = px["Close"]
    jump_today = close.pct_change().abs() > jump
    back_to_normal = (close.shift(-1) / close.shift(1) - 1).abs() < jump / 2
    bad_tick = jump_today & back_to_normal
    removed = int(bad_tick.sum())
    px = px[~bad_tick.fillna(False)]
    return px, removed


def fit_limits(x, low=config.WINSOR_LOW, high=config.WINSOR_HIGH):
    """
    Find the lower and upper limit of every feature, using TRAINING data only.
    x has shape (examples, steps, features); returns two arrays of length `features`.
    """
    flat = x.reshape(-1, x.shape[-1]).astype("float64")
    lower = np.nanpercentile(flat, low, axis=0)
    upper = np.nanpercentile(flat, high, axis=0)
    return lower, upper


def apply_limits(x, lower, upper):
    """Pull every value that is outside [lower, upper] back to the limit. NaN stays NaN."""
    return np.clip(x, lower, upper)
