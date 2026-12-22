"""
STEP 1 of 5  -  download daily prices.

Gets daily Open/High/Low/Close/Volume of the 60 stocks, the NIFTY 50 index and the 5 sector
indices (NIFTY Bank, FMCG, IT, Realty, Pharma) from Yahoo Finance and saves one CSV per symbol
in data/raw/prices/.

Run:  python -m ml.step1_get_prices            (only downloads files that are missing)
      python -m ml.step1_get_prices --refresh  (download everything again)

Prices are "adjusted" for splits and bonus issues, so a 1:5 split does not look like an 80% crash.
Needs internet and the `yfinance` package (it is in requirements.txt).
"""
import argparse
import time

import pandas as pd

import config


def download_one(symbol: str):
    """Download one symbol. Returns a table, or None if Yahoo has nothing."""
    import yfinance as yf          # imported here so the other steps work without it
    df = yf.Ticker(symbol).history(start=config.START_DATE, end=config.END_DATE, auto_adjust=True)
    if df is None or df.empty:
        return None
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    df.index.name = "Date"
    return df[["Open", "High", "Low", "Close", "Volume"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-download existing files too")
    args = ap.parse_args()
    if config.DEMO_MARKER.exists():
        raise SystemExit("Fake demo data is still in data/. Delete it first:  python -m ml.make_demo_data --clean")

    config.PRICES_DIR.mkdir(parents=True, exist_ok=True)
    index_symbols = [sym for sym, _, _ in config.INDICES]
    symbols = config.TICKERS + index_symbols
    failed = []

    for i, sym in enumerate(symbols, 1):
        path = config.price_file(sym)
        if path.exists() and not args.refresh:
            print(f"[{i:2d}/{len(symbols)}] {sym:<15} already have it")
            continue

        df = None
        for attempt in range(3):                       # internet hiccups are common, so try 3 times
            try:
                df = download_one(sym)
                break
            except Exception as err:
                print(f"    attempt {attempt + 1} failed: {err}")
                time.sleep(2)
        if df is None:
            print(f"[{i:2d}/{len(symbols)}] {sym:<15} FAILED")
            failed.append(sym)
            continue

        df.to_csv(path)
        jumps = int((df["Close"].pct_change().abs() > config.BAD_TICK_JUMP).sum())
        note = f"   (!) {jumps} day(s) with a big move (step 3 removes the broken ones)" if jumps else ""
        print(f"[{i:2d}/{len(symbols)}] {sym:<15} {len(df):>5} rows{note}")
        time.sleep(0.5)                                # be polite to Yahoo

    if failed:
        print(f"\nFailed: {failed}\nRun the same command again; it only retries the missing ones.")
        stocks_failed = [s for s in failed if s in config.TICKERS]
        if stocks_failed:
            print("If a COMPANY keeps failing, Yahoo may have renamed or dropped it. Replace it in config.py "
                  "with another company of the same sector (and add its Screener file).")
        if any(s in index_symbols for s in failed):
            print("If a SECTOR INDEX keeps failing, step 3 still works: it compares with the average of "
                  "that sector's own stocks instead.")
    else:
        print("\nAll prices downloaded.")


if __name__ == "__main__":
    main()
