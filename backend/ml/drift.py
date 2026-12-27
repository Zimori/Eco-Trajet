"""Compare the last 12 months with the champion's training data, as a Markdown report."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from . import registry
from .data import ML_DIR, load_panel
from .evaluate import FOLD_MONTHS, before, between, predict, score, split_months
from .features import BASELINES, FEATURES, build_rows

# Usual rule of thumb for the population stability index.
PSI_ALERT = 0.2
# No PSI on the calendar, nor on network columns: they hold one value per month and train type.
ROUTE_FEATURES = [
    name for name in FEATURES
    if name not in ("horizon", "calendar_month") and not name.startswith("network_")
]


def psi(reference: pd.Series, recent: pd.Series) -> float:
    """Population stability index over the reference's deciles (0 = same distribution)."""
    edges = np.unique(np.nanquantile(reference, np.linspace(0.1, 0.9, 9)))
    shares = []
    for values in (reference.dropna(), recent.dropna()):
        counts = np.bincount(np.searchsorted(edges, values), minlength=len(edges) + 1)
        shares.append((counts + 0.5) / (counts.sum() + 0.5 * len(counts)))
    old, new = shares
    return float(((new - old) * np.log(new / old)).sum())


def build_report() -> str:
    panel = load_panel()
    rows = build_rows(panel)
    _, start = split_months(panel)
    version, model = registry.champion()
    trained_before = pd.Period(version.tags["trained_before"], "M")
    reference, recent = before(rows, trained_before), between(rows, start)

    lines = [
        f"# Drift report, {start} to {start + FOLD_MONTHS - 1}",
        "",
        f"Champion: {version.tags['model']} v{version.version}, trained before {trained_before}.",
        "",
        "| Column | Training mean | Recent mean | PSI | |",
        "|---|---|---|---|---|",
    ]
    for name in ["share", *ROUTE_FEATURES]:
        value = psi(reference[name], recent[name])
        flag = "drift" if value > PSI_ALERT else ""
        lines.append(
            f"| {name} | {reference[name].mean():.3f} | {recent[name].mean():.3f} "
            f"| {value:.3f} | {flag} |"
        )
    lines += [
        "",
        "| Quarter | Late trains, observed | Champion, expected | Champion MAE | Past average MAE |",
        "|---|---|---|---|---|",
    ]
    recent = recent.assign(expected=predict(model, recent))
    for first in range(0, FOLD_MONTHS, 3):
        part = between(recent, start + first, 3)
        observed, expected = np.average(
            part[["share", "expected"]], axis=0, weights=part["run"]
        )
        mae = score(part, part["expected"])["mae"]
        baseline = score(part, part[BASELINES["past_average"]])["mae"]
        lines.append(
            f"| {start + first} to {start + first + 2} | {observed:.1%} | {expected:.1%} "
            f"| {100 * mae:.2f} pts | {100 * baseline:.2f} pts |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ML_DIR / "drift.md")
    args = parser.parse_args()
    registry.connect(ML_DIR)
    args.output.write_text(build_report(), encoding="utf-8")
    print(args.output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
