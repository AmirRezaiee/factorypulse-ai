-- FactoryPulse AI 2.0
-- Quality intervention-free rate by production line
-- This is a yield proxy, NOT actual first-pass yield.

SELECT
    line_id,
    COUNT(*) AS total_modules,
    SUM(CASE WHEN has_quality_intervention = 'True' THEN 1 ELSE 0 END) AS intervention_modules,
    SUM(CASE WHEN has_quality_intervention = 'False' THEN 1 ELSE 0 END) AS no_intervention_modules,
    ROUND(
        100.0 * SUM(CASE WHEN has_quality_intervention = 'False' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS yield_proxy_pct
FROM quality
GROUP BY line_id
ORDER BY yield_proxy_pct DESC;
