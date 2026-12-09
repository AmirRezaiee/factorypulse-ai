-- FactoryPulse AI 2.0
-- Unplanned downtime by production line
-- Source: synthetic capacity data

SELECT
    line_id,
    COUNT(CASE
        WHEN CAST(unplanned_stop_min AS REAL) > 0 THEN 1
    END) AS unplanned_incidents,
    ROUND(SUM(CAST(planned_stop_min AS REAL)), 1) AS planned_stop_min,
    ROUND(SUM(CAST(unplanned_stop_min AS REAL)), 1) AS unplanned_stop_min,
    ROUND(SUM(CAST(total_stop_min AS REAL)), 1) AS total_stop_min
FROM capacity
GROUP BY line_id
ORDER BY unplanned_stop_min DESC;
