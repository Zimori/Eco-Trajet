import pandas as pd
import pytest

pytest.importorskip("mlflow")

from ml import registry
from ml.features import FEATURES
from ml.registry import Baseline


@pytest.fixture
def holdout(tmp_path):
    registry.connect(tmp_path)
    share = [0.1, 0.3, 0.2] * 4
    columns = {name: 0.0 for name in FEATURES} | {
        "share": share,
        "run": 100,
        "month": pd.period_range("2025-01", periods=12, freq="M"),
        "past_share": [value + 0.2 for value in share],  # always wrong
        "share_12m": share,  # always right
        # Better on average, but only thanks to one month.
        "last_share": [0.1] + [value + 0.2 for value in share[1:]],
    }
    return pd.DataFrame(columns)


def challenge(column, holdout):
    return registry.challenge(column, Baseline(column), holdout, {}, {"file": "x"})


def champion_column():
    return registry.champion()[1].column


def test_only_a_clear_win_on_the_holdout_takes_the_alias(holdout):
    assert registry.champion() is None
    assert challenge("past_share", holdout)  # nobody to beat
    assert not challenge("past_share", holdout)  # a tie is not a win
    assert not challenge("last_share", holdout)  # better, but within the noise
    assert champion_column() == "past_share"
    assert challenge("share_12m", holdout)
    assert not challenge("past_share", holdout)  # worse
    version, model = registry.champion()
    assert (int(version.version), model.column) == (4, "share_12m")
    assert version.tags["trained_before"] == "2025-01"


def test_a_champion_trained_on_the_holdout_is_refused(holdout):
    challenge("past_share", holdout)
    earlier = holdout.assign(month=holdout["month"] - 6)
    with pytest.raises(ValueError, match="trained on hold-out"):
        challenge("share_12m", earlier)
