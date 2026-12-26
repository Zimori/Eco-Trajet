import pandas as pd
import pytest

pytest.importorskip("sklearn")

from ml import evaluate
from ml.features import build_rows
from test_features import make_panel


def test_folds_stop_where_the_holdout_starts():
    folds, holdout = evaluate.split_months(make_panel(months=100))  # 2022-01 to 2030-04
    assert str(holdout) == "2029-05"
    assert (str(folds[0]), str(folds[-1]), len(folds)) == ("2023-05", "2028-05", 6)


def test_each_fold_only_trains_on_published_months(monkeypatch):
    seen = []
    real_fit = evaluate.fit
    monkeypatch.setattr(evaluate, "GRID", [{"max_leaf_nodes": 4, "max_iter": 2}])
    monkeypatch.setattr(
        evaluate, "fit", lambda rows, params: seen.append(rows["month"].max()) or real_fit(rows, params)
    )
    start = pd.Period("2024-06", "M")
    predicted = evaluate.walk_forward(build_rows(make_panel(months=48)), [start])
    # April and May 2024 are not published yet when June is predicted 3 months ahead.
    # Tuning keeps the same gap before its own 12 months.
    assert [str(month) for month in seen] == ["2023-01", "2024-03"]
    assert (predicted["month"].min(), predicted["month"].max()) == (start, start + 11)


def test_brier_is_the_squared_error_over_single_trains():
    rows = pd.DataFrame({"share": [0.25], "run": [4], "month": [pd.Period("2025-01", "M")]})
    by_hand = ((1 - 0.2) ** 2 + 3 * 0.2**2) / 4
    assert evaluate.score(rows, pd.Series([0.2]))["brier"] == pytest.approx(by_hand)


def test_brier_difference_interval_tells_a_real_gain_from_none():
    rows = pd.DataFrame(
        {
            "share": [0.1, 0.2] * 6,
            "run": 100,
            "month": pd.period_range("2025-01", periods=12, freq="M"),
        }
    )
    _, low, high = evaluate.brier_difference(rows, rows["share"], rows["share"] + 0.1)
    assert low <= high < 0
    assert evaluate.brier_difference(rows, rows["share"], rows["share"]) == (0, 0, 0)
