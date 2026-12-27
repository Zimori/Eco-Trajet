import numpy as np
import pandas as pd
import pytest
from ml.features import BASELINES, FEATURES, HORIZONS, KEYS, build_rows


def make_panel(months=30, seed=0):
    rng = np.random.default_rng(seed)
    routes = [("TGV", "A", "B"), ("TGV", "B", "A"), ("Intercités", "A", "C")]
    return pd.DataFrame(
        [
            (*route, month, 100, int(rng.integers(0, 40)))
            for month in pd.period_range("2022-01", periods=months, freq="M")
            for route in routes
        ],
        columns=[*KEYS, "month", "run", "late"],
    )


@pytest.mark.parametrize("horizon", HORIZONS)
def test_features_do_not_change_when_unpublished_months_change(horizon):
    panel = make_panel()
    target = pd.Period("2024-01", "M")
    known_until = target - horizon

    def features(changed_after):
        changed = panel.copy()
        after = changed["month"] > changed_after
        changed.loc[after, ["run", "late"]] = [977, 911]
        rows = build_rows(changed)
        rows = rows[(rows["month"] == target) & (rows["horizon"] == horizon)]
        return rows.set_index(KEYS)[FEATURES]

    pd.testing.assert_frame_equal(features(known_until), features(panel["month"].max()))
    # The last known month does matter, otherwise the check above proves nothing.
    assert not features(known_until - 1).equals(features(known_until))


def test_forecast_rows_match_the_ones_built_once_the_month_is_known():
    panel = make_panel()
    cut = panel["month"].max() - 3
    forecast = build_rows(panel[panel["month"] <= cut])
    forecast = forecast[forecast["share"].isna()]
    assert sorted(forecast["month"].astype(str).unique()) == ["2024-04", "2024-05", "2024-06"]
    known = build_rows(panel).set_index([*KEYS, "month", "horizon"]).loc[
        lambda rows: rows.index.isin(forecast.set_index([*KEYS, "month", "horizon"]).index)
    ]
    columns = [name for name in FEATURES if name != "horizon"]
    pd.testing.assert_frame_equal(
        forecast.set_index([*KEYS, "month", "horizon"])[columns].sort_index(),
        known[columns].sort_index(),
        check_names=False,
    )


def test_baselines_are_what_they_say():
    panel = make_panel(months=14)
    rows = build_rows(panel).set_index([*KEYS, "month", "horizon"])
    route = ("TGV", "A", "B")
    late = panel[(panel["origin"] == "A") & (panel["train_type"] == "TGV")].set_index("month")["late"]
    row = rows.loc[(*route, pd.Period("2023-02", "M"), 2)]
    assert row[BASELINES["last_month"]] == late["2022-12"] / 100
    assert row[BASELINES["same_month_last_year"]] == late["2022-02"] / 100
    assert row[BASELINES["past_average"]] == pytest.approx(late[:"2022-12"].mean() / 100)
