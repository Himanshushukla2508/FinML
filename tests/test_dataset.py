"""Tests for ml/dataset.py  -  examples, labels, time-safe splits, scaling and input shapes."""
import numpy as np
import pandas as pd
import pytest

import config
from ml.dataset import (add_labels, apply_scaler, build_samples_for_stock, feature_name_grid,
                        fit_scaler, flat_feature_names, make_folds, make_input, split_validation)
from ml.features import FUND_COLS, TECH_COLS, fundamental_features


def test_label_is_the_future_return(prices, annual):
    """The answers must come from the prices 20 days AFTER the example day (stock, NIFTY and sector)."""
    px, idx = prices
    sector = idx * (1 + 0.001 * np.arange(len(idx)))          # a different fake sector index
    fund = fundamental_features(annual)
    sample_dates = idx.index[190::5]
    _, _, rows = build_samples_for_stock(px, idx, fund, sample_dates, sector)
    assert rows, "expected some examples"
    date, stock_ret, nifty_ret, sector_ret = rows[3]
    i = px.index.get_loc(date)
    h = config.HORIZON
    assert stock_ret == pytest.approx(px["Close"].iloc[i + h] / px["Close"].iloc[i] - 1)
    assert nifty_ret == pytest.approx(idx.iloc[i + h] / idx.iloc[i] - 1)
    assert sector_ret == pytest.approx(sector.iloc[i + h] / sector.iloc[i] - 1)


def test_example_shapes(prices, annual):
    px, idx = prices
    xt, xf, rows = build_samples_for_stock(px, idx, fundamental_features(annual), idx.index[190::5])
    assert np.asarray(xt).shape[1:] == (config.WINDOW, len(TECH_COLS))
    assert np.asarray(xf).shape[1:] == (config.FUND_REPORTS, len(FUND_COLS))
    assert len(xt) == len(xf) == len(rows)


def test_labels_compare_the_stock_with_nifty_and_with_its_sector():
    """y_nifty and y_sector are 1 exactly when the stock's 20-day change is bigger than the index's."""
    meta = pd.DataFrame({"stock_return": [0.05, 0.05, -0.02, 0.00],
                         "nifty_return": [0.02, 0.08, -0.05, 0.00],
                         "sector_return": [0.07, 0.01, -0.01, -0.01]})
    out = add_labels(meta)
    assert out["y_nifty"].tolist() == [1, 0, 1, 0]       # a tie (0.00 vs 0.00) is NOT a win
    assert out["y_sector"].tolist() == [0, 1, 0, 1]


def test_folds_train_strictly_before_test_with_a_gap():
    dates = pd.bdate_range("2019-01-01", "2025-12-31")
    folds = make_folds(dates)
    assert len(folds) == len(config.TEST_YEARS)
    for fold in folds:
        train_end, test_start = dates[fold["train"]].max(), dates[fold["test"]].min()
        assert (test_start - train_end).days >= config.EMBARGO_DAYS
        assert not set(fold["train"]) & set(fold["test"])
        assert dates[fold["test"]].year.unique().tolist() == [fold["year"]]


def test_validation_set_is_the_most_recent_part_of_training():
    dates = pd.bdate_range("2019-01-01", "2021-12-31")
    fit, val = split_validation(dates)
    assert dates[fit].max() < dates[val].min()
    assert (dates[val].min() - dates[fit].max()).days >= config.EMBARGO_DAYS
    assert fit.sum() > val.sum() > 0


def test_scaler_is_learned_on_training_data_only_and_limits_outliers():
    rng = np.random.default_rng(0)
    train = rng.normal(5, 2, (500, 10, 3))
    scaler = fit_scaler(train)
    test = rng.normal(5, 2, (50, 10, 3))
    test[0] = 1e6                                          # an absurd value in the TEST data
    scaled = apply_scaler(test, scaler)
    assert np.allclose(scaler[2], fit_scaler(train)[2])    # unchanged by the test data
    assert scaled.max() <= config.SCALE_CLIP               # no explosion
    assert abs(apply_scaler(train, scaler).mean()) < 0.1   # training data is centred around 0


def test_missing_values_become_zero_after_scaling():
    train = np.random.default_rng(0).normal(0, 1, (100, 4, 2))
    scaler = fit_scaler(train)
    x = np.full((1, 4, 2), np.nan)
    assert (apply_scaler(x, scaler) == 0).all()


def test_input_shapes_for_all_data_types():
    n, steps = 30, config.WINDOW
    tech = np.random.rand(n, steps, len(TECH_COLS)).astype("float32")
    fund = np.random.rand(n, config.FUND_REPORTS, len(FUND_COLS)).astype("float32")
    t, f, r = len(TECH_COLS), len(FUND_COLS), config.FUND_REPORTS
    assert make_input("technical", "flat", tech, fund).shape == (n, steps * t)
    assert make_input("fundamental", "flat", tech, fund).shape == (n, r * f)
    assert make_input("both", "flat", tech, fund).shape == (n, steps * t + r * f)
    assert make_input("technical", "sequence", tech, fund).shape == (n, steps, t)
    assert make_input("fundamental", "sequence", tech, fund).shape == (n, r, f)
    assert make_input("both", "sequence", tech, fund).shape == (n, steps, t + r * f)


def test_feature_names_cover_every_cell_of_every_input():
    """Permutation importance needs to know which feature sits in every cell of the model input."""
    tech = np.zeros((5, config.WINDOW, len(TECH_COLS)), "float32")
    fund = np.zeros((5, config.FUND_REPORTS, len(FUND_COLS)), "float32")
    names = flat_feature_names("both")
    assert len(names) == config.WINDOW * len(TECH_COLS) + config.FUND_REPORTS * len(FUND_COLS)
    for dt in ("technical", "fundamental", "both"):
        for kind in ("flat", "sequence"):
            X = make_input(dt, kind, tech, fund)
            grid = feature_name_grid(dt, kind, X.shape[1:])
            assert grid.shape == X.shape[1:]
    grid = feature_name_grid("both", "sequence", make_input("both", "sequence", tech, fund).shape[1:])
    assert (grid == "rsi_14").sum() == config.WINDOW                       # once per day
    assert (grid == "roe").sum() == config.WINDOW * config.FUND_REPORTS    # 2 reports copied onto every day


def test_missing_sector_index_falls_back_to_the_average_of_its_stocks(tmp_path, monkeypatch, prices):
    """No NIFTY Bank file -> Banking stocks are compared with the average of the Banking stocks."""
    from ml.dataset import sector_benchmarks
    monkeypatch.setattr(config, "PRICES_DIR", tmp_path)                  # empty folder: no index files
    px, _ = prices
    other = px.copy()
    other["Close"] = px["Close"] * (1 + 0.001 * np.arange(len(px)))
    out = sector_benchmarks({"HDFCBANK.NS": px, "ICICIBANK.NS": other}, verbose=False)
    close, source = out["Banking"]
    assert "average" in source
    day = close.pct_change().iloc[10]
    expected = (px["Close"].pct_change().iloc[10] + other["Close"].pct_change().iloc[10]) / 2
    assert day == pytest.approx(expected)
    assert "IT" not in out                                                 # no IT stocks given, no IT benchmark
