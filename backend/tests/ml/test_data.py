import pandas as pd
import pytest
from ml.data import clean
from ml.stations import station_pairs


def tgv(**changes):
    row = {
        "date": "2025-07",
        "service": "National",
        "gare_depart": "DIJON VILLE",
        "gare_arrivee": "PARIS LYON",
        "nb_train_prevu": 100,
        "nb_annulation": 10,
        "nb_train_retard_arrivee": 9,
        "prct_cause_infra": 40.0,
    }
    return row | changes


def test_clean_sums_split_services_and_drops_months_without_trains():
    raw = pd.DataFrame(
        [
            tgv(),
            tgv(service="International", nb_train_prevu=30, nb_annulation=0),
            tgv(date="2020-04", nb_train_prevu=0, nb_annulation=8, nb_train_retard_arrivee=0),
        ]
    )
    panel = clean(raw, "TGV")
    assert panel[["run", "late"]].to_dict("records") == [{"run": 120, "late": 18}]
    # Same-month causes and mean delays must not reach the features.
    assert list(panel) == ["train_type", "month", "origin", "destination", "run", "late"]


def test_clean_rejects_impossible_counts():
    with pytest.raises(ValueError, match="more late trains"):
        clean(pd.DataFrame([tgv(nb_train_retard_arrivee=91)]), "TGV")


def test_city_labels_cover_every_main_station_and_mixed_labels_none():
    assert station_pairs("LILLE", "PARIS NORD") == ["87223263-87271007", "87286005-87271007"]
    assert station_pairs("ALBI/RODEZ", "PARIS-AUSTERLITZ") == []
