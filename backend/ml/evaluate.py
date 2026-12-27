"""Walk-forward evaluation of the baselines and the model, before the hold-out.

Run ``python -m ml.evaluate`` for the development folds. The hold-out (last 12 months) is
only scored by ``ml.train``.
"""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from .data import load_panel
from .features import BASELINES, FEATURES, HORIZONS, build_rows

FOLD_MONTHS = 12
FOLDS = 6
GRID = [
    {"max_leaf_nodes": leaves, "max_iter": iterations}
    for leaves, iterations in itertools.product((4, 8, 16), (100, 300))
]


def split_months(panel: pd.DataFrame) -> tuple[list[pd.Period], pd.Period]:
    """First month of each development fold, and first month of the hold-out.

    The hold-out is the last 12 months published for every train type.
    """
    end = panel.groupby("train_type")["month"].max().min()
    holdout = end - FOLD_MONTHS + 1
    return [holdout - FOLD_MONTHS * k for k in range(FOLDS, 0, -1)], holdout


def between(rows: pd.DataFrame, start: pd.Period, months: int = FOLD_MONTHS) -> pd.DataFrame:
    """Rows with a known share in the ``months`` months from ``start``."""
    return rows[rows["share"].notna() & (rows["month"] >= start) & (rows["month"] < start + months)]


def training_end(test_start: pd.Period) -> pd.Period:
    """First month too recent to train on: 3 months ahead, the last 2 are not published yet."""
    return test_start - (max(HORIZONS) - 1)


def before(rows: pd.DataFrame, month: pd.Period) -> pd.DataFrame:
    return rows[rows["share"].notna() & (rows["month"] < month)]


def fit(rows: pd.DataFrame, params: dict) -> HistGradientBoostingRegressor:
    # Late trains are counts out of trains run: Poisson loss on the share, weighted by trains.
    model = HistGradientBoostingRegressor(
        loss="poisson", learning_rate=0.05, min_samples_leaf=50, random_state=0, **params
    )
    return model.fit(rows[FEATURES], rows["share"], sample_weight=rows["run"])


def predict(model: HistGradientBoostingRegressor, rows: pd.DataFrame) -> np.ndarray:
    return model.predict(rows[FEATURES]).clip(0, 1)


def select_params(rows: pd.DataFrame, end: pd.Period) -> dict:
    """Best grid point on the last 12 months before ``end``, trained on what precedes them."""
    start = end - FOLD_MONTHS
    train, valid = before(rows, training_end(start)), between(rows, start)
    return min(GRID, key=lambda params: score(valid, predict(fit(train, params), valid))["brier"])


def brier(rows: pd.DataFrame, predicted: np.ndarray | pd.Series) -> pd.Series:
    """Mean squared error of "this train is late" over the trains of each row (a proper score)."""
    return rows["share"] * (1 - predicted) ** 2 + (1 - rows["share"]) * predicted**2


def score(rows: pd.DataFrame, predicted: np.ndarray | pd.Series) -> dict[str, float]:
    """Train-weighted scores: a busy route counts more than a rare one."""
    error = (rows["share"] - predicted).abs()
    return {
        "mae": float(np.average(error, weights=rows["run"])),
        "brier": float(np.average(brier(rows, predicted), weights=rows["run"])),
    }


def brier_difference(
    rows: pd.DataFrame, predicted: np.ndarray | pd.Series, reference: np.ndarray | pd.Series
) -> tuple[float, float, float]:
    """Brier score minus the reference's, with a 95 % interval (negative = better).

    Block bootstrap over 3 consecutive months: a bad month hits every route at once, so
    route-months are far from independent.
    """
    gain = (brier(rows, predicted) - brier(rows, reference)) * rows["run"]
    by_month = pd.DataFrame({"gain": gain, "run": rows["run"]}).groupby(rows["month"]).sum()
    values = by_month.to_numpy()
    n = len(values)
    starts = np.random.default_rng(0).integers(0, n, size=(5000, -(-n // 3)))
    picks = ((starts[:, :, None] + np.arange(3)) % n).reshape(5000, -1)[:, :n]
    samples = values[picks].sum(axis=1)
    low, high = np.percentile(samples[:, 0] / samples[:, 1], [2.5, 97.5])
    return float(values[:, 0].sum() / values[:, 1].sum()), float(low), float(high)


def walk_forward(rows: pd.DataFrame, folds: list[pd.Period]) -> pd.DataFrame:
    """Predict each 12-month fold with a model trained and tuned on earlier months only."""
    parts = []
    for start in folds:
        end = training_end(start)
        params = select_params(rows, end)
        test = between(rows, start)
        model = fit(before(rows, end), params)
        parts.append(test.assign(fold=str(start), model=predict(model, test), params=str(params)))
    return pd.concat(parts)


def best_baseline(rows: pd.DataFrame) -> str:
    return min(BASELINES, key=lambda name: score(rows, rows[BASELINES[name]])["brier"])


def report(rows: pd.DataFrame, reference: str) -> pd.DataFrame:
    """MAE (points) and Brier of every predictor, and the model against the reference baseline."""
    line = {"rows": len(rows), "trains": int(rows["run"].sum() / rows["horizon"].nunique())}
    line["late_%"] = 100 * np.average(rows["share"], weights=rows["run"])
    for name, column in {**BASELINES, "model": "model"}.items():
        result = score(rows, rows[column])
        line[f"mae_{name}"] = 100 * result["mae"]
        line[f"brier_{name}"] = result["brier"]
    difference = brier_difference(rows, rows["model"], rows[BASELINES[reference]])
    line |= dict(zip(["diff_e4", "low_e4", "high_e4"], (1e4 * value for value in difference)))
    return pd.DataFrame([line])


def main() -> None:
    panel = load_panel()
    folds, holdout = split_months(panel)
    rows = walk_forward(build_rows(panel), folds)
    reference = best_baseline(rows)
    print(f"hold-out starts {holdout}, not scored here; best baseline: {reference}")
    print(rows.groupby("fold")["params"].first().to_string())
    parts = {"all": rows}
    parts |= dict(iter(rows.groupby("fold")))
    parts |= {f"horizon {h}": rows[rows["horizon"] == h] for h in HORIZONS}
    parts |= dict(iter(rows.groupby("train_type")))
    table = pd.concat({name: report(part, reference) for name, part in parts.items()}).droplevel(1)
    print(table.round(4).to_string())


if __name__ == "__main__":
    main()
