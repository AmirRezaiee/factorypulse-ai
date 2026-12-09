"""Local, read-only CSV -> validated SQLite analytics pipeline."""
import argparse
import csv
import sqlite3
from collections import Counter
from pathlib import Path

TABLES = {
    'production': ('fact_module_production.csv', ('module_id','line_id','production_date','packing_completed')),
    'quality': ('fact_module_quality.csv', ('module_id','line_id','production_date','has_repair','has_simulator_retest','has_quality_intervention')),
    'capacity': ('fact_line_capacity_hourly.csv', ('line_id','timestamp','date','planned_stop_min','unplanned_stop_min','available_min','stop_reason')),
    'lines': ('dim_line.csv', ('line_id',)),
}

def read_csv(folder, filename, required):
    with (folder / filename).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        missing = set(required) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f'{filename}: missing columns {sorted(missing)}')
        return list(reader), reader.fieldnames

def validate(data):
    p,q,c,l = (data[k][0] for k in ('production','quality','capacity','lines'))
    for label,rows,cols in [('production',p,('module_id',)),('quality',q,('module_id',)),('capacity',c,('line_id','timestamp')),('lines',l,('line_id',))]:
        keys = [tuple(row[col] for col in cols) for row in rows]
        if any(not all(key) for key in keys) or len(keys)!=len(set(keys)):
            raise ValueError(f'{label}: null or duplicate primary key')
    lines={r['line_id'] for r in l}
    for label,rows in [('production',p),('quality',q),('capacity',c)]:
        if any(r['line_id'] not in lines for r in rows):
            raise ValueError(f'{label}: unknown line_id')
    pm={r['module_id']:r for r in p}
    if set(pm)!={r['module_id'] for r in q}:
        raise ValueError('production/quality module_id sets differ')
    for r in q:
        ref=pm[r['module_id']]
        if (r['line_id'],r['production_date']) != (ref['line_id'],ref['production_date']):
            raise ValueError(f"module {r['module_id']}: mismatched line/date")
    for label,rows,fields in [('production',p,['packing_completed']),('quality',q,['has_repair','has_simulator_retest','has_quality_intervention'])]:
        for r in rows:
            for field in fields:
                if r[field].strip().lower() not in ('0','1','true','false'):
                    raise ValueError(f'{label}: invalid {field}={r[field]}')
    for r in c:
        try:
            planned,unplanned,available=[float(r[k]) for k in ('planned_stop_min','unplanned_stop_min','available_min')]
        except ValueError as exc:
            raise ValueError('capacity: invalid minute value') from exc
        if min(planned,unplanned,available)<0 or planned+unplanned>60.00001 or available>60.00001:
            raise ValueError('capacity: invalid minute accounting')
    return {k:len(v[0]) for k,v in data.items()}

def build(source, target):
    data={k:read_csv(source,*spec) for k,spec in TABLES.items()}
    counts=validate(data)
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists(): target.unlink()
    with sqlite3.connect(target) as db:
        for table,(rows,fields) in data.items():
            cols=', '.join('"'+f+'" TEXT' for f in fields)
            db.execute(f'CREATE TABLE "{table}" ({cols})')
            placeholders=','.join('?' for _ in fields)
            db.executemany(f'INSERT INTO "{table}" VALUES ({placeholders})', ([row[f] for f in fields] for row in rows))
        db.executescript('''
        CREATE VIEW mart_line_daily_operations AS
        WITH modules AS (
          SELECT p.line_id, p.production_date AS date,
            COUNT(*) AS production_modules,
            SUM(CASE WHEN lower(p.packing_completed) IN ('1','true') THEN 1 ELSE 0 END) AS packed_modules,
            SUM(CASE WHEN lower(q.has_repair) IN ('1','true') THEN 1 ELSE 0 END) AS repair_modules,
            SUM(CASE WHEN lower(q.has_simulator_retest) IN ('1','true') THEN 1 ELSE 0 END) AS retest_modules,
            SUM(CASE WHEN lower(q.has_quality_intervention) IN ('1','true') THEN 1 ELSE 0 END) AS intervention_modules
          FROM production p JOIN quality q ON p.module_id=q.module_id
          GROUP BY p.line_id,p.production_date
        ), hours AS (
          SELECT line_id,date,
            SUM(CAST(planned_stop_min AS REAL)) AS planned_stop_min,
            SUM(CAST(unplanned_stop_min AS REAL)) AS unplanned_stop_min,
            SUM(CAST(available_min AS REAL)) AS available_min,
            COUNT(*)*60.0 AS observed_calendar_min
          FROM capacity GROUP BY line_id,date
        )
        SELECT m.*, h.planned_stop_min,h.unplanned_stop_min,h.available_min,h.observed_calendar_min,
          ROUND(100.0*m.repair_modules/NULLIF(m.production_modules,0),2) AS repair_rate_pct,
          ROUND(100.0*m.packed_modules/NULLIF(m.production_modules,0),2) AS completion_rate_pct,
          ROUND(100.0*h.available_min/NULLIF(h.observed_calendar_min,0),2) AS observed_availability_pct
        FROM modules m LEFT JOIN hours h ON m.line_id=h.line_id AND m.date=h.date;
        CREATE VIEW mart_downtime_reasons AS
        SELECT line_id,date,COALESCE(NULLIF(TRIM(stop_reason),''),'Unspecified') AS stop_reason,
          COUNT(*) AS hourly_records,
          ROUND(SUM(CAST(unplanned_stop_min AS REAL)),2) AS unplanned_stop_min
        FROM capacity GROUP BY line_id,date,COALESCE(NULLIF(TRIM(stop_reason),''),'Unspecified');
        CREATE VIEW mart_line_quality AS
        SELECT line_id,date,production_modules,repair_modules,retest_modules,intervention_modules,
          repair_rate_pct,
          ROUND(100.0*retest_modules/NULLIF(production_modules,0),2) AS retest_rate_pct,
          ROUND(100.0*intervention_modules/NULLIF(production_modules,0),2) AS intervention_rate_pct
        FROM mart_line_daily_operations;
        ''')
        db.commit()
    return counts

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True,help='Existing powerbi/data/gold directory')
    parser.add_argument('--output',type=Path,default=Path('pipeline/output/factorypulse.sqlite'))
    args=parser.parse_args()
    print('Validated rows:',build(args.source,args.output))
    print('SQLite output:',args.output)
