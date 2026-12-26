"""Count how much of the rail graph the monthly punctuality data can cover."""

from __future__ import annotations

import itertools
import random

from app.core.config import Settings
from app.main import _build_engine_from_environment

from .data import load_panel
from .stations import STATION_UICS, station_pairs

# 20 of the largest cities, city-centre coordinates.
CITIES = {
    "Paris": (48.8566, 2.3522), "Marseille": (43.2965, 5.3698), "Lyon": (45.764, 4.8357),
    "Toulouse": (43.6045, 1.444), "Nice": (43.7102, 7.262), "Nantes": (47.2184, -1.5536),
    "Montpellier": (43.6108, 3.8767), "Strasbourg": (48.5734, 7.7521),
    "Bordeaux": (44.8378, -0.5792), "Lille": (50.6292, 3.0573), "Rennes": (48.1173, -1.6778),
    "Toulon": (43.1242, 5.928), "Reims": (49.2583, 4.0317), "Saint-Étienne": (45.4397, 4.3872),
    "Le Havre": (49.4944, 0.1079), "Dijon": (47.322, 5.0415), "Grenoble": (45.1885, 5.7245),
    "Angers": (47.4784, -0.5632), "Nîmes": (43.8367, 4.3601), "Clermont-Ferrand": (45.7772, 3.087),
}  # fmt: skip


def main() -> None:
    engine = _build_engine_from_environment(Settings.from_env())
    graph = engine.rail_graph
    panel = load_panel()
    unknown = {u for uics in STATION_UICS.values() for u in uics} - set(graph)
    print("mapped stations missing from the graph:", sorted(unknown))

    covered: set[str] = set()
    for train_type, part in panel.groupby("train_type"):
        current = part[part["month"] == part["month"].max()]
        pairs = [station_pairs(r.origin, r.destination) for r in current.itertuples()]
        covered.update(itertools.chain.from_iterable(pairs))
        print(f"{train_type} {part['month'].max()}: {sum(map(bool, pairs))}/{len(pairs)} routes mapped")
    french = [uic for uic in graph if uic.startswith("87")]
    direct = sum(f"{a}-{b}" in covered or f"{b}-{a}" in covered for a, b in graph.edges)
    print(f"{len(covered)} ordered station pairs of {len(french) * (len(french) - 1)}")
    print(f"{direct} graph edges of {graph.number_of_edges()} join the two ends of a route")

    def is_covered(origin: tuple[float, float], destination: tuple[float, float]) -> bool:
        pair = engine._select_station_pair(origin, destination)
        return pair is not None and f"{pair[0]['code_uic']}-{pair[1]['code_uic']}" in covered

    trips = list(itertools.permutations(CITIES, 2))
    hits = [t for t in trips if is_covered(CITIES[t[0]], CITIES[t[1]])]
    paris = [t for t in trips if "Paris" in t]
    print(f"{len(hits)}/{len(trips)} trips between 20 large cities")
    print(f"{sum('Paris' in t for t in hits)}/{len(paris)} of them to or from Paris")
    rng = random.Random(0)
    random_trips = [rng.sample(french, 2) for _ in range(400)]
    found = sum(is_covered(*map(engine._station_coordinate, trip)) for trip in random_trips)
    print(f"{found}/400 trips between two random French stations")


if __name__ == "__main__":
    main()
