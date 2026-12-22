"""
STEP 6 (OPTIONAL)  -  hyperparameter tuning for ALL three models.

A "hyperparameter" is a setting WE choose before training (tree depth, size of the LSTM memory,
number of Transformer layers ...). The model does not learn it by itself.
"Tuning" = trying a few settings and keeping the one that works best.

Why tune all three and not only XGBoost? Fairness. If only one model got tuned, it would have an
unfair head start in the comparison.

How we stay honest:
  * every setting is judged on the VALIDATION slice of the FIRST fold only (data before 2022);
    the test years are never touched, so tuning cannot "peek" at the answers it is graded on
  * small grids, chosen in advance (below), so we do not search until something looks lucky
  * we tune on the "both" data (technical + fundamental) and use the winner for all three data types
  * every question (beat NIFTY / beat sector) gets its own winner

It saves the winners to results/best_params.json. Step 4 uses that file automatically.
Delete the file to go back to the default settings.

Run (after step 3, before step 4):
    python -m ml.step6_tune_models                      all models, both questions (about 20-30 minutes)
    python -m ml.step6_tune_models --models xgboost,lstm   only some models
    python -m ml.step6_tune_models --quick              tiny check that the code runs
"""
import argparse
import itertools
import json
import time

import config
from ml.dataset import (TARGETS, apply_scaler, fit_scaler, label_column, load_dataset, make_folds,
                        make_input, split_validation)
from ml.metrics import classification_scores
from ml.models import MODELS, default_params, get_fit_predict, input_kind

# The settings we try (every combination of the lists).
GRIDS = {
    "xgboost": {"max_depth": [3, 5], "learning_rate": [0.03, 0.08], "min_child_weight": [5, 20]},   # 8
    "lstm": {"hidden": [16, 32, 64], "lr": [0.001, 0.003]},                                          # 6
    "transformer": {"d_model": [16, 32], "layers": [1, 2]},                                          # 4
}


def combinations(grid):
    """{"a": [1, 2], "b": [3]} -> [{"a": 1, "b": 3}, {"a": 2, "b": 3}]"""
    keys = list(grid)
    return [dict(zip(keys, values)) for values in itertools.product(*grid.values())]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(MODELS), help="comma separated, e.g. xgboost,lstm")
    ap.add_argument("--quick", action="store_true", help="tiny check that the code runs")
    args = ap.parse_args()
    models = [m.strip() for m in args.models.split(",") if m.strip() in MODELS]

    X_tech, X_fund, meta = load_dataset()
    fold = make_folds(meta["date"])[0]                       # the first fold only
    tr = fold["train"]
    tech = apply_scaler(X_tech[tr], fit_scaler(X_tech[tr]))  # scaling learned on these rows only
    fund = apply_scaler(X_fund[tr], fit_scaler(X_fund[tr]))
    fit_mask, val_mask = split_validation(meta["date"].to_numpy()[tr])
    print(f"Tuning on data before {fold['year']} only: {fit_mask.sum():,} training and "
          f"{val_mask.sum():,} validation examples. Test years are not used.\n")

    out_file = config.RESULTS_DIR / "best_params.json"
    best_all = json.loads(out_file.read_text()) if out_file.exists() else {}

    for target in TARGETS:
        y = meta[label_column(target)].to_numpy()[tr].astype("float32")
        print(f"=== {config.TARGETS[target]} ===")
        for model in models:
            fit_predict, kind = get_fit_predict(model), input_kind(model)
            X = make_input("both", kind, tech, fund)
            best_auc, best = -1.0, None
            for setting in combinations(GRIDS[model]):
                params = {**default_params(model), **setting}
                started = time.time()
                # refit=False: trained on the training slice, judged on the validation slice
                prob = fit_predict(X[fit_mask], y[fit_mask], X[val_mask], y[val_mask], X[val_mask],
                                   seed=0, quick=args.quick, params=params, refit=False)["prob"]
                auc = classification_scores(y[val_mask], prob)["roc_auc"]
                print(f"  {model:<11} {setting}  -> validation AUC {auc:.4f}  ({time.time() - started:.0f}s)")
                if auc > best_auc:
                    best_auc, best = auc, setting
            best_all.setdefault(target, {})[model] = best
            print(f"  best {model}: {best} (validation AUC {best_auc:.4f})\n")

    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(best_all, indent=2))
    print(f"Saved the winners to {out_file.name}. Step 4 will use them.")
    print("A validation AUC close to 0.50 for every setting means the setting hardly matters: "
          "there is little to find in the data. That is a normal result for stock prediction.")


if __name__ == "__main__":
    main()
