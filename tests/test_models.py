"""
Tests for ml/models/  -  every model must train on tiny data and return valid probabilities.

These tests need PyTorch and XGBoost. If a package is missing the test is SKIPPED (not failed).
"""
import numpy as np
import pytest

from ml.dataset import make_input
from ml.models import MODELS, default_params, get_fit_predict, input_kind, load_params

REQUIRED_PACKAGE = {"xgboost": "xgboost", "lstm": "torch", "transformer": "torch"}


@pytest.mark.parametrize("name", list(MODELS))
def test_every_model_trains_and_returns_probabilities(name):
    pytest.importorskip(REQUIRED_PACKAGE[name])
    fit_predict, kind = get_fit_predict(name), input_kind(name)
    rng = np.random.default_rng(1)
    tech = rng.normal(size=(120, 20, 4)).astype("float32")
    fund = rng.normal(size=(120, 2, 3)).astype("float32")
    X = make_input("both", kind, tech, fund)
    y = rng.integers(0, 2, 120).astype("float32")

    result = fit_predict(X[:80], y[:80], X[80:100], y[80:100], X[100:], seed=0, quick=True)
    prob = result["prob"]
    assert prob.shape == (20,)
    assert np.all((prob >= 0) & (prob <= 1))
    assert np.allclose(result["predict"](X[100:]), prob, atol=1e-5)   # the predict function gives the same answers


@pytest.mark.parametrize("name", list(MODELS))
def test_every_model_accepts_other_settings(name):
    """Step 6 tries other settings: every model must accept the ones in its grid."""
    pytest.importorskip(REQUIRED_PACKAGE[name])
    from ml.step6_tune_models import GRIDS, combinations
    fit_predict, kind = get_fit_predict(name), input_kind(name)
    rng = np.random.default_rng(4)
    X = make_input("both", kind, rng.normal(size=(60, 8, 3)).astype("float32"),
                   rng.normal(size=(60, 2, 2)).astype("float32"))
    y = rng.integers(0, 2, 60).astype("float32")
    setting = combinations(GRIDS[name])[-1]
    prob = fit_predict(X[:40], y[:40], X[40:50], y[40:50], X[50:], seed=0, quick=True,
                       params={**default_params(name), **setting})["prob"]
    assert prob.shape == (10,)


def test_same_seed_gives_same_answer():
    pytest.importorskip("xgboost")
    rng = np.random.default_rng(3)
    X = rng.normal(size=(120, 8)).astype("float32")
    y = rng.integers(0, 2, 120).astype("float32")
    run = lambda: get_fit_predict("xgboost")(X[:80], y[:80], X[80:100], y[80:100], X[100:], seed=5, quick=True)["prob"]
    assert np.allclose(run(), run())


def test_tuned_settings_are_used_when_the_file_exists(tmp_path, monkeypatch):
    """No file -> default settings. With results/best_params.json -> the tuned ones (per question)."""
    import json

    import config
    monkeypatch.setattr(config, "RESULTS_DIR", tmp_path)
    assert load_params("xgboost", "nifty")[1] == "default"
    (tmp_path / "best_params.json").write_text(json.dumps({"nifty": {"xgboost": {"max_depth": 3}}}))
    params, source = load_params("xgboost", "nifty")
    assert source == "tuned" and params["max_depth"] == 3
    assert load_params("xgboost", "sector")[1] == "default"
