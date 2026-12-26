"""Train on everything before the last 12 months, score on them, promote, export.

Run ``python -m ml.data`` first, then ``python -m ml.train``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from . import registry
from .data import DATA_DIR, ML_DIR, load_panel
from .evaluate import (
    FOLD_MONTHS,
    FOLDS,
    before,
    best_baseline,
    between,
    fit,
    predict,
    report,
    select_params,
    split_months,
    training_end,
)
from .features import BASELINES, HORIZONS, build_rows
from .stations import station_pairs

FORECAST_FILE = DATA_DIR / "expected_late_share.json"


def forecasts(rows: pd.DataFrame, model) -> dict[str, dict[str, dict]]:
    """Month -> station pair -> expected share, for the routes that ran in the last 3 months."""
    future = rows[rows["share"].isna() & rows["share_3m"].notna()]
    future = future.assign(expected=predict(model, future))
    months: dict[str, dict[str, dict]] = {}
    # If two train types share a station pair, the one with the most trains is written last.
    for row in future.sort_values("last_run").itertuples():
        for pair in station_pairs(row.origin, row.destination):
            months.setdefault(str(row.month), {})[pair] = {
                "share": round(row.expected, 4),
                "train_type": row.train_type,
            }
    return dict(sorted(months.items()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=FORECAST_FILE)
    args = parser.parse_args()
    panel = load_panel()
    manifest = json.loads((ML_DIR / "manifest.json").read_text(encoding="utf-8"))
    rows = build_rows(panel)
    folds, start = split_months(panel)
    reference = best_baseline(between(rows, folds[0], FOLDS * FOLD_MONTHS))
    end = training_end(start)
    params = select_params(rows, end)
    model = fit(before(rows, end), params)

    holdout = between(rows, start)
    holdout = holdout.assign(model=predict(model, holdout))
    parts = {"hold-out": holdout}
    parts |= {f"horizon {h}": holdout[holdout["horizon"] == h] for h in HORIZONS}
    parts |= dict(iter(holdout.groupby("train_type")))
    table = pd.concat({name: report(part, reference) for name, part in parts.items()}).droplevel(1)
    print(f"hold-out from {start}, reference {reference}, params {params}")
    print(table.round(4).to_string())

    registry.connect(ML_DIR)
    baseline = registry.Baseline(BASELINES[reference])
    for name, contender, settings in (
        (reference, baseline, {}),
        ("gradient_boosting", model, params),
    ):
        promoted = registry.challenge(name, contender, holdout, settings, manifest)
        print(f"{name}: {'promoted' if promoted else 'not promoted'}")

    version, champion = registry.champion()
    published = panel.groupby("train_type")["month"].max().astype(str).to_dict()
    payload = {
        "model_version": f"{version.tags['model']}-v{version.version}",
        "published_until": published,
        "source": "SNCF Open Data, monthly TGV and Intercités punctuality by route (ODbL)",
        "months": forecasts(rows, champion),
    }
    args.output.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{payload['model_version']} -> {args.output}: "
          f"{ {month: len(pairs) for month, pairs in payload['months'].items()} } station pairs")


if __name__ == "__main__":
    main()
