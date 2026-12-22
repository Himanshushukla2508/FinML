"""
A "smoke test": runs steps 2 and 3 and the exporter on a tiny FAKE data set inside a temporary
folder, to prove the pieces fit together. It never touches your real data folders.
"""
import json
import sys

import numpy as np
import pandas as pd
import pytest

import config
from ml import make_demo_data, step2_get_fundamentals, step3_build_dataset, step5_export_results


@pytest.fixture
def temp_project(tmp_path, monkeypatch):
    """Point every folder of config.py to a temporary folder and keep only 12 companies."""
    monkeypatch.setattr(config, "PRICES_DIR", tmp_path / "prices")
    monkeypatch.setattr(config, "FUNDAMENTALS_DIR", tmp_path / "fundamentals")
    monkeypatch.setattr(config, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(config, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(config, "DEMO_MARKER", tmp_path / "DEMO.txt")
    monkeypatch.setattr(config, "TICKERS", config.TICKERS[:6] + config.TICKERS[12:18])
    monkeypatch.setattr(config, "END_DATE", "2019-12-31")
    return tmp_path


def test_steps_2_and_3_build_a_dataset_from_fake_data(temp_project, monkeypatch):
    make_demo_data.create()
    monkeypatch.setattr(sys, "argv", ["step2"])                       # no --check flag
    step2_get_fundamentals.main()
    assert (config.PROCESSED_DIR / "fundamentals.csv").exists()

    X_tech, X_fund, meta = step3_build_dataset.build_dataset(verbose=False)
    assert len(X_tech) == len(X_fund) == len(meta) > 0
    assert not np.isinf(X_tech).any()
    assert meta["y_nifty"].isin([0, 1]).all() and meta["y_sector"].isin([0, 1]).all()
    assert 0.2 < meta["y_nifty"].mean() < 0.8                          # both answers occur
    assert meta["date"].is_monotonic_increasing                       # sorted oldest first


def test_export_files_have_the_keys_the_website_needs(temp_project):
    runs = pd.DataFrame([{"target": t, "year": 2022, "data_type": dt, "model": m, "seed": 0, "accuracy": 0.51,
                          "f1": 0.5, "roc_auc": 0.52, "baseline_accuracy": 0.55, "pos_rate": 0.45}
                         for t in ("nifty", "sector")
                         for dt in ("technical", "fundamental", "both")
                         for m in ("xgboost", "lstm", "transformer")])
    summary = step5_export_results.build_summary(runs, None, n_stocks=60, n_examples=1000, quick=False)
    assert set(summary["by_target"]) == {"nifty", "sector"}
    for part in summary["by_target"].values():
        assert len(part["cells"]) == 9
        for key in ("cells", "by_year", "momentum_baseline", "majority_accuracy", "best"):
            assert key in part
    for key in ("test_years", "targets", "benchmark", "sector_index", "settings"):
        assert key in summary
    json.dumps(summary)                                               # must be JSON-safe (no NaN objects)

    importance = pd.DataFrame([{"target": "nifty", "year": 2022, "model": "lstm", "feature": f, "group": g,
                                "importance": v} for f, g, v in
                               [("rsi_14", "technical", 0.02), ("roe", "fundamental", 0.01), ("ret_1d", "technical", -0.01)]])
    features = step5_export_results.build_features(importance)
    lstm = features["nifty"]["lstm"]
    assert lstm["groups"]["technical"] == pytest.approx(2 / 3, abs=1e-3)   # negative drops count as 0
    assert lstm["top"][0]["feature"] == "rsi_14"
    json.dumps(features)
