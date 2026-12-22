"""
features.py  -  turns raw prices and yearly financials into model-ready numbers.

GOLDEN RULE: a feature may only use information that was known ON THAT DAY.
(tests/test_features.py checks this rule.)

Every feature is a ratio or a percentage, never a raw price, so a Rs 5000 stock
and a Rs 50 stock look comparable to the models.

There are three groups:
  TECH_COLS  19 numbers per day, built from prices and volume (a "technical" view)
  FUND ratio 8 numbers per yearly report (a "fundamental" view of company health)
  FUND extra 2 flags + 3 valuation numbers (is it a bank? is the stock cheap?)
"""
import numpy as np
import pandas as pd

import config

# =========================================================== TECHNICAL ========
TECH_COLS = [
    "ret_1d",              # today's % change
    "ret_5d",              # % change over 5 days
    "ret_20d",             # % change over 20 days (about 1 month)
    "ret_60d",             # % change over 60 days  (momentum)
    "ret_120d",            # % change over 120 days (momentum, about 6 months)
    "volatility_10d",      # how jumpy the last 10 days were
    "rsi_14",              # momentum from 0 to 1 (high = rose a lot recently)
    "macd_hist",           # trend strength as % of price
    "bollinger_pos",       # where the price sits inside its normal 20-day range
    "sma20_gap",           # % distance from the 20-day average price
    "volume_ratio",        # today's volume vs the 20-day average (log)
    "range_pct",           # the day's high-low swing as % of price
    "rel_ret_1d",          # today's % change minus NIFTY's
    "rel_ret_20d",         # 20-day % change minus NIFTY's
    "rel_ret_60d",         # 60-day % change minus NIFTY's
    "sector_rel_ret_20d",  # 20-day % change minus its own sector index's
    "dist_high_120d",      # how far below the 120-day high the price is (0 = at the high)
    "market_ret_20d",      # NIFTY's own 20-day % change (is the whole market rising?)
    "market_vol_20d",      # how jumpy NIFTY has been (is the market nervous?)
]

# Which column of TECH_COLS is the 120-day momentum. The "momentum baseline" in step 4 uses it.
MOMENTUM_COL = TECH_COLS.index("ret_120d")


def equal_weight_index(close_by_ticker: dict) -> pd.Series:
    """
    A home-made index: every day, the AVERAGE % change of the given stocks, chained together
    (starts at 100). Used for a sector only when its real NSE sector index could not be downloaded.
    """
    daily = pd.concat([c.pct_change() for c in close_by_ticker.values()], axis=1).mean(axis=1)
    return 100 * (1 + daily.fillna(0)).cumprod()


def technical_features(px: pd.DataFrame, index_close: pd.Series, sector_close=None) -> pd.DataFrame:
    """
    px: Open/High/Low/Close/Volume indexed by date.   index_close: the NIFTY 50 close.
    sector_close: the close of this stock's sector index (optional).
    Returns one row per day with the TECH_COLS columns.
    """
    close, high, low, vol = px["Close"], px["High"], px["Low"], px["Volume"]
    ret = close.pct_change()
    idx = index_close.reindex(px.index).ffill()          # NIFTY on the same days as this stock
    idx_ret = idx.pct_change()

    f = pd.DataFrame(index=px.index)
    f["ret_1d"] = ret
    f["ret_5d"] = close.pct_change(5)
    f["ret_20d"] = close.pct_change(20)
    f["ret_60d"] = close.pct_change(60)
    f["ret_120d"] = close.pct_change(120)
    f["volatility_10d"] = ret.rolling(10).std()

    # RSI: average up-moves compared with average down-moves
    change = close.diff()
    up = change.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    down = (-change.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    f["rsi_14"] = (100 - 100 / (1 + up / down)) / 100

    # MACD histogram, divided by price so it is comparable between stocks
    macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    f["macd_hist"] = (macd - macd.ewm(span=9, adjust=False).mean()) / close

    sma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()
    f["bollinger_pos"] = (close - sma20) / (2 * std20)
    f["sma20_gap"] = close / sma20 - 1

    f["volume_ratio"] = np.log((vol + 1) / (vol.rolling(20).mean() + 1))
    f["range_pct"] = (high - low) / close

    f["rel_ret_1d"] = ret - idx_ret
    f["rel_ret_20d"] = f["ret_20d"] - idx.pct_change(20)
    f["rel_ret_60d"] = f["ret_60d"] - idx.pct_change(60)
    if sector_close is None:
        f["sector_rel_ret_20d"] = 0.0
    else:
        sector = sector_close.reindex(px.index).ffill()
        f["sector_rel_ret_20d"] = f["ret_20d"] - sector.pct_change(20)
    f["dist_high_120d"] = close / close.rolling(120).max() - 1
    f["market_ret_20d"] = idx.pct_change(20)
    f["market_vol_20d"] = idx_ret.rolling(20).std()

    return f[TECH_COLS].replace([np.inf, -np.inf], np.nan)


# ========================================================== FUNDAMENTAL =======
RATIO_COLS = [
    "sales_growth",      # % growth in sales vs last year
    "profit_growth",     # % growth in net profit vs last year
    "operating_margin",  # operating profit / sales
    "net_margin",        # net profit / sales
    "roe",               # net profit / shareholders' money (return on equity)
    "debt_to_equity",    # borrowings / shareholders' money
    "interest_cover",    # operating profit / interest paid
    "cash_flow_margin",  # cash from operations / sales
]
FLAG_COLS = [
    "is_bank",           # 1 for banks (their ratios mean something different), else 0
    "cash_flow_missing", # 1 if the cash-flow number was missing (it is filled with a neutral value)
]
VALUATION_COLS = [
    "earnings_yield",    # yearly net profit / market value  (high = cheap)
    "book_to_price",     # shareholders' money / market value (high = cheap)
    "sales_to_price",    # yearly sales / market value        (high = cheap)
]
FUND_COLS = RATIO_COLS + FLAG_COLS + VALUATION_COLS           # 13 numbers per report


def _growth(series: pd.Series) -> pd.Series:
    """Year-on-year growth. abs() in the bottom so a loss turning into profit is not 'negative'."""
    prev = series.shift(1)
    return (series - prev) / prev.abs().replace(0, np.nan)


def fundamental_features(annual: pd.DataFrame, is_bank: bool = False) -> pd.DataFrame:
    """
    annual: one company's yearly table (columns written by step 2).
    Returns one row per report with RATIO_COLS + FLAG_COLS, the raw numbers needed later for the
    valuation features, and `available_date` (the day the report became public).
    """
    a = annual.sort_values("report_date").reset_index(drop=True)
    sales = a["sales"].replace(0, np.nan)
    net_worth = (a["equity_capital"] + a["reserves"]).replace(0, np.nan)
    operating_profit = a["pbt"] - a["other_income"] + a["depreciation"] + a["interest"]

    f = pd.DataFrame({"report_date": pd.to_datetime(a["report_date"])})
    # The .clip() lines are a first safety net against absurd ratios (tiny denominators).
    f["sales_growth"] = _growth(a["sales"]).clip(-1, 3)
    f["profit_growth"] = _growth(a["net_profit"]).clip(-1, 3)
    f["operating_margin"] = (operating_profit / sales).clip(-1, 1)
    f["net_margin"] = (a["net_profit"] / sales).clip(-1, 1)
    f["roe"] = (a["net_profit"] / net_worth).clip(-1, 1)
    f["debt_to_equity"] = (a["borrowings"] / net_worth).clip(-5, 10)
    cover = operating_profit / a["interest"].replace(0, np.nan)
    # No interest paid = very safe company (only for non-banks; for a bank we leave it empty).
    f["interest_cover"] = (cover if is_bank else cover.fillna(50)).clip(-10, 50)
    f["cash_flow_margin"] = (a["cash_from_operations"] / sales).clip(-1, 1)

    f["is_bank"] = 1.0 if is_bank else 0.0
    f["cash_flow_missing"] = a["cash_from_operations"].isna().astype(float)

    # raw numbers kept for the valuation features
    f["profit_abs"] = a["net_profit"]
    f["net_worth_abs"] = net_worth
    f["sales_abs"] = sales
    f["shares_cr"] = a["adjusted_shares_cr"] if "adjusted_shares_cr" in a else np.nan

    # THE IMPORTANT LINE: a report is only usable some time after the year ends.
    f["available_date"] = f["report_date"] + pd.Timedelta(days=config.REPORT_LAG_DAYS)
    return f.reset_index(drop=True)


def reports_as_of(fund: pd.DataFrame, date, n: int, price: float):
    """
    The last `n` reports that were already public on `date`, oldest first, as an
    (n, len(FUND_COLS)) array. Returns None if fewer than n reports are public.

    `price` is the stock's price on `date`. It is used for the 3 valuation numbers:
    market value = price x number of shares (in crore, the same unit as the financials).
    """
    public = fund[fund["available_date"] <= pd.Timestamp(date)]
    if len(public) < n:
        return None
    last = public.tail(n)

    base = last[RATIO_COLS + FLAG_COLS].to_numpy(dtype="float64")

    shares = last["shares_cr"].iloc[-1]                     # share count of the newest report
    market_value = price * shares if (pd.notna(shares) and shares > 0) else np.nan
    valuation = np.column_stack([
        (last["profit_abs"] / market_value).clip(-1, 1),       # earnings_yield
        (last["net_worth_abs"] / market_value).clip(-1, 10),  # book_to_price
        (last["sales_abs"] / market_value).clip(0, 20),       # sales_to_price
    ]).astype("float64")
    return np.concatenate([base, valuation], axis=1)
