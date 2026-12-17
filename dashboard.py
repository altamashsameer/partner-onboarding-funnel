"""Build a portable dashboard from the funnel summary. Requires no JS or web server."""
import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path

from generate_data import STAGES

LABELS = dict(zip(STAGES, ('Landing', 'Signup', 'Verification', 'Activation')))
CSS = '''
*{box-sizing:border-box}body{margin:0;background:#f4efec;color:#251f21;font:16px/1.5 system-ui,sans-serif}
main{max-width:1060px;margin:30px auto;padding:34px 38px;background:white;border-radius:24px}
h1,h2{font-family:Georgia,serif;line-height:1.14;font-weight:400;margin:0 0 10px}
h1{font-size:clamp(2.1rem,5vw,3.4rem)}h2{font-size:1.55rem}p{margin:.3em 0 1em}
.kicker{font-size:.78rem;text-transform:uppercase;letter-spacing:.12em;font-weight:700;color:#365b51}
.muted,small{color:#585254}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px;margin:22px 0}
.card{border:1px solid #eae9ea;border-radius:10px;padding:12px 15px}.metric{display:block;font-weight:700;font-size:1.7rem;color:#365b51}
.insight{background:#f4efec;padding:12px 16px;border-radius:8px;margin:20px 0}
.grid{display:grid;grid-template-columns:1.12fr 1fr;gap:28px}.bar-row{margin:13px 0}
.bar-label{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;column-gap:8px}.track{background:#f3f1f1;height:9px;border-radius:10px;margin:5px 0}
.bar{display:block;background:#73a89a;height:100%;border-radius:10px}.counts{font-variant-numeric:tabular-nums}
table{width:100%;border-collapse:collapse;text-align:right;font-size:.88rem}th,td{padding:8px 3px;border-bottom:1px solid #eae9ea}th:first-child,td:first-child{text-align:left}
summary{cursor:pointer;min-height:44px;padding:10px 0;font-weight:650}footer{margin-top:20px;border-top:1px solid #eae9ea;padding-top:16px}
@media(max-width:720px){main{margin:0;padding:24px 18px;border-radius:0}.grid{grid-template-columns:1fr}.cards{grid-template-columns:1fr 1fr}}
@media(max-width:350px){body{font-size:15px}.card{padding:8px}.metric{font-size:1.42rem}}
'''


def pct(numerator, denominator):
    return f'{100 * numerator / denominator:.1f}%' if denominator else 'n/a'


def totals(rows):
    return {stage: sum(row[stage] for row in rows) for stage in STAGES}


def build(summary):
    rows = summary['cohorts']
    all_counts = totals(rows)
    land, sign, verify, active = (all_counts[stage] for stage in STAGES)
    date = escape(summary['as_of'][:10])
    cohorts = defaultdict(list)
    groups = defaultdict(list)
    for row in rows:
        cohorts[row['cohort_week']].append(row)
        groups[row['channel']].append(row)
    weeks = sorted(cohorts)
    range_text = f'Weeks starting {escape(weeks[0])} through {escape(weeks[-1])} (UTC)' if weeks else 'No complete cohorts'
    cards = ''.join(f'<div class="card"><span>{name}</span><strong class="metric counts">{value}</strong></div>'
                    for name, value in (('Partners landed', f'{land:,}'),
                                        ('Partners activated', f'{active:,}'),
                                        ('7-day activation', pct(active, land)),
                                        ('Complete weeks', f'{len(weeks):,}')))
    bars = ''
    previous = land
    for stage in STAGES:
        count = all_counts[stage]
        caption = 'Starting population' if stage == 'landing' else f'{pct(count, previous)} of prior stage'
        bars += (f'<div class="bar-row"><div class="bar-label"><strong>{LABELS[stage]}</strong>'
                 f'<span class="counts">{count:,} · {pct(count, land)} of landings</span></div>'
                 f'<div class="track" aria-hidden="true"><span class="bar" style="width:{100 * count / land if land else 0:.2f}%"></span></div>'
                 f'<small>{caption}</small></div>')
        previous = count
    channel_rows = ''
    for channel, subset in sorted(groups.items()):
        c = totals(subset)
        channel_rows += (f'<tr><th scope="row">{escape(channel.title())}</th><td>{c["landing"]:,}</td>'
                         f'<td>{pct(c["verification"], c["signup"])}</td>'
                         f'<td>{pct(c["activation"], c["landing"])}</td></tr>')
    week_rows = ''
    for week in weeks:
        c = totals(cohorts[week])
        week_rows += (f'<tr><th scope="row">{escape(week)}</th><td>{c["landing"]:,}</td>'
                      f'<td>{c["signup"]:,}</td><td>{c["verification"]:,}</td><td>{c["activation"]:,}</td></tr>')
    next_steps = [('signup', land - sign, land), ('verification', sign - verify, sign),
                  ('activation', verify - active, verify)]
    stage, loss, prior = max(next_steps, key=lambda stage: stage[1])
    insight = (f'<strong>Largest drop in this simulation:</strong> {loss:,} partners did not reach '
               f'{stage} ({pct(loss, prior)} of the prior stage).') if land else 'No mature landing cohorts to compare.'
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Partner onboarding funnel</title><style>{CSS}</style><main>
<header><div class="kicker">Product analytics / Fictional demo</div><h1>Partner onboarding funnel</h1>
<p>From first landing to activation within seven days.</p>
<p class="muted">{range_text} · Observation cutoff {date} (UTC, exclusive)</p></header>
<div class="cards">{cards}</div><p class="insight">{insight}</p>
<div class="grid"><section><h2>Step-by-step funnel</h2><p class="muted">Bar length is the share of first landings.</p>{bars}</section>
<section><h2>First-touch channel</h2><p class="muted">Rates within each channel. These are not causal comparisons.</p>
<table><thead><tr><th scope="col">Channel</th><th scope="col">Landings</th><th scope="col">Verified / signup</th><th scope="col">Activated / landed</th></tr></thead><tbody>{channel_rows}</tbody></table></section></div>
<details><summary>Weekly cohort counts</summary><table><thead><tr><th scope="col">Week of</th><th scope="col">Landed</th><th scope="col">Signed up</th><th scope="col">Verified</th><th scope="col">Activated</th></tr></thead><tbody>{week_rows}</tbody></table></details>
<footer class="muted"><small>Fictional event data; AI-assisted portfolio example. The simulated verification gap was planted intentionally and does not describe any real company. Only complete weeks with full follow-up are shown.</small></footer>
</main></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('funnel.json'))
    parser.add_argument('--output', type=Path, default=Path('dashboard.html'))
    args = parser.parse_args()
    summary = json.loads(args.input.read_text(encoding='utf-8'))
    args.output.write_text(build(summary) + '\n', encoding='utf-8')
    print(f'Wrote the dashboard to {args.output}')


if __name__ == '__main__':
    main()
