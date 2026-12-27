"""Features and baselines known before the month to predict."""

from __future__ import annotations

import pandas as pd

# Figures are published 1 to 3 months late, so a month is predicted from 1, 2 or 3 months before.
HORIZONS = (1, 2, 3)
KEYS = ["train_type", "origin", "destination"]
# Each baseline is one column, used as the prediction.
BASELINES = {
    "last_month": "last_share",
    "same_month_last_year": "last_year_share",
    "past_average": "past_share",
}
FEATURES = [
    "horizon",
    "calendar_month",
    "is_intercites",
    "last_share",
    "last_run",
    "share_3m",
    "share_12m",
    "past_share",
    "last_year_share",
    "network_last_share",
    "network_share_12m",
    "network_last_year_share",
]


def build_rows(panel: pd.DataFrame) -> pd.DataFrame:
    """One row per route, month and horizon; months after the last published one have no target.

    With horizon h, features of month t only use months up to t - h.
    """
    return pd.concat(
        _rows(part, train_type, horizon)
        for train_type, part in panel.groupby("train_type")
        for horizon in HORIZONS
    ).reset_index(drop=True)


def _rows(panel: pd.DataFrame, train_type: str, horizon: int) -> pd.DataFrame:
    last_month = panel["month"].max()
    months = pd.period_range(panel["month"].min(), last_month + horizon, freq="M", name="month")
    counts = panel.pivot(index="month", columns=["origin", "destination"], values=["late", "run"])
    counts = counts.reindex(months)
    late, run = counts["late"], counts["run"]
    share = late / run
    late, run = late.fillna(0), run.fillna(0)
    network_late, network_run = late.sum(axis=1), run.sum(axis=1)
    network_share = network_late / network_run

    # Indexed by the last month known, then moved to the month they predict.
    known = {
        "last_share": share.ffill(),
        "last_run": run,
        "share_3m": late.rolling(3, min_periods=1).sum() / run.rolling(3, min_periods=1).sum(),
        "share_12m": late.rolling(12, min_periods=1).sum() / run.rolling(12, min_periods=1).sum(),
        "past_share": late.cumsum() / run.cumsum(),
    }
    known = {name: frame.shift(horizon) for name, frame in known.items()}
    known["last_year_share"] = share.shift(12).fillna(known["past_share"])
    rows = pd.concat(known | {"share": share, "run": counts["run"]}, axis=1)
    rows = rows.stack(["origin", "destination"], future_stack=True).reset_index()

    network_12m = network_late.rolling(12, min_periods=1).sum() / (
        network_run.rolling(12, min_periods=1).sum()
    )
    rows["network_last_share"] = rows["month"].map(network_share.shift(horizon))
    rows["network_share_12m"] = rows["month"].map(network_12m.shift(horizon))
    rows["network_last_year_share"] = rows["month"].map(network_share.shift(12))
    rows["train_type"] = train_type
    rows["is_intercites"] = int(train_type == "Intercités")
    rows["horizon"] = horizon
    rows["calendar_month"] = rows["month"].dt.month
    # A route needs a past; without a target, only the forecast from the last month is real.
    is_past = (rows["month"] <= last_month) & (rows["run"] > 0)
    is_forecast = rows["month"] == last_month + horizon
    return rows[rows["past_share"].notna() & (is_past | is_forecast)]
