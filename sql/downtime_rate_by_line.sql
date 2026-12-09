-- FactoryPulse AI 2.0
-- Unplanned downtime as a percentage of recorded time
-- Not equivalent to OEE Availability

SELECT
    line_id,
    ROUND(SUM(CAST(unplanned_stop_min AS REAL)), 1) AS unplanned_stop_min,
    ROUND(
        100.0 * SUM(CAST(unplanned_stop_min AS REAL))
        / NULLIF(
            SUM(CAST(available_min AS REAL) + CAST(total_stop_min AS REAL)),
            0
        ),
        2
    ) AS unplanned_downtime_pct
FROM capacity
GROUP BY line_id
ORDER BY unplanned_downtime_pct DESC;
