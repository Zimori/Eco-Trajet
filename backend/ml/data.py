"""Download and clean the SNCF monthly punctuality data (TGV and Intercités routes)."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
ML_DIR = DATA_DIR / "ml"
SOURCES = {
    "TGV": "regularite-mensuelle-tgv-aqst",
    "Intercités": "regularite-mensuelle-intercites",
}
EXPORT_URL = (
    "https://ressources.data.sncf.com/api/explore/v2.1/catalog/datasets/{}/exports/csv?delimiter=%3B"
)
# Counts only. The TGV file also has causes and mean delays of the same month: never loaded.
COLUMNS = {
    "TGV": {
        "date": "month",
        "gare_depart": "origin",
        "gare_arrivee": "destination",
        "nb_train_prevu": "scheduled",
        "nb_annulation": "cancelled",
        "nb_train_retard_arrivee": "late",
    },
    "Intercités": {
        "date": "month",
        "depart": "origin",
        "arrivee": "destination",
        "nombre_de_trains_programmes": "scheduled",
        "nombre_de_trains_annules": "cancelled",
        "nombre_de_trains_en_retard_a_l_arrivee": "late",
    },
}


def download(directory: Path = ML_DIR) -> dict:
    """Fetch both files and write manifest.json next to them (URL, date, sha256)."""
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for train_type, dataset in SOURCES.items():
        url = EXPORT_URL.format(dataset)
        with urlopen(Request(url, headers={"User-Agent": "trip-planner-dev/1.0"}), timeout=120) as r:
            content = r.read()
        (directory / f"{dataset}.csv").write_bytes(content)
        manifest[train_type] = {
            "file": f"{dataset}.csv",
            "url": url,
            "downloaded_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "sha256": hashlib.sha256(content).hexdigest(),
        }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return manifest


def load_panel(directory: Path = ML_DIR) -> pd.DataFrame:
    """One row per train type, route and month, from both downloaded files."""
    return pd.concat(
        clean(pd.read_csv(directory / f"{dataset}.csv", sep=";"), train_type)
        for train_type, dataset in SOURCES.items()
    ).reset_index(drop=True)


def clean(raw: pd.DataFrame, train_type: str) -> pd.DataFrame:
    """Keep the months where trains ran, with how many ran and how many arrived late."""
    frame = raw[list(COLUMNS[train_type])].rename(columns=COLUMNS[train_type])
    frame["month"] = pd.PeriodIndex(frame["month"], freq="M")
    frame["run"] = frame["scheduled"] - frame["cancelled"]
    frame = frame[frame["run"] > 0]
    if ((frame["late"] < 0) | (frame["late"] > frame["run"])).any():
        raise ValueError(f"{train_type}: more late trains than trains run.")
    # Some months list a route twice (day/night trains, national/international service).
    panel = frame.groupby(["month", "origin", "destination"], as_index=False)[["run", "late"]].sum()
    panel.insert(0, "train_type", train_type)
    return panel


if __name__ == "__main__":
    print(json.dumps(download(), indent=2, ensure_ascii=False))
