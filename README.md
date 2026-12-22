# FinML

Compares **XGBoost**, an **LSTM** and a **Transformer** on 60 NSE stocks using technical data, fundamental data and both together, under one fair, leakage-aware walk-forward test.

Every model answers two yes/no questions about the next 20 trading days:

1. **Beats NIFTY 50:** will the stock's percentage change beat the NIFTY 50's?
2. **Beats its sector index:** will it beat its own sector index (NIFTY Bank, NIFTY FMCG, NIFTY IT, NIFTY Realty or NIFTY Pharma)?

3 models × 3 kinds of data = 9 experiments per question. Each experiment is trained and tested on 2022, 2023, 2024 and 2025 with 3 random seeds, which makes **216 trainings** in all.

> **Phase-1 result:** on the NIFTY 50 question every experiment scored like a coin flip (AUC 0.498 to 0.509). Against the sector index, fundamental data gave a small edge for all three models, led by XGBoost at AUC 0.522. That is a weak hint after four test years, not a proven effect. Details in [Evaluation and results](docs/06_evaluation_and_results.md).

## Quick start

**See the website** (needs only Node.js 18 or newer; it shows the results already in `results/`):

```bash
cd backend
npm install
npm start
```

Open <http://localhost:4000>. If `frontend/dist` is missing (it is not kept in git), build the website once:

```bash
cd frontend
npm install
npm run build
```

**Reproduce the results** (Python 3.10 to 3.12):

```bash
python -m venv venv
venv\Scripts\activate              # macOS / Linux: source venv/bin/activate
pip install -r requirements.txt

# save one Screener.in "Export to Excel" file per company in data/raw/fundamentals/
python run_all.py                  # steps 1 to 5 on real data
```

The full real run took about 172 minutes on a laptop CPU. On a fresh copy with an empty `data/` folder, `python run_all.py --demo` first proves that everything runs on fake data. The step-by-step guide is [Getting started](docs/01_getting_started.md).

## How it works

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

The Python steps write plain CSV and JSON files. The Express API only reads them and the website only shows them, so nothing is trained or predicted while the website runs. More in [Architecture](docs/02_architecture.md).

## Results at a glance

Mean AUC over 4 test years × 3 seeds (0.50 = coin flip):

| Data | Model | Beats NIFTY 50 | Beats its sector index |
| --- | --- | --- | --- |
| Technical | XGBoost | 0.498 | 0.496 |
| Technical | LSTM | 0.503 | 0.507 |
| Technical | Transformer | 0.498 | 0.499 |
| Fundamental | XGBoost | 0.503 | **0.522** |
| Fundamental | LSTM | 0.504 | 0.517 |
| Fundamental | Transformer | 0.500 | 0.511 |
| Both | XGBoost | 0.503 | 0.512 |
| Both | LSTM | 0.501 | 0.510 |
| Both | Transformer | **0.509** | 0.510 |
| Momentum baseline (no machine learning) | – | 0.505 | 0.506 |

The kind of data mattered more than the kind of model. The Transformer was the slowest by far (about 159 of the 172 minutes) without being more accurate.

## Project structure

```text
FinML/
├── config.py          all settings: companies, dates, windows, model defaults
├── run_all.py         runs steps 1, 2, 3, (6), 4, 5 in order
├── requirements.txt   Python packages
├── ml/                the six steps, features, dataset, metrics and the three models
├── data/              raw prices, Screener files, processed tables
├── results/           CSV results of every run and the JSON files the website reads
├── backend/           Express API (read-only)
├── frontend/          React + Vite website
├── tests/             pytest suite
└── docs/              guides (Markdown) and the earlier PDF guides
```

## Documentation

| Guide | What it covers |
| --- | --- |
| [01 Getting started](docs/01_getting_started.md) | Install, demo run, real run, starting the website |
| [02 Architecture](docs/02_architecture.md) | How the parts fit together, design decisions, every file |
| [03 Data](docs/03_data.md) | The 60 companies, benchmarks, data sources and cleaning |
| [04 Features and labels](docs/04_features_and_labels.md) | The 19 technical and 13 fundamental inputs, and the two answers |
| [05 Models and training](docs/05_models_and_training.md) | Walk-forward splits, scaling, the three models, tuning |
| [06 Evaluation and results](docs/06_evaluation_and_results.md) | Metrics, baselines, all Phase-1 numbers, leak check |
| [07 API reference](docs/07_api_reference.md) | The eight REST endpoints and their JSON |
| [08 Website guide](docs/08_website.md) | Using the Markets and Model results pages |
| [09 Configuration](docs/09_configuration.md) | Every setting in `config.py` and every command-line option |
| [10 Testing](docs/10_testing.md) | Running the tests and what they check |
| [11 Troubleshooting](docs/11_troubleshooting.md) | Error messages and their fixes |
| [12 Limitations and roadmap](docs/12_limitations_and_roadmap.md) | Known limitations and the Phase-2 plan |
| [How_To_Start.pdf](docs/How_To_Start.pdf), [Project_Explained.pdf](docs/Project_Explained.pdf) | The earlier PDF guides |

## Tech stack

- **Machine learning:** Python, pandas, NumPy, scikit-learn, XGBoost, PyTorch, yfinance, openpyxl
- **API:** Node.js, Express 4 (no database)
- **Website:** React 18, Vite 5, Recharts; the price chart is drawn by hand in SVG
- **Tests:** pytest and Node's built-in test runner

## Disclaimer

FinML is a learning and research project, not financial advice. Every number here is a backtest on past data, without trading costs.
