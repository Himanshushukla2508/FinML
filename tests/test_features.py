"""
Tests for ml/features.py  -  the most important rule: features never use the FUTURE.

Run all tests:  python -m pytest tests -v
"""
import numpy as np
import pandas as pd

import config
from ml.features import (FUND_COLS, TECH_COLS, fundamental_features, reports_as_of,
                         technical_features)


def test_technical_features_have_the_right_columns(prices):
    px, idx = prices
    f = technical_features(px, idx)
    assert list(f.columns) == TECH_COLS
    assert len(f) == len(px)


def test_technical_features_never_use_the_future(prices):
    """Changing prices AFTER day t must not change the features ON day t."""
    px, idx = prices
    full = technical_features(px, idx)
    t = 300
    altered = px.copy()
    altered.iloc[t + 1:, :4] *= 3.0                       # wreck all prices after day t
    changed = technical_features(altered, idx)
    pd.testing.assert_series_equal(full.iloc[t], changed.iloc[t])


def test_fundamentals_respect_the_publishing_lag(annual):
    """A yearly report may only be used 90 days after the year ends."""
    fund = fundamental_features(annual)
    year_end = pd.Timestamp("2019-03-31")
    just_before = year_end + pd.Timedelta(days=config.REPORT_LAG_DAYS - 1)
    just_after = year_end + pd.Timedelta(days=config.REPORT_LAG_DAYS)
    seen_before = fund[fund["available_date"] <= just_before]["report_date"].max()
    seen_after = fund[fund["available_date"] <= just_after]["report_date"].max()
    assert seen_before < year_end            # the 2019 report is NOT usable yet
    assert seen_after == year_end            # ...and becomes usable once the lag has passed


def test_reports_as_of_returns_none_when_too_few_reports(annual):
    fund = fundamental_features(annual)
    assert reports_as_of(fund, "2016-05-01", 2, price=100.0) is None


def test_reports_as_of_shape_and_valuation(annual):
    fund = fundamental_features(annual)
    arr = reports_as_of(fund, "2022-01-01", 2, price=50.0)
    assert arr.shape == (2, len(FUND_COLS))
    # market value = price 50 x 10 crore shares = 500 crore; net profit of the newest report / 500
    newest_profit = fund[fund["available_date"] <= pd.Timestamp("2022-01-01")]["profit_abs"].iloc[-1]
    earnings_yield = arr[-1, FUND_COLS.index("earnings_yield")]
    assert earnings_yield == np.float64(np.clip(newest_profit / 500.0, -1, 1))


def test_bank_flag_and_missing_cash_flow_flag(annual):
    annual = annual.copy()
    annual.loc[0, "cash_from_operations"] = np.nan
    bank = fundamental_features(annual, is_bank=True)
    other = fundamental_features(annual, is_bank=False)
    assert (bank["is_bank"] == 1).all() and (other["is_bank"] == 0).all()
    assert bank["cash_flow_missing"].iloc[0] == 1 and bank["cash_flow_missing"].iloc[1] == 0


def test_extreme_ratios_are_clipped(annual):
    """A tiny sales number must not create a gigantic margin."""
    annual = annual.copy()
    annual.loc[3, "sales"] = 0.0001
    fund = fundamental_features(annual)
    assert fund["operating_margin"].abs().max() <= 1
    assert fund["net_margin"].abs().max() <= 1
