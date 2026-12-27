"""Unit tests for health_chart.py. Run: python3 -m unittest project/tools/test_health_chart.py"""
import glob
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import health_chart  # noqa: E402

GOOD = '''flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S1[1. Availability Check] --> S2[2. Performance Check]
  S2 --> P2(["Details: VM performance health check"])
  click P2 "https://example.org" "x" _blank
  class P2 detail'''
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge', 'vsphere', 'object-types')


class HealthChartTest(unittest.TestCase):
    def test_good_chart(self):
        self.assertEqual(health_chart.problems(GOOD), [])

    def test_label_fails(self):
        self.assertTrue(health_chart.problems(GOOD.replace('S2 --> P2', 'S2 -->|performance| P2')))

    def test_other_label_forms_fail(self):
        for bad in ('S2 -- performance --> P2', 'S2 ==> P2', 'S2 == performance ==> P2', 'S2 -. performance .-> P2', 'S2 --- P2'):
            self.assertTrue(health_chart.problems(GOOD.replace('S2 --> P2', bad)), bad)

    def test_rectangle_link_box_fails(self):
        self.assertTrue(health_chart.problems(GOOD.replace('P2(["Details: VM performance health check"])', 'P2["Details: VM performance health check"]')))

    def test_chain_and_plain_steps_pass(self):
        self.assertEqual(health_chart.problems(GOOD + '\n  S3[3. x] --> S4[4. y] --> S5[5. z]'), [])

    def test_dotted_fails(self):
        self.assertTrue(health_chart.problems(GOOD.replace('S2 --> P2', 'S2 -.-> P2')))

    def test_arrow_out_of_a_link_box_fails(self):
        self.assertTrue(health_chart.problems(GOOD + '\n  P2 --> S1'))

    def test_box_outside_the_class_fails(self):
        self.assertTrue(health_chart.problems(GOOD.replace('class P2 detail', '')))

    def test_box_without_prefix_fails(self):
        self.assertTrue(health_chart.problems(GOOD.replace('Details: ', '')))

    def test_the_three_charts_pass(self):
        files = glob.glob(os.path.join(ROOT, '*', '*-health-check.md'))
        files = [f for f in files if not f.endswith('-performance-health-check.md')]
        self.assertEqual(len(files), 3)
        for f in files:
            chart = re.search(r'```mermaid\n(.*?)\n```', open(f).read(), re.S).group(1)
            self.assertEqual(health_chart.problems(chart), [], f)


if __name__ == '__main__':
    unittest.main()
