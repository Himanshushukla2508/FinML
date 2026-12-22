# 01 · Getting started

The website runs with Node.js alone, because the Phase-1 results are already saved in `results/`. Producing new results needs Python, an internet connection for prices, and one Excel export per company from Screener.in.

## What you need

| Need | Version or detail | Used for |
| --- | --- | --- |
| Python | 3.10 to 3.12 | Steps 1 to 6 (machine learning) |
| Python packages | numpy, pandas, scikit-learn, xgboost 2, torch 2.2+, yfinance, openpyxl, pytest ([`requirements.txt`](../requirements.txt)) | Data, models, tests |
| Node.js | 18 or newer | API server and website |
| Screener.in account | Sign in to use "Export to Excel" | Yearly reports, one file per company |
| A terminal | Opened in the project folder (the one with `config.py` and `run_all.py`) | Every command below |

## 1. Install once

```bash
python -m venv venv
venv\Scripts\activate              # Windows; macOS / Linux: source venv/bin/activate
pip install -r requirements.txt

cd backend
npm install
cd ../frontend
npm install                        # only needed to change or rebuild the website
```

## 2. Optional: a demo run with fake data

On a fresh copy whose `data/raw/` folders hold no real files, one command proves that the whole pipeline runs, without internet:

```bash
python run_all.py --demo
```

It creates random prices and fake Screener files (marked by `data/DEMO_DATA.txt`), builds the dataset and runs a quick training. Models should score about 0.50: random data has nothing to learn and nothing to leak. The website then shows a **DEMO DATA** badge.

Delete the fake data before the real run:

```bash
python -m ml.make_demo_data --clean
```

`--clean` empties `data/raw/prices`, `data/raw/fundamentals`, `data/processed` and `results`. Both commands refuse to touch real data: the demo will not start if real files are present, and `--clean` does nothing without the demo marker.

## 3. The real run, step by step

### Step 1: prices

```bash
python -m ml.step1_get_prices
```

Downloads daily open, high, low, close and volume for the 60 stocks, the NIFTY 50 and the 5 sector indices: 66 CSV files in `data/raw/prices/`. A second run downloads only the missing files; `--refresh` downloads everything again.

### Step 2: yearly reports (by hand)

1. Sign in at screener.in, open a company's page and click **Export to Excel**.
2. Save the file in `data/raw/fundamentals/`, named after the ticker without `.NS`: `TATAELXSI.xlsx`, `TCS.xlsx`, and so on.
3. Check the files:

   ```bash
   python -m ml.step2_get_fundamentals --check
   ```

   It must say **Matched 60 of 60**. A file that matches no company is listed at the end.
4. Read them into one table (`data/processed/fundamentals.csv`):

   ```bash
   python -m ml.step2_get_fundamentals
   ```

### Step 3: build the dataset

```bash
python -m ml.step3_build_dataset
```

Writes `data/processed/dataset.npz` (the numbers) and `data/processed/dataset_meta.csv` (stock, date and both answers for every example). Phase-1 produced 21,527 examples.

### Step 6 (optional): tune the models

```bash
python -m ml.step6_tune_models
```

Tries a few settings per model on validation data (about 15 to 30 minutes) and saves the winners in `results/best_params.json`. Step 4 uses that file automatically when it exists. Phase-1 used the default settings.

### Step 4: train and compare

```bash
python -m ml.step4_train_and_compare
```

Runs 2 questions × 9 experiments × 4 test years × 3 seeds = 216 trainings. The Phase-1 run took about 172 minutes on a laptop CPU. Ctrl+C is safe: run the same command again and it continues where it stopped.

### Step 5: export for the website

```bash
python -m ml.step5_export_results
```

Writes `results/summary.json`, `stocks.json`, `indices.json` and `features.json`.

### Or all at once

```bash
python run_all.py                   # steps 1, 2, 3, 4, 5
python run_all.py --skip-download   # prices are already saved
python run_all.py --tune            # also run step 6 before step 4
```

`run_all.py` stops at the first step that fails and prints its error.

## 4. Start the website

```bash
cd backend
npm start                           # API and the built website on http://localhost:4000
```

To change the website, keep the backend running and start the development server in a second terminal:

```bash
cd frontend
npm run dev                         # http://localhost:5173, reloads on save; /api goes to port 4000
npm run build                       # writes frontend/dist, which the backend serves
```

## 5. Run the tests

```bash
python -m pytest tests -v
cd backend && npm test
```

What they check: [10 · Testing](10_testing.md). If something goes wrong: [11 · Troubleshooting](11_troubleshooting.md).

---

Next: [02 · Architecture](02_architecture.md)
