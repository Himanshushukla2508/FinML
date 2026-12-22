"""
STEP 4 of 5  -  train and compare the 9 experiments, for both questions.

    technical    | XGBoost | LSTM | Transformer
    fundamental  | XGBoost | LSTM | Transformer
    both         | XGBoost | LSTM | Transformer

The two questions (config.TARGETS):
    nifty   Will the stock beat the NIFTY 50 over the next 20 trading days?
    sector  Will the stock beat its own sector index over the next 20 trading days?

Every experiment is trained separately for each question, for every test year (walk-forward)
and every random seed: 2 questions x 9 experiments x 4 years x 3 seeds = 216 runs.
One line per run is saved in results/all_runs.csv. If you stop the script (Ctrl+C) and start it
again, it carries on where it stopped.

Run:  python -m ml.step4_train_and_compare                  everything (about 2-3 hours on a laptop CPU)
      python -m ml.step4_train_and_compare --target nifty   only the NIFTY question (half the time)
      python -m ml.step4_train_and_compare --quick          short test run, checks that the code works
      python -m ml.step4_train_and_compare --fresh          delete earlier results and start over
      python -m ml.step4_train_and_compare --check-leaks    the "shuffled answers" safety test

Files written to results/:
    all_runs.csv            one line per run (accuracy, F1, AUC, ...)
    predictions.csv         every probability of seed 0 (the website shows the newest ones)
    baseline.csv            the no-machine-learning momentum baseline, per year and question
    feature_importance.csv  which inputs each model relied on ("both" data, seed 0, every year)
"""
import argparse
import time

import numpy as np
import pandas as pd

import config
from ml.dataset import (DATA_TYPES, TARGETS, apply_scaler, fit_scaler, label_column, load_dataset,
                        make_folds, make_input, split_validation)
from ml.features import MOMENTUM_COL
from ml.importance import feature_group, permutation_importance
from ml.metrics import classification_scores, majority_accuracy
from ml.models import MODELS, get_fit_predict, input_kind, load_params


def prepare_fold(X_tech, X_fund, fold):
    """
    Scale the numbers using TRAINING rows only (outlier limits, average and spread), then apply the
    same scaling to the test rows. Returns scaled training and test tables.
    """
    tr, te = fold["train"], fold["test"]
    tech_scaler, fund_scaler = fit_scaler(X_tech[tr]), fit_scaler(X_fund[tr])
    return (apply_scaler(X_tech[tr], tech_scaler), apply_scaler(X_fund[tr], fund_scaler),
            apply_scaler(X_tech[te], tech_scaler), apply_scaler(X_fund[te], fund_scaler))


def momentum_baseline(X_tech, meta, fold, target):
    """
    The simplest possible "model": stocks that rose most over the last 120 days get the highest
    score (ranked within each day). No training at all. Returns its scores for the test year.
    """
    te = fold["test"]
    momentum = X_tech[te][:, -1, MOMENTUM_COL]                 # raw (unscaled) value on the last day
    dates = meta["date"].to_numpy()[te]
    score = pd.Series(momentum).groupby(dates).rank(pct=True).fillna(0.5).to_numpy()   # 0..1 within each day
    return classification_scores(meta[label_column(target)].to_numpy()[te], score)


def output_files(quick):
    suffix = "_quick" if quick else ""
    return {name: config.RESULTS_DIR / f"{name}{suffix}.csv"
            for name in ("all_runs", "predictions", "baseline", "feature_importance")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="tiny test run, the numbers are meaningless")
    ap.add_argument("--fresh", action="store_true", help="ignore earlier results and start over")
    ap.add_argument("--check-leaks", action="store_true", help="run the shuffled-answers safety test")
    ap.add_argument("--target", choices=TARGETS + ["all"], default="all", help="which question to train")
    args = ap.parse_args()

    X_tech, X_fund, meta = load_dataset()
    if label_column(TARGETS[0]) not in meta.columns:
        raise SystemExit("dataset_meta.csv is from an older version. Run step 3 again:  python -m ml.step3_build_dataset")
    folds = make_folds(meta["date"])
    targets = TARGETS if args.target == "all" else [args.target]
    if args.check_leaks:
        for target in targets:
            leak_check(X_tech, X_fund, meta, folds, target)
        return

    files = output_files(args.quick)
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    old_format = files["all_runs"].exists() and "target" not in pd.read_csv(files["all_runs"], nrows=1).columns
    if args.fresh or old_format:
        if old_format:
            print("Found results from the older version of the project (one question only). Starting fresh.\n")
        for f in files.values():
            f.unlink(missing_ok=True)

    seeds = config.SEEDS[:1] if args.quick else config.SEEDS
    if args.quick:
        print("QUICK MODE: 1 seed and 2 training rounds. It only checks that the code runs. "
              "Ignore the numbers.\n")

    rows = pd.read_csv(files["all_runs"]).to_dict("records") if files["all_runs"].exists() else []
    baseline_rows = pd.read_csv(files["baseline"]).to_dict("records") if files["baseline"].exists() else []
    done = {(r["target"], r["year"], r["data_type"], r["model"], r["seed"]) for r in rows}
    if done:
        print(f"Resuming: {len(done)} runs already finished.\n")
    total = len(targets) * len(folds) * len(DATA_TYPES) * len(MODELS) * len(seeds)

    # which settings each model uses (tuned by step 6, or the defaults)
    settings = {(t, m): load_params(m, t) for t in targets for m in MODELS}
    for t in targets:
        used = ", ".join(f"{m} {settings[(t, m)][1]}" for m in MODELS)
        print(f"Settings for '{t}': {used}")
    print()

    dates_all = meta["date"].to_numpy()
    for fold in folds:
        year, te = fold["year"], fold["test"]
        tech_tr, fund_tr, tech_te, fund_te = prepare_fold(X_tech, X_fund, fold)
        fit_mask, val_mask = split_validation(dates_all[fold["train"]])

        for target in targets:
            y_all = meta[label_column(target)].to_numpy()
            y_te = y_all[te].astype("float32")
            y_tr_full = y_all[fold["train"]].astype("float32")
            pos_rate = float(y_te.mean())
            print(f"[{config.TARGETS[target]}]  test year {year}: {len(fold['train']):,} training examples, "
                  f"{len(te):,} test examples, {pos_rate:.1%} are 'yes'")

            # the no-machine-learning baseline for this year and question
            if not any(b["year"] == year and b["target"] == target for b in baseline_rows):
                baseline_rows.append({"target": target, "year": year,
                                      **momentum_baseline(X_tech, meta, fold, target),
                                      "majority_accuracy": majority_accuracy(y_te)})
                pd.DataFrame(baseline_rows).to_csv(files["baseline"], index=False)

            for data_type in DATA_TYPES:
                for model_name in MODELS:
                    pending = [s for s in seeds if (target, year, data_type, model_name, s) not in done]
                    if not pending:
                        continue
                    fit_predict, kind = get_fit_predict(model_name), input_kind(model_name)
                    params, _ = settings[(target, model_name)]
                    X_tr = make_input(data_type, kind, tech_tr, fund_tr)
                    X_te = make_input(data_type, kind, tech_te, fund_te)

                    for seed in pending:
                        started = time.time()
                        result = fit_predict(X_tr[fit_mask], y_tr_full[fit_mask],
                                             X_tr[val_mask], y_tr_full[val_mask],
                                             X_te, seed, quick=args.quick, params=params)
                        prob = result["prob"]
                        scores = classification_scores(y_te, prob)

                        # seed 0 only: keep the predictions, and measure what the model looked at
                        if seed == config.SEEDS[0]:
                            save_predictions(files["predictions"], meta.iloc[te], target, year,
                                             data_type, model_name, prob)
                            if data_type == "both":
                                imp = permutation_importance(result["predict"], X_te, y_te, data_type, kind,
                                                             seed=seed, max_rows=config.IMPORTANCE_ROWS)
                                save_importance(files["feature_importance"], target, year, model_name, imp)

                        rows.append({"target": target, "year": year, "data_type": data_type,
                                     "model": model_name, "seed": seed,
                                     "n_train": int(fit_mask.sum()), "n_test": len(te),
                                     **scores, "pos_rate": pos_rate,
                                     "baseline_accuracy": majority_accuracy(y_te),
                                     "seconds": round(time.time() - started, 1)})
                        pd.DataFrame(rows).to_csv(files["all_runs"], index=False)
                        print(f"  [{len(rows):>3}/{total}] {data_type:<11} {model_name:<11} seed {seed}  "
                              f"acc {scores['accuracy']:.3f}  auc {scores['roc_auc']:.3f}  "
                              f"({rows[-1]['seconds']}s)")

    print(f"\nDone. Results saved to {files['all_runs']}")
    print("Next: python -m ml.step5_export_results" + (" --quick" if args.quick else ""))


def save_predictions(path, meta_part, target, year, data_type, model_name, prob):
    """Append the probabilities of one run to predictions.csv (with the real answer next to it)."""
    out = meta_part[["ticker", "date"]].copy()
    out.insert(0, "target", target)
    out.insert(1, "year", year)
    out.insert(2, "data_type", data_type)
    out.insert(3, "model", model_name)
    out["actual"] = meta_part[label_column(target)].to_numpy()
    out["prob"] = np.round(prob, 4)
    out.to_csv(path, mode="a", index=False, header=not path.exists())


def save_importance(path, target, year, model_name, importance):
    """Append one model's permutation importance (AUC drop per input) to feature_importance.csv."""
    if not importance:
        return
    out = pd.DataFrame({"target": target, "year": year, "model": model_name,
                        "feature": list(importance),
                        "group": [feature_group(f) for f in importance],
                        "importance": np.round(list(importance.values()), 5)})
    out.to_csv(path, mode="a", index=False, header=not path.exists())


def leak_check(X_tech, X_fund, meta, folds, target):
    """
    Shuffle the answers in the training data. A model trained on nonsense must score about 50% on
    the real test data. If it scores much higher, information is leaking from the future.
    """
    fold = folds[0]
    tech_tr, fund_tr, tech_te, fund_te = prepare_fold(X_tech, X_fund, fold)
    y = meta[label_column(target)].to_numpy().astype("float32")
    y_tr, y_te = y[fold["train"]], y[fold["test"]]
    fit_mask, val_mask = split_validation(meta["date"].to_numpy()[fold["train"]])

    X_tr = make_input("both", "flat", tech_tr, fund_tr)
    X_te = make_input("both", "flat", tech_te, fund_te)
    shuffled = np.random.default_rng(0).permutation(y_tr)
    fit_predict = get_fit_predict("xgboost")

    print(f"Leak check: {config.TARGETS[target]} (technical + fundamental, XGBoost, test year {fold['year']})")
    for label, labels in [("real answers    ", y_tr), ("shuffled answers", shuffled)]:
        prob = fit_predict(X_tr[fit_mask], labels[fit_mask], X_tr[val_mask], labels[val_mask],
                           X_te, seed=0, refit=False)["prob"]
        res = classification_scores(y_te, prob)
        print(f"  trained on {label}: accuracy {res['accuracy']:.3f}   AUC {res['roc_auc']:.3f}")
    print(f"  (always saying the most common answer would give accuracy {majority_accuracy(y_te):.3f})")
    print("With shuffled answers the AUC should sit near 0.50. "
          "If it is clearly higher (say 0.58+), something is leaking.\n")


if __name__ == "__main__":
    main()
