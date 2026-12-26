# Expected share of late trains

What can be predicted about train delays from open data, how well, and where it stops.

## 1. What data exists

Checked on 2026-12-25: the full SNCF catalogue (166 datasets, `ressources.data.sncf.com`), and searches on data.gouv.fr and transport.data.gouv.fr.

| Dataset | Unit | History | Rows | Late means |
|---|---|---|---|---|
| [TGV by route](https://ressources.data.sncf.com/explore/dataset/regularite-mensuelle-tgv-aqst) | route × month | 2018-01 → 2026-09 | 12,907 | arrival delay of 5 / 10 / 15 min for a trip under 1h30 / 1h30–3h / over 3h |
| [Intercités by route](https://ressources.data.sncf.com/explore/dataset/regularite-mensuelle-intercites) | route × month | 2014-01 → 2026-11 | 6,153 | same rule |
| [TER](https://ressources.data.sncf.com/explore/dataset/regularite-mensuelle-ter) | region × month | 2013-01 → 2026-11 | 2,422 | 5 min at the terminus |
| [Transilien](https://ressources.data.sncf.com/explore/dataset/ponctualite-mensuelle-transilien) | line × month | since 2013 | 2,113 | passengers more than 5 min late, not trains |
| [Observed delays, Train Nomade](https://trainnomade.fr/donnees/retards-trains/) | train × stop × day | 2026-10-22 → 2026-12-24 | ~198,000 per day | delay in seconds, last known value |

All are under the Open Database License (ODbL): reuse is allowed with attribution, and a derived database has to stay under ODbL.

**Used here: TGV and Intercités by route.** They share one definition of late, and give the number of trains run and late.

- TER is left out: one figure per region says nothing about a route.
- The live SNCF feeds (GTFS-RT, SIRI) have no archive. Train Nomade, a third party, has archived them since 2026-10-22. It is far finer and covers TER: on 2026-12-15 it lists 16,325 trains and the two ends of 3,662 of our 4,023 graph edges as consecutive stops. But 64 days hold no full season and no earlier year to test against. **This is the dataset to move to once it has a year of history.**

### Quality

- No missing month in either file. No empty cell in the columns used.
- TGV `commentaire_annulation` and `commentaire_retards_depart` are always empty; `commentaires_retard_arrivee` is empty in 12,209 of 12,907 rows. None is used.
- 73 TGV rows (2020-04 to 2020-12) and 162 Intercités rows have no train run: dropped.
- From July to September 2025, 14 TGV routes are split between national and international service, and Paris–Toulouse Intercités is listed twice a month since 2022: rows are summed.
- Some TGV mean-delay columns hold impossible values (down to −473 minutes). They are not used.
- TGV figures arrive late: on 2026-12-25 the last month was September. Intercités had November.

### Coverage of the rail graph

`cd backend && ROUTING_DATA_DIR=data python -m ml.coverage`, 2026-12-25:

| | Covered |
|---|---|
| TGV routes of the last month mapped to French stations | 107 of 121 |
| Intercités routes of the last month mapped to French stations | 28 of 32 |
| Ordered pairs of French stations | 151 of 5,728,842 |
| Graph edges joining the two ends of a route | 32 of 4,023 |
| Trips between 20 large cities | 32 of 380 |
| … of them to or from Paris | 20 of 38 |
| Trips between two random French stations (seed 0) | 0 of 400 |

Unmapped routes end abroad, or mix several terminals in one label ("ALBI/RODEZ").

### Verdict

The data supports one thing: **the expected share of late trains on a route in a month**, for main lines, mostly to and from Paris. It cannot support the risk of one given train: there is no day, hour or train number. Outside the 151 station pairs the API returns `null`.
