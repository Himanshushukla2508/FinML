# 02 · Architecture

FinML is a batch pipeline plus a read-only viewer. Python steps write plain CSV and JSON files, a small Express server hands those files to the browser, and a React page shows them. Nothing is trained or predicted while the website runs.

## The big picture

```text
 Yahoo Finance (daily prices)          Screener.in Excel exports (yearly reports)
          |                                          |
          v                                          v
 step 1  get prices                         step 2  read reports
 data/raw/prices/*.csv                      data/processed/fundamentals.csv
          |                                          |
          +--------------------+---------------------+
                               v
                    step 3  build dataset            data/processed/dataset.npz
                               |
 step 6  tune (optional) ------+-----> results/best_params.json
                               v
                    step 4  train and compare        results/all_runs.csv, predictions.csv, ...
                               v
                    step 5  export results           results/summary.json, stocks.json, ...
                               v
                    Express API (backend/, read-only, port 4000)
                               v
                    React website (frontend/)
```

Steps 1 and 2 do not depend on each other; step 3 joins their outputs. The API re-reads a result file when it changes on disk, so a new export from step 5 appears on the website without a restart.

## Who writes and reads each file

| File | Written by | Read by |
| --- | --- | --- |
| `data/raw/prices/<symbol>.csv` (66 files) | Step 1 | Step 3, step 5, the API (candles) |
| `data/raw/fundamentals/<TICKER>.xlsx` (60 files) | You, from Screener.in | Step 2 |
| `data/processed/fundamentals.csv` | Step 2 | Step 3 |
| `data/processed/dataset.npz`, `dataset_meta.csv` | Step 3 | Steps 4, 5 and 6 |
| `results/best_params.json` (optional) | Step 6 | Step 4 |
| `results/all_runs.csv` | Step 4, one line per finished run | Step 5 |
| `results/baseline.csv` | Step 4 (momentum baseline per year and question) | Step 5 |
| `results/predictions.csv` | Step 4 (every test probability, seed 0) | Step 5 |
| `results/feature_importance.csv` | Step 4 (seed 0, combined data) | Step 5 |
| `results/summary.json`, `stocks.json`, `indices.json`, `features.json` | Step 5 | The API |

The data files and results are listed in `.gitignore` (only empty folders are kept), so a fresh clone has no data or results until the pipeline or the demo runs.

## Design decisions

| Decision | Reason |
| --- | --- |
| Plain files, no database | Any step can be rerun on its own, every result can be opened and checked, and the server needs no setup. |
| One interface for all models | Every model file has `fit_predict(X_tr, y_tr, X_val, y_val, X_te, seed, quick=False, params=None, refit=None)` returning `{"prob": ..., "predict": fn}`, so step 4 treats XGBoost, the LSTM and the Transformer the same way. |
| One settings file | [`config.py`](../config.py) holds the companies, dates, window sizes, outlier limits and model defaults. |
| Results saved run by run | Step 4 appends every finished run to `all_runs.csv`, so a stopped run continues where it left off. |
| Time-safe by construction | Scaling and outlier limits are learned on training rows only, and a 35-day gap separates training from validation and test data. See [05 · Models and training](05_models_and_training.md). |
| Read-only API | The server only reads result files, so nothing on the website can change a result. |

## The Python code (`ml/`)

| File | Responsibility |
| --- | --- |
| [`step1_get_prices.py`](../ml/step1_get_prices.py) | Download daily prices from Yahoo Finance with `yfinance`; only missing files unless `--refresh` |
| [`step2_get_fundamentals.py`](../ml/step2_get_fundamentals.py) | Match the Screener Excel files to companies and read their "Data Sheet" tab |
| [`step3_build_dataset.py`](../ml/step3_build_dataset.py) | Build every example and both answers (calls `dataset.build_dataset`) |
| [`step4_train_and_compare.py`](../ml/step4_train_and_compare.py) | Walk-forward training of all 216 runs, momentum baseline, permutation importance, leak check |
| [`step5_export_results.py`](../ml/step5_export_results.py) | Summarise the CSV results into the four JSON files the website reads |
| [`step6_tune_models.py`](../ml/step6_tune_models.py) | Optional small grid search on validation data |
| [`features.py`](../ml/features.py) | `technical_features` (19 columns), `fundamental_features` (13 columns), `reports_as_of` (90-day publishing lag) |
| [`dataset.py`](../ml/dataset.py) | Labels, sector benchmarks and their fallback, `make_folds`, `split_validation`, scaling, `make_input` |
| [`outliers.py`](../ml/outliers.py) | `clean_prices` (bad ticks, broken rows) and winsorizing limits |
| [`metrics.py`](../ml/metrics.py) | Accuracy, F1, ROC AUC and majority accuracy |
| [`importance.py`](../ml/importance.py) | Permutation importance, the same method for all three models |
| [`make_demo_data.py`](../ml/make_demo_data.py) | Fake prices and Screener files for an offline test; `--clean` removes them |
| [`models/__init__.py`](../ml/models/__init__.py) | Model registry, default or tuned settings (`load_params`) |
| [`models/xgboost_model.py`](../ml/models/xgboost_model.py) | Gradient-boosted trees on one flat row per example |
| [`models/lstm_model.py`](../ml/models/lstm_model.py) | One-layer LSTM on the day-by-day sequence |
| [`models/transformer_model.py`](../ml/models/transformer_model.py) | Transformer encoder with a learned position per day |
| [`models/nn_trainer.py`](../ml/models/nn_trainer.py) | Shared training loop for both networks: batches, early stopping, refit, GPU if present |

## The API (`backend/`)

| File | Responsibility |
| --- | --- |
| [`server.js`](../backend/server.js) | Express app on `PORT` (default 4000); serves `/api` and, when it exists, the built website in `frontend/dist` |
| [`src/routes.js`](../backend/src/routes.js) | The eight GET endpoints ([07 · API reference](07_api_reference.md)) |
| [`src/store.js`](../backend/src/store.js) | Reads result files and price CSVs and caches them until the file changes on disk |
| [`tests/api.test.js`](../backend/tests/api.test.js) | Seven API tests with Node's built-in test runner |

## The website (`frontend/src/`)

| File | What it draws |
| --- | --- |
| `App.jsx` | Loads all data once, keeps the theme, switches between the two tabs |
| `api.js` | One `get()` helper with readable error messages |
| `labels.js` | Display names, colours, metrics and small helpers (average chance, formatting) |
| `components/TopBar.jsx` | Logo, tabs, status badges, theme button |
| `components/Markets.jsx` | The Markets tab: watchlist, chart and the panel under it |
| `components/Watchlist.jsx` | Indices and stocks with search, sector filter and sort |
| `components/PriceChart.jsx` | Candles, line or area chart in SVG, moving averages, volume, crosshair |
| `components/Predictions.jsx` | What each model says about the chosen stock |
| `components/IndexPanel.jsx` | Which stocks may beat the chosen index |
| `components/Comparison.jsx` | The Model results tab: key numbers, 3 × 3 grid, bar chart, summary, year table |
| `components/FeatureBars.jsx` | What the models looked at (permutation importance) |

How to use the pages: [08 · Website guide](08_website.md).

---

Previous: [01 · Getting started](01_getting_started.md) · Next: [03 · Data](03_data.md)
