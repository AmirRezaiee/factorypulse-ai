"""Export reproducible Power BI KPI CSVs from the SQLite database."""
import argparse
import csv
import sqlite3
from pathlib import Path

KPI_QUERIES = (
    "downtime_rate_by_line",
    "quality_by_line",
)

def export_kpis(database, sql_dir, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(database) as connection:
        for name in KPI_QUERIES:
            query = (sql_dir / f"{name}.sql").read_text(encoding="utf-8-sig")
            cursor = connection.execute(query)
            columns = [column[0] for column in cursor.description]

            destination = output_dir / f"{name}.csv"
            with destination.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(columns)
                writer.writerows(cursor.fetchall())

            print(f"Exported: {destination}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("pipeline/output/factorypulse.sqlite"),
    )
    parser.add_argument("--sql-dir", type=Path, default=Path("sql"))
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("pipeline/output/kpi"),
    )
    args = parser.parse_args()
    export_kpis(args.database, args.sql_dir, args.output_dir)
