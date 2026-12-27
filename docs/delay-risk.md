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

## 2. Method

- **Target**: late trains / trains run, per route, direction and month.
- **When it is known**: figures come out 1 to 3 months late, so each month is predicted from 1, 2 and 3 months before (the horizon). Features only use months up to that point: `tests/ml/test_features.py` rewrites every later month and fails if a feature moves. Same-month causes and delays are never loaded.
- **Baselines**: last known month, same month last year (the route's past average when missing), route's past average.
- **Model**: scikit-learn histogram gradient boosting, Poisson loss, weighted by trains run. 12 features: the route's recent and past shares, the same for all routes of that train type, trains run, calendar month, horizon.
- **Development**: six 12-month folds, October 2019 to September 2025. For each one, the model is trained on earlier months only, leaving out the last 2 (three months ahead, they would not be published yet), and its six settings are compared on the last 12 months of that training window.
- **Hold-out**: October 2025 to September 2026. The method, the settings and the promotion rule were fixed and committed before it was scored. One correction came after: the first version trained on those 2 unpublished months. Leaving them out moved the hold-out MAE from 4.86 to 4.94; nothing else changed.
- **Scores**: MAE in points, and the Brier score (squared error of "this train is late", a proper score), both weighted by trains run. The 95 % interval of a difference resamples blocks of 3 months, because a bad month hits every route at once.

## 3. Results

Measured on 2026-12-25 on the files downloaded that day (TGV sha256 `ea357724…`, Intercités `fb1ea607…`). Differences are model minus past average, in 10⁻⁴ of Brier; negative means the model is better. "Rows" are route × month × horizon.

Development folds, `python -m ml.evaluate`:

| Period (12 months from) | Rows | Late | MAE last month | MAE last year | MAE past average | MAE model | Brier difference [95 %] |
|---|---|---|---|---|---|---|---|
| 2019-10 (Covid) | 5,094 | 13.8 % | 6.81 | 5.36 | 5.07 | 5.05 | +1.6 [−6.5, +11.4] |
| 2020-10 | 5,196 | 11.1 % | 4.69 | 6.56 | 5.23 | 3.98 | −16.4 [−27.8, −7.4] |
| 2021-10 | 5,373 | 14.3 % | 5.54 | 6.19 | 4.93 | 4.48 | −1.8 [−9.9, +5.0] |
| 2022-10 | 5,310 | 14.5 % | 4.61 | 4.83 | 3.46 | 3.46 | −1.0 [−5.1, +3.0] |
| 2023-10 | 5,370 | 14.2 % | 4.28 | 4.31 | 3.60 | 3.41 | −2.1 [−3.6, −0.1] |
| 2024-10 | 5,484 | 14.3 % | 4.49 | 4.33 | 3.62 | 3.33 | −3.7 [−6.6, −1.2] |
| **All** | 31,827 | 13.8 % | 4.97 | 5.19 | 4.22 | 3.87 | −3.7 [−7.0, −0.7] |

The past average is the best baseline there, so it is the reference.

Hold-out, `python -m ml.train`:

| | Rows | Late | MAE last month | MAE last year | MAE past average | MAE model | Brier past average | Brier model | Brier difference [95 %] |
|---|---|---|---|---|---|---|---|---|---|
| **All** | 5,487 | 18.4 % | 6.21 | 5.77 | 5.55 | **4.94** | 0.1496 | 0.1484 | −11.6 [−23.9, −2.6] |
| 1 month ahead | 1,829 | 18.4 % | 5.36 | 5.77 | 5.52 | 4.80 | 0.1495 | 0.1481 | −13.7 [−28.0, −3.0] |
| 2 months ahead | 1,829 | 18.4 % | 6.39 | 5.77 | 5.55 | 4.96 | 0.1496 | 0.1484 | −11.4 [−24.3, −1.7] |
| 3 months ahead | 1,829 | 18.4 % | 6.86 | 5.77 | 5.57 | 5.06 | 0.1496 | 0.1487 | −9.7 [−18.9, −2.8] |
| TGV | 4,356 | 18.4 % | 6.13 | 5.70 | 5.50 | 4.86 | 0.1495 | 0.1483 | −12.2 [−24.4, −3.1] |
| Intercités | 1,131 | 19.5 % | 7.40 | 6.72 | 6.29 | 6.20 | 0.1508 | 0.1505 | −2.8 [−15.6, +7.4] |

The model beats the baseline, by 0.6 point of MAE. It is served.

What this does not say:

- **The gain is small.** In three of the six development folds the interval includes zero, and in the first one the model does slightly worse. Three months ahead, the gain is not proven on the development folds (−2.2 [−6.0, +1.4]).
- **For Intercités there is no proven gain** over the past average.
- **The model was too optimistic on the hold-out.** Delays rose to 18.4 % and it expected 3.6 points less on average. The drift report shows it in each of the four quarters.
- **61.6 % of trains run on a route-month predicted within 5 points** (56.1 % with the past average). With this many trains per route, chance alone would leave about 1.7 points of MAE.
- The hold-out interval rests on 12 months, so about 4 independent blocks: read it as an order of magnitude.
- One TGV counts on every route it serves, so "trains" in the weights are trains per route.

## 4. Serving

`ml.train` writes `backend/data/expected_late_share.json`: the champion's forecast for the 3 months after the last published one, per station pair. The API reads it once at startup and never imports MLflow or scikit-learn. On the train segment:

```json
"expected_late_share": {"share": 0.1041, "month": "2026-12", "train_type": "TGV"}
```

and `metadata.late_share_model_version` is `"gradient_boosting-v2"`.

- It is the share for the current month: a trip request has no date.
- It is `null` when the station pair is not a published route, when the month is not in the file, or without the file. A file that cannot be read is logged and ignored.
- It describes trains of that type between those two stations. The path drawn by the router can use other lines.
- With the files of 2026-12-25, December 2026 has 151 station pairs, January and February 2027 only the 32 Intercités ones, until SNCF publishes the last TGV quarter.
- From the centre of Paris the router often picks Austerlitz, where few published routes start: Paris–Nantes is `null` from the centre, and covered from Montparnasse.

## 5. Retraining

`make delay-model` downloads, trains, compares and exports. Runs, metrics, the data manifest and models go to a local MLflow registry (`backend/data/ml/mlflow.db`, not in git).

**Promotion rule**: a new version takes the `champion` alias only if its Brier score on the last 12 months is lower than the champion's, with the whole 95 % interval below zero. The best baseline goes through the same rule, first, so the model has to beat it to be served. Neither may have been trained on those 12 months. `tests/ml/test_registry.py` covers a clear win, a win within the noise, a tie, a loss, and a champion trained on the hold-out.

`.github/workflows/delay-model.yml` does this on the 5th of each month or on demand, and uploads the registry, the forecasts and a drift report as artefacts. It does not push or deploy: the forecast file is copied by hand and the API restarted. **It has not run on GitHub yet.** Its Python steps were run locally in a clean clone; the restore through `gh run download` and the uploads were not.

Known limits:

- The rule is strict: an equally good model trained on fresher data does not replace the champion.
- From the second month on, the hold-out overlaps the previous one. It is no longer unseen by the process, only by the models.
- Artefacts are kept 90 days. If the registry is lost, the best baseline starts again as champion.
- The drift alert (PSI above 0.2) is a rule of thumb, and nothing acts on it.
