# 09 · Configuration

Every setting lives in [`config.py`](../config.py). After changing the companies, dates, windows or labels, run steps 3, 4 and 5 again, and step 1 first if new symbols were added.

## Settings in `config.py`

### Companies and benchmarks

| Setting | Phase-1 value | Meaning |
| --- | --- | --- |
| `COMPANIES` | 60 entries of (Yahoo ticker, name, sector) | The stock universe, 12 per sector |
| `BANK_SECTOR` | `"Banking"` | Stocks in this sector get `is_bank = 1` |
| `BENCHMARK`, `BENCHMARK_NAME` | `"^NSEI"`, `"NIFTY 50"` | Market index for question 1 |
| `SECTOR_INDEX` | sector → (Yahoo symbol, name) for the 5 sectors | Index for question 2 |
| `INDICES` | NIFTY 50 followed by the 5 sector indices | Order of the indices in the watchlist |

### Dates and windows

| Setting | Phase-1 value | Meaning |
| --- | --- | --- |
| `START_DATE`, `END_DATE` | `"2017-01-01"`, `"2025-12-31"` | Price download range (the end date is exclusive) |
| `TEST_YEARS` | `[2022, 2023, 2024, 2025]` | Walk-forward test years |
| `WINDOW` | 60 | Trading days of technical data per example |
| `HORIZON` | 20 | Trading days ahead that the answers cover |
| `SAMPLE_EVERY` | 5 | One example per stock every 5 trading days |
| `FIRST_SAMPLE_OFFSET` | 190 | Trading days skipped so that 120-day features have history |
| `FUND_REPORTS` | 2 | Yearly reports per example (more reports = later first example = less data) |
| `REPORT_LAG_DAYS` | 90 | Days after a year ends before its report counts as public |
| `TARGETS` | `nifty`: "Beats NIFTY 50", `sector`: "Beats its sector index" | The two questions; every model is trained for each |

### Outliers and validation

| Setting | Phase-1 value | Meaning |
| --- | --- | --- |
| `BAD_TICK_JUMP` | 0.40 | A one-day move above 40% that reverses the next day is a bad tick |
| `WINSOR_LOW`, `WINSOR_HIGH` | 1.0, 99.0 | Percentiles for cutting extreme values (learned on training rows) |
| `SCALE_CLIP` | 5.0 | Largest absolute value after standardising |
| `EMBARGO_DAYS` | 35 | Gap before each test year and before the validation slice |
| `VAL_FRACTION` | 0.15 | Share of the latest training dates used for early stopping |
| `REFIT_ON_FULL` | `True` | Retrain on fit + validation rows after early stopping |

### Training and importance

| Setting | Phase-1 value | Meaning |
| --- | --- | --- |
| `SEEDS` | `[0, 1, 2]` | Random seeds per experiment |
| `MAX_EPOCHS`, `PATIENCE` | 30, 5 | Network training limit and early-stopping patience |
| `GRAD_CLIP` | 1.0 | Gradient-norm limit for the networks |
| `DEFAULT_PARAMS` | see [05 · Models and training](05_models_and_training.md#the-three-models) | Model settings used when `results/best_params.json` does not exist |
| `IMPORTANCE_ROWS` | 2000 | Test examples used for permutation importance |

### Folders

| Setting | Folder |
| --- | --- |
| `PRICES_DIR` | `data/raw/prices` (step 1 saves one CSV per symbol here) |
| `FUNDAMENTALS_DIR` | `data/raw/fundamentals` (one Screener `.xlsx` per company, saved by hand) |
| `PROCESSED_DIR` | `data/processed` (tables built by steps 2 and 3) |
| `RESULTS_DIR` | `results` (everything the website shows) |
| `DEMO_MARKER` | `data/DEMO_DATA.txt` (exists only while fake demo data is in use) |

`price_file(symbol)` turns a symbol into a file name: `^NSEI` → `INDEX_NSEI.csv`, `M&M.NS` → `MANDM.NS.csv`.

## Command-line options

| Command | Option | Effect |
| --- | --- | --- |
| `python run_all.py` | (none) | Steps 1, 2, 3, 4, 5 on real data |
| | `--demo` | Fake data and a quick run, no internet needed (refuses if real data is present) |
| | `--quick` | Quick training run; the numbers mean nothing |
| | `--skip-download` | Skip step 1 because prices are already saved |
| | `--tune` | Run step 6 before step 4 |
| `python -m ml.step1_get_prices` | `--refresh` | Download existing files again |
| `python -m ml.step2_get_fundamentals` | `--check` | Only list which Excel files matched which company |
| `python -m ml.step4_train_and_compare` | `--target nifty`, `sector` or `all` | Train one question or both (default `all`) |
| | `--fresh` | Ignore earlier runs and start over |
| | `--check-leaks` | Run the shuffled-answers leak check |
| | `--quick` | Tiny run, written to `*_quick.csv` files |
| `python -m ml.step5_export_results` | `--quick` | Export the quick-run CSV files |
| `python -m ml.step6_tune_models` | `--models xgboost,lstm` | Tune only the listed models (comma-separated) |
| | `--quick` | Tiny check that tuning runs |
| `python -m ml.make_demo_data` | (none) / `--clean` | Create fake data / delete it again |

## Environment and ports

| Where | Setting | Default |
| --- | --- | --- |
| Backend (`npm start`) | `PORT` environment variable | 4000 |
| Frontend dev server (`npm run dev`) | `server.port` in [`vite.config.js`](../frontend/vite.config.js) | 5173 |
| Frontend dev server | `server.proxy` sends `/api` to | `http://localhost:4000` |

## Two outputs shared by quick and real runs

- `step5 --quick` writes the same four JSON files the website reads. The page then shows a **QUICK TEST** badge until `python -m ml.step5_export_results` runs again without `--quick`.
- `step6 --quick` writes `results/best_params.json`, and step 4 uses that file from then on. Delete it before a real run if it came from a quick tuning.

---

Previous: [08 · Website guide](08_website.md) · Next: [10 · Testing](10_testing.md)
