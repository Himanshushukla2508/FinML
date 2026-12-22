"""Tests for ml/metrics.py and ml/importance.py  -  the scores must behave sensibly on easy cases."""
import warnings

import numpy as np

from ml.dataset import make_input
from ml.features import FUND_COLS, TECH_COLS
from ml.importance import feature_group, permutation_importance
from ml.metrics import classification_scores, majority_accuracy


def test_perfect_and_random_classification():
    y = np.array([0, 1] * 50)
    perfect = classification_scores(y, y.astype(float))
    assert perfect["accuracy"] == 1.0 and perfect["roc_auc"] == 1.0
    random_prob = np.random.default_rng(0).random(100)
    assert 0.3 < classification_scores(y, random_prob)["roc_auc"] < 0.7


def test_auc_is_nan_when_only_one_class():
    with warnings.catch_warnings():
        warnings.simplefilter("error")                    # and no warning is printed either
        assert np.isnan(classification_scores(np.ones(10), np.linspace(0, 1, 10))["roc_auc"])


def test_majority_accuracy_is_the_share_of_the_common_answer():
    assert majority_accuracy([1, 1, 1, 0]) == 0.75
    assert majority_accuracy([0, 0, 1, 0, 0]) == 0.8


def test_permutation_importance_finds_the_input_the_model_uses():
    """A fake 'model' that only looks at rsi_14 on the last day: only rsi_14 may matter."""
    rng = np.random.default_rng(0)
    n = 600
    tech = rng.normal(size=(n, 60, len(TECH_COLS))).astype("float32")
    fund = rng.normal(size=(n, 2, len(FUND_COLS))).astype("float32")
    rsi = TECH_COLS.index("rsi_14")
    y = (tech[:, -1, rsi] > 0).astype(int)

    X = make_input("both", "sequence", tech, fund)
    predict = lambda x: 1 / (1 + np.exp(-3 * x[:, -1, rsi]))       # uses rsi_14 only
    imp = permutation_importance(predict, X, y, "both", "sequence")
    assert set(imp) == set(TECH_COLS) | set(FUND_COLS)
    assert max(imp, key=imp.get) == "rsi_14" and imp["rsi_14"] > 0.3
    assert abs(imp["roe"]) < 1e-9                                    # never looked at: no drop at all
    assert feature_group("rsi_14") == "technical" and feature_group("roe") == "fundamental"
