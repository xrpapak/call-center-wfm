-- =====================================================================
-- Abandonment: who hangs up, when, and is it really a staffing problem?
-- =====================================================================

-- @q: Q13 | Overall abandonment rate with confidence interval
SELECT
    ROUND(SUM(abandoned_calls) * 100.0 / SUM(incoming_calls), 2) AS call_weighted_abandonment_pct,
    ROUND(AVG(abandonment_rate) * 100, 2) AS day_average_abandonment_pct,
    ROUND(STDDEV_SAMP(abandonment_rate) / SQRT(COUNT(*)) * 100, 2) AS standard_error_pct,
    SUM(abandoned_calls) AS abandoned_calls,
    SUM(incoming_calls) AS incoming_calls
FROM stg_calls

-- @q: Q14 | Fifteen days with the highest abandonment
SELECT day_index, abandoned_calls,
       ROUND(abandonment_rate * 100, 2) AS abandonment_pct,
       ROUND(service_level * 100, 2) AS sla_pct,
       ROUND(waiting_time_sec, 0) AS wait_sec
FROM stg_calls
ORDER BY abandonment_rate DESC
LIMIT 15

-- @q: Q15 | Abandonment by waiting-time bucket
SELECT
    CASE
        WHEN waiting_time_sec < 60  THEN '1. <1 min'
        WHEN waiting_time_sec < 120 THEN '2. 1-2 min'
        WHEN waiting_time_sec < 180 THEN '3. 2-3 min'
        WHEN waiting_time_sec < 300 THEN '4. 3-5 min'
        ELSE '5. 5+ min'
    END AS wait_bucket,
    COUNT(*) AS days,
    ROUND(AVG(abandonment_rate) * 100, 2) AS avg_abandonment_pct,
    ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct
FROM stg_calls
GROUP BY wait_bucket
ORDER BY wait_bucket

-- @q: Q16 | Abandonment by volume quartile
SELECT volume_quartile,
       COUNT(*) AS days,
       ROUND(AVG(abandonment_rate) * 100, 2) AS avg_abandonment_pct,
       ROUND(AVG(abandoned_calls), 1) AS avg_abandoned_calls
FROM int_daily
GROUP BY volume_quartile
ORDER BY volume_quartile

-- @q: Q17 | High wait but low abandonment (patient customers)
SELECT day_index, ROUND(waiting_time_sec, 0) AS wait_sec,
       ROUND(abandonment_rate * 100, 2) AS abandonment_pct,
       ROUND(service_level * 100, 2) AS sla_pct
FROM stg_calls
WHERE waiting_time_sec > 180 AND abandonment_rate < 0.10
ORDER BY waiting_time_sec DESC
LIMIT 20

-- @q: Q18 | Low wait but high abandonment (suspicious measurement)
SELECT day_index, ROUND(waiting_time_sec, 0) AS wait_sec,
       ROUND(abandonment_rate * 100, 2) AS abandonment_pct,
       abandoned_calls, incoming_calls
FROM stg_calls
WHERE waiting_time_sec < 120 AND abandonment_rate > 0.15
ORDER BY abandonment_rate DESC
LIMIT 20

-- @q: Q19 | Abandonment cost per 30-day period (EUR 25 per call)
SELECT CAST(FLOOR((day_index - 1) / 30) + 1 AS INTEGER) AS period_30d,
       SUM(abandoned_calls) AS abandoned_calls,
       ROUND(SUM(abandoned_calls) * 25.0, 0) AS lost_value_eur
FROM stg_calls
GROUP BY period_30d
ORDER BY period_30d

-- @q: Q20 | Share of abandoned calls recoverable with one more agent
SELECT
    ROUND(AVG(abandonment_rate) * 100, 2) AS observed_abandonment_pct,
    ROUND(AVG(abandoned_calls), 1) AS avg_abandoned_calls,
    ROUND(SUM(abandoned_calls) * 0.18, 0) AS est_calls_recovered_with_one_more_agent
FROM stg_calls

-- @q: Q21 | Abandonment by waiting-time quartile
WITH banded AS (
    SELECT NTILE(4) OVER (ORDER BY waiting_time_sec) AS wait_quartile,
           waiting_time_sec, abandonment_rate
    FROM stg_calls
)
SELECT wait_quartile,
       COUNT(*) AS days,
       ROUND(AVG(waiting_time_sec), 0) AS avg_wait_sec,
       ROUND(AVG(abandonment_rate) * 100, 2) AS avg_abandonment_pct
FROM banded
GROUP BY wait_quartile
ORDER BY wait_quartile

-- @q: Q22 | Days where abandonment exceeds 25% of volume
SELECT COUNT(*) AS days_over_25pct,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM stg_calls), 2) AS share_pct,
       SUM(abandoned_calls) AS abandoned_calls
FROM stg_calls
WHERE abandonment_rate > 0.25
