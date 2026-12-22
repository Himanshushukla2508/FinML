"""
dataset.py  -  builds the training examples and splits them safely by time.

ONE EXAMPLE = one stock on one day.
  inputs (X) : the last 60 days of technical features        -> X_tech (60 x 19)
               the last 2 yearly reports (public by then)    -> X_fund (2 x 13)
  answers (y), one per question in config.TARGETS:
               y_nifty  = 1 if the stock beat the NIFTY 50 over the next 20 trading days, else 0
               y_sector = 1 if the stock beat ITS SECTOR INDEX over the next 20 trading days, else 0

Every model sees exactly the same examples and the same answers.
"""
import numpy as np
import pandas as pd

import config
from ml.features import (FUND_COLS, TECH_COLS, equal_weight_index, fundamental_features,
                         reports_as_of, technical_features)
from ml.outliers import apply_limits, clean_prices, fit_limits

DATA_TYPES = ["technical", "fundamental", "both"]
TARGETS = list(config.TARGETS)          # ["nifty", "sector"]


def label_column(target: str) -> str:
    """'nifty' -> 'y_nifty'  (the column of dataset_meta.csv that holds that answer)"""
    return f"y_{target}"


def read_prices(symbol: str, verbose=False):
    """Read one price CSV and clean it. Returns None if the file does not exist."""
    path = config.price_file(symbol)
    if not path.exists():
        return None
    px = pd.read_csv(path, index_col="Date", parse_dates=True)
    px, removed = clean_prices(px)
    if removed and verbose:
        print(f"      removed {removed} bad price point(s)")
    return px


# ------------------------------------------------------------ build examples --
def build_samples_for_stock(px, index_close, fund, sample_dates, sector_close=None,
                            window=config.WINDOW, horizon=config.HORIZON,
                            n_reports=config.FUND_REPORTS):
    """
    Make the examples of ONE stock. Only the days in `sample_dates` are used (the same
    days for every stock, so we can compare stocks on the same day later).
    index_close = NIFTY 50, sector_close = this stock's sector index (NIFTY 50 is used if None).
    Returns (list of tech tables, list of fund tables, list of rows).
    A row is (date, stock_return, nifty_return, sector_return), all over the next `horizon` days.
    """
    if sector_close is None:
        sector_close = index_close
    tech = technical_features(px, index_close, sector_close).to_numpy(dtype="float64")
    close = px["Close"].to_numpy(dtype="float64")
    index = index_close.reindex(px.index).ffill().to_numpy(dtype="float64")
    sector = sector_close.reindex(px.index).ffill().to_numpy(dtype="float64")

    positions = px.index.get_indexer(sample_dates)         # -1 where the stock has no price that day
    X_tech, X_fund, rows = [], [], []
    for i in positions:
        if i < window or i + horizon >= len(px):
            continue
        win = tech[i - window + 1: i + 1]                  # days up to and INCLUDING day i
        if np.isnan(win).any():
            continue
        date = px.index[i]
        reports = reports_as_of(fund, date, n_reports, price=close[i])
        if reports is None:
            continue

        # the answers look FORWARD from day i and are never used as inputs
        stock_return = close[i + horizon] / close[i] - 1
        nifty_return = index[i + horizon] / index[i] - 1
        sector_return = sector[i + horizon] / sector[i] - 1
        if np.isnan([stock_return, nifty_return, sector_return]).any():
            continue

        X_tech.append(win)
        X_fund.append(reports)
        rows.append((date, stock_return, nifty_return, sector_return))
    return X_tech, X_fund, rows


def add_labels(meta: pd.DataFrame) -> pd.DataFrame:
    """
    Add the answer columns to the table of examples.
      y_nifty  : 1 if the stock's 20-day % change was bigger than the NIFTY 50's, else 0
      y_sector : 1 if the stock's 20-day % change was bigger than its sector index's, else 0
    """
    meta = meta.copy()
    meta["y_nifty"] = (meta["stock_return"] > meta["nifty_return"]).astype(int)
    meta["y_sector"] = (meta["stock_return"] > meta["sector_return"]).astype(int)
    return meta


def sector_benchmarks(prices: dict, verbose=True) -> dict:
    """
    The comparison index of every sector: {sector: (close Series, where it came from)}.
    Normally the real NSE sector index from step 1. If its file is missing, the average of the
    sector's own stocks is used instead (an "equal-weight" index), with a warning.
    """
    out = {}
    for sector, (symbol, name) in config.SECTOR_INDEX.items():
        px = read_prices(symbol)
        if px is not None and len(px) > 300:
            out[sector] = (px["Close"], name)
            continue
        members = {t: p["Close"] for t, p in prices.items() if config.SECTORS[t] == sector}
        if not members:
            continue
        out[sector] = (equal_weight_index(members), f"average of our {len(members)} {sector} stocks")
        if verbose:
            print(f"  (!) {name} ({symbol}) not found: {sector} stocks are compared with "
                  f"the average of the sector's own stocks instead.")
    return out


def build_dataset(verbose=True):
    """Read prices + fundamentals for all companies, build every example, and save them."""
    fundamentals = pd.read_csv(config.PROCESSED_DIR / "fundamentals.csv", parse_dates=["report_date"])
    index_px = read_prices(config.BENCHMARK)
    if index_px is None:
        raise SystemExit("NIFTY 50 prices not found. Run step 1 first:  python -m ml.step1_get_prices")
    index_close = index_px["Close"]

    # load every stock that has both prices and financials
    prices = {}
    for ticker in config.TICKERS:
        annual = fundamentals[fundamentals["ticker"] == ticker]
        px = read_prices(ticker, verbose=verbose)
        if px is None or annual.empty:
            if verbose:
                print(f"  {ticker:<15} skipped (missing prices or fundamentals)")
            continue
        prices[ticker] = px
    if not prices:
        raise SystemExit("No examples could be built. Check prices and fundamentals first.")

    benchmarks = sector_benchmarks(prices, verbose=verbose)
    sample_dates = index_close.index[config.FIRST_SAMPLE_OFFSET::config.SAMPLE_EVERY]

    all_tech, all_fund, all_meta = [], [], []
    for ticker, px in prices.items():
        annual = fundamentals[fundamentals["ticker"] == ticker]
        fund = fundamental_features(annual, is_bank=(config.SECTORS[ticker] == config.BANK_SECTOR))
        sector_close = benchmarks.get(config.SECTORS[ticker], (index_close, ""))[0]
        xt, xf, rows = build_samples_for_stock(px, index_close, fund, sample_dates, sector_close)
        if not rows:
            if verbose:
                print(f"  {ticker:<15} skipped (no usable examples)")
            continue
        all_tech += xt
        all_fund += xf
        meta = pd.DataFrame(rows, columns=["date", "stock_return", "nifty_return", "sector_return"])
        meta.insert(0, "ticker", ticker)
        all_meta.append(meta)
        if verbose:
            print(f"  {ticker:<15} {len(rows):>5} examples")

    if not all_meta:
        raise SystemExit("No examples could be built. Check prices and fundamentals first.")

    meta = add_labels(pd.concat(all_meta, ignore_index=True))
    X_tech = np.asarray(all_tech, dtype="float32")
    X_fund = np.asarray(all_fund, dtype="float32")

    order = np.argsort(meta["date"].to_numpy(), kind="stable")   # oldest first
    meta, X_tech, X_fund = meta.iloc[order].reset_index(drop=True), X_tech[order], X_fund[order]

    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(config.PROCESSED_DIR / "dataset.npz", X_tech=X_tech, X_fund=X_fund)
    meta.to_csv(config.PROCESSED_DIR / "dataset_meta.csv", index=False)
    if verbose:
        print(f"\nSaved {len(meta):,} examples from {meta['ticker'].nunique()} companies "
              f"({meta['date'].min():%Y-%m-%d} to {meta['date'].max():%Y-%m-%d}).")
        for target, question in config.TARGETS.items():
            print(f"  {question:<24} 'yes' in {meta[label_column(target)].mean():.1%} of the examples")
        for sector, (_, source) in benchmarks.items():
            print(f"  {sector:<12} compared with {source}")
    return X_tech, X_fund, meta


def load_dataset():
    """Read the files made by build_dataset()."""
    npz = np.load(config.PROCESSED_DIR / "dataset.npz")
    meta = pd.read_csv(config.PROCESSED_DIR / "dataset_meta.csv", parse_dates=["date"])
    return npz["X_tech"], npz["X_fund"], meta


# --------------------------------------------------------- splitting by time --
def make_folds(dates, test_years=config.TEST_YEARS, embargo_days=config.EMBARGO_DAYS):
    """
    One fold per test year. Training uses ONLY days before the test year, minus a gap
    (the "embargo") so that answers which look 20 days ahead cannot reach into the test year.
    The test set is the full calendar year.
    """
    dates = pd.DatetimeIndex(dates)
    folds = []
    for year in test_years:
        test_start, test_end = pd.Timestamp(year, 1, 1), pd.Timestamp(year, 12, 31)
        train = np.flatnonzero(dates < test_start - pd.Timedelta(days=embargo_days))
        test = np.flatnonzero((dates >= test_start) & (dates <= test_end))
        if len(train) and len(test):
            folds.append({"year": year, "train": train, "test": test})
    return folds


def split_validation(train_dates, fraction=config.VAL_FRACTION, embargo_days=config.EMBARGO_DAYS):
    """
    Cut the END of the training period off as a validation set (it only decides when to stop
    training). Chronological with a gap, never random.
    Returns two boolean masks over train_dates: (fit_mask, val_mask).
    """
    train_dates = pd.DatetimeIndex(train_dates)
    ordered = np.sort(train_dates.unique())
    cut = pd.Timestamp(ordered[int(len(ordered) * (1 - fraction))])
    fit = np.asarray(train_dates < cut - pd.Timedelta(days=embargo_days))
    val = np.asarray(train_dates >= cut)
    return fit, val


# ------------------------------------------------- outliers + scaling (train) --
def fit_scaler(x):
    """
    Learn how to normalise a feature table, using TRAINING data only.
    Step 1: find the 1st / 99th percentile limits (outlier cut).
    Step 2: after cutting, measure the average and spread of every feature.
    Returns a tuple (lower, upper, mean, std).
    """
    lower, upper = fit_limits(x)
    flat = apply_limits(x.reshape(-1, x.shape[-1]).astype("float64"), lower, upper)
    mean = np.nanmean(flat, axis=0)
    std = np.nanstd(flat, axis=0)
    std[std < 1e-8] = 1.0                     # a feature that never changes: avoid dividing by ~0
    return lower, upper, mean, std


def apply_scaler(x, scaler, clip=config.SCALE_CLIP):
    """Cut outliers, subtract the average, divide by the spread. Missing values become 0 (= average)."""
    lower, upper, mean, std = scaler
    z = (apply_limits(x, lower, upper) - mean) / std
    z = np.clip(z, -clip, clip)
    return np.nan_to_num(z, nan=0.0).astype("float32")


# ------------------------------------------------------------ model inputs ----
def make_input(data_type, kind, tech, fund):
    """
    Shape the (already scaled) data for a model.

      kind="flat"      -> (examples, columns)         for XGBoost
      kind="sequence"  -> (examples, steps, features) for LSTM / Transformer

    Both shapes hold the same numbers, only arranged differently.
    "both" = technical + fundamental together. For sequence models the yearly reports
    are copied onto every one of the 60 daily steps.
    """
    n = len(tech)
    if kind == "flat":
        parts = {"technical": [tech], "fundamental": [fund], "both": [tech, fund]}[data_type]
        return np.concatenate([p.reshape(n, -1) for p in parts], axis=1)
    if data_type == "technical":
        return tech
    if data_type == "fundamental":
        return fund
    fund_everywhere = np.repeat(fund.reshape(n, 1, -1), tech.shape[1], axis=1)
    return np.concatenate([tech, fund_everywhere], axis=2)


def flat_feature_names(data_type, n_steps=config.WINDOW, n_reports=config.FUND_REPORTS):
    """The name of every column of the flat (XGBoost) input, in the same order as make_input()."""
    tech = [name for _ in range(n_steps) for name in TECH_COLS]
    fund = [name for _ in range(n_reports) for name in FUND_COLS]
    return {"technical": tech, "fundamental": fund, "both": tech + fund}[data_type]


def feature_name_grid(data_type, kind, shape):
    """
    For ONE example of the model input: which feature name sits in every cell.
    `shape` is the shape of one example (X.shape[1:]).

      flat (XGBoost)         -> (columns,)              e.g. 'rsi_14' appears 60 times (one per day)
      sequence, technical    -> (60 days, 19)           every day has the 19 technical names
      sequence, fundamental  -> (2 reports, 13)         every report has the 13 fundamental names
      sequence, both         -> (60 days, 19 + 2 x 13)  the 2 reports are copied onto every day

    The permutation importance (ml/importance.py) uses this to shuffle ALL cells of one feature.
    """
    if kind == "flat":
        n_steps = (shape[0] - (config.FUND_REPORTS * len(FUND_COLS) if data_type == "both" else 0)) // len(TECH_COLS)
        names = flat_feature_names(data_type, n_steps=max(n_steps, 0))
        return np.array(names, dtype=object).reshape(shape)
    per_step = {"technical": TECH_COLS, "fundamental": FUND_COLS,
                "both": TECH_COLS + FUND_COLS * config.FUND_REPORTS}[data_type]
    return np.tile(np.array(per_step, dtype=object), (shape[0], 1)).reshape(shape)
