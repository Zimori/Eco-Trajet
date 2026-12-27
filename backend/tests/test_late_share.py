import json
from datetime import UTC, datetime

import pytest
from test_routing_api import rail_trip

from app.api.v1.endpoints.routing import _to_response
from app.services.late_share import load_late_share_forecasts

MONTH = f"{datetime.now(UTC):%Y-%m}"


def load(tmp_path, months):
    path = tmp_path / "expected_late_share.json"
    path.write_text(json.dumps({"model_version": "test-v1", "months": months}), encoding="utf-8")
    return load_late_share_forecasts(path)


def test_covered_rail_segment_gets_the_share_of_the_current_month(tmp_path):
    late_shares = load(tmp_path, {MONTH: {"1-2": {"share": 0.17, "train_type": "TGV"}}})
    response = _to_response(rail_trip(), "test", 1.0, late_shares)
    assert response.metadata.late_share_model_version == "test-v1"
    assert [s.expected_late_share and s.expected_late_share.model_dump() for s in response.segments] == [
        None,
        {"share": 0.17, "month": MONTH, "train_type": "TGV"},
    ]


@pytest.mark.parametrize(
    "months",
    [
        {MONTH: {"2-1": {"share": 0.17, "train_type": "TGV"}}},  # other direction
        {"2020-01": {"1-2": {"share": 0.17, "train_type": "TGV"}}},  # outdated file
    ],
)
def test_uncovered_route_or_month_is_null(tmp_path, months):
    response = _to_response(rail_trip(), "test", 1.0, load(tmp_path, months))
    assert all(segment.expected_late_share is None for segment in response.segments)


def test_missing_or_broken_file_leaves_the_response_as_before(tmp_path):
    assert load_late_share_forecasts(tmp_path / "absent.json") is None
    broken = tmp_path / "broken.json"
    broken.write_text('{"model_version": "x", "months": {"2026-12": {"1-2": {"share": 7}}}}')
    assert load_late_share_forecasts(broken) is None
    response = _to_response(rail_trip(), "test", 1.0, None)
    assert response.metadata.late_share_model_version is None
    assert all(segment.expected_late_share is None for segment in response.segments)
