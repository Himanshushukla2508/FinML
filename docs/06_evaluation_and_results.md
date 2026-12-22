# 06 · Evaluation and results

On the NIFTY 50 question all nine experiments scored like a coin flip. On the sector question, fundamental data gave a small edge for all three models, led by XGBoost at AUC 0.522. With four test years and overlapping answers, that is a weak hint, not a proven effect.

All numbers below come from the Phase-1 run on real data (216 trainings, exported 12 November 2026) and can be re-checked in `results/summary.json`.

## How each run is scored

| Measure | What it means | Used for |
| --- | --- | --- |
| ROC AUC | The chance that a stock which beat the index gets a higher probability than one which did not. 0.50 = coin flip, 1.00 = perfect. Not affected by how many answers were "yes". | Main comparison |
| Accuracy | Share of right yes/no answers (probability of 0.5 or more = "yes") | Secondary |
| F1 | Balance of precision and recall for the "yes" class | Secondary |
| Majority accuracy | Accuracy of always giving the more common answer of that test year (known only afterwards, so a generous floor) | Floor for accuracy |
| Momentum baseline | No training: stocks are ranked within each day by their 120-day change, and the rank is used as the score | Floor for AUC |
| Spread (±) | Standard deviation over the 12 runs of one cell (4 test years × 3 seeds) | Judging noise |

## Question 1: beats the NIFTY 50

| Data | Model | AUC (± spread) | Accuracy | F1 |
| --- | --- | --- | --- | --- |
| Technical | XGBoost | 0.498 ± 0.015 | 46.7% | 0.373 |
| Technical | LSTM | 0.503 ± 0.017 | 49.2% | 0.518 |
| Technical | Transformer | 0.498 ± 0.024 | 48.0% | 0.469 |
| Fundamental | XGBoost | 0.503 ± 0.024 | 47.3% | 0.386 |
| Fundamental | LSTM | 0.504 ± 0.041 | 49.0% | 0.513 |
| Fundamental | Transformer | 0.500 ± 0.030 | 49.1% | 0.438 |
| Both | XGBoost | 0.503 ± 0.012 | 47.1% | 0.381 |
| Both | LSTM | 0.501 ± 0.014 | 49.7% | 0.530 |
| Both | Transformer | **0.509 ± 0.025** | 50.4% | 0.459 |
| Momentum baseline | (no training) | 0.505 | 50.4% | – |

Average majority accuracy over the four years: 54.0%.

## Question 2: beats its sector index

| Data | Model | AUC (± spread) | Accuracy | F1 |
| --- | --- | --- | --- | --- |
| Technical | XGBoost | 0.496 ± 0.007 | 50.6% | 0.647 |
| Technical | LSTM | 0.507 ± 0.006 | 50.3% | 0.581 |
| Technical | Transformer | 0.499 ± 0.009 | 50.1% | 0.527 |
| Fundamental | XGBoost | **0.522 ± 0.018** | 51.8% | 0.592 |
| Fundamental | LSTM | 0.517 ± 0.022 | 51.1% | 0.591 |
| Fundamental | Transformer | 0.511 ± 0.018 | 51.1% | 0.584 |
| Both | XGBoost | 0.512 ± 0.018 | 51.3% | 0.622 |
| Both | LSTM | 0.510 ± 0.016 | 51.0% | 0.588 |
| Both | Transformer | 0.510 ± 0.011 | 50.8% | 0.544 |
| Momentum baseline | (no training) | 0.506 | 50.7% | – |

Average majority accuracy over the four years: 51.9%.

## Year by year

AUC per test year (mean of the 3 seeds).

**Beats NIFTY 50**

| Data | Model | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- |
| Technical | XGBoost | 0.505 | 0.482 | 0.492 | 0.514 |
| Technical | LSTM | 0.516 | 0.514 | 0.496 | 0.488 |
| Technical | Transformer | 0.468 | 0.521 | 0.508 | 0.494 |
| Fundamental | XGBoost | 0.470 | 0.522 | 0.504 | 0.518 |
| Fundamental | LSTM | 0.445 | 0.549 | 0.509 | 0.516 |
| Fundamental | Transformer | 0.479 | 0.536 | 0.510 | 0.474 |
| Both | XGBoost | 0.490 | 0.504 | 0.506 | 0.511 |
| Both | LSTM | 0.488 | 0.513 | 0.506 | 0.497 |
| Both | Transformer | 0.486 | 0.537 | 0.514 | 0.500 |
| Momentum baseline | – | 0.522 | 0.511 | 0.516 | 0.470 |

**Beats its sector index**

| Data | Model | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- |
| Technical | XGBoost | 0.502 | 0.493 | 0.493 | 0.494 |
| Technical | LSTM | 0.505 | 0.503 | 0.513 | 0.507 |
| Technical | Transformer | 0.508 | 0.495 | 0.493 | 0.499 |
| Fundamental | XGBoost | 0.505 | 0.549 | 0.515 | 0.520 |
| Fundamental | LSTM | 0.510 | 0.553 | 0.503 | 0.504 |
| Fundamental | Transformer | 0.495 | 0.537 | 0.504 | 0.509 |
| Both | XGBoost | 0.498 | 0.503 | 0.510 | 0.537 |
| Both | LSTM | 0.492 | 0.526 | 0.508 | 0.516 |
| Both | Transformer | 0.501 | 0.519 | 0.501 | 0.519 |
| Momentum baseline | – | 0.519 | 0.509 | 0.507 | 0.488 |

**Context of each test year**

| Test year | Test examples | Beat NIFTY 50 | Majority accuracy (Q1) | Beat sector index | Majority accuracy (Q2) |
| --- | --- | --- | --- | --- | --- |
| 2022 | 2,940 | 49.7% | 50.3% | 52.4% | 52.4% |
| 2023 | 2,940 | 59.4% | 59.4% | 53.4% | 53.4% |
| 2024 | 3,000 | 50.0% | 50.0% | 49.0% | 51.0% |
| 2025 | 2,700 | 43.7% | 56.3% | 50.7% | 50.7% |

## Reading the results

1. **NIFTY 50: a coin flip.** Every cell sits between 0.498 and 0.509, and only one of the nine beats the momentum baseline. Every cell's accuracy (46.7% to 50.4%) is below the 54.0% average majority accuracy: in 2025 only 43.7% of the stocks beat the NIFTY 50, while models trained on earlier years leaned towards "yes".
2. **Sector index: a small fundamental edge.** All three models score best with fundamental data, and XGBoost and the LSTM stay above 0.50 in every test year with it. Much of the edge comes from 2023. Seven of the nine sector cells beat the momentum baseline. Once the movement of the whole sector is removed, company information such as profit growth and valuation has more room to matter.
3. **Data mattered more than the model.** Within each row the three models are close together; the gap between the fundamental and technical rows of the sector question is larger.
4. **Bigger was not better.** The Transformer used about 159 of the 172 minutes without being more accurate.

## What the models looked at

Permutation importance shuffles one input across the test examples (on all days at once), keeps everything else, and records how much the AUC drops. It is measured the same way for all three models, with seed 0, on combined data, on up to 2,000 test examples per year.

| Question | Model | Technical share | Fundamental share | Total drop | Top five inputs |
| --- | --- | --- | --- | --- | --- |
| NIFTY 50 | XGBoost | 79% | 21% | 0.010 | `market_ret_20d`, `market_vol_20d`, `net_margin`, `sma20_gap`, `macd_hist` |
| NIFTY 50 | LSTM | 22% | 78% | 0.033 | `roe`, `profit_growth`, `earnings_yield`, `book_to_price`, `net_margin` |
| NIFTY 50 | Transformer | 14% | 86% | 0.039 | `debt_to_equity`, `roe`, `profit_growth`, `earnings_yield`, `net_margin` |
| Sector | XGBoost | 18% | 82% | 0.034 | `profit_growth`, `cash_flow_margin`, `earnings_yield`, `net_margin`, `sma20_gap` |
| Sector | LSTM | 32% | 68% | 0.047 | `roe`, `earnings_yield`, `debt_to_equity`, `net_margin`, `is_bank` |
| Sector | Transformer | 11% | 89% | 0.028 | `earnings_yield`, `profit_growth`, `debt_to_equity`, `net_margin`, `sales_to_price` |

The drops are tiny. Importance shows what a model used, not what really moves a stock.

## Checks on the result

**Shuffled-label leak check** (`python -m ml.step4_train_and_compare --check-leaks`): XGBoost on combined data, test year 2022, trained once on the real answers and once on randomly shuffled answers.

| Question | AUC, real answers | AUC, shuffled answers | Majority accuracy |
| --- | --- | --- | --- |
| Beats NIFTY 50 | 0.508 | 0.538 | 0.503 |
| Beats its sector index | 0.480 | 0.495 | 0.524 |

Both shuffled results are below the alarm level of about 0.58. A model trained on shuffled answers cannot learn a real link, so the 0.538 shows how noisy the AUC of a single year is (about 49 example days), not a leak. It is also why gaps of about 0.02 between cells should not be over-read.

**Seed spread:** the standard deviation between the 3 seeds of one cell and year was about 0.005 to 0.015, as large as most gaps between cells.

**Time:** 171.8 minutes in total on a laptop CPU (Transformer 159.0, LSTM 9.1, XGBoost 3.7).

---

Previous: [05 · Models and training](05_models_and_training.md) · Next: [07 · API reference](07_api_reference.md)
