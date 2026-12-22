# 05 · Models and training

Each model learns only from data dated before its test year, with a 35-day gap, and is then scored on the whole test year. This repeats for 2022, 2023, 2024 and 2025 with seeds 0, 1 and 2.

## Walk-forward splits

```text
 older dates ─────────────────────────────────────────────────────────────────► newer dates

 [ fit rows ............................ ] gap [ validation ] gap [ test year       ]
   the model learns from these            35d   decides when   35d   1 Jan to 31 Dec,
                                                to stop              scored once
```

1. **Training rows:** every example dated before 1 January of the test year minus 35 days (`make_folds`). The gap covers the 20-trading-day answer, which can reach about 30 calendar days ahead, so no training answer overlaps the test year.
2. **Validation slice:** the last 15% of training dates, after a second 35-day gap (`split_validation`). It only decides when to stop training.
3. **Test:** every example in the test year.
4. Each finished test year joins the training data of the next one.

| Test year | Rows used for fitting | Test examples |
| --- | --- | --- |
| 2022 | 7,827 | 2,940 |
| 2023 | 10,247 | 2,940 |
| 2024 | 12,767 | 3,000 |
| 2025 | 15,287 | 2,700 |

## Outliers and scaling

All limits are learned from the training rows of the fold only, then applied unchanged to the validation and test rows:

1. each feature is winsorized at its 1st and 99th percentile;
2. standardised with the training mean and standard deviation;
3. clipped to ±5;
4. a missing value becomes 0, which is the training average.

## The three models

All three receive the same numbers in the shapes described in [04 · Features and labels](04_features_and_labels.md#what-the-models-receive), and all three share one interface:

```python
fit_predict(X_tr, y_tr, X_val, y_val, X_te, seed, quick=False, params=None, refit=None)
# returns {"prob": probabilities for X_te, "predict": function for new inputs}
```

| Model | Structure | Default settings | Stopping |
| --- | --- | --- | --- |
| XGBoost ([`xgboost_model.py`](../ml/models/xgboost_model.py)) | Gradient-boosted trees, `hist` method, log-loss | max_depth 4, learning rate 0.05, min_child_weight 5, 80% of rows and 80% of columns per tree, L2 penalty 5 | Up to 300 trees; stops after 30 rounds without improvement on validation |
| LSTM ([`lstm_model.py`](../ml/models/lstm_model.py)) | One LSTM layer; its memory after the last step goes through dropout to a linear output | hidden size 32, dropout 0.3, learning rate 0.001 | Up to 30 epochs, patience 5 |
| Transformer ([`transformer_model.py`](../ml/models/transformer_model.py)) | Linear embedding per day + a learned position per day; encoder with 4 attention heads and feed-forward size 2 × d_model; average over all days; linear output | d_model 32, 2 layers, dropout 0.2, learning rate 0.001 | Up to 30 epochs, patience 5 |

### Network training ([`nn_trainer.py`](../ml/models/nn_trainer.py))

- AdamW optimiser with weight decay 0.001, batches of 256, binary cross-entropy on the logits, gradient clipping at 1.0.
- Early stopping on validation loss: an epoch counts as better only if the loss drops by more than 0.0001.
- PyTorch uses a GPU automatically when it finds one; otherwise the CPU.

### Refit

After early stopping has found the best number of trees or epochs, each model is trained again from scratch on the fit and validation rows together, for exactly that number (`REFIT_ON_FULL = True`).

### Quick mode

`--quick` limits XGBoost to 30 trees and the networks to 2 epochs. It only proves that the code runs; the numbers mean nothing.

## Tuning (optional step 6)

[`step6_tune_models.py`](../ml/step6_tune_models.py) tries small grids that were fixed in advance, so the search cannot go on until something looks lucky:

| Model | Settings tried | Runs |
| --- | --- | --- |
| XGBoost | max_depth 3 or 5 × learning rate 0.03 or 0.08 × min_child_weight 5 or 20 | 8 |
| LSTM | hidden 16, 32 or 64 × learning rate 0.001 or 0.003 | 6 |
| Transformer | d_model 16 or 32 × 1 or 2 layers | 4 |

- Every setting is judged only on the validation slice of the first fold (data before 2022), so the test years are never seen.
- Tuning uses the combined data, separately for each question, and the winner is used for all three data types.
- The winners go to `results/best_params.json`; step 4 uses them automatically. Deleting the file returns to the defaults.
- Phase-1 used the defaults: step 6 was not run.

## Runs, saving and resuming

Step 4 ([`step4_train_and_compare.py`](../ml/step4_train_and_compare.py)) runs:

```text
2 questions × 3 data types × 3 models × 4 test years × 3 seeds = 216 trainings
```

- Each finished run is appended to `results/all_runs.csv`. Started again after a stop, step 4 skips the runs already there; `--fresh` starts over.
- Seed 0 also saves every test probability to `results/predictions.csv` and, for combined data, the permutation importance to `results/feature_importance.csv`.
- The momentum baseline for each year and question goes to `results/baseline.csv`.

`all_runs.csv` columns: `target, year, data_type, model, seed, n_train, n_test, accuracy, f1, roc_auc, pos_rate, baseline_accuracy, seconds`.

### Time

The Phase-1 run took 171.8 minutes on a laptop CPU: the Transformer 159.0 minutes, the LSTM 9.1 and XGBoost 3.7.

---

Previous: [04 · Features and labels](04_features_and_labels.md) · Next: [06 · Evaluation and results](06_evaluation_and_results.md)
