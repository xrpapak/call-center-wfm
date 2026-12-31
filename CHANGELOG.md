# Changelog

All notable changes to this project. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-12-31

Second major release. The analysis was rebuilt around queueing theory and
statistical inference, and five incorrect assumptions from v1 were removed.

### Added

- **Erlang queueing models** (`src/wfm/erlang.py`): Erlang B, Erlang C, and
  M/M/c+M with abandonment solved by level crossing, plus vectorised variants.
  Covered by 13 tests, including convergence to Erlang C at zero abandonment.
- **Statistical inference** (`src/wfm/stats.py`): bootstrap confidence intervals,
  exact binomial tests against the SLA target, Mann-Whitney U with rank-biserial
  effect size, and Cohen's d.
- **Demand forecasting** (`src/wfm/forecast.py`): rolling-origin backtest of
  Holt-Winters, SARIMAX, seasonal naive, moving average and naive baselines,
  scored on MAE, RMSE, WAPE, MAPE and bias.
- **Anomaly detection** (`src/wfm/anomaly.py`): robust z-score on median absolute
  deviation, multivariate Isolation Forest, and two-sided CUSUM change points.
- **Cost model** (`src/wfm/cost.py`): prices agent hours, waiting time and
  abandonment in euros, and finds the cost-optimal and SLA-optimal headcount.
- **Scenario simulation** (`src/wfm/simulate.py`): headcount deltas, volume growth
  scenarios, and Monte Carlo resampling of historical days.
- **Layered SQL** (`sql/`): staging, intermediate and mart layers in DuckDB.
- **64 catalogued business questions** (`sql/questions/`): each declared with an
  `-- @q: Qnn | title` marker, executed by the pipeline, written to
  `reports/questions/Qnn.csv`, and verified in CI.
- **Streamlit dashboard** (`dashboard/app.py`): five tabs — Overview, Staffing,
  Cost, Forecast, Questions.
- **Reproducible figures** (`scripts/make_figures.py`): six charts rendered from
  the processed parquet into `docs/figures/`.
- **Generated documentation** (`scripts/make_questions_doc.py`): builds
  `docs/QUESTIONS.md` from the executed manifest instead of a hand-written list.
- **Test suite** (`tests/`): 23 tests covering the queueing mathematics, ingestion,
  feature engineering and every catalogued question.
- **CI pipeline** (`.github/workflows/ci.yml`): runs the tests, the full pipeline,
  and fails if any catalogued question breaks.
- **`Makefile`** targets: `setup`, `pipeline`, `figures`, `docs`, `test`,
  `dashboard`, `all`, `clean`.

### Changed

- Staffing requirement is now the smallest integer headcount reaching 80/20 under
  Erlang C, replacing a formula that divided seconds by seconds.
- Effective headcount is inferred per day from the observed service level via
  inverse Erlang C, replacing a constant column.
- Anomaly detection moved from a fixed 2-sigma rule to robust and multivariate
  methods suited to a skewed distribution.
- Documentation rewritten in English, with six figures embedded in the README.

### Removed

- `CEIL((talk + wait) / 1800)` as a headcount estimate — dimensionally invalid.
- The `service_level + 0.05` assumption that one extra agent is always worth
  exactly five percentage points.
- `required_agents - available_agents` as a staffing gap, since `available_agents`
  was a constant 10 across all 1,251 days.

### Fixed

- Days with a perfect observed service level no longer return an unbounded
  headcount from the inverse Erlang C solver.
- Duration columns (`H:MM:SS`) and percentage strings are parsed explicitly rather
  than relying on dtype inference.

### Findings

- Mean service level is **70.87%** (95% CI 69.80–71.85) against an 80% target;
  only **36.6%** of days meet it (binomial test, p ≈ 4·10⁻²⁴⁴).
- Holt-Winters reaches **37.6%** WAPE against **53.5%** for the naive baseline.
- Erlang C is optimistic by **15.0 pp** at the implied headcount, because the
  dataset carries no after-call work and no intraday variability.

## [1.0.0] - 2025-05-20

Initial release: a Tableau workbook, a set of SQL query results and a small
Python package with exploratory charts.

[2.0.0]: https://github.com/xrpapak/call-center-wfm/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/xrpapak/call-center-wfm/releases/tag/v1.0.0
