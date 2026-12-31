# Call Center Workforce Management Analytics

[![ci](https://github.com/xrpapak/call-center-wfm/actions/workflows/ci.yml/badge.svg)](https://github.com/xrpapak/call-center-wfm/actions/workflows/ci.yml)

**Author:** Christos Papakostas · **Stack:** Python · DuckDB · SQL · Erlang C/A · Streamlit · Tableau

A workforce-management analytics project on 1,251 days of call center operations
(248,373 calls). It replaces ad-hoc staffing formulas with Erlang queueing models,
attaches confidence intervals to every headline KPI, backtests demand forecasts
against naive baselines, prices service level in euros, and ships 64 catalogued
business questions that are executed and verified in CI.

![Service level over time](docs/figures/sla_over_time.png)

---

## What this project does

The starting point was a daily extract with 1,251 rows and nine columns. On top of
it sits a full pipeline: ingestion → queueing models → statistical inference → SQL
marts → dashboard → reports. Every number in this README is produced by code that
runs with a single command.

```
data/raw/*.csv
      │  wfm.metrics        cleaning, duration parsing, KPIs
      ▼
data/processed/daily_enriched.parquet
      │  sql/00_staging → 10_intermediate → 20_marts      (DuckDB)
      ▼
marts + reports/*.csv + reports/questions/Q01..Q64.csv
      │
      ├── dashboard/app.py        Streamlit, 5 tabs
      └── docs/QUESTIONS.md       64 questions with answers
```

## Quick start

```bash
make setup       # venv + dependencies
make pipeline    # parquet, marts, 64 answers, reports
make figures     # README charts into docs/figures/
make test        # 23 tests
make dashboard   # Streamlit on :8501
```

## Results

| KPI | Value | Note |
|---|---|---|
| Days / calls | 1,251 / 248,373 | 27,139 abandoned |
| Mean SLA (80/20) | **70.87%** | 95% CI 69.80–71.85 |
| Days meeting target | **36.6%** | binomial test vs 80%: p ≈ 4·10⁻²⁴⁴ |
| Mean abandonment | **7.31%** | 95% CI 6.86–7.82 |
| Mean speed of answer | 24.9 sec | mean talk time 157.6 sec |
| Offered load | 1.11 Erlangs | 8-hour operating assumption |
| Required vs implied agents | 2.99 vs 2.88 | 0.11 agent shortfall per day |
| Occupancy | 35.0% | low — a sign of overstaffing on quiet days |
| Wait–SLA correlation | **−0.676** | Spearman, CI −0.708…−0.638 |

**Forecast.** In a 250-day rolling-origin backtest, Holt-Winters wins with WAPE
**37.6%** against **53.5%** for the naive baseline — seasonality carries real
information rather than decoration.

**Volume scenarios.** With headcount frozen, mean SLA falls from 87.9% (×1.0) to
79.3% (×1.25), 69.6% (×1.5) and 50.2% (×2.0). Only 22.7% of days meet target at
double the volume.

**Cost.** At EUR 18 per agent hour, EUR 25 per abandonment and EUR 0.40 per waiting
minute, the cost-optimal headcount differs by **EUR 47,515 per year** over 250
working days, with overstaffing on 931 of 1,251 days.

**Anomalies.** 19 days with extreme SLA (robust z > 3.5), 25 multivariate anomalies
(Isolation Forest) and 54 regime change points (CUSUM).

## Figures

| | |
|---|---|
| ![SLA bands](docs/figures/sla_category_distribution.png) | ![Abandonment](docs/figures/abandonment_vs_wait.png) |
| Days per service-level band | Abandonment rises with waiting time |
| ![Staffing](docs/figures/staffing_gap.png) | ![Forecast](docs/figures/forecast_backtest.png) |
| Required vs implied headcount | Forecast backtest against baselines |
| ![Scenarios](docs/figures/volume_scenarios.png) | |

## Methodology corrections over the first version

The first version carried five silent assumptions that do not hold. They are
recorded here because finding a mistake in your own deliverable is part of the work.

| Before | Problem | Now |
|---|---|---|
| `CEIL((talk + wait) / 1800)` as "required agents" | Seconds divided by seconds — not a headcount | Erlang C: smallest integer `c` with `SL(20s) ≥ 80%` |
| `service_level + 0.05` for "+1 agent" | Fixed 5 pp gain regardless of load | Real SLA curve per headcount, non-linear |
| `required_agents - available_agents` | The `available_agents` column was a constant 10 across the dataset | `implied_agents` inferred per day from observed SLA |
| 2-sigma anomaly rule | The SLA distribution is skewed; 2 sigma means different things in each tail | Robust z (MAD) + Isolation Forest + CUSUM |
| "No understaffing at +50%" | Compared against a constant 10 that did not come from the data | Erlang scenarios with explicit re-sizing |

**New finding: Erlang C is optimistic by 15.0 pp.** At the implied headcount of
3 agents, the model predicts 85.9% SLA while 70.9% is observed. The gap is expected:
the dataset carries no after-call work and no intraday variability, two factors an
M/M/c model cannot see. Scenarios are read as **relative**, not absolute.

## Technologies

- **DuckDB** as the local analytics store — SQL marts with no cloud cost, same SQL as BigQuery.
- **Erlang B / C / A** implemented from scratch (`wfm/erlang.py`), with M/M/c+M solved
  by level crossing and covered by 13 tests, including convergence to Erlang C when the
  abandonment rate is zero.
- **statsmodels / scikit-learn** for Holt-Winters, SARIMAX and Isolation Forest.
- **scipy.stats** for bootstrap, binomial tests, Mann-Whitney and rank-biserial effect size.
- **Streamlit + Plotly** for the dashboard, **pytest** for 23 tests, **GitHub Actions** for CI.

## Layout

```
src/wfm/         erlang.py metrics.py stats.py forecast.py anomaly.py cost.py simulate.py questions.py
sql/             00_staging · 10_intermediate · 20_marts · questions/ (64 questions)
dashboard/       app.py
scripts/         make_figures.py · make_questions_doc.py
tests/           test_erlang.py · test_pipeline.py
docs/            QUESTIONS.md · figures/
pipeline.py      one command, all of the above
```

## Limitations

The dataset is a daily aggregate with no timestamps and no agent headcount. The
conclusions hold at day level and in **relative** comparisons; they do not replace
interval-level staffing. The full list of what cannot be answered is in
[`docs/QUESTIONS.md`](docs/QUESTIONS.md).

## Next steps

1. Interval-level extract (15 minutes) for real intraday staffing and adherence.
2. Agent headcount per day, so `implied_agents` can be replaced by a measurement.
3. After-call work, to close the 15 pp calibration gap.
4. dbt-duckdb for lineage and tests on the marts.
