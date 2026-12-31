"""Demand forecasting with an honest backtest against naive baselines.

A forecast is only worth showing if it beats "tomorrow equals today", so every
model here is scored against naive and seasonal-naive benchmarks on a held-out
tail of the series.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import acf

from wfm.config import CONFIG


def weekly_autocorrelation(series: pd.Series, nlags: int = 14) -> pd.Series:
    """ACF of the series, used to justify (or reject) a weekly seasonal period."""
    values = acf(series.dropna().to_numpy(), nlags=nlags, fft=True)
    return pd.Series(values, index=range(len(values)), name="acf")


def error_metrics(actual, predicted) -> dict[str, float]:
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    mask = ~(np.isnan(actual) | np.isnan(predicted))
    actual, predicted = actual[mask], predicted[mask]
    if actual.size == 0:
        return {"mae": np.nan, "rmse": np.nan, "wape": np.nan, "mape": np.nan, "bias": np.nan}
    error = actual - predicted
    return {
        "mae": float(np.mean(np.abs(error))),
        "rmse": float(np.sqrt(np.mean(error ** 2))),
        "wape": float(np.sum(np.abs(error)) / np.sum(np.abs(actual))),
        "mape": float(np.mean(np.abs(error) / np.where(actual == 0, np.nan, actual))),
        "bias": float(np.mean(error)),
    }


def _fit_predict(train: pd.Series, horizon: int, model: str) -> np.ndarray:
    if model == "naive":
        return np.repeat(train.iloc[-1], horizon)
    if model == "seasonal_naive":
        period = CONFIG.weekly_period
        tail = train.iloc[-period:].to_numpy()
        return np.resize(tail, horizon)
    if model == "moving_average_7":
        return np.repeat(train.iloc[-7:].mean(), horizon)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if model == "holt_winters":
            fit = ExponentialSmoothing(
                train, trend="add", seasonal="add",
                seasonal_periods=CONFIG.weekly_period, initialization_method="estimated",
            ).fit()
            return np.asarray(fit.forecast(horizon))
        if model == "sarima":
            fit = SARIMAX(
                train, order=(1, 0, 1), seasonal_order=(0, 0, 1, CONFIG.weekly_period),
                enforce_stationarity=False, enforce_invertibility=False,
            ).fit(disp=False)
            return np.asarray(fit.forecast(horizon))
    raise ValueError(f"unknown model {model!r}")


def backtest(series: pd.Series, models: list[str] | None = None) -> pd.DataFrame:
    """Rolling-origin backtest: refit every ``weekly_period`` days on the tail."""
    models = models or ["naive", "seasonal_naive", "moving_average_7",
                        "holt_winters", "sarima"]
    horizon = max(7, int(len(series) * CONFIG.test_fraction))
    split = len(series) - horizon
    rows = []
    for model in models:
        predictions, actuals = [], []
        for origin in range(split, len(series), CONFIG.weekly_period):
            train = series.iloc[:origin]
            steps = min(CONFIG.weekly_period, len(series) - origin)
            try:
                predictions.extend(_fit_predict(train, steps, model))
            except Exception:
                predictions.extend([np.nan] * steps)
            actuals.extend(series.iloc[origin:origin + steps].to_numpy())
        rows.append({"model": model, **error_metrics(actuals, predictions)})
    result = pd.DataFrame(rows).sort_values("wape").reset_index(drop=True)
    result["rank"] = result.index + 1
    return result


def forecast_next(series: pd.Series, horizon: int = 14,
                  model: str = "holt_winters") -> pd.DataFrame:
    """Point forecast with an 80% interval from the residual spread."""
    predictions = _fit_predict(series, horizon, model)
    residuals = series.diff().dropna()
    sigma = float(residuals.std())
    last = int(series.index.max()) if series.index.dtype.kind in "iu" else len(series)
    index = pd.RangeIndex(start=last + 1, stop=last + 1 + horizon, name="day_index")
    return pd.DataFrame({
        "day_index": index,
        "forecast": predictions,
        "lower_80": predictions - 1.2816 * sigma * np.sqrt(np.arange(1, horizon + 1)),
        "upper_80": predictions + 1.2816 * sigma * np.sqrt(np.arange(1, horizon + 1)),
    })
