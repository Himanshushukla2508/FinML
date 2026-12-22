"""
The three models, one file each:

    xgboost_model.py      XGBoost (many small decision trees)         wants FLAT input
    lstm_model.py         LSTM (reads the days one after another)     wants SEQUENCE input
    transformer_model.py  Transformer (looks at all days at once)     wants SEQUENCE input
    nn_trainer.py         the training loop shared by the two neural networks

Every model file has ONE function with the same signature:

    result = fit_predict(X_train, y_train, X_val, y_val, X_test, seed, quick=False)

and returns a dictionary:   {"prob": probabilities from 0 to 1 for X_test,
                             "predict": a function that gives probabilities for any new input}
(step 4 uses "predict" to measure which inputs mattered, see ml/importance.py)

The models are imported only when they are used (so, for example, the tests of the data code
still run on a computer where PyTorch is not installed).

Settings: the defaults are in config.DEFAULT_PARAMS. The optional step 6 tunes them and writes
results/best_params.json; load_params() returns the tuned settings when that file exists.
"""
import importlib
import json

import config

# name -> (python module, input shape the model wants)
MODELS = {
    "xgboost":     ("ml.models.xgboost_model", "flat"),
    "lstm":        ("ml.models.lstm_model", "sequence"),
    "transformer": ("ml.models.transformer_model", "sequence"),
}


def get_fit_predict(name):
    """Return the fit_predict function of a model, importing its file now."""
    return importlib.import_module(MODELS[name][0]).fit_predict


def input_kind(name):
    """'flat' or 'sequence'."""
    return MODELS[name][1]


def default_params(name):
    """The model's default settings from config.py (a copy)."""
    return dict(config.DEFAULT_PARAMS[name])


def load_params(name, target):
    """
    Settings to train `name` for `target`: the tuned ones from step 6 if that file exists,
    otherwise the defaults. Returns (settings, "tuned" or "default").
    """
    tuned_file = config.RESULTS_DIR / "best_params.json"     # read config each time (tests move folders)
    if tuned_file.exists():
        tuned = json.loads(tuned_file.read_text()).get(target, {}).get(name)
        if tuned:
            return {**default_params(name), **tuned}, "tuned"
    return default_params(name), "default"
