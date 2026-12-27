"""MLflow tracking and registry in a local SQLite file, and the promotion rule."""

from __future__ import annotations

from pathlib import Path

import mlflow
import pandas as pd
from mlflow.exceptions import MlflowException
from sklearn.base import BaseEstimator

from .evaluate import brier_difference, predict, score

MODEL_NAME = "expected-late-share"
ALIAS = "champion"


class Baseline(BaseEstimator):
    """A feature column served as the prediction, so a baseline can hold the champion alias."""

    def __init__(self, column: str) -> None:
        self.column = column

    def predict(self, features: pd.DataFrame) -> pd.Series:
        return features[self.column]


def connect(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(f"sqlite:///{directory.resolve()}/mlflow.db")
    if mlflow.get_experiment_by_name(MODEL_NAME) is None:
        mlflow.create_experiment(MODEL_NAME, (directory.resolve() / "mlruns").as_uri())
    mlflow.set_experiment(MODEL_NAME)


def champion() -> tuple[mlflow.entities.model_registry.ModelVersion, BaseEstimator] | None:
    try:
        version = mlflow.MlflowClient().get_model_version_by_alias(MODEL_NAME, ALIAS)
    except MlflowException as exc:
        if exc.error_code in ("RESOURCE_DOES_NOT_EXIST", "INVALID_PARAMETER_VALUE"):
            return None  # no model or no champion registered yet
        raise
    return version, mlflow.sklearn.load_model(f"models:/{MODEL_NAME}/{version.version}")


def challenge(
    name: str, model: BaseEstimator, holdout: pd.DataFrame, params: dict, manifest: dict
) -> bool:
    """Register a model trained before the hold-out; make it champion if it beats the current one.

    "Beats" means a lower Brier score on the hold-out, with the whole 95 % interval of the
    difference below zero. The first model registered has nobody to beat.
    """
    start = str(holdout["month"].min())
    current = champion()
    predicted = predict(model, holdout)
    with mlflow.start_run(run_name=name):
        mlflow.log_params({"model": name, "trained_before": start, **params})
        mlflow.log_dict(manifest, "data_manifest.json")
        mlflow.log_metrics(score(holdout, predicted))
        promoted = current is None
        if current is not None:
            version, current_model = current
            if version.tags["trained_before"] > start:
                raise ValueError(f"Champion v{version.version} was trained on hold-out months.")
            difference, low, high = brier_difference(
                holdout, predicted, predict(current_model, holdout)
            )
            mlflow.log_param("compared_to_version", version.version)
            mlflow.log_metrics(
                {"brier_difference": difference, "difference_low": low, "difference_high": high}
            )
            promoted = high < 0
        info = mlflow.sklearn.log_model(
            model, name="model", registered_model_name=MODEL_NAME, serialization_format="cloudpickle"
        )
    client = mlflow.MlflowClient()
    version = info.registered_model_version
    client.set_model_version_tag(MODEL_NAME, version, "model", name)
    client.set_model_version_tag(MODEL_NAME, version, "trained_before", start)
    if promoted:
        client.set_registered_model_alias(MODEL_NAME, ALIAS, version)
    return promoted
