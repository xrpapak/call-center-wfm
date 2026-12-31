-- Layer 1 - staging: typed, renamed, one row per operating day.
-- The parquet is produced by wfm.metrics.enrich; this view is the contract that
-- every downstream model and question reads from.
CREATE OR REPLACE VIEW stg_calls AS
SELECT
    CAST(day_index            AS INTEGER) AS day_index,
    CAST(incoming_calls       AS INTEGER) AS incoming_calls,
    CAST(answered_calls       AS INTEGER) AS answered_calls,
    CAST(abandoned_calls      AS INTEGER) AS abandoned_calls,
    CAST(answer_rate          AS DOUBLE)  AS answer_rate,
    CAST(service_level        AS DOUBLE)  AS service_level,
    CAST(abandonment_rate     AS DOUBLE)  AS abandonment_rate,
    CAST(answer_speed_sec     AS DOUBLE)  AS answer_speed_sec,
    CAST(talk_duration_sec    AS DOUBLE)  AS handle_time_sec,
    CAST(waiting_time_sec     AS DOUBLE)  AS waiting_time_sec,
    CAST(offered_load_erlangs AS DOUBLE)  AS offered_load_erlangs,
    CAST(required_agents      AS INTEGER) AS required_agents,
    CAST(implied_agents       AS DOUBLE)  AS implied_agents,
    CAST(staffing_gap         AS DOUBLE)  AS staffing_gap,
    CAST(occupancy            AS DOUBLE)  AS occupancy,
    CAST(workload_index       AS DOUBLE)  AS workload_index,
    CAST(agent_hours_required AS DOUBLE)  AS agent_hours_required,
    CAST(sla_gap              AS DOUBLE)  AS sla_gap,
    CAST(sla_met              AS BOOLEAN) AS sla_met,
    sla_category
FROM daily_enriched
ORDER BY day_index;
