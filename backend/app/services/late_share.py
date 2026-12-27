"""Expected share of late trains per route and month, read from the file ml.train exports."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class RouteForecast(BaseModel):
    share: float = Field(ge=0, le=1)
    train_type: str


class LateShareForecasts(BaseModel):
    """``months`` maps "2026-12" -> "origin UIC-destination UIC" -> forecast."""

    model_version: str
    months: dict[str, dict[str, RouteForecast]]

    def get(self, origin_uic: str, destination_uic: str, date: datetime) -> RouteForecast | None:
        return self.months.get(f"{date:%Y-%m}", {}).get(f"{origin_uic}-{destination_uic}")


def load_late_share_forecasts(path: Path) -> LateShareForecasts | None:
    """``None`` without a usable file: the forecast is optional, routing is not."""
    if not path.is_file():
        return None
    try:
        return LateShareForecasts.model_validate_json(path.read_bytes())
    except (OSError, ValueError) as exc:
        logger.warning("Ignoring the late share forecasts in %s: %s", path, exc)
        return None
