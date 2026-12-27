import numpy as np
import pandas as pd
import pytest

pytest.importorskip("mlflow")

from ml.drift import PSI_ALERT, psi


def test_psi_flags_a_shift_and_not_a_resample():
    rng = np.random.default_rng(0)
    reference = pd.Series(rng.normal(0.14, 0.05, 5000))
    assert psi(reference, pd.Series(rng.normal(0.14, 0.05, 1000))) < 0.05
    assert psi(reference, pd.Series(rng.normal(0.20, 0.05, 1000))) > PSI_ALERT


def test_psi_handles_a_two_value_column():
    flag = pd.Series([0] * 80 + [1] * 20)
    assert psi(flag, flag) == pytest.approx(0)
    assert psi(flag, 1 - flag) > PSI_ALERT
