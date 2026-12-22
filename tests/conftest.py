"""
conftest.py  -  shared helpers for all tests.

pytest loads this file automatically. It does two things:
  1. makes sure the project folder is on Python's path (so `import config` works),
  2. offers small FAKE data sets (fixtures) that the tests use. Fake data is used on purpose:
     the tests must run in seconds and must not need internet or your real files.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def prices():
    """(prices of one fake stock, fake index closes) with 500 business days."""
    rng = np.random.default_rng(0)
    n = 500
    dates = pd.bdate_range("2020-01-01", periods=n)
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    px = pd.DataFrame({"Open": close, "High": close * 1.01, "Low": close * 0.99,
                       "Close": close, "Volume": rng.integers(1000, 5000, n)}, index=dates)
    index_close = pd.Series(1000 * np.exp(np.cumsum(rng.normal(0, 0.008, n))), index=dates)
    return px, index_close


@pytest.fixture
def annual():
    """Eight fake yearly reports of one company (same columns as step 2 writes)."""
    dates = pd.date_range("2016-03-31", periods=8, freq="YE-MAR")
    n = len(dates)
    return pd.DataFrame({
        "report_date": dates, "sales": np.linspace(1000, 2000, n),
        "other_income": 20.0, "depreciation": 50.0, "interest": 30.0,
        "pbt": np.linspace(150, 300, n), "net_profit": np.linspace(110, 220, n),
        "equity_capital": 100.0, "reserves": np.linspace(500, 1500, n),
        "borrowings": 200.0, "cash_from_operations": np.linspace(120, 250, n),
        "adjusted_shares_cr": 10.0})
