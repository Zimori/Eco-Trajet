import pytest

pytest.importorskip("mlflow")

from ml.features import build_rows
from ml.registry import Baseline
from ml.train import forecasts
from test_features import make_panel


def test_forecasts_cover_mapped_running_routes_for_the_next_three_months():
    panel = make_panel().replace({"A": "PARIS LYON", "B": "LYON PART DIEU"})
    # The TGV route towards Lyon stopped long before the last month.
    stopped = (panel["destination"] == "LYON PART DIEU") & (panel["month"] > "2023-12")
    months = forecasts(build_rows(panel[~stopped]), Baseline("past_share"))
    assert list(months) == ["2024-07", "2024-08", "2024-09"]
    route = panel[panel["origin"] == "LYON PART DIEU"]
    expected = round(route["late"].sum() / route["run"].sum(), 4)
    assert months["2024-07"] == {
        "87723197-87686006": {"share": expected, "train_type": "TGV"}
    }
