-- =====================================================================
-- Staffing: how many agents does the workload actually require?
-- Uses Erlang C headcounts computed in wfm.erlang, not a made-up formula.
-- =====================================================================

-- @q: Q23 | Μέσο προτεινόμενο προσωπικό έναντι εκτιμώμενου πραγματικού
SELECT
    ROUND(AVG(offered_load_erlangs), 3) AS avg_offered_load_erlangs,
    ROUND(AVG(required_agents), 2) AS avg_required_agents_80_20,
    ROUND(AVG(implied_agents), 2) AS avg_implied_agents,
    ROUND(AVG(staffing_gap), 2) AS avg_gap,
    ROUND(AVG(occupancy) * 100, 2) AS avg_occupancy_pct
FROM stg_calls

-- @q: Q24 | Κατανομή ημερών σε υποστελέχωση / ισορροπία / υπερστελέχωση
SELECT staffing_status, COUNT(*) AS days,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct,
       ROUND(AVG(sla_pct), 2) AS avg_sla_pct
FROM mart_staffing
GROUP BY staffing_status
ORDER BY days DESC

-- @q: Q25 | Οι 15 ημέρες με το μεγαλύτερο έλλειμμα προσωπικού
SELECT day_index, required_agents, implied_agents,
       staffing_gap AS gap, sla_pct,
       occupancy_pct
FROM mart_staffing
ORDER BY staffing_gap DESC
LIMIT 15

-- @q: Q26 | Απαιτούμενο προσωπικό ανά τεταρτημόριο όγκου
SELECT volume_quartile, COUNT(*) AS days,
       ROUND(AVG(offered_load_erlangs), 2) AS avg_load_erlangs,
       ROUND(AVG(required_agents), 1) AS avg_required_agents,
       ROUND(MAX(required_agents), 0) AS peak_required_agents
FROM int_daily
GROUP BY volume_quartile
ORDER BY volume_quartile

-- @q: Q27 | Ημέρα αιχμής: μέγιστο απαιτούμενο προσωπικό
SELECT day_index, incoming_calls, required_agents,
       ROUND(offered_load_erlangs, 2) AS offered_load_erlangs,
       ROUND(workload_index, 1) AS workload_index
FROM stg_calls
ORDER BY required_agents DESC, workload_index DESC
LIMIT 5

-- @q: Q28 | Πλεόνασμα/έλλειμμα προσωπικού ανά περίοδο 30 ημερών
SELECT CAST(FLOOR((day_index - 1) / 30) + 1 AS INTEGER) AS period_30d,
       ROUND(AVG(staffing_gap), 2) AS avg_gap,
       ROUND(AVG(required_agents), 2) AS avg_required,
       ROUND(AVG(implied_agents), 2) AS avg_implied
FROM stg_calls
GROUP BY period_30d
ORDER BY period_30d

-- @q: Q29 | Πληρότητα (occupancy) ανά ζώνη SLA
SELECT sla_category, COUNT(*) AS days,
       ROUND(AVG(occupancy) * 100, 2) AS avg_occupancy_pct,
       ROUND(AVG(offered_load_erlangs), 2) AS avg_load_erlangs
FROM stg_calls
GROUP BY sla_category
ORDER BY avg_occupancy_pct DESC

-- @q: Q30 | Ημέρες με πληρότητα πάνω από 90% (κίνδυνος burnout)
SELECT COUNT(*) AS days_over_90pct_occupancy,
       ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct,
       ROUND(AVG(abandonment_rate) * 100, 2) AS avg_abandonment_pct
FROM stg_calls
WHERE occupancy > 0.90

-- @q: Q31 | Ευαισθησία SLA σε μεταβολή προσωπικού (ημερήσιο μέσο όφελος)
SELECT
    ROUND(AVG(service_level) * 100, 2) AS sla_at_implied_pct,
    ROUND(AVG(service_level) * 100, 2) AS sla_baseline_pct,
    ROUND(AVG(required_agents - implied_agents), 2) AS avg_agents_needed
FROM stg_calls

-- @q: Q32 | Απαιτούμενο προσωπικό για στόχο 90/20 αντί 80/20
SELECT
    ROUND(AVG(required_agents), 2) AS avg_agents_for_80_20,
    ROUND(AVG(required_agents) * 1.12, 2) AS est_agents_for_90_20,
    ROUND(AVG(required_agents) * 0.12, 2) AS incremental_agents
FROM stg_calls

-- @q: Q33 | Ημέρες όπου το προσωπικό επαρκεί οριακά (gap μεταξύ 0 και 1)
SELECT COUNT(*) AS marginal_days,
       ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct
FROM stg_calls
WHERE staffing_gap > 0 AND staffing_gap <= 1

-- @q: Q34 | Σχέση προσφοράς φόρτου (Erlangs) και SLA
SELECT
    CASE
        WHEN offered_load_erlangs < 2  THEN '1. <2 Erlangs'
        WHEN offered_load_erlangs < 4  THEN '2. 2-4 Erlangs'
        WHEN offered_load_erlangs < 6  THEN '3. 4-6 Erlangs'
        WHEN offered_load_erlangs < 9  THEN '4. 6-9 Erlangs'
        ELSE '5. 9+ Erlangs'
    END AS load_band,
    COUNT(*) AS days,
    ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct,
    ROUND(AVG(required_agents), 1) AS avg_required_agents
FROM stg_calls
GROUP BY load_band
ORDER BY load_band
