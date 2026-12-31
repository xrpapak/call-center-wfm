-- =====================================================================
-- Service level: is the 80/20 contract being met, and where does it break?
-- =====================================================================

-- @q: Q01 | Μέσο SLA με τυπικό σφάλμα και 95% διάστημα εμπιστοσύνης
SELECT
    ROUND(AVG(service_level) * 100, 2) AS mean_sla_pct,
    ROUND(STDDEV_SAMP(service_level) / SQRT(COUNT(*)) * 100, 2) AS standard_error_pct,
    ROUND((AVG(service_level) - 1.96 * STDDEV_SAMP(service_level) / SQRT(COUNT(*))) * 100, 2) AS ci_low_pct,
    ROUND((AVG(service_level) + 1.96 * STDDEV_SAMP(service_level) / SQRT(COUNT(*))) * 100, 2) AS ci_high_pct,
    COUNT(*) AS days
FROM stg_calls

-- @q: Q02 | Πόσες ημέρες χάνουν τον στόχο 80% και πόσο μακριά
SELECT
    COUNT(*) FILTER (WHERE NOT sla_met) AS days_below_target,
    ROUND(100.0 * COUNT(*) FILTER (WHERE NOT sla_met) / COUNT(*), 2) AS share_below_target_pct,
    ROUND(AVG(sla_gap) FILTER (WHERE NOT sla_met) * 100, 2) AS mean_shortfall_pp,
    ROUND(MAX(sla_gap) * 100, 2) AS worst_shortfall_pp
FROM stg_calls

-- @q: Q03 | Κατανομή ημερών ανά ζώνη SLA
SELECT
    sla_category,
    COUNT(*) AS days,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM stg_calls
GROUP BY sla_category
ORDER BY days DESC

-- @q: Q04 | Οι 10 χειρότερες ημέρες ως προς SLA
SELECT day_index, ROUND(service_level * 100, 2) AS sla_pct,
       incoming_calls, ROUND(abandonment_rate * 100, 2) AS abandonment_pct,
       ROUND(waiting_time_sec, 0) AS wait_sec
FROM stg_calls
ORDER BY service_level ASC
LIMIT 10

-- @q: Q05 | Οι 10 καλύτερες ημέρες ως προς SLA
SELECT day_index, ROUND(service_level * 100, 2) AS sla_pct,
       incoming_calls, ROUND(abandonment_rate * 100, 2) AS abandonment_pct
FROM stg_calls
ORDER BY service_level DESC
LIMIT 10

-- @q: Q06 | SLA ανά τεταρτημόριο όγκου κλήσεων
SELECT volume_quartile,
       COUNT(*) AS days,
       ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct,
       ROUND(AVG(incoming_calls), 0) AS avg_calls
FROM int_daily
GROUP BY volume_quartile
ORDER BY volume_quartile

-- @q: Q07 | Τάση SLA: κλίση γραμμικής παλινδρόμησης ανά ημέρα
SELECT ROUND(REGR_SLOPE(service_level, day_index) * 100 * 30, 3) AS sla_slope_pp_per_30d,
       ROUND(REGR_R2(service_level, day_index), 4) AS r_squared,
       COUNT(*) AS days
FROM stg_calls

-- @q: Q08 | Ημέρα με τη χαμηλότερη κυλιόμενη SLA 7 ημερών
SELECT day_index, ROUND(sla_rolling_7d * 100, 2) AS sla_rolling_7d_pct
FROM int_daily
WHERE sla_rolling_7d IS NOT NULL
ORDER BY sla_rolling_7d ASC
LIMIT 1

-- @q: Q09 | Μεταβλητότητα SLA ανά περίοδο 30 ημερών
SELECT CAST(FLOOR((day_index - 1) / 30) + 1 AS INTEGER) AS period_30d,
       COUNT(*) AS days,
       ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct,
       ROUND(STDDEV_SAMP(service_level) * 100, 2) AS sla_std_pct
FROM stg_calls
GROUP BY period_30d
ORDER BY period_30d

-- @q: Q10 | Μεγαλύτερες ημερήσιες πτώσεις SLA
SELECT day_index,
       ROUND(sla_prev_day * 100, 2) AS sla_prev_pct,
       ROUND(service_level * 100, 2) AS sla_pct,
       ROUND(sla_day_over_day * 100, 2) AS delta_pp
FROM int_daily
WHERE sla_day_over_day IS NOT NULL
ORDER BY sla_day_over_day ASC
LIMIT 10

-- @q: Q11 | Συσχέτιση SLA με όγκο κλήσεων και χρόνο αναμονής
SELECT
    ROUND(CORR(service_level, incoming_calls), 4) AS corr_sla_vs_calls,
    ROUND(CORR(service_level, waiting_time_sec), 4) AS corr_sla_vs_wait,
    ROUND(CORR(service_level, handle_time_sec), 4) AS corr_sla_vs_handle_time,
    ROUND(CORR(service_level, occupancy), 4) AS corr_sla_vs_occupancy
FROM stg_calls

-- @q: Q12 | Ημέρες με SLA κάτω από 70% και ταυτόχρονα υψηλή πληρότητα
SELECT day_index, ROUND(service_level * 100, 2) AS sla_pct,
       ROUND(occupancy * 100, 1) AS occupancy_pct,
       required_agents, ROUND(implied_agents, 1) AS implied_agents
FROM stg_calls
WHERE service_level < 0.70 AND occupancy > 0.85
ORDER BY occupancy DESC
LIMIT 20
