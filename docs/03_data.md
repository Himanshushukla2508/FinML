# 03 · Data

Phase-1 used 66 daily price files (60 stocks, the NIFTY 50 and 5 sector indices) and 60 Screener.in exports, which gave 599 yearly reports and 21,527 examples dated from 5 April 2018 to 26 November 2025.

## The stock universe

5 sectors × 12 companies. Every stock is compared with the NIFTY 50 (question 1) and with its own sector index (question 2).

| Sector | Sector index (Yahoo symbol) | Companies (NSE ticker; Yahoo adds `.NS`) |
| --- | --- | --- |
| Banking | NIFTY Bank (`^NSEBANK`) | HDFCBANK, ICICIBANK, SBIN, AXISBANK, KOTAKBANK, INDUSINDBK, BANKBARODA, CANBK, PNB, IDFCFIRSTB, FEDERALBNK, YESBANK |
| FMCG | NIFTY FMCG (`^CNXFMCG`) | HINDUNILVR, ITC, NESTLEIND, BRITANNIA, DABUR, MARICO, GODREJCP, COLPAL, TATACONSUM, VBL, EMAMILTD, PATANJALI |
| IT | NIFTY IT (`^CNXIT`) | TCS, INFY, HCLTECH, WIPRO, TECHM, PERSISTENT, COFORGE, TATAELXSI, MPHASIS, OFSS, KPITTECH, CYIENT |
| Real Estate | NIFTY Realty (`^CNXREALTY`) | DLF, GODREJPROP, OBEROIRLTY, PHOENIXLTD, PRESTIGE, SOBHA, BRIGADE, LODHA, MAHLIFE, SUNTECK, PURVA, KOLTEPATIL |
| Healthcare | NIFTY Pharma (`^CNXPHARMA`) | SUNPHARMA, DRREDDY, CIPLA, DIVISLAB, APOLLOHOSP, MAXHEALTH, FORTIS, LUPIN, AUROPHARMA, ZYDUSLIFE, TORNTPHARM, ALKEM |

The market benchmark is the NIFTY 50 (`^NSEI`). Notes on the list:

- **Healthcare uses NIFTY Pharma**, because no long-running healthcare index is available on Yahoo. Nine of the twelve companies make drugs; Apollo Hospitals, Max Healthcare and Fortis are hospital chains.
- **Tata Elxsi replaced LTIMindtree.** LTIMindtree's NSE symbol changed from LTIM to LTM in February 2026 and Yahoo stopped serving `LTIM.NS`.
- **Short histories are fine.** Lodha (193 examples), Max Healthcare (225) and KPIT (291) listed later, so they simply have no examples before their data starts.
- The full list, with company names, is `COMPANIES` in [`config.py`](../config.py).

## Prices (step 1)

- **Source:** Yahoo Finance through `yfinance`, daily open, high, low, close and volume.
- **Range:** 1 January 2017 to 30 December 2025 (the configured end date of 31 December is exclusive). The NIFTY 50 file has 2,219 trading days.
- **Adjustment:** stock prices use `auto_adjust=True`, so splits, bonus issues and dividends are adjusted. Index levels are price-only.
- **Files:** one CSV per symbol in `data/raw/prices/`, columns `Date,Open,High,Low,Close,Volume`. The file name comes from the symbol: `^NSEI` becomes `INDEX_NSEI.csv`, and an `&` becomes `AND`.
- **Indices** have no real volume on Yahoo, so the website hides volume bars for them.
- **Failures:** a symbol that fails is reported at the end; a second run retries only the missing files.

## Yearly reports (step 2)

**Source:** Screener.in's "Export to Excel" for each company, saved by hand in `data/raw/fundamentals/` and named after the ticker without `.NS` (for example `TCS.xlsx`).

Step 2 reads the **Data Sheet** tab, yearly numbers only:

| Part | Rows read |
| --- | --- |
| Profit and loss | Sales, other income, depreciation, interest, profit before tax, net profit |
| Balance sheet | Share capital, reserves, borrowings |
| Cash flow | Cash from operating activity |
| Derived | Adjusted number of shares (in crore), used for the valuation features |

**Matching a file to a company** happens in two passes: first an exact match of the file name with the ticker or the company name; then, for companies still unmatched, the most similar file name if it is at least 85% similar to the company name. Excel lock files (`~$...`) are ignored. `python -m ml.step2_get_fundamentals --check` lists every match and every leftover file.

**A file is rejected** when a required row is empty: sales, profit before tax, net profit, share capital, reserves or borrowings. Companies without a usable file are skipped in all experiments and listed as "Still missing".

## Cleaning

1. Rows without a positive closing price are dropped.
2. Missing or negative volume becomes 0; High and Low are repaired so that High is the day's largest price and Low its smallest.
3. A **bad tick**, a one-day move above 40% that reverses the next day, is removed. A real crash that stays down is kept. Moves above 40% were flagged for IndusInd Bank, Punjab National Bank, Yes Bank and Patanjali Foods.
4. Extreme feature values are winsorized at the 1st and 99th percentile of the training rows of each fold, and only then standardised (see [05 · Models and training](05_models_and_training.md)).

## When a sector index is missing

If a sector index file cannot be downloaded, step 3 prints a warning and compares that sector's stocks with the equal-weight average of the 12 stocks instead, so the project still runs. In Phase-1 all five sector indices were downloaded.

## Class balance

Over all 21,527 examples, 50.0% beat the NIFTY 50 and 51.1% beat their sector index. The share changes a lot by year: in 2023, 59.4% of the test examples beat the NIFTY 50; in 2025, only 43.7% did. See [06 · Evaluation and results](06_evaluation_and_results.md).

---

Previous: [02 · Architecture](02_architecture.md) · Next: [04 · Features and labels](04_features_and_labels.md)
