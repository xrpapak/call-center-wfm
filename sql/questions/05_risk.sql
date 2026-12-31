-- =====================================================================
-- Risk, anomalies and data quality: what should an ops lead look at first?
-- =====================================================================

-- @q: Q45 | Ακραίες ημέρες SLA με κριτήριο 3 τυπικών αποκλίσεων
WITH stats AS (
    SELECT AVG(service_level) AS mu, STDDEV_SAMP(service_level) AS sigma FROM stg_calls
)
SELECT c.day_index, ROUND(c.service_level * 100, 2) AS sla_pct,
       ROUND((c.service_level - s.mu) / s.sigma, 2) AS z_score
FROM stg_calls c CROSS JOIN stats s
WHERE ABS((c.service_level - s.mu) / s.sigma) > 3
ORDER BY z_score

-- @q: Q46 | Ημέρες με ταυτόχρονη αποτυχία SLA και υψηλή εγκατάλειψη
SELECT COUNT(*) AS compound_risk_days,
       ROUND(AVG(incoming_calls), 0) AS avg_calls,
       ROUND(AVG(occupancy) * 100, 1) AS avg_occupancy_pct
FROM stg_calls
WHERE service_level < 0.70 AND abandonment_rate > 0.15

-- @q: Q47 | Έλεγχος συνέπειας: απαντημένες + εγκαταλελειμμένες = εισερχόμενες
SELECT COUNT(*) AS inconsistent_days,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM stg_calls), 3) AS share_pct
FROM stg_calls
WHERE answered_calls + abandoned_calls <> incoming_calls

-- @q: Q48 | Έλεγχος συνέπειας: answer_rate έναντι απαντημένων/εισερχόμενων
SELECT COUNT(*) AS days_off_by_more_than_0_1pp
FROM stg_calls
WHERE ABS(answer_rate - answered_calls * 1.0 / incoming_calls) > 0.001

-- @q: Q49 | Ημέρες με μηδενική ή αρνητική αναμονή (πιθανό σφάλμα μέτρησης)
SELECT COUNT(*) AS zero_wait_days,
       COUNT(*) FILTER (WHERE waiting_time_sec = 0) AS exactly_zero,
       COUNT(*) FILTER (WHERE waiting_time_sec < 0) AS negative
FROM stg_calls

-- @q: Q50 | Ημέρες με ακραίο όγκο κλήσεων (πάνω από 3 IQR)
WITH bounds AS (
    SELECT QUANTILE_CONT(incoming_calls, 0.25) AS q1,
           QUANTILE_CONT(incoming_calls, 0.75) AS q3
    FROM stg_calls
)
SELECT c.day_index, c.incoming_calls,
       ROUND(b.q3 + 3 * (b.q3 - b.q1), 0) AS upper_fence
FROM stg_calls c CROSS JOIN bounds b
WHERE c.incoming_calls > b.q3 + 3 * (b.q3 - b.q1)
ORDER BY c.incoming_calls DESC

-- @q: Q51 | Ημέρες με SLA 100% (πιθανή υπο-καταγραφή ή πολύ χαμηλός φόρτος)
SELECT COUNT(*) AS perfect_sla_days,
       ROUND(AVG(incoming_calls), 0) AS avg_calls,
       ROUND(AVG(occupancy) * 100, 1) AS avg_occupancy_pct
FROM stg_calls
WHERE service_level >= 0.999

-- @q: Q52 | Μεταβολές καθεστώτος: περίοδοι με συστηματικά χαμηλό SLA
SELECT period_30d, avg_sla_pct,
       CASE WHEN avg_sla_pct < 70 THEN 'critical'
            WHEN avg_sla_pct < 80 THEN 'below target'
            ELSE 'on target' END AS regime
FROM mart_period
ORDER BY period_30d

-- @q: Q53 | Ημέρες με ακραία απόκλιση μεταξύ αναμονής και εγκατάλειψης
WITH stats AS (
    SELECT AVG(waiting_time_sec) AS mu_w, STDDEV_SAMP(waiting_time_sec) AS sd_w,
           AVG(abandonment_rate) AS mu_a, STDDEV_SAMP(abandonment_rate) AS sd_a
    FROM stg_calls
)
SELECT c.day_index,
       ROUND((c.waiting_time_sec - s.mu_w) / s.sd_w, 2) AS wait_z,
       ROUND((c.abandonment_rate - s.mu_a) / s.sd_a, 2) AS abandon_z
FROM stg_calls c CROSS JOIN stats s
WHERE ABS((c.waiting_time_sec - s.mu_w) / s.sd_w - (c.abandonment_rate - s.mu_a) / s.sd_a) > 3
ORDER BY ABS((c.waiting_time_sec - s.mu_w) / s.sd_w) DESC
LIMIT 20

-- @q: Q54 | Πληρότητα δεδομένων: εύρος και μοναδικότητα ημερών
SELECT COUNT(*) AS rows,
       COUNT(DISTINCT day_index) AS distinct_days,
       MIN(day_index) AS first_day,
       MAX(day_index) AS last_day,
       COUNT(*) - COUNT(DISTINCT day_index) AS duplicate_days
FROM stg_calls
