-- =====================================================================
-- Cost and forecasting: what does service level cost, and where is demand going?
-- =====================================================================

-- @q: Q55 | Κόστος στελέχωσης ανά ημέρα (18 EUR / ώρα, 8 ώρες)
SELECT
    ROUND(AVG(implied_agents * 8 * 18.0), 0) AS avg_daily_staffing_cost_eur,
    ROUND(SUM(implied_agents * 8 * 18.0), 0) AS total_staffing_cost_eur,
    ROUND(AVG(implied_agents * 8 * 18.0) / NULLIF(AVG(answered_calls), 0), 2) AS cost_per_answered_call_eur
FROM stg_calls

-- @q: Q56 | Κόστος εγκατάλειψης και αναμονής ανά ημέρα
SELECT
    ROUND(AVG(abandoned_calls * 25.0), 0) AS avg_abandonment_cost_eur,
    ROUND(SUM(abandoned_calls * 25.0), 0) AS total_abandonment_cost_eur,
    ROUND(AVG(answered_calls * (waiting_time_sec / 60.0) * 0.40), 0) AS avg_waiting_cost_eur
FROM stg_calls

-- @q: Q57 | Συνολικό κόστος λειτουργίας ανά ζώνη SLA
SELECT sla_category, COUNT(*) AS days,
       ROUND(AVG(implied_agents * 8 * 18.0 + abandoned_calls * 25.0), 0) AS avg_daily_cost_eur,
       ROUND(AVG(answered_calls), 0) AS avg_answered_calls
FROM stg_calls
GROUP BY sla_category
ORDER BY avg_daily_cost_eur DESC

-- @q: Q58 | Κόστος ανά απαντημένη κλήση ανά περίοδο 30 ημερών
SELECT CAST(FLOOR((day_index - 1) / 30) + 1 AS INTEGER) AS period_30d,
       SUM(incoming_calls) AS calls,
       ROUND(SUM(implied_agents * 8 * 18.0) / NULLIF(SUM(answered_calls), 0), 2) AS cost_per_call_eur,
       ROUND(AVG(service_level) * 100, 2) AS avg_sla_pct
FROM stg_calls
GROUP BY period_30d
ORDER BY period_30d

-- @q: Q59 | Σφάλμα naive πρόβλεψης (χθες = αύριο) σε όλο το δείγμα
WITH lagged AS (
    SELECT day_index, incoming_calls,
           LAG(incoming_calls) OVER (ORDER BY day_index) AS prev_calls
    FROM stg_calls
)
SELECT
    ROUND(AVG(ABS(incoming_calls - prev_calls)), 1) AS mae,
    ROUND(SUM(ABS(incoming_calls - prev_calls)) * 1.0 / SUM(incoming_calls), 4) AS wape,
    ROUND(AVG(incoming_calls - prev_calls), 1) AS bias
FROM lagged
WHERE prev_calls IS NOT NULL

-- @q: Q60 | Πρόβλεψη κινούμενου μέσου 7 ημερών και σφάλμα της
WITH lagged AS (
    SELECT day_index, incoming_calls,
           AVG(incoming_calls) OVER (ORDER BY day_index ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) AS ma7
    FROM stg_calls
)
SELECT ROUND(AVG(ABS(incoming_calls - ma7)), 1) AS mae,
       ROUND(SUM(ABS(incoming_calls - ma7)) * 1.0 / SUM(incoming_calls), 4) AS wape,
       COUNT(*) AS scored_days
FROM lagged
WHERE ma7 IS NOT NULL

-- @q: Q61 | Εποχικός δείκτης θέσης στον κύκλο 7 ημερών (υπόθεση εβδομαδιαίας περιοδικότητας)
SELECT CAST((day_index - 1) % 7 AS INTEGER) AS cycle_position,
       COUNT(*) AS days,
       ROUND(AVG(incoming_calls), 1) AS avg_calls,
       ROUND(AVG(incoming_calls) / (SELECT AVG(incoming_calls) FROM stg_calls), 3) AS seasonal_index
FROM stg_calls
GROUP BY cycle_position
ORDER BY cycle_position

-- @q: Q62 | Τάση όγκου κλήσεων ανά 30 ημέρες
SELECT ROUND(REGR_SLOPE(calls, period_30d), 1) AS calls_slope_per_period,
       ROUND(REGR_R2(calls, period_30d), 4) AS r_squared,
       COUNT(*) AS periods
FROM mart_period

-- @q: Q63 | Πρόβλεψη όγκου επόμενης περιόδου με γραμμική τάση
SELECT ROUND(REGR_INTERCEPT(calls, period_30d) + REGR_SLOPE(calls, period_30d) * (MAX(period_30d) + 1), 0) AS next_period_calls_forecast,
       ROUND(AVG(calls), 0) AS current_avg_calls
FROM mart_period

-- @q: Q64 | Ημέρες όπου η υπερστελέχωση κόστισε περισσότερο από την εγκατάλειψη
SELECT COUNT(*) AS days,
       ROUND(SUM(ABS(staffing_gap) * 8 * 18.0), 0) AS excess_staffing_cost_eur
FROM stg_calls
WHERE staffing_gap < -0.5
