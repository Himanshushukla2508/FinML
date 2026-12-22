"""
STEP 2 of 5  -  read the Screener.in Excel files (fundamental data).

Reads one Excel file per company from data/fundamentals and writes ONE yearly table:
data/processed/fundamentals.csv

Run:  python -m ml.step2_get_fundamentals --check   (shows which companies still need a file)
      python -m ml.step2_get_fundamentals           (builds data/processed/fundamentals.csv)

HOW TO GET THE FILES (you do this by hand, Screener has no free bulk download)
  1. Log in at https://www.screener.in  (free account)
  2. Open a company, for example https://www.screener.in/company/TCS/consolidated/
  3. Click "Export to Excel".
  4. Save it in  data/raw/fundamentals/  and name it after the ticker:  TCS.xlsx
     (the list of names is in docs/Project_Explained.pdf and in config.py)

What we take from the tab called "Data Sheet" (yearly numbers only):
  Profit & Loss : sales, other income, depreciation, interest, profit before tax, net profit
  Balance Sheet : share capital, reserves, borrowings
  Cash Flow     : cash from operating activity
  Derived       : adjusted number of shares (used for the "is the stock cheap?" features)
"""
import argparse
import difflib
import re
import sys

import numpy as np
import pandas as pd

import config

# column we want  ->  row labels Screener may use for it (lower case, see clean())
PROFIT_LOSS = {
    "sales":        ["sales", "revenue"],
    "other_income": ["other income"],
    "depreciation": ["depreciation"],
    "interest":     ["interest"],
    "pbt":          ["profit before tax"],
    "net_profit":   ["net profit", "profit after tax"],
}
BALANCE_SHEET = {
    "equity_capital": ["equity share capital", "share capital"],
    "reserves":       ["reserves"],
    "borrowings":     ["borrowings"],
}
CASH_FLOW = {
    "cash_from_operations": ["cash from operating activity", "cash from operating activities"],
}
SHARES_LABEL = ["adjusted equity shares in cr"]
REQUIRED = ["sales", "pbt", "net_profit", "equity_capital", "reserves", "borrowings"]
SECTION_TITLES = ["meta", "profit loss", "quarters", "balance sheet", "cash flow", "derived", "price"]


def clean(text) -> str:
    """'Profit & Loss' -> 'profit loss'  (lowercase letters and digits only)."""
    if text is None or (isinstance(text, float) and np.isnan(text)):
        return ""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", str(text).lower())).strip()


def find_section(sheet: pd.DataFrame, title: str):
    """Return (first_row, last_row) of a section such as 'balance sheet', or None."""
    labels = [clean(v) for v in sheet.iloc[:, 0]]
    if title not in labels:
        return None
    start = labels.index(title)
    stop = len(labels)
    for r in range(start + 1, len(labels)):
        if labels[r] in SECTION_TITLES:
            stop = r
            break
    return start, stop


def read_block(sheet: pd.DataFrame, title: str, wanted: dict):
    """Read one yearly block into a table with one row per fiscal year."""
    bounds = find_section(sheet, title)
    if bounds is None:
        return None
    start, stop = bounds
    labels = {r: clean(sheet.iat[r, 0]) for r in range(start, stop)}

    date_row = next((r for r, lab in labels.items() if lab == "report date"), None)
    if date_row is None:
        return None
    dates = pd.to_datetime(sheet.iloc[date_row, 1:], errors="coerce")
    ok = dates.notna().values
    out = pd.DataFrame({"report_date": dates[ok].values})

    for column, names in wanted.items():
        row = next((r for r, lab in labels.items() if lab in names), None)
        if row is None:
            out[column] = np.nan
        else:
            out[column] = pd.to_numeric(sheet.iloc[row, 1:], errors="coerce")[ok].values
    return out


def read_shares(sheet: pd.DataFrame):
    """
    The "Derived" block has no date row of its own: its columns line up with the Balance Sheet
    columns. So we take the dates from the Balance Sheet and the numbers from the Derived row.
    """
    derived = find_section(sheet, "derived")
    balance = find_section(sheet, "balance sheet")
    if derived is None or balance is None:
        return None
    row = next((r for r in range(*derived) if clean(sheet.iat[r, 0]) in SHARES_LABEL), None)
    date_row = next((r for r in range(*balance) if clean(sheet.iat[r, 0]) == "report date"), None)
    if row is None or date_row is None:
        return None
    dates = pd.to_datetime(sheet.iloc[date_row, 1:], errors="coerce")
    ok = dates.notna().values
    return pd.DataFrame({"report_date": dates[ok].values,
                         "adjusted_shares_cr": pd.to_numeric(sheet.iloc[row, 1:], errors="coerce")[ok].values})


def read_screener_file(path):
    """One Screener .xlsx -> yearly table (or None if it cannot be read)."""
    try:
        sheets = pd.read_excel(path, sheet_name=None, header=None)
    except Exception as err:
        print(f"      cannot open file: {err}")
        return None
    # Screener puts everything on a tab called "Data Sheet"
    sheet = next((df for name, df in sheets.items() if clean(name) == "data sheet"),
                 max(sheets.values(), key=lambda d: d.shape[1]))

    pl = read_block(sheet, "profit loss", PROFIT_LOSS)
    bs = read_block(sheet, "balance sheet", BALANCE_SHEET)
    cf = read_block(sheet, "cash flow", CASH_FLOW)
    if pl is None or bs is None:
        print("      could not find the 'Profit & Loss' or 'Balance Sheet' block")
        return None

    table = pl.merge(bs, on="report_date", how="left")
    table = table.merge(cf, on="report_date", how="left") if cf is not None else table.assign(cash_from_operations=np.nan)
    shares = read_shares(sheet)
    table = table.merge(shares, on="report_date", how="left") if shares is not None else table.assign(adjusted_shares_cr=np.nan)

    missing = [c for c in REQUIRED if table[c].isna().all()]
    if missing:
        print(f"      missing rows: {missing}")
        return None
    return table.sort_values("report_date").reset_index(drop=True)


# ------------------------------------------------------ matching file names --
def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower().replace("&", "and"))


def match_files():
    """Pair every ticker with its Excel file. Returns (matches, leftover_files)."""
    files = [f for f in config.FUNDAMENTALS_DIR.glob("*.xls*") if not f.name.startswith("~$")]
    matches, free = {}, list(files)

    for ticker in config.TICKERS:                       # pass 1: exact ticker or exact company name
        keys = {squash(ticker.replace(".NS", "")), squash(config.NAMES[ticker])}
        hit = next((f for f in free if squash(f.stem) in keys), None)
        if hit:
            matches[ticker] = hit
            free.remove(hit)

    for ticker in config.TICKERS:                       # pass 2: a very similar name
        if ticker in matches:
            continue
        target = squash(config.NAMES[ticker])
        scored = [(difflib.SequenceMatcher(None, squash(f.stem), target).ratio(), f) for f in free]
        if scored:
            score, best = max(scored, key=lambda x: x[0])
            if score >= 0.85:
                matches[ticker] = best
                free.remove(best)
    return matches, free


def check():
    matches, leftover = match_files()
    print(f"\nMatched {len(matches)} of {len(config.TICKERS)} companies:\n")
    for t in config.TICKERS:
        if t in matches:
            print(f"  ok       {t:<15} <- {matches[t].name}")
        else:
            print(f"  MISSING  {t:<15} ({config.NAMES[t]})  -> save as {t.replace('.NS', '')}.xlsx")
    if leftover:
        print("\nFiles that matched no company (rename them to the ticker):")
        for f in leftover:
            print(f"  {f.name}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only show which files are found")
    args = ap.parse_args()
    config.FUNDAMENTALS_DIR.mkdir(parents=True, exist_ok=True)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    if args.check:
        check()
        return

    matches, _ = match_files()
    if not matches:
        sys.exit(f"No Excel files found in {config.FUNDAMENTALS_DIR}\n"
                 "Read docs/How_To_Start.pdf, Part 2, step 2.")

    frames = []
    for ticker in config.TICKERS:
        if ticker not in matches:
            continue
        print(f"  {ticker:<15}", end=" ")
        table = read_screener_file(matches[ticker])
        if table is None or table.empty:
            continue
        table.insert(0, "ticker", ticker)
        frames.append(table)
        print(f"{len(table)} yearly reports")

    if not frames:
        sys.exit("No file could be read.")
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(config.PROCESSED_DIR / "fundamentals.csv", index=False)

    left = [t for t in config.TICKERS if t not in set(out["ticker"])]
    print(f"\nSaved fundamentals for {out['ticker'].nunique()} companies.")
    if left:
        print(f"Still missing ({len(left)}): {', '.join(left)}")
        print("Those companies are skipped in all experiments until you add their files.")


if __name__ == "__main__":
    main()
