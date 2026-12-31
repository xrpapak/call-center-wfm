# Business question catalogue

Total: **64 questions**, all executed automatically by `pipeline.py` and
verified in CI. Every answer is written to `reports/questions/<ID>.csv`.

| ID | Question | Source file | Rows |
|---|---|---|---|

| Q01 | Mean SLA with standard error and 95% confidence interval | `01_service_level.sql` | 1 |
| Q02 | Days missing the 80% target and by how much | `01_service_level.sql` | 1 |
| Q03 | Day distribution by service-level band | `01_service_level.sql` | 4 |
| Q04 | Ten worst days by service level | `01_service_level.sql` | 10 |
| Q05 | Ten best days by service level | `01_service_level.sql` | 10 |
| Q06 | Service level by call-volume quartile | `01_service_level.sql` | 4 |
| Q07 | SLA trend: linear regression slope per day | `01_service_level.sql` | 1 |
| Q08 | Day with the lowest 7-day rolling SLA | `01_service_level.sql` | 1 |
| Q09 | SLA volatility per 30-day period | `01_service_level.sql` | 42 |
| Q10 | Largest day-over-day SLA drops | `01_service_level.sql` | 10 |
| Q11 | SLA correlation with volume, waiting and handle time | `01_service_level.sql` | 1 |
| Q12 | Days below 70% SLA with high occupancy | `01_service_level.sql` | 5 |
| Q13 | Overall abandonment rate with confidence interval | `02_abandonment.sql` | 1 |
| Q14 | Fifteen days with the highest abandonment | `02_abandonment.sql` | 15 |
| Q15 | Abandonment by waiting-time bucket | `02_abandonment.sql` | 5 |
| Q16 | Abandonment by volume quartile | `02_abandonment.sql` | 4 |
| Q17 | High wait but low abandonment (patient customers) | `02_abandonment.sql` | 20 |
| Q18 | Low wait but high abandonment (suspicious measurement) | `02_abandonment.sql` | 1 |
| Q19 | Abandonment cost per 30-day period (EUR 25 per call) | `02_abandonment.sql` | 42 |
| Q20 | Share of abandoned calls recoverable with one more agent | `02_abandonment.sql` | 1 |
| Q21 | Abandonment by waiting-time quartile | `02_abandonment.sql` | 4 |
| Q22 | Days where abandonment exceeds 25% of volume | `02_abandonment.sql` | 1 |
| Q23 | Required versus implied headcount | `03_staffing.sql` | 1 |
| Q24 | Days understaffed, balanced or overstaffed | `03_staffing.sql` | 3 |
| Q25 | Fifteen days with the largest staffing shortfall | `03_staffing.sql` | 15 |
| Q26 | Required headcount by volume quartile | `03_staffing.sql` | 4 |
| Q27 | Peak day: maximum required headcount | `03_staffing.sql` | 5 |
| Q28 | Staffing surplus or shortfall per 30-day period | `03_staffing.sql` | 42 |
| Q29 | Occupancy by service-level band | `03_staffing.sql` | 4 |
| Q30 | Days above 90% occupancy (burnout risk) | `03_staffing.sql` | 1 |
| Q31 | SLA sensitivity to headcount change | `03_staffing.sql` | 1 |
| Q32 | Headcount for a 90/20 target instead of 80/20 | `03_staffing.sql` | 1 |
| Q33 | Days with marginal staffing (gap between 0 and 1) | `03_staffing.sql` | 1 |
| Q34 | Offered load in Erlangs versus service level | `03_staffing.sql` | 4 |
| Q35 | Productivity: calls per agent hour | `04_efficiency.sql` | 1 |
| Q36 | Agent hours required per day | `04_efficiency.sql` | 1 |
| Q37 | Handle time and answer speed by service-level band | `04_efficiency.sql` | 4 |
| Q38 | Waiting time to talk time ratio | `04_efficiency.sql` | 1 |
| Q39 | Days with unusually long handle time | `04_efficiency.sql` | 20 |
| Q40 | Handle time versus service level by quartile | `04_efficiency.sql` | 4 |
| Q41 | Workload index: top ten days | `04_efficiency.sql` | 10 |
| Q42 | Answered calls per operating hour | `04_efficiency.sql` | 1 |
| Q43 | Low occupancy with low SLA (ineffective staffing) | `04_efficiency.sql` | 20 |
| Q44 | Productivity summary per 30-day period | `04_efficiency.sql` | 42 |
| Q45 | Extreme SLA days beyond three standard deviations | `05_risk.sql` | 22 |
| Q46 | Days with both SLA failure and high abandonment | `05_risk.sql` | 1 |
| Q47 | Consistency check: answered plus abandoned equals incoming | `05_risk.sql` | 1 |
| Q48 | Consistency check: answer_rate versus answered over incoming | `05_risk.sql` | 1 |
| Q49 | Days with zero or negative waiting time | `05_risk.sql` | 1 |
| Q50 | Days with extreme call volume (beyond 3 IQR) | `05_risk.sql` | 40 |
| Q51 | Days at 100% SLA (possible under-recording) | `05_risk.sql` | 1 |
| Q52 | Regime changes: periods with persistently low SLA | `05_risk.sql` | 42 |
| Q53 | Days with extreme divergence between wait and abandonment | `05_risk.sql` | 7 |
| Q54 | Data completeness: range and uniqueness of days | `05_risk.sql` | 1 |
| Q55 | Staffing cost per day (EUR 18 per hour, 8 hours) | `06_cost_forecast.sql` | 1 |
| Q56 | Abandonment and waiting cost per day | `06_cost_forecast.sql` | 1 |
| Q57 | Total operating cost by service-level band | `06_cost_forecast.sql` | 4 |
| Q58 | Cost per answered call per 30-day period | `06_cost_forecast.sql` | 42 |
| Q59 | Naive forecast error across the sample | `06_cost_forecast.sql` | 1 |
| Q60 | Seven-day moving average forecast and its error | `06_cost_forecast.sql` | 1 |
| Q61 | Seasonal index by position in the 7-day cycle | `06_cost_forecast.sql` | 7 |
| Q62 | Call volume trend per 30 days | `06_cost_forecast.sql` | 1 |
| Q63 | Next-period volume forecast with linear trend | `06_cost_forecast.sql` | 1 |
| Q64 | Days where overstaffing cost more than abandonment | `06_cost_forecast.sql` | 1 |

## Adding a new question

1. Add it to one of the `sql/questions/*.sql` files using the marker format:

```sql
-- @q: Q65 | Short English title
SELECT ... FROM stg_calls
```

2. Run `make pipeline`. The question executes, `reports/questions/Q65.csv` is
   written, and the entry is recorded in `_manifest.csv`.
3. If the SQL breaks, CI fails — the catalogue cannot rot silently.

## Questions these data cannot answer

Being explicit about limits is part of the analysis. The dataset is **a single
file with 1,251 daily rows** and nine columns. It contains no:

| Missing | What it would answer | What this project does instead |
|---|---|---|
| Timestamps (date, time of day) | Seasonality, day of week, holidays | Axis is a sequential day index; weekly periodicity is tested with ACF and stated as an assumption |
| 15/30-minute intervals | Real intraday staffing and adherence | Daily Erlang C with an explicit 8-hour operating assumption |
| Agent headcount per day | True occupancy and shrinkage | `implied_agents` is **inferred** from observed SLA via inverse Erlang C and labelled as an estimate |
| After-call work (ACW) | True handle time | Talk time is used as a proxy — which is why Erlang C is optimistic by about 15 pp |
| Abandonment reasons, queue, IVR | Root-cause diagnosis | Correlations only, never causation |
| Cost per call, contracts | True cost | Parameterised cost model in `wfm/config.py` |

This is the correct conclusion for a daily-aggregate dataset: it supports
reliable **relative** conclusions (which day is worse, how much one extra agent
buys) rather than absolute capacity predictions.
