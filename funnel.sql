-- SQLite. Bind :as_of to an exclusive UTC observation cutoff.
-- Output: one row per complete-week landing cohort and first-touch channel.
WITH dedup AS (
    SELECT DISTINCT event_id, partner_id, event_name, CAST(strftime('%s', event_ts) AS INTEGER) AS ts, channel
    FROM raw_events
    WHERE CAST(strftime('%s', event_ts) AS INTEGER) < CAST(strftime('%s', :as_of) AS INTEGER)
), landings AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY partner_id ORDER BY ts, event_id) AS rn
    FROM dedup WHERE event_name = 'landing'
), cohort_entries AS (
    SELECT partner_id, channel, ts AS landed,
           date(ts, 'unixepoch', '-6 days', 'weekday 1') AS cohort_week
    FROM landings WHERE rn = 1
), mature AS (
    -- Keep whole cohorts only: the last instant of the week has seven days to convert.
    SELECT * FROM cohort_entries
    WHERE CAST(strftime('%s', cohort_week, '+14 days') AS INTEGER) <= CAST(strftime('%s', :as_of) AS INTEGER)
), signups AS (
    SELECT m.*, (
        SELECT MIN(e.ts) FROM dedup e WHERE e.partner_id = m.partner_id
        AND e.event_name = 'signup' AND e.ts >= m.landed AND e.ts <= m.landed + 604800
    ) AS signed_up FROM mature m
), verifications AS (
    SELECT s.*, (
        SELECT MIN(e.ts) FROM dedup e WHERE e.partner_id = s.partner_id
        AND e.event_name = 'verification' AND e.ts >= s.signed_up AND e.ts <= s.landed + 604800
    ) AS verified FROM signups s
), activations AS (
    SELECT v.*, (
        SELECT MIN(e.ts) FROM dedup e WHERE e.partner_id = v.partner_id
        AND e.event_name = 'activation' AND e.ts >= v.verified AND e.ts <= v.landed + 604800
    ) AS activated FROM verifications v
)
SELECT cohort_week, channel, COUNT(*) AS landing, COUNT(signed_up) AS signup,
       COUNT(verified) AS verification, COUNT(activated) AS activation
FROM activations
GROUP BY cohort_week, channel
ORDER BY cohort_week, channel;
