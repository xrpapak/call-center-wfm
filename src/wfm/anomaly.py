"""Anomaly and change-point detection on the daily KPI series.

The original project flagged outliers with a fixed 2-sigma rule on a skewed
distribution. Here we use a median-absolute-deviation z-score (robust to the
skew), a multivariate Isolation Forest, and a CUSUM change-point detector.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from wfm.config import CONFIG

MULTIVARIATE_FEATURES = [
    "incoming_calls", "service_level", "abandonment_rate",
    "waiting_time_sec", "handle_time_sec",
]


def robust_z(values: pd.Series) -> pd.Series:
    """Modified z-score: 0.6745 * (x - median) / MAD."""
    median = values.median()
    mad = (values - median).abs().median()
    if mad == 0:
        return pd.Series(np.zeros(len(values)), index=values.index)
    return 0.6745 * (values - median) / mad


def flag_univariate(df: pd.DataFrame, column: str = "service_level",
                    threshold: float = 3.5) -> pd.DataFrame:
    """Flag days whose KPI deviates more than ``threshold`` robust sigmas."""
    z = robust_z(df[column])
    out = pd.DataFrame({
        "day_index": df["day_index"],
        "value": df[column],
        "robust_z": z,
        "direction": np.where(z < 0, "below", "above"),
        "is_anomaly": z.abs() > threshold,
    })
    return out[out["is_anomaly"]].sort_values("robust_z").reset_index(drop=True)


def isolation_forest_flags(df: pd.DataFrame, contamination: float = 0.02) -> pd.DataFrame:
    """Multivariate outliers across volume, service level and handling time."""
    features = df[MULTIVARIATE_FEATURES].astype(float)
    model = IsolationForest(
        n_estimators=300, contamination=contamination,
        random_state=CONFIG.random_state,
    )
    labels = model.fit_predict(features)
    scores = -model.score_samples(features)
    out = df[["day_index", *MULTIVARIATE_FEATURES]].copy()
    out["anomaly_score"] = scores
    out["is_anomaly"] = labels == -1
    return out[out["is_anomaly"]].sort_values("anomaly_score", ascending=False).reset_index(drop=True)


def cusum_change_points(values: pd.Series, threshold: float = 5.0,
                        drift: float = 0.5) -> pd.DataFrame:
    """Two-sided CUSUM on standardised values; returns detected shift days."""
    series = pd.Series(values).astype(float).reset_index(drop=True)
    standardised = (series - series.mean()) / series.std(ddof=0)
    pos = neg = 0.0
    points = []
    for i, value in enumerate(standardised.fillna(0.0)):
        pos = max(0.0, pos + value - drift)
        neg = min(0.0, neg + value + drift)
        if pos > threshold or neg < -threshold:
            points.append({
                "day_index": int(series.index[i]) + 1,
                "direction": "upward shift" if pos > threshold else "downward shift",
                "cusum": pos if pos > threshold else neg,
            })
            pos = neg = 0.0
    return pd.DataFrame(points, columns=["day_index", "direction", "cusum"])
