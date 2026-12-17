"""Validate event data and write the SQLite funnel results as JSON."""
import argparse
import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
import sqlite3

from generate_data import AS_OF, CHANNELS, COLUMNS, STAGES

SQL = Path(__file__).with_name('funnel.sql').read_text(encoding='utf-8')


def as_utc_seconds(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() != timedelta(0) or dt.microsecond:
        raise ValueError('timestamps must be UTC with seconds precision')
    return int(dt.timestamp())


def summarize(rows, as_of=AS_OF.isoformat()):
    as_utc_seconds(as_of)
    by_id = {}
    for row in rows:
        event_id, partner_id, event_name, ts, channel = row
        as_utc_seconds(ts)
        if not event_id or not partner_id or event_name not in STAGES or channel not in CHANNELS:
            raise ValueError(f'invalid event row: {row!r}')
        if event_id in by_id and row != by_id[event_id]:
            raise ValueError(f'conflicting payload for event_id {event_id!r}')
        by_id[event_id] = row
    with sqlite3.connect(':memory:') as db:
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE raw_events(event_id TEXT, partner_id TEXT, event_name TEXT, event_ts TEXT, channel TEXT)')
        db.executemany('INSERT INTO raw_events VALUES (?, ?, ?, ?, ?)', by_id.values())
        db.execute('CREATE INDEX lookup ON raw_events(partner_id, event_name)')
        result = [dict(row) for row in db.execute(SQL, {'as_of': as_of})]
    for row in result:
        counts = [row[stage] for stage in STAGES]
        if counts != sorted(counts, reverse=True):
            raise ValueError('unexpected non-monotonic stage counts')
    return {'as_of': as_of, 'window_days': 7, 'cohorts': result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('events.csv'))
    parser.add_argument('--output', type=Path, default=Path('funnel.json'))
    parser.add_argument('--as-of', default=AS_OF.isoformat())
    args = parser.parse_args()
    with args.input.open(newline='', encoding='utf-8') as stream:
        reader = csv.reader(stream)
        if tuple(next(reader, [])) != COLUMNS:
            parser.error(f'expected header: {", ".join(COLUMNS)}')
        result = summarize([tuple(row) for row in reader], args.as_of)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f'Wrote {len(result["cohorts"])} cohort/channel rows to {args.output}')


if __name__ == '__main__':
    main()
