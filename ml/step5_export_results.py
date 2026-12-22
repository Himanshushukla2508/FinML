"""
STEP 5 of 5  -  make the files the website reads.

Turns the result tables of step 4 into four small JSON files in results/:
    summary.json   for each question: the 3 x 3 comparison, per-year numbers, the baselines
    stocks.json    every company with its latest price, sector index, and the newest prediction
                   of every model for both questions
    indices.json   NIFTY 50 and the 5 sector indices (price, change, how many stocks the models
                   expect to beat each index)
    features.json  for each question and each model: which inputs it relied on most, and how much
                   of that was technical vs fundamental

Run:  python -m ml.step5_export_results           (add --quick after a quick test run)
"""
import argparse
import json
from datetime import datetime

import numpy as np
import pandas as pd

import config
from ml.models import MODELS, load_params

MODEL_ORDER = ["xgboost", "lstm", "transformer"]
TYPE_ORDER = ["technical", "fundamental", "both"]
TOP_FEATURES = 12


def clean(value):
    """Make a number JSON-safe (NaN -> None, numpy -> python, rounded)."""
    if value is None:
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return None if np.isnan(value) else round(float(value), 4)
    return value


def mean_and_std(frame, column):
    """Average over the runs and the spread between them (the website shows it as +/-)."""
    return clean(frame[column].mean()), clean(frame[column].std())


# ------------------------------------------------------------------ summary --
def summarise_target(runs, baseline):
    """The comparison for ONE question (runs and baseline already filtered to that question)."""
    cells = []
    for dt in TYPE_ORDER:
        for model in MODEL_ORDER:
            r = runs[(runs["data_type"] == dt) & (runs["model"] == model)]
            if r.empty:
                continue
            acc, acc_std = mean_and_std(r, "accuracy")
            auc, auc_std = mean_and_std(r, "roc_auc")
            cells.append({"data_type": dt, "model": model, "runs": len(r),
                          "accuracy": acc, "accuracy_std": acc_std, "f1": clean(r["f1"].mean()),
                          "roc_auc": auc, "roc_auc_std": auc_std})

    by_year = [{"year": int(year), "data_type": dt, "model": model,
                "accuracy": clean(r["accuracy"].mean()), "roc_auc": clean(r["roc_auc"].mean()),
                "baseline_accuracy": clean(r["baseline_accuracy"].mean()), "pos_rate": clean(r["pos_rate"].mean())}
               for (year, dt, model), r in runs.groupby(["year", "data_type", "model"])]

    def average_of(column):
        return [{"name": name, "accuracy": clean(g["accuracy"].mean()), "roc_auc": clean(g["roc_auc"].mean())}
                for name, g in runs.groupby(column)]

    base = None
    if baseline is not None and not baseline.empty:
        base = {"name": "Momentum (120-day return)",
                "accuracy": clean(baseline["accuracy"].mean()), "roc_auc": clean(baseline["roc_auc"].mean()),
                "by_year": [{"year": int(r["year"]), "accuracy": clean(r["accuracy"]), "roc_auc": clean(r["roc_auc"]),
                             "majority_accuracy": clean(r.get("majority_accuracy"))} for _, r in baseline.iterrows()]}

    ranked = [c for c in cells if c["roc_auc"] is not None]
    return {
        "cells": cells,
        "by_year": by_year,
        "by_data_type": average_of("data_type"),
        "by_model": average_of("model"),
        "momentum_baseline": base,
        "majority_accuracy": clean(runs["baseline_accuracy"].mean()),   # "always give the common answer"
        "pos_rate": clean(runs["pos_rate"].mean()),                     # share of 'yes' in the test years
        "best": max(ranked, key=lambda c: c["roc_auc"]) if ranked else None,
    }


def build_summary(runs, baseline, n_stocks, n_examples, quick):
    by_target = {}
    for target in config.TARGETS:
        r = runs[runs["target"] == target]
        if r.empty:
            continue
        b = baseline[baseline["target"] == target] if baseline is not None and "target" in baseline else None
        by_target[target] = summarise_target(r, b)
    return {
        "project": config.PROJECT_NAME,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "demo": config.DEMO_MARKER.exists(),
        "quick": quick,
        "stocks": n_stocks,
        "examples": n_examples,
        "test_years": sorted(int(y) for y in runs["year"].unique()),
        "horizon_days": config.HORIZON,
        "benchmark": config.BENCHMARK_NAME,
        "sector_index": {sector: name for sector, (_, name) in config.SECTOR_INDEX.items()},
        "targets": [{"key": k, "label": v} for k, v in config.TARGETS.items() if k in by_target],
        "settings": {t: {m: load_params(m, t)[1] for m in MODELS} for t in by_target},   # tuned or default
        "by_target": by_target,
    }


# ------------------------------------------------------------- price facts --
def price_facts(symbol):
    """Last close, 1-day change and 1-year return of one price file (None if missing)."""
    path = config.price_file(symbol)
    if not path.exists():
        return None
    px = pd.read_csv(path, index_col="Date", parse_dates=True)["Close"].dropna()
    if len(px) < 2:
        return None
    year_ago = px.iloc[-253] if len(px) > 253 else px.iloc[0]
    return {"price_file": path.name, "last_close": clean(px.iloc[-1]), "last_date": px.index[-1].strftime("%Y-%m-%d"),
            "change_1d": clean(px.iloc[-1] / px.iloc[-2] - 1), "return_1y": clean(px.iloc[-1] / year_ago - 1)}


# ------------------------------------------------------------------ stocks ---
def newest_predictions(preds):
    """{ticker: {"date", "nifty": {dt: {model: prob}}, "sector": {...}, "actual": {target: 0/1}}}"""
    latest = {}
    if preds is None or preds.empty:
        return latest
    for target, part in preds.groupby("target"):
        recent = part[part["year"] == part["year"].max()]
        for ticker, g in recent.groupby("ticker"):
            newest = g[g["date"] == g["date"].max()]
            entry = latest.setdefault(ticker, {"date": str(g["date"].max())[:10], "actual": {}})
            table = entry.setdefault(target, {})
            for _, row in newest.iterrows():
                table.setdefault(row["data_type"], {})[row["model"]] = clean(row["prob"])
            entry["actual"][target] = int(newest["actual"].iloc[0])
    return latest


def build_stocks(preds):
    """One entry per company: latest price, its sector index and its newest predictions."""
    latest = newest_predictions(preds)
    stocks = []
    for ticker in config.TICKERS:
        facts = price_facts(ticker)
        if facts is None:
            continue
        sector = config.SECTORS[ticker]
        stocks.append({"ticker": ticker, "name": config.NAMES[ticker], "sector": sector,
                       "sector_index": config.SECTOR_INDEX[sector][1], **facts,
                       "prediction": latest.get(ticker)})
    return stocks


def average_vote(stock, target):
    """Average probability of the 3 models on 'both' data for one question (None if missing)."""
    table = ((stock.get("prediction") or {}).get(target) or {}).get("both") or {}
    values = [v for v in table.values() if v is not None]
    return float(np.mean(values)) if values else None


def build_indices(stocks):
    """NIFTY 50 + the 5 sector indices, with the share of their stocks the models expect to beat them."""
    out = []
    for symbol, name, sector in config.INDICES:
        facts = price_facts(symbol)
        if facts is None:
            continue
        members = [s for s in stocks if sector is None or s["sector"] == sector]
        target = "nifty" if sector is None else "sector"
        votes = [average_vote(s, target) for s in members]
        votes = [v for v in votes if v is not None]
        out.append({"symbol": symbol, "name": name, "kind": "market" if sector is None else "sector",
                    "sector": sector, **facts, "members": len(members), "target": target,
                    "expected_to_beat": sum(v > 0.5 for v in votes) if votes else None,
                    "with_prediction": len(votes)})
    return out


# ---------------------------------------------------------------- features ---
def build_features(importance):
    """
    For every question and model: the inputs whose shuffling hurt the AUC most (averaged over the
    test years), and the share of technical vs fundamental inputs in the total.
    """
    out = {}
    if importance is None or importance.empty:
        return out
    for (target, model), part in importance.groupby(["target", "model"]):
        avg = part.groupby(["feature", "group"], as_index=False)["importance"].mean()
        positive = avg["importance"].clip(lower=0)
        total = positive.sum()
        avg["share"] = positive / total if total > 0 else 0.0
        groups = avg.assign(p=positive).groupby("group")["p"].sum()
        top = avg.sort_values("importance", ascending=False).head(TOP_FEATURES)
        out.setdefault(target, {})[model] = {
            "years": sorted(int(y) for y in part["year"].unique()),
            "total_drop": clean(total),              # how much AUC the model lost in total (small = relies on little)
            "groups": {g: clean(groups.get(g, 0.0) / total) if total > 0 else None
                       for g in ("technical", "fundamental")},
            "top": [{"feature": r["feature"], "group": r["group"], "importance": clean(r["importance"]),
                     "share": clean(r["share"])} for _, r in top.iterrows()],
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="export the quick-test results")
    args = ap.parse_args()
    suffix = "_quick" if args.quick else ""

    runs_file = config.RESULTS_DIR / f"all_runs{suffix}.csv"
    if not runs_file.exists():
        raise SystemExit(f"{runs_file} not found. Run  python -m ml.step4_train_and_compare  first.")

    def read(name):
        path = config.RESULTS_DIR / f"{name}{suffix}.csv"
        return pd.read_csv(path) if path.exists() else None

    runs = pd.read_csv(runs_file)
    if "target" not in runs.columns:
        raise SystemExit("all_runs.csv is from the older version. Run step 4 again with --fresh.")
    preds, baseline, importance = read("predictions"), read("baseline"), read("feature_importance")
    meta = pd.read_csv(config.PROCESSED_DIR / "dataset_meta.csv")

    summary = build_summary(runs, baseline, meta["ticker"].nunique(), len(meta), args.quick)
    stocks = build_stocks(preds)
    indices = build_indices(stocks)
    features = build_features(importance)

    for name, data in (("summary", summary), ("stocks", stocks), ("indices", indices), ("features", features)):
        (config.RESULTS_DIR / f"{name}.json").write_text(json.dumps(data, indent=2))
    print(f"Wrote results/summary.json ({len(summary['by_target'])} questions x 9 experiments), "
          f"results/stocks.json ({len(stocks)} companies), results/indices.json ({len(indices)} indices) "
          f"and results/features.json")
    if summary["demo"]:
        print("Note: these numbers come from FAKE demo data.")


if __name__ == "__main__":
    main()
