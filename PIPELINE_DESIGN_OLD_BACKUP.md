# FactoryPulse AI 2.0 — Pipeline Design (v0.1)

## Scope
Design only. No modifications to the existing FactoryPulse repository. Input is the uploaded factorypulse-ai-main.zip.

## Existing input tables (confirmed from ZIP)
- fact_module_production.csv: 7,200 rows; module_id, line_id, production_date, shift_id, packing_completed, packing_date, journey_duration_min, etc.
- fact_module_quality.csv: 7,200 rows; module_id, line_id, production_date, shift_id, has_repair, has_simulator_retest, has_quality_intervention, etc.
- fact_line_capacity_hourly.csv: 8,640 rows; line_id, timestamp, line_stopped, stop_reason, planned_stop_min, unplanned_stop_min, available_min, etc.
- dim_line.csv: 4 rows; line_id, line_name.
- dim_date.csv: 91 rows.
- Existing derived tables: line_availability_daily, line_capacity_hourly, line_downtime_summary, quality_kpi_by_line, capacity_scenarios.

## Proposed local architecture
Existing CSV files (read-only) -> Python ingest/validation -> SQLite staging -> SQL analytical views -> outputs for Power BI and ML.

## Keys and grain
- Module production: one row per module_id (to verify uniqueness).
- Module quality: one row per module_id (to verify uniqueness). Join to production on module_id; validate matching line_id and production_date, do not assume.
- Capacity: one row per line_id + timestamp (to verify uniqueness).
- Dimensions: dim_line keyed by line_id; dim_date keyed by date.

## Initial quality gates
1. Required columns present; parse dates and numeric minute columns.
2. Unique non-null module_id in production and quality; unique (line_id, timestamp) in hourly capacity.
3. Referential integrity for line_id and module_id; no duplicate joins.
4. Flags limited to valid Boolean representations; duration values nonnegative.
5. Hourly stop-minute accounting: planned_stop_min + unplanned_stop_min <= 60; available_min between 0 and 60; report inconsistencies, don't silently repair.
6. Compare regenerated aggregates to existing gold tables with documented tolerances.

## Proposed SQL outputs
- mart_line_daily_operations: per line/date production modules, packing completed, repaired modules, retested modules, intervention modules, stop minutes and availability.
- mart_downtime_reasons: per line/date/stop_reason stop duration and stopped hours (only where reason is populated).
- mart_line_quality: per line/date repair_rate_pct, retest_rate_pct, intervention_rate_pct.

## KPI rules
- Repair rate = repaired modules / quality-assessed modules * 100 (confirm denominator after join validation).
- Completion rate = packing_completed modules / production modules * 100.
- Availability = available minutes / calendar minutes * 100; confirm planned-stop handling against existing reports.
- True first-pass yield / final yield: NOT computable without a trustworthy pass/fail or accepted-unit definition. Do not label completion or repair rates as yield.
- Predictive maintenance: separate future phase; current repair prediction does not establish equipment failure prediction.

## Implementation guardrails
- No paid cloud resources; no changes to existing PBIP or ml/train.py in initial phase.
- Deterministic outputs, tests for keys and metrics, CLI instructions, clear synthetic-data disclaimer.
- Keep Enerlytix as an independent repository.

## Open questions
- Whether production and quality rows are exactly 1:1 by module_id.
- How existing Power BI measures define availability and production counts.
- Whether timestamps and dates use a single consistent timezone.
- Whether stop reasons support event-level downtime or only hourly summaries.
- Whether user wants a new branch or subfolder in the same FactoryPulse repository.
