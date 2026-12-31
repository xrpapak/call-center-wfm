"""Inference helpers: bootstrap intervals, proportion tests, effect sizes.

A dashboard shows a number; a reviewer asks how uncertain that number is.
These functions attach the uncertainty so every headline KPI ships with a
confidence interval instead of a bare point estimate.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from wfm.config import CONFIG


def bootstrap_ci(values, statistic=np.mean, iterations: int | None = None,
                 confidence: float = 0.95, seed: int | None = None) -> tuple[float, float]:
    """Percentile bootstrap confidence interval for any statistic."""
    rng = np.random.default_rng(CONFIG.random_state if seed is None else seed)
    sample = np.asarray(values, dtype=float)
    sample = sample[~np.isnan(sample)]
    if sample.size == 0:
        return (np.nan, np.nan)
    draws = rng.choice(sample, size=(iterations or CONFIG.bootstrap_iterations, sample.size),
                       replace=True)
    estimates = statistic(draws, axis=1)
    alpha = (1.0 - confidence) / 2.0
    return (float(np.quantile(estimates, alpha)), float(np.quantile(estimates, 1 - alpha)))


def one_sample_proportion_test(successes: int, total: int, target: float) -> dict[str, float]:
    """Exact binomial test of an observed rate against a contractual target."""
    result = stats.binomtest(int(successes), int(total), target, alternative="two-sided")
    return {
        "observed": successes / total if total else np.nan,
        "target": target,
        "p_value": float(result.pvalue),
        "ci_low": float(result.proportion_ci(0.95).low),
        "ci_high": float(result.proportion_ci(0.95).high),
    }


def correlation_with_ci(x, y, method: str = "spearman",
                        iterations: int | None = None) -> dict[str, float]:
    """Correlation plus a bootstrap interval, so weak effects are not oversold."""
    frame = pd.DataFrame({"x": x, "y": y}).dropna()
    if len(frame) < 10:
        return {"r": np.nan, "p_value": np.nan, "ci_low": np.nan, "ci_high": np.nan}
    fn = stats.spearmanr if method == "spearman" else stats.pearsonr
    r, p = fn(frame["x"], frame["y"])
    rng = np.random.default_rng(CONFIG.random_state)
    idx = rng.integers(0, len(frame), size=(iterations or 500, len(frame)))
    draws = [fn(frame["x"].to_numpy()[i], frame["y"].to_numpy()[i])[0] for i in idx]
    draws = np.asarray(draws, dtype=float)
    draws = draws[~np.isnan(draws)]
    return {
        "r": float(r),
        "p_value": float(p),
        "ci_low": float(np.quantile(draws, 0.025)) if draws.size else np.nan,
        "ci_high": float(np.quantile(draws, 0.975)) if draws.size else np.nan,
    }


def compare_groups(frame: pd.DataFrame, value: str, group: str) -> dict[str, float]:
    """Mann-Whitney U test with a rank-biserial effect size for two groups."""
    levels = frame[group].dropna().unique()
    if len(levels) != 2:
        raise ValueError(f"expected 2 groups in {group!r}, found {len(levels)}")
    a = frame.loc[frame[group] == levels[0], value].dropna()
    b = frame.loc[frame[group] == levels[1], value].dropna()
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    effect = 1.0 - (2.0 * u) / (len(a) * len(b))
    return {
        "group_a": str(levels[0]), "group_b": str(levels[1]),
        "median_a": float(a.median()), "median_b": float(b.median()),
        "u_statistic": float(u), "p_value": float(p),
        "rank_biserial": float(effect),
    }


def cohens_d(a, b) -> float:
    """Standardised mean difference (pooled standard deviation)."""
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    pooled = np.sqrt(((a.size - 1) * a.var(ddof=1) + (b.size - 1) * b.var(ddof=1))
                     / (a.size + b.size - 2))
    return float((a.mean() - b.mean()) / pooled) if pooled else np.nan
