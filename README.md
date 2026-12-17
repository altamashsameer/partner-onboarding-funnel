# Partner onboarding funnel

A product analytics case study: **where do new partners drop out between their first visit and activation, and what should the team test next?** The data is fictional and the project was built with AI assistance. It is not affiliated with any company or based on employer data.

![Dashboard showing 2,124 landings, 622 activations, and the largest drop at verification](dashboard-preview.png)

## Findings from the simulated data

| Seven-day step | Partners | % of previous step | % of landings |
|---|---:|---:|---:|
| Landing | 2,124 | | 100.0% |
| Signup | 1,421 | 66.9% | 66.9% |
| Verification | 698 | 49.1% | 32.9% |
| Activation | 622 | 89.1% | 29.3% |

From signup to verification, 723 partners dropped out (50.9% of signups), the largest loss by count and rate. In the simulation, 35.0% of paid-channel signups verified, compared with 55.1% of direct signups and 61.7% of referrals. The generator deliberately sets different probabilities by channel. This comparison shows how to spot a gap, not why real partners drop out. The eight complete UTC weeks start from 2 March to 20 April 2026, with a 4 May 2026 exclusive observation cutoff.

### What to test next

Run a partner-level A/B test at signup: current flow vs. clearer verification instructions and a checklist, with the same verification requirements. Randomize by partner, stratify by first-touch channel, and analyze everyone as assigned. Primary metric: verification within seven days of first landing among assigned signups. Track activation as a secondary metric and support contacts and invalid verification attempts as guardrails. Use real baseline rates, traffic, and a preselected minimum meaningful lift to size the test before launch. Do not use these simulated conversion rates to plan a real test.

## Run locally

Python 3.8+ with SQLite 3.25+ and a web browser. No packages, accounts, API keys, or network calls required.

```sh
python generate_data.py
python analyze.py
python -m unittest -v
python dashboard.py
```

Open `dashboard.html` in a browser. It includes the funnel, first-touch channel breakdown and an expandable weekly cohort table. The default dashboard is checked in as a preview; rerun the commands after changing simulation inputs.

## Data and metric contracts

- `generate_data.py`: seeded event simulator. Grain: one row per event (`event_id`, `partner_id`, `event_name`, `event_ts`, `channel`), with exact retries and shuffled delivery order. IDs and partners are fictional. Source: the generator only.
- `funnel.sql`: selects each partner's first landing, assigns its channel and UTC Monday cohort, and looks for the earliest valid occurrence of each successive stage. Each stage must follow the prior one (equal timestamps are allowed at second precision). The seven-day window starts at landing and includes the exact end instant. Whole cohorts without full seven-day follow-up are excluded.
- `analyze.py`: validates allowed stages and channels, UTC timestamps and event identifiers. It collapses exact replays, rejects conflicting payloads for the same event ID, and emits cohort-by-channel counts. Rates are ratios of summed counts, not averages of cohort percentages.
- `test_funnel.py`: checks deterministic output, mature cohort enforcement, first-touch attribution, the seven-day boundary, stage order and duplicate handling.
- `dashboard.py`: renders a standalone HTML dashboard from the validated JSON output; raw events aren't embedded.

The model assumes stable partner identifiers and does not infer missing stages. In production, confirm tracking coverage, event latency and identity stitching before interpreting a drop as customer behavior.
