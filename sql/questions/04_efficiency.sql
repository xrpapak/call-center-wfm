-- =====================================================================
-- Efficiency and productivity: is the capacity being used well?
-- =====================================================================

-- @q: Q35 | Παραγωγικότητα: κλήσεις ανά ώρα εργασίας agent
SELECT
    ROUND(AVG(calls_per_agent_hour), 2) AS avg_calls_per_agent_hour,
    ROUND(MIN(calls_per_agent_hour), 2) AS min_calls_per_agent_hour,
    ROUND(MAX(calls_per_agent_hour), 2) AS max_calls_per_agent_hour
FROM daily_enriched

-- @q: Q36 | Ώρες εργασίας agent που απαιτούνται ανά ημέρα
SELECT
    ROUND(AVG(agent_hours_required), 1) AS avg_agent_hours_per_day,
    ROUND(SUM(agent_hours_required), 0) AS total_agent_hours,
    ROUND(AVG(agent_hours_required) / 8, 2) AS avg_fte_equivalent
FROM stg_calls

-- @q: Q37 | Μέσος χρόνος χειρισμού και διάρκεια ομιλίας ανά ζώνη SLA
SELECT sla_category, COUNT(*) AS days,
       ROUND(AVG(handle_time_sec), 0) AS avg_handle_sec,
       ROUND(AVG(answer_speed_sec), 0) AS avg_asa_sec
FROM stg_calls
GROUP BY sla_category
ORDER BY avg_handle_sec DESC

-- @q: Q38 | Αναλογία χρόνου αναμονής προς χρόνο ομιλίας
SELECT
    ROUND(AVG(waiting_time_sec / NULLIF(handle_time_sec, 0)), 3) AS avg_wait_to_talk_ratio,
    ROUND(MAX(waiting_time_sec / NULLIF(handle_time_sec, 0)), 3) AS max_wait_to_talk_ratio
FROM stg_calls

-- @q: Q39 | Ημέρες με ασυνήθιστα μεγάλο χρόνο χειρισμού
SELECT day_index, ROUND(handle_time_sec, 0) AS handle_sec,
       ROUND(service_level * 100, 2) AS sla_pct, incoming_calls
FROM stg_calls
WHERE handle_time_sec > (SELECT AVG(handle_time_sec) + 2 * STDDEV_SAMP(handle_time_sec) FROM stg_calls)
ORDER BY handle_time_sec DESC
LIMIT 20

-- @q: Q40 | Σχέση χρόνου χειρισμού και SLA ανά τεταρτημόριο
WITH banded AS (
    SELECT NTILE(4) OVER (ORDER BY handle_time_sec) AS handle_quartile,
           handle_time_sec, service_level
    FROM stg_calls
)
SELECT handle_quartile, COUNT(*) AS days,
       ROUND(AVG(handle_time_sec), 0) AS avg_handle_sec,
       ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct
FROM banded
GROUP BY handle_quartile
ORDER BY handle_quartile

-- @q: Q41 | Δείκτης φόρτου εργασίας: κορυφαίες 10 ημέρες
SELECT day_index, ROUND(workload_index, 1) AS workload_index,
       incoming_calls, ROUND(handle_time_sec, 0) AS handle_sec,
       ROUND(service_level * 100, 2) AS sla_pct
FROM stg_calls
ORDER BY workload_index DESC
LIMIT 10

-- @q: Q42 | Αποδοτικότητα ανά ώρα: απαντημένες κλήσεις ανά ώρα λειτουργίας
SELECT
    ROUND(AVG(answered_calls / 8.0), 1) AS avg_answered_per_hour,
    ROUND(AVG(incoming_calls / 8.0), 1) AS avg_offered_per_hour,
    ROUND(AVG(answered_calls / 8.0) / NULLIF(AVG(implied_agents), 0), 2) AS answered_per_agent_hour
FROM stg_calls

-- @q: Q43 | Ημέρες με χαμηλή πληρότητα αλλά χαμηλό SLA (αναποτελεσματική στελέχωση)
SELECT day_index, ROUND(occupancy * 100, 1) AS occupancy_pct,
       ROUND(service_level * 100, 2) AS sla_pct,
       required_agents, ROUND(implied_agents, 1) AS implied_agents
FROM stg_calls
WHERE occupancy < 0.70 AND service_level < 0.80
ORDER BY service_level ASC
LIMIT 20

-- @q: Q44 | Σύνοψη παραγωγικότητας ανά περίοδο 30 ημερών
SELECT period_30d, days, calls,
       ROUND(calls * 1.0 / days, 1) AS calls_per_day,
       ROUND(avg_sla_pct, 2) AS avg_sla_pct,
       ROUND(avg_asa_sec, 0) AS avg_asa_sec
FROM mart_period
ORDER BY period_30d
