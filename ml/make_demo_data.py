""" 
 "This demo file is of no use I made this file in starting for testing purpose "
make_demo_data.py  -  create FAKE data so you can test the whole project without internet.

Run:  python -m ml.make_demo_data           (create fake prices + fake Screener Excel files)
      python -m ml.make_demo_data --clean   (delete the fake data again, do this before real data)

The fake data is random, so models should score about 50%. That is the point: it proves the code
runs, and it proves nothing leaks (random data has nothing to leak). The website shows a yellow
"Demo data" banner while fake data is in use. This tool refuses to touch REAL data.
"""
import argparse
import shutil

import numpy as np
import pandas as pd

import config


def fake_prices(rng, dates, market, sector_move):
    """A random price history that moves a bit with the (fake) market and its (fake) sector."""
    beta = rng.uniform(0.6, 1.4)
    daily = 0.0002 + beta * market + sector_move + rng.normal(0, 0.012, len(dates))
    close = rng.uniform(50, 3000) * np.exp(np.cumsum(daily))
    open_ = close * (1 + rng.normal(0, 0.004, len(dates)))
    high = np.maximum(open_, close) * (1 + np.abs(rng.normal(0, 0.006, len(dates))))
    low = np.minimum(open_, close) * (1 - np.abs(rng.normal(0, 0.006, len(dates))))
    volume = rng.lognormal(13, 0.5, len(dates)).astype(int)
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume},
                        index=pd.Index(dates, name="Date"))


def fake_screener_sheet(rng, name):
    """A table laid out like Screener's 'Data Sheet' tab (labels down column A)."""
    years = pd.date_range("2016-03-31", "2025-03-31", freq="YE-MAR")
    n = len(years)
    sales = rng.uniform(2000, 90000) * np.cumprod(1 + rng.normal(0.10, 0.08, n))
    op_margin = rng.uniform(0.08, 0.30)
    depreciation = sales * rng.uniform(0.02, 0.05)
    interest = sales * rng.uniform(0.0, 0.03)
    other_income = sales * rng.uniform(0.005, 0.02)
    pbt = sales * op_margin + other_income - depreciation - interest
    net_profit = pbt * 0.75
    equity = np.full(n, rng.uniform(100, 1000))
    reserves = np.cumsum(net_profit * 0.6) + rng.uniform(2000, 20000)
    borrowings = rng.uniform(0, 1.5) * reserves * np.cumprod(1 + rng.normal(0, 0.05, n))
    cash_ops = net_profit * rng.uniform(0.8, 1.4, n)

    def row(label, values):
        return [label] + list(values)

    quarters = pd.date_range("2022-06-30", periods=12, freq="QE-MAR")
    rows = [
        ["COMPANY NAME", name],
        [],
        ["PROFIT & LOSS"],
        row("Report Date", years),
        row("Sales", sales),
        row("Other Income", other_income),
        row("Depreciation", depreciation),
        row("Interest", interest),
        row("Profit before tax", pbt),
        row("Tax", pbt * 0.25),
        row("Net profit", net_profit),
        [],
        ["Quarters"],
        row("Report Date", quarters),
        row("Sales", rng.uniform(500, 20000, 12)),
        row("Net profit", rng.uniform(50, 3000, 12)),      # must NOT be mistaken for the yearly one
        [],
        ["BALANCE SHEET"],
        row("Report Date", years),
        row("Equity Share Capital", equity),
        row("Reserves", reserves),
        row("Borrowings", borrowings),
        [],
        ["CASH FLOW:"],
        row("Report Date", years),
        row("Cash from Operating Activity", cash_ops),
        [],
        ["DERIVED:"],
        row("Adjusted Equity Shares in Cr", np.full(n, rng.uniform(10, 500))),
    ]
    # make every row the same length, so pandas does not have to pad them itself
    width = max(len(r) for r in rows)
    return pd.DataFrame([list(r) + [None] * (width - len(r)) for r in rows])


def create():
    existing = list(config.PRICES_DIR.glob("*.csv")) + list(config.FUNDAMENTALS_DIR.glob("*.xls*"))
    if existing and not config.DEMO_MARKER.exists():
        raise SystemExit("data/raw already holds real files. Demo data will not overwrite them.\n"
                         "Move them somewhere else first if you really want a demo.")
    for folder in (config.PRICES_DIR, config.FUNDAMENTALS_DIR, config.PROCESSED_DIR, config.RESULTS_DIR):
        folder.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    dates = pd.bdate_range(config.START_DATE, config.END_DATE)
    market = rng.normal(0.0004, 0.009, len(dates))

    def save_index(symbol, daily_moves, start):
        close = start * np.exp(np.cumsum(daily_moves))
        index = pd.DataFrame({"Close": close}, index=pd.Index(dates, name="Date"))
        index["Open"] = np.r_[close[0], close[:-1]] * (1 + rng.normal(0, 0.002, len(dates)))   # near yesterday's close
        index["High"] = np.maximum(index["Open"], close) * (1 + np.abs(rng.normal(0, 0.003, len(dates))))
        index["Low"] = np.minimum(index["Open"], close) * (1 - np.abs(rng.normal(0, 0.003, len(dates))))
        index["Volume"] = 0                                       # Yahoo gives no real volume for NSE indices
        index[["Open", "High", "Low", "Close", "Volume"]].to_csv(config.price_file(symbol))

    save_index(config.BENCHMARK, market, 10000)
    sector_moves = {}
    for sector, (symbol, _) in config.SECTOR_INDEX.items():
        sector_moves[sector] = rng.normal(0, 0.004, len(dates))          # what the whole sector does
        save_index(symbol, market + sector_moves[sector], rng.uniform(5000, 40000))

    for ticker in config.TICKERS:
        fake_prices(rng, dates, market, sector_moves[config.SECTORS[ticker]]).to_csv(config.price_file(ticker))
        sheet = fake_screener_sheet(rng, config.NAMES[ticker])
        sheet.to_excel(config.FUNDAMENTALS_DIR / f"{ticker.replace('.NS', '')}.xlsx",
                       sheet_name="Data Sheet", header=False, index=False)

    config.DEMO_MARKER.write_text("This folder holds FAKE demo data. Run: python -m ml.make_demo_data --clean\n")
    print(f"Created fake prices and fundamentals for {len(config.TICKERS)} companies.")


def clean():
    if not config.DEMO_MARKER.exists():
        raise SystemExit("No demo data marker found, so nothing was deleted (your real data is safe).")
    for folder in (config.PRICES_DIR, config.FUNDAMENTALS_DIR, config.PROCESSED_DIR, config.RESULTS_DIR):
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".gitkeep").touch()
    config.DEMO_MARKER.unlink()
    print("Demo data deleted. The folders are empty and ready for your real data.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean", action="store_true", help="delete the fake data")
    args = ap.parse_args()
    clean() if args.clean else create()
