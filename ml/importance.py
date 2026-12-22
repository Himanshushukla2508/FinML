"""
importance.py  -  "What did the model look at?"  (the same method for all three models)

PERMUTATION IMPORTANCE, in plain words:
  1. Take a trained model and the test examples. Measure its AUC.
  2. Pick ONE input, for example rsi_14. Shuffle it between the examples
     (stock A now gets stock B's RSI, and so on). Every other input stays the same.
  3. Measure the AUC again. If the model really used rsi_14, its answers get worse and the AUC drops.
     If the AUC hardly changes, the model was not using rsi_14.
  importance(rsi_14) = AUC before - AUC after shuffling

Why this method? XGBoost has its own built-in importance, but the LSTM and the Transformer do not.
Shuffling works for ANY model, so all three are measured in exactly the same way and can be compared.

For "both" data every input belongs to one of two groups: technical (price and volume) or
fundamental (company reports). Adding up the importance per group shows which kind of data the
model relied on more.
"""
import numpy as np

from ml.dataset import feature_name_grid
from ml.features import FUND_COLS, TECH_COLS
from ml.metrics import classification_scores


def feature_group(name: str) -> str:
    """'rsi_14' -> 'technical',  'roe' -> 'fundamental'"""
    return "technical" if name in TECH_COLS else "fundamental"


def permutation_importance(predict, X, y, data_type, kind, seed=0, max_rows=2000):
    """
    predict   : function that turns model inputs into probabilities (returned by every fit_predict)
    X, y      : test inputs and answers
    data_type : "technical" / "fundamental" / "both"     kind: "flat" or "sequence"
    Returns {feature name: AUC drop}. Bigger = the model depended more on that input.
    """
    rng = np.random.default_rng(seed)
    if len(X) > max_rows:                                   # a random sample keeps it quick
        pick = np.sort(rng.choice(len(X), max_rows, replace=False))
        X, y = X[pick], y[pick]
    if len(np.unique(y)) < 2:
        return {}

    base_auc = classification_scores(y, predict(X))["roc_auc"]
    names = feature_name_grid(data_type, kind, X.shape[1:])
    result = {}
    for name in dict.fromkeys(names.ravel()):              # every feature name once, in order
        cells = names == name                               # all cells of this feature (every day / report)
        shuffled = X.copy()
        order = rng.permutation(len(X))                     # the same shuffle for all its cells
        shuffled[:, cells] = X[order][:, cells]
        auc = classification_scores(y, predict(shuffled))["roc_auc"]
        result[str(name)] = float(base_auc - auc)
    return result
