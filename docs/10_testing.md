# 10 · Testing

The Python suite has 35 test cases (31 test functions, two of which run once per model) and the API has 7. Their main job is to catch silent mistakes, such as a feature that uses future data, which would make the results look better than they are instead of crashing.

## Run the tests

```bash
python -m pytest tests -v       # Python: small fake data, no internet, real files untouched
cd backend && npm test          # API: Node's built-in test runner
```

- [`tests/conftest.py`](../tests/conftest.py) puts the project folder on Python's path and provides the fake data: `prices` (one fake stock and index over 500 business days) and `annual` (eight fake yearly reports of one company).
- Model tests are **skipped, not failed**, when PyTorch or XGBoost is not installed.
- The API tests start the app on a random free port. The tests that need results (stocks, meta, indices) skip themselves until `results/` has been filled.

## What is covered

| File | Cases | What is checked |
| --- | --- | --- |
| [`test_features.py`](../tests/test_features.py) | 7 | Correct columns; technical features never use future prices; the 90-day report delay; too few reports gives no example; report shapes and valuation; bank and missing-cash-flow flags; extreme ratios clipped |
| [`test_dataset.py`](../tests/test_dataset.py) | 10 | Labels come from the next 20 days; each label compares with the right index; folds end 35+ days before the test year; validation is the latest part of training; the scaler is learned on training rows only and limits outliers; missing values become 0; input shapes for all data types; feature names cover every cell; sector-index fallback |
| [`test_outliers.py`](../tests/test_outliers.py) | 4 | A one-day spike that reverses is removed; a real crash that stays is kept; broken rows are fixed or dropped; winsorizing pulls extremes back but keeps rows |
| [`test_metrics.py`](../tests/test_metrics.py) | 4 | Perfect and random classification; AUC is empty with only one class; majority accuracy; permutation importance finds the input a model really uses |
| [`test_models.py`](../tests/test_models.py) | 8 | Every model trains and returns probabilities (×3); every model accepts other settings (×3); the same seed gives the same answer; the tuned settings file is used when it exists |
| [`test_pipeline_smoke.py`](../tests/test_pipeline_smoke.py) | 2 | Steps 2 and 3 build a dataset from fake files in a temporary folder; the exported JSON has every key the website needs |
| [`backend/tests/api.test.js`](../backend/tests/api.test.js) | 7 | Health answers ok; an unknown API address is a JSON 404; an unknown company or index is a 404, not a crash; prices come back as candles; meta names the two questions; NIFTY 50 comes first among the indices and its candles load |

## Writing a new test

The future-data test shows the pattern to copy:

```python
def test_technical_features_never_use_the_future(prices):
    """Changing prices AFTER day t must not change the features ON day t."""
    px, idx = prices
    full = technical_features(px, idx)
    t = 300
    altered = px.copy()
    altered.iloc[t + 1:, :4] *= 3.0          # wreck all prices after day t
    changed = technical_features(altered, idx)
    pd.testing.assert_series_equal(full.iloc[t], changed.iloc[t])
```

A new feature should get the same kind of test: change only what happens after day *t*, and check that nothing on day *t* moves. Keep tests on the fake fixtures so they stay fast and offline.

## Phase-1 results

| Suite | Result |
| --- | --- |
| Python | 31 passed, 4 skipped (the LSTM and Transformer model tests, in an environment without PyTorch), about 26 seconds. The network code itself ran in full in the 144 LSTM and Transformer trainings of the real run. |
| API | 7 of 7 passed |
| User interface | 14 checks at desktop, tablet and phone widths, in both themes: 12 passed, 1 failed (bar chart grouping on Model results), 1 not done (Firefox, Safari, a real phone, a screen reader) |
| Full run | All 216 trainings finished on real data in about 172 minutes |
| Leak check | Shuffled-answer AUC 0.538 (NIFTY 50) and 0.495 (sector), below the 0.58 alarm level; see [06 · Evaluation and results](06_evaluation_and_results.md#checks-on-the-result) |

---

Previous: [09 · Configuration](09_configuration.md) · Next: [11 · Troubleshooting](11_troubleshooting.md)
