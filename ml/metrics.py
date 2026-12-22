"""
metrics.py  -  how we score a model.

Every model gives a probability (0 to 1) that the answer is "yes" (the stock beats the index).
We turn that into three scores:

  accuracy  share of yes/no answers that were right (probability >= 0.5 counts as "yes")
  F1        balance between finding the "yes" cases and not raising false alarms
  AUC       "area under the ROC curve": pick one stock that really beat the index and one that did
            not. AUC is the chance that the model gave the first one the higher probability.
            0.50 = no better than a coin flip, 1.00 = perfect.

Why AUC is the main score: how many stocks beat the NIFTY changes from year to year
(in some years 60% do, in others 40%). A model that always says "yes" gets 60% accuracy in
the first kind of year without any skill. AUC does not have that problem, so it is fair in every year.
For accuracy we therefore also show the "always say the most common answer" baseline.
"""
import numpy as np
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score


def classification_scores(y_true, prob, threshold=0.5):
    """Accuracy, F1 and AUC. AUC is empty (NaN) when the test data holds only one class."""
    y_true = np.asarray(y_true)
    pred = (np.asarray(prob) >= threshold).astype(int)
    auc = roc_auc_score(y_true, prob) if len(np.unique(y_true)) == 2 else np.nan
    return {"accuracy": accuracy_score(y_true, pred),
            "f1": f1_score(y_true, pred, zero_division=0),
            "roc_auc": auc}


def majority_accuracy(y_true):
    """Accuracy of always giving the most common answer (no model at all)."""
    share = float(np.mean(y_true))
    return max(share, 1 - share)
