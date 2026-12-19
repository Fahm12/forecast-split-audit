"""Measure how much each split flatters the same model.

    python -m src.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor

from src import data, features, protocols

ROOT = Path(__file__).resolve().parent.parent
SEED = 7


def fit_predict(train, test):
    model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.06,
                                          max_depth=6, random_state=SEED)
    model.fit(np.array([r.features for r in train]), np.array([r.target for r in train]))
    return model.predict(np.array([r.features for r in test]))


def score(actual, predicted) -> dict:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    absolute = np.abs(actual - predicted)
    denominator = np.abs(actual).sum()
    return {
        "rows": int(len(actual)),
        "mae": round(float(absolute.mean()), 3),
        "wape": round(float(absolute.sum() / denominator), 4) if denominator else None,
        "bias": round(float((predicted - actual).sum() / denominator), 4) if denominator else None,
        "under_1_unit_share": round(float((absolute <= 1).mean()), 4),
    }


def evaluate(panel, rows, protocol: str) -> dict:
    if protocol == "random":
        train, test = protocols.random_split(rows)
        return score([r.target for r in test], fit_predict(train, test))
    if protocol == "last_block":
        train, test = protocols.last_block(rows, panel)
        return score([r.target for r in test], fit_predict(train, test))
    if protocol == "rolling_origin":
        folds = protocols.rolling_origin(rows, panel)
        actual, predicted = [], []
        for train, test in folds:
            actual.extend(r.target for r in test)
            predicted.extend(fit_predict(train, test))
        result = score(actual, predicted)
        result["folds"] = len(folds)
        result["test_rows_per_fold"] = [len(test) for _, test in folds]
        return result
    raise ValueError(protocol)


def main() -> None:
    panel = data.load()
    honest = features.build(panel)
    leaky = features.build(panel, mode="leaky")
    peeking = features.build(panel, mode="target")

    results = {
        "dataset": {"skus": len(panel.skus), "days": panel.n_days,
                    "rows": len(honest), "leaky_rows": len(leaky),
                    "dates": [panel.dates[0], panel.dates[-1]]},
        "protocols": {},
        "leak": {},
    }
    for protocol in ("random", "last_block", "rolling_origin"):
        results["protocols"][protocol] = evaluate(panel, honest, protocol)

    # the same leaky features, judged by the two splits people argue about
    results["leak"]["centred_window_random"] = evaluate(panel, leaky, "random")
    results["leak"]["centred_window_backtest"] = evaluate(panel, leaky, "rolling_origin")
    results["leak"]["target_feature_random"] = evaluate(panel, peeking, "random")
    results["leak"]["target_feature_backtest"] = evaluate(panel, peeking, "rolling_origin")

    ROOT.joinpath("reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "metrics.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8")

    for name, block in results["protocols"].items():
        print(f"{name:<16} rows {block['rows']:>6}  MAE {block['mae']:>7}  WAPE {block['wape']:>7}")
    for name, block in results["leak"].items():
        print(f"{name:<24} rows {block['rows']:>6}  MAE {block['mae']:>7}  WAPE {block['wape']:>7}")

    from src import dashboard
    dashboard.main()


if __name__ == "__main__":
    main()
