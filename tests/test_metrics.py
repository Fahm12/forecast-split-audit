import json
from pathlib import Path

from src import run

ROOT = Path(__file__).resolve().parent.parent


def test_score_arithmetic():
    result = run.score([10.0, 0.0, 5.0], [8.0, 1.0, 5.0])
    assert result["mae"] == 1.0
    assert result["wape"] == 0.2
    assert result["rows"] == 3


def test_a_random_split_flatters_the_same_model():
    metrics = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
    random_wape = metrics["protocols"]["random"]["wape"]
    backtest_wape = metrics["protocols"]["rolling_origin"]["wape"]
    assert random_wape < backtest_wape


def test_a_split_does_not_catch_a_feature_that_peeks():
    """The point of the whole repo, pinned as a test."""
    metrics = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
    honest = metrics["protocols"]["rolling_origin"]["wape"]
    peeking_random = metrics["leak"]["target_feature_random"]["wape"]
    peeking_backtest = metrics["leak"]["target_feature_backtest"]["wape"]
    assert peeking_random < honest / 10
    assert peeking_backtest < honest / 10


def test_dashboard_is_generated_from_the_metrics():
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    metrics = json.loads((ROOT / "reports" / "metrics.json").read_text(encoding="utf-8"))
    assert f"{metrics['protocols']['rolling_origin']['wape']:.4f}" in html
