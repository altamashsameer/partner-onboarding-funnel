import unittest

from analyze import summarize
from dashboard import build
from generate_data import events


class DashboardTest(unittest.TestCase):
    def test_empty_input_renders_an_explanation(self):
        self.assertIn('No mature landing cohorts', build(summarize([])))

    def test_weighted_totals_and_clear_denominators(self):
        markup = build(summarize(events()))
        self.assertIn('29.3%', markup)
        self.assertIn('723 partners did not reach verification', markup)
        self.assertIn('35.0%', markup)
        self.assertEqual(markup.count('<details>'), 1)


if __name__ == '__main__':
    unittest.main()
