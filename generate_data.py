"""Write repeatable, fictional partner onboarding events. No external inputs."""
import argparse
import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

SEED = 137
START = datetime(2026, 3, 2, tzinfo=timezone.utc)
AS_OF = datetime(2026, 5, 4, tzinfo=timezone.utc)
COLUMNS = ('event_id', 'partner_id', 'event_name', 'event_ts', 'channel')
STAGES = ('landing', 'signup', 'verification', 'activation')
CHANNELS = ('direct', 'paid', 'referral')
# Assumptions for the simulation, not external benchmarks.
PROBABILITIES = {'direct': (0.68, 0.57, 0.89), 'paid': (0.62, 0.36, 0.87),
                 'referral': (0.74, 0.63, 0.92)}


def events(seed=SEED, partners=2400):
    rng = random.Random(seed)
    rows = []
    for index in range(partners):
        partner = f'p{index + 1:05}'
        channel = rng.choices(CHANNELS, weights=(4, 4, 2))[0]
        ts = START + timedelta(minutes=rng.randrange(63 * 24 * 60))
        for step, stage in enumerate(STAGES):
            if step:
                if rng.random() >= PROBABILITIES[channel][step - 1]:
                    break
                ts += timedelta(minutes=rng.randint(10, (30, 90, 72)[step - 1] * 60))
            if ts >= AS_OF:
                break
            row = (f'{partner}-{step}', partner, stage, ts.isoformat(), channel)
            rows.append(row)
            if rng.random() < 0.025:
                rows.append(row)  # Simulated exact replay from a retrying event stream.
    rng.shuffle(rows)  # Simulate arrival order differing from event time.
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('events.csv'))
    parser.add_argument('--seed', type=int, default=SEED)
    parser.add_argument('--partners', type=int, default=2400)
    args = parser.parse_args()
    if args.partners < 1:
        parser.error('--partners must be positive')
    rows = events(args.seed, args.partners)
    with args.output.open('w', newline='', encoding='utf-8') as output:
        writer = csv.writer(output)
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    print(f'Wrote {len(rows):,} synthetic event rows to {args.output}')


if __name__ == '__main__':
    main()
