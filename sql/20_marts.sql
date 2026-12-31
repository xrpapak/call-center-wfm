-- Layer 3 - presentation marts consumed by the dashboard and the reports.
CREATE OR REPLACE TABLE mart_daily_kpi AS
SELECT
    day_index, incoming_calls, answered_calls, abandoned_calls,
    service_level, abandonment_rate, answer_speed_sec, handle_time_sec,
    waiting_time_sec, offered_load_erlangs, required_agents, implied_agents,
    staffing_gap, occupancy, sla_category, sla_met,
    sla_rolling_7d, sla_rolling_30d, sla_volatility_30d, volume_quartile
FROM int_daily;

CREATE OR REPLACE TABLE mart_sla_bands AS
SELECT
    sla_category,
    COUNT(*)                                   AS days,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_days_pct,
    ROUND(AVG(incoming_calls), 1)              AS avg_calls,
    ROUND(AVG(abandonment_rate) * 100, 2)      AS avg_abandonment_pct,
    ROUND(AVG(waiting_time_sec), 1)            AS avg_wait_sec,
    ROUND(AVG(occupancy) * 100, 2)             AS avg_occupancy_pct
FROM int_daily
GROUP BY sla_category
ORDER BY days DESC;

CREATE OR REPLACE TABLE mart_volume_quartile AS
SELECT
    volume_quartile,
    COUNT(*)                              AS days,
    ROUND(MIN(incoming_calls), 0)         AS min_calls,
    ROUND(MAX(incoming_calls), 0)         AS max_calls,
    ROUND(AVG(service_level) * 100, 2)    AS avg_sla_pct,
    ROUND(AVG(abandonment_rate) * 100, 2) AS avg_abandonment_pct,
    ROUND(AVG(required_agents), 2)        AS avg_required_agents,
    ROUND(AVG(occupancy) * 100, 2)        AS avg_occupancy_pct
FROM int_daily
GROUP BY volume_quartile
ORDER BY volume_quartile;

CREATE OR REPLACE TABLE mart_staffing AS
SELECT
    day_index,
    incoming_calls,
    ROUND(offered_load_erlangs, 3) AS offered_load_erlangs,
    required_agents,
    ROUND(implied_agents, 1)       AS implied_agents,
    ROUND(staffing_gap, 1)         AS staffing_gap,
    ROUND(occupancy * 100, 1)      AS occupancy_pct,
    ROUND(service_level * 100, 2)  AS sla_pct,
    CASE
        WHEN staffing_gap > 0.5  THEN 'understaffed'
        WHEN staffing_gap < -0.5 THEN 'overstaffed'
        ELSE 'balanced'
    END AS staffing_status
FROM int_daily;

CREATE OR REPLACE TABLE mart_period AS
SELECT
    CAST(FLOOR((day_index - 1) / 30) + 1 AS INTEGER) AS period_30d,
    COUNT(*)                                AS days,
    SUM(incoming_calls)                     AS calls,
    ROUND(AVG(service_level) * 100, 2)      AS avg_sla_pct,
    ROUND(AVG(abandonment_rate) * 100, 2)   AS avg_abandonment_pct,
    ROUND(AVG(answer_speed_sec), 1)         AS avg_asa_sec,
    ROUND(AVG(required_agents), 2)          AS avg_required_agents
FROM int_daily
GROUP BY period_30d
ORDER BY period_30d;
