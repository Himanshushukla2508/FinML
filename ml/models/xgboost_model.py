"""
xgboost_model.py  -  XGBoost: many small decision trees, built one after another.

Each new tree tries to fix the mistakes of the trees before it. We stop adding trees when the
score on the validation data stops improving (early stopping).

Input is FLAT: the 60 days are laid out as separate columns (60 x 19 = 1140 columns). XGBoost does
not know that column 41 and column 42 are neighbours in time, it just treats them as numbers.

The settings below are sensible defaults. The optional step 6 (python -m ml.step6_tune_models)
tries a few other settings on the VALIDATION data and saves the best into results/best_params.json.
Step 4 then passes them in as `params`.
"""
import numpy as np
from xgboost import XGBClassifier

import config

DEFAULT_PARAMS = config.DEFAULT_PARAMS["xgboost"]       # the numbers live in config.py


def _make_model(params, seed, n_trees, early_stopping):
    return XGBClassifier(
        n_estimators=n_trees,
        max_depth=params["max_depth"],
        learning_rate=params["learning_rate"],
        min_child_weight=params["min_child_weight"],
        colsample_bytree=params["colsample_bytree"],
        subsample=0.8,                   # every tree sees a random 80% of the examples
        reg_lambda=5.0,                  # penalty for complicated trees
        early_stopping_rounds=30 if early_stopping else None,
        eval_metric="logloss",
        tree_method="hist",
        random_state=seed,
        n_jobs=-1,
        verbosity=0,
    )


def fit_predict(X_tr, y_tr, X_val, y_val, X_te, seed, quick=False, params=None, refit=None):
    """Train on X_tr, stop using X_val. Returns {"prob": probabilities for X_te, "predict": function}."""
    params = {**DEFAULT_PARAMS, **(params or {})}
    refit = config.REFIT_ON_FULL if refit is None else refit
    n_trees = 30 if quick else 300

    # Round 1: grow trees until the validation score stops improving.
    model = _make_model(params, seed, n_trees, early_stopping=True)
    model.fit(X_tr, y_tr, eval_set=[(X_val, y_val)], verbose=False)

    # Round 2 (optional): train again on ALL training rows (including the validation slice, which
    # is the most recent data) using the number of trees found in round 1.
    if refit:
        best = getattr(model, "best_iteration", None)
        n_best = (best + 1) if best is not None else n_trees
        model = _make_model(params, seed, n_best, early_stopping=False)
        model.fit(np.concatenate([X_tr, X_val]), np.concatenate([y_tr, y_val]), verbose=False)

    return {"prob": model.predict_proba(X_te)[:, 1],
            "predict": lambda X: model.predict_proba(X)[:, 1]}
