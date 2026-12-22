# 04 · Features and labels

One example is one stock on one day: the last 60 trading days of 19 technical values, plus the last 2 public yearly reports of 13 values, with two yes/no answers taken from the next 20 trading days.

The golden rule of [`ml/features.py`](../ml/features.py): a feature may only use information that was known on that day. [`tests/test_features.py`](../tests/test_features.py) checks it.

## Technical features (19 per day, `TECH_COLS`)

Every feature is a ratio or a percentage, never a raw price, so a ₹5,000 share and a ₹50 share look alike to the models.

| Feature | How it is computed |
| --- | --- |
| `ret_1d`, `ret_5d`, `ret_20d` | Percentage change of the close over 1, 5 and 20 days |
| `ret_60d`, `ret_120d` | Percentage change over 60 and 120 days (momentum) |
| `volatility_10d` | Standard deviation of daily changes over the last 10 days |
| `rsi_14` | 14-day Relative Strength Index (smoothed average up-moves vs down-moves), scaled to 0–1 |
| `macd_hist` | MACD histogram (12/26-day EMAs, 9-day signal) divided by the price |
| `bollinger_pos` | (close − 20-day average) / (2 × 20-day standard deviation) |
| `sma20_gap` | close / 20-day average − 1 |
| `volume_ratio` | log((volume + 1) / (20-day average volume + 1)) |
| `range_pct` | (high − low) / close |
| `rel_ret_1d`, `rel_ret_20d`, `rel_ret_60d` | The stock's change minus the NIFTY 50's change over 1, 20 and 60 days |
| `sector_rel_ret_20d` | 20-day change minus the sector index's 20-day change |
| `dist_high_120d` | close / 120-day highest close − 1 (0 = at the high) |
| `market_ret_20d` | The NIFTY 50's own 20-day change |
| `market_vol_20d` | Standard deviation of the NIFTY 50's daily changes over 20 days |

## Fundamental features (13 per report, `FUND_COLS`)

Operating profit is computed as profit before tax − other income + depreciation + interest. "Net worth" is share capital + reserves.

| Group | Feature | How it is computed | Limits |
| --- | --- | --- | --- |
| Ratios | `sales_growth` | Growth on the previous year's sales (divided by its absolute value) | −100% to +300% |
| Ratios | `profit_growth` | Growth on the previous year's net profit (same rule) | −100% to +300% |
| Ratios | `operating_margin` | Operating profit / sales | −1 to 1 |
| Ratios | `net_margin` | Net profit / sales | −1 to 1 |
| Ratios | `roe` | Net profit / net worth | −1 to 1 |
| Ratios | `debt_to_equity` | Borrowings / net worth | −5 to 10 |
| Ratios | `interest_cover` | Operating profit / interest; 50 when a non-bank pays no interest, left empty for banks | −10 to 50 |
| Ratios | `cash_flow_margin` | Cash from operations / sales | −1 to 1 |
| Flags | `is_bank` | 1 for the 12 banks, whose debt ratios mean something different | |
| Flags | `cash_flow_missing` | 1 when the cash-flow number was missing | |
| Valuation | `earnings_yield` | Net profit / market value | −1 to 1 |
| Valuation | `book_to_price` | Net worth / market value | −1 to 10 |
| Valuation | `sales_to_price` | Sales / market value | 0 to 20 |

Market value = the stock's price on the example day × the adjusted share count (in crore) of the newest public report. The valuation features therefore change every day, while the other ten change once a year.

## How an example is built

1. **Sample days** are NIFTY 50 trading days: the first 190 are skipped so that the 120-day features have enough history, then every 5th day is used.
2. **Technical window:** the 60 trading days ending on the example day itself, never later.
3. **Reports:** a yearly report counts as public 90 days after its year ends (`available_date = report_date + 90 days`). The example takes the last 2 public reports, oldest first, and is skipped if fewer than 2 exist.
4. **Answers:** the next 20 trading days decide both labels.

With P = the stock's close, N = the NIFTY 50 and S = the stock's sector index:

```text
stock_return  = P[t+20] / P[t] - 1
nifty_return  = N[t+20] / N[t] - 1
sector_return = S[t+20] / S[t] - 1

y_nifty  = 1 if stock_return > nifty_return  else 0
y_sector = 1 if stock_return > sector_return else 0
```

A tie counts as "no". The returns and both labels are stored in `data/processed/dataset_meta.csv` next to the ticker and date.

## What the models receive

The same numbers reach all three models, in two shapes:

| Data type | XGBoost (one flat row) | LSTM and Transformer (a sequence) |
| --- | --- | --- |
| Technical | 1,140 columns (60 days × 19) | 60 steps × 19 values |
| Fundamental | 26 columns (2 reports × 13) | 2 steps × 13 values |
| Both | 1,166 columns | 60 steps × 45 values (the 26 report values copied onto every day) |

## The dataset in numbers

| | Value |
| --- | --- |
| Examples | 21,527, from 5 April 2018 to 26 November 2025 |
| Beat the NIFTY 50 | 50.0% of all examples |
| Beat their sector index | 51.1% of all examples |
| Most examples for one stock | Varun Beverages, 378 |
| Fewest | Lodha 193, Max Healthcare 225, KPIT 291, Nestlé India 329 |

---

Previous: [03 · Data](03_data.md) · Next: [05 · Models and training](05_models_and_training.md)
