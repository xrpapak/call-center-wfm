-- Layer 2 - intermediate: window functions, lags and rolling aggregates.
-- Kept separate from staging so that business logic is testable in isolation.
CREATE OR REPLACE VIEW int_daily AS
WITH base AS (
    SELECT * FROM stg_calls
)
SELECT
    *,
    LAG(service_level)      OVER (ORDER BY day_index) AS sla_prev_day,
    LAG(incoming_calls)     OVER (ORDER BY day_index) AS calls_prev_day,
    AVG(service_level)      OVER (ORDER BY day_index ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)  AS sla_rolling_7d,
    AVG(service_level)      OVER (ORDER BY day_index ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) AS sla_rolling_30d,
    AVG(incoming_calls)     OVER (ORDER BY day_index ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)  AS calls_rolling_7d,
    STDDEV_SAMP(service_level) OVER (ORDER BY day_index ROWS BETWEEN 29 PRECEDING AND CURRENT ROW) AS sla_volatility_30d,
    SUM(abandoned_calls)    OVER (ORDER BY day_index ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)  AS abandoned_rolling_7d,
    RANK()                  OVER (ORDER BY service_level DESC) AS sla_rank_best,
    RANK()                  OVER (ORDER BY service_level ASC)  AS sla_rank_worst,
    NTILE(4)                OVER (ORDER BY incoming_calls)     AS volume_quartile,
    service_level - LAG(service_level) OVER (ORDER BY day_index) AS sla_day_over_day
FROM base;
