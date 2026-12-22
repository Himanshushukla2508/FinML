"""Tests for ml/outliers.py  -  bad data points and extreme values are handled safely."""
import numpy as np
import pandas as pd

from ml.outliers import apply_limits, clean_prices, fit_limits


def test_a_one_day_spike_that_reverses_is_removed(prices):
    px, _ = prices
    px = px.copy()
    bad_day = px.index[100]
    px.loc[bad_day, ["Open", "High", "Low", "Close"]] *= 3.0         # a wrong price for one day
    cleaned, removed = clean_prices(px)
    assert removed == 1
    assert bad_day not in cleaned.index


def test_a_real_crash_that_stays_is_kept(prices):
    """A 50% fall that does NOT reverse is a real event, not a data error."""
    px, _ = prices
    px = px.copy()
    px.iloc[100:, :4] *= 0.5
    cleaned, removed = clean_prices(px)
    assert removed == 0 and len(cleaned) == len(px)


def test_broken_rows_are_fixed_or_dropped(prices):
    px, _ = prices
    px = px.copy()
    px.iloc[10, px.columns.get_loc("Close")] = np.nan                 # missing close -> dropped
    px.iloc[11, px.columns.get_loc("Volume")] = -5                    # negative volume -> 0
    cleaned, _ = clean_prices(px)
    assert len(cleaned) == len(px) - 1
    assert (cleaned["Volume"] >= 0).all()
    assert (cleaned["High"] >= cleaned["Low"]).all()


def test_winsorizing_pulls_extremes_back_but_keeps_rows():
    rng = np.random.default_rng(0)
    x = rng.normal(0, 1, (1000, 5, 2))
    x[0, 0, 0] = 1e6                                                   # one absurd value
    lower, upper = fit_limits(x)
    y = apply_limits(x, lower, upper)
    assert y.shape == x.shape                                          # nothing was deleted
    assert y.max() < 10                                                # the absurd value is gone
    assert np.isnan(apply_limits(np.array([np.nan]), lower[0], upper[0])).all()   # NaN stays NaN
