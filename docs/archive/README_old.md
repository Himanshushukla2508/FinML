# FinML

Compares **XGBoost**, **LSTM** and **Transformer** on 60 Indian stocks (5 sectors x 12 companies)
using technical data, fundamental data, and both together (9 experiments).

Every experiment answers two yes/no questions, each over the next 20 trading days:

1. *Will this stock beat the **NIFTY 50**?*
2. *Will this stock beat **its own sector index**?* (NIFTY Bank, NIFTY FMCG, NIFTY IT, NIFTY Realty, NIFTY Pharma)

| Folder / file | What it is |
|---|---|
| `config.py` | all settings (companies, sector indices, dates, windows, questions, outlier limits, model settings) |
| `run_all.py` | runs the whole ML part with one command |
| `ml/step1_get_prices.py` ... `step5_export_results.py` | the 5 steps, run in this order |
| `ml/step6_tune_models.py` | optional: tune the settings of all 3 models on validation data |
| `ml/features.py`, `ml/outliers.py`, `ml/dataset.py`, `ml/metrics.py`, `ml/importance.py` | helpers used by the steps |
| `ml/models/` | one file per model (XGBoost, LSTM, Transformer) + shared training loop |
| `tests/` | automatic safety tests (`python -m pytest tests -v`) |
| `data/raw/prices`, `data/raw/fundamentals` | your downloaded data |
| `data/processed`, `results` | files the code creates |
| `backend/` | small Express API (no machine learning) |
| `frontend/` | React website (TradingView-style, dark and light theme) |
| `docs/` | How_To_Start.pdf and Project_Explained.pdf |

**Start here:** `docs/How_To_Start.pdf`.  **How everything works:** `docs/Project_Explained.pdf`.

Quick look at the website (a demo with FAKE data is included, only Node.js is needed):

    cd backend
    npm install
    npm start

Open http://localhost:4000

The included demo results are only placeholders so the website has something to show.
`python run_all.py --demo` rebuilds them on your computer with the real models.

Learning project, not financial advice.
