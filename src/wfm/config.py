"""Central configuration: paths, SLA targets and cost assumptions.

Every business assumption lives here so that a reviewer can change one number
and re-run the whole pipeline instead of hunting through notebooks.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
SQL_DIR = ROOT / "sql"
FIGURES = ROOT / "docs" / "figures"


@dataclass(frozen=True)
class Config:
    """Business and modelling assumptions."""

    # --- Service level contract -------------------------------------------
    sla_target: float = 0.80
    """Share of calls that must be answered within ``sla_threshold_sec``."""

    sla_threshold_sec: int = 20
    """Answer threshold used by the ``service_level_20s`` column."""

    # --- Operating window --------------------------------------------------
    operating_hours: float = 8.0
    """Assumed productive hours per day, used to convert daily volume into
    offered load in Erlangs. The dataset has no timestamps, so this is an
    explicit assumption, not a measurement."""

    # --- Cost model (EUR) --------------------------------------------------
    cost_per_agent_hour: float = 18.0
    cost_per_abandonment: float = 25.0
    """Lost value per abandoned call (churn, callback, escalation)."""

    cost_per_waiting_minute: float = 0.40
    """Goodwill cost of customer waiting time."""

    # --- Modelling ---------------------------------------------------------
    test_fraction: float = 0.20
    random_state: int = 42
    bootstrap_iterations: int = 2000
    weekly_period: int = 7
    """Assumed weekly cycle on the sequential day index. Verified against the
    autocorrelation function in ``wfm.forecast`` before being used."""

    @property
    def operating_seconds(self) -> float:
        return self.operating_hours * 3600.0


CONFIG = Config()
