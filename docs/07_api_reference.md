# 07 · API reference

The API is read-only: eight GET endpoints under `http://localhost:4000/api` that return the files written by step 5 and the price CSVs as JSON. It trains and predicts nothing.

- **Start:** `cd backend && npm start` (port from the `PORT` environment variable, default 4000).
- **Code:** [`server.js`](../backend/server.js), [`src/routes.js`](../backend/src/routes.js), [`src/store.js`](../backend/src/store.js).

## Endpoints

| Method and path | Returns | Errors |
| --- | --- | --- |
| `GET /api/health` | `{ok: true, uptime_seconds}` | – |
| `GET /api/meta` | `{ready: false}` before any results exist, otherwise the small facts the page needs first | – |
| `GET /api/summary` | `results/summary.json`: the comparison for both questions | 404 until results exist |
| `GET /api/stocks` | `results/stocks.json`: one entry per company with its newest predictions | 404 until results exist |
| `GET /api/indices` | `results/indices.json`: NIFTY 50 first, then the 5 sector indices | `[]` until results exist |
| `GET /api/features` | `results/features.json`: what each model relied on | `{}` until results exist |
| `GET /api/stocks/:ticker/prices?days=N` | The stock's entry plus `prices`, its last N daily candles | 404: unknown company, or no price file |
| `GET /api/indices/:symbol/prices?days=N` | The index's entry plus `prices` | 404: unknown index, or no price file |

- `days` is clamped to 20–3,000 and defaults to 500.
- Tickers include `.NS` (`TCS.NS`). In an index symbol the `^` is sent as `%5E` (`/api/indices/%5ENSEI/prices`).
- Every error is JSON: `{"error": "..."}`. An unknown `/api` address gives 404 `{"error": "Unknown API address"}`; an unexpected failure gives 500 `{"error": "Server error: ..."}`.

## Examples

```bash
curl http://localhost:4000/api/meta
curl "http://localhost:4000/api/stocks/TCS.NS/prices?days=60"
curl "http://localhost:4000/api/indices/%5ENSEI/prices?days=250"
```

### `GET /api/meta`

```json
{
  "ready": true,
  "project": "FinML",
  "demo": false,
  "quick": false,
  "generated_at": "2026-11-12 16:32",
  "horizon_days": 20,
  "test_years": [2022, 2023, 2024, 2025],
  "targets": [
    {"key": "nifty", "label": "Beats NIFTY 50"},
    {"key": "sector", "label": "Beats its sector index"}
  ],
  "benchmark": "NIFTY 50",
  "sector_index": {"Banking": "NIFTY Bank", "FMCG": "NIFTY FMCG", "IT": "NIFTY IT",
                   "Real Estate": "NIFTY Realty", "Healthcare": "NIFTY Pharma"}
}
```

`demo` and `quick` are true when the results come from fake data or a quick run; the website then shows a warning badge.

### `GET /api/summary`

The same top-level facts as `/api/meta` (plus `stocks`, `examples` and `settings`), and `by_target` with one block per question:

| Key in `by_target.nifty` / `by_target.sector` | Content |
| --- | --- |
| `cells` | The 9 experiments: `data_type`, `model`, `runs`, `accuracy`, `accuracy_std`, `f1`, `roc_auc`, `roc_auc_std` |
| `by_year` | One row per year and experiment: `year`, `data_type`, `model`, `accuracy`, `roc_auc`, `baseline_accuracy`, `pos_rate` |
| `by_data_type`, `by_model` | Averages: `name`, `accuracy`, `roc_auc` |
| `momentum_baseline` | `name`, `accuracy`, `roc_auc` and its own `by_year` (with `majority_accuracy`) |
| `majority_accuracy`, `pos_rate` | Average majority accuracy and share of "yes" answers in the test years |
| `best` | The cell with the highest AUC |

`settings` says, per question and model, whether the default or tuned settings were used.

### `GET /api/stocks` (one entry)

```json
{
  "ticker": "HDFCBANK.NS",
  "name": "HDFC Bank",
  "sector": "Banking",
  "sector_index": "NIFTY Bank",
  "price_file": "HDFCBANK.NS.csv",
  "last_close": 974.7778,
  "last_date": "2025-12-30",
  "change_1d": -0.0008,
  "return_1y": 0.1171,
  "prediction": {
    "date": "2025-11-26",
    "actual": {"nifty": 0, "sector": 0},
    "nifty": {
      "technical":   {"xgboost": 0.5131, "lstm": 0.5178, "transformer": 0.6049},
      "fundamental": {"xgboost": 0.5116, "lstm": 0.4857, "transformer": 0.4731},
      "both":        {"xgboost": 0.5148, "lstm": 0.5024, "transformer": 0.4923}
    },
    "sector": {
      "technical":   {"xgboost": 0.511,  "lstm": 0.5149, "transformer": 0.5251},
      "fundamental": {"xgboost": 0.492,  "lstm": 0.4864, "transformer": 0.4594},
      "both":        {"xgboost": 0.5021, "lstm": 0.495,  "transformer": 0.4641}
    }
  }
}
```

`prediction` holds, for each question, data type and model, the probability that the stock beats the index over the 20 trading days after `date`, the newest example day of the last test year (seed 0). `actual` is what really happened (1 = it did beat it). Changes are fractions: `0.1171` = 11.71%.

### `GET /api/indices` (one entry)

```json
{
  "symbol": "^NSEBANK", "name": "NIFTY Bank", "kind": "sector", "sector": "Banking",
  "price_file": "INDEX_NSEBANK.csv", "last_close": 59171.25, "last_date": "2025-12-30",
  "change_1d": 0.0041, "return_1y": 0.153,
  "members": 12, "target": "sector", "expected_to_beat": 7, "with_prediction": 12
}
```

`kind` is `market` for the NIFTY 50 (its `target` is `nifty` and `members` is 60). `expected_to_beat` counts the member stocks whose average chance (3 models, combined data) is above 50%; `with_prediction` counts those that have a prediction at all.

### `GET /api/features`

`{nifty: {xgboost: …, lstm: …, transformer: …}, sector: {…}}`, where each model has:

| Key | Content |
| --- | --- |
| `years` | Test years the importance was averaged over |
| `total_drop` | Sum of the positive AUC drops over all inputs (negative drops count as 0) |
| `groups` | `{technical: share, fundamental: share}` of that total |
| `top` | The 12 most important inputs: `feature`, `group`, `importance` (AUC drop), `share` |

### `GET /api/stocks/:ticker/prices`

The stock's entry from `/api/stocks` plus:

```json
"prices": [
  {"date": "2025-12-30", "open": 975.1, "high": 980.2, "low": 970.0, "close": 974.78, "volume": 1234567}
]
```

Candles are oldest first; prices are rounded to 2 decimals (the numbers above only show the shape).

## Behaviour worth knowing

- **Caching:** [`store.js`](../backend/src/store.js) keeps each file in memory and reads it again only when its modified time changes. A new Python run shows up without restarting the server.
- **No file paths from the URL:** the price routes look the ticker or symbol up in `stocks.json` or `indices.json` first and read only the file name stored there, so a request cannot reach any other file.
- **Headers:** `/api` responses carry `Cache-Control: no-cache`; CORS is open for local development.
- **Website:** when `frontend/dist` exists, the same server serves the built website at `/`.

---

Previous: [06 · Evaluation and results](06_evaluation_and_results.md) · Next: [08 · Website guide](08_website.md)
