import unittest

from analyze import summarize
from generate_data import STAGES, events


def event(index, partner, stage, when, channel='direct'):
    return (str(index), partner, stage, f'2026-03-{when}+00:00', channel)


class FunnelTest(unittest.TestCase):
    def test_reproducible_generation_and_aggregate(self):
        self.assertEqual(events(), events())
        result = summarize(events())['cohorts']
        self.assertEqual(len(result), 24)
        self.assertEqual(sum(r['landing'] for r in result), 2124)

    def test_order_exact_replay_attribution_window_and_maturity(self):
        rows = [event(1, 'a', 'landing', '02T10:00:00'),
                event(2, 'a', 'signup', '02T14:00:00', 'paid'),
                event(3, 'a', 'verification', '02T12:00:00'),  # Too early.
                event(4, 'a', 'verification', '05T12:00:00'),
                event(5, 'a', 'activation', '09T10:00:00'),    # Exact 7-day edge.
                event(6, 'b', 'landing', '03T10:00:00'),
                event(7, 'b', 'signup', '10T10:00:01'),        # One second late.
                event(8, 'c', 'landing', '12T10:00:00')]       # Week not yet mature.
        row, = summarize([rows[0], *reversed(rows)], '2026-03-16T00:00:00+00:00')['cohorts']
        self.assertEqual((row['channel'], row['cohort_week']), ('direct', '2026-03-02'))
        self.assertEqual([row[s] for s in STAGES], [2, 1, 1, 1])

    def test_conflicting_replay_fails(self):
        rows = [event(1, 'a', 'landing', '02T10:00:00'),
                event(1, 'a', 'landing', '02T10:01:00')]
        with self.assertRaisesRegex(ValueError, 'conflicting payload'):
            summarize(rows)

    def test_empty_input_produces_no_rates(self):
        result = summarize([])
        self.assertEqual(result['cohorts'], [])


if __name__ == '__main__':
    unittest.main()
