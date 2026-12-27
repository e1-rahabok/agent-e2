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


FLOW_GOOD = '''flowchart TD
  classDef detail fill:#f4f4f4,stroke:#888,stroke-dasharray:4 3
  S21["2.1 Host busy"] -->|busy| S211["2.1.1 Share"]
  S21 -->|free| TP(["Details: Resource pool CPU slow"])
  click TP "https://example.org" "x" _blank
  class TP detail'''
KB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge')


class FlowChartTest(unittest.TestCase):
    """T-E2-100c: the rules of R-E2-100 for the chart of every performance flow."""

    def test_good_flow_chart(self):
        self.assertEqual(health_chart.flow_problems(FLOW_GOOD), [])

    def test_labels_are_allowed(self):
        self.assertEqual(health_chart.flow_problems(FLOW_GOOD.replace('-->|free|', '-- free -->')), [])

    def test_box_outside_the_class_fails(self):
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('class TP detail', '')))

    def test_box_without_prefix_fails(self):
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('Details: ', '')))

    def test_next_object_prefix_passes(self):
        self.assertEqual(health_chart.flow_problems(FLOW_GOOD.replace('Details: ', 'Next object: ')), [])

    def test_arrow_out_of_a_link_box_fails(self):
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD + '\n  TP --> S21'))

    def test_step_number_in_a_link_box_fails(self):
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('Details: Resource', 'Details: 2.2 Resource')))
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('Details: Resource', '2.2 Resource')))

    def test_two_arrows_of_one_step_with_one_label_fail(self):
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('-->|free|', '-->|busy|')))

    def test_same_label_on_two_steps_passes(self):
        self.assertEqual(health_chart.flow_problems(FLOW_GOOD + '\n  S211 -->|busy| TP'), [])

    def test_label_equal_to_a_box_text_fails(self):
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('-->|free|', '-->|Resource pool CPU slow|')))
        self.assertTrue(health_chart.flow_problems(FLOW_GOOD.replace('-->|free|', '-->|Share|')))

    def test_vm_cpu_slow_on_main_fails(self):
        """The chart of VM CPU slow as main had it before its fix (copied from the commit of PR 760): 13 hits."""
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures_vm_cpu_slow_chart.txt'), encoding='utf-8') as f:
            found = health_chart.flow_problems(f.read())
        self.assertEqual(len(found), 13)
        self.assertTrue(any('"busy"' in m for m in found))
        self.assertEqual(sum('is not in class detail' in m for m in found), 6)

    def test_every_arrow_form_with_a_text_label(self):
        """Two arrows of one step with one label fail in every form that writes a label."""
        for form in ('S21 -- busy --> S212', 'S21 == busy ==> S212', 'S21 -. busy .-> S212', 'S21 -- busy --- S212', 'S21 ==>|busy| S212', 'S21 -.->|busy| S212'):
            chart = FLOW_GOOD.replace('-->|free|', '-->|busy|') + '\n  ' + form
            self.assertTrue(any('busy' in m for m in health_chart.flow_problems(FLOW_GOOD.replace('S21 -->|free| TP', form.replace('S212', 'TP')).replace('-->|busy| S211', '-->|busy| S211'))), form)
            self.assertTrue(any('busy' in m for m in health_chart.flow_problems(chart)), form)

    def test_text_label_with_a_hyphen_or_a_bracket(self):
        chart = FLOW_GOOD.replace('-->|free|', '-- co-stop (high) -->')
        self.assertEqual(health_chart.flow_problems(chart), [])
        self.assertTrue(health_chart.flow_problems(chart.replace('co-stop (high)', 'Share')))

    def test_arrow_out_of_a_link_box_in_every_form(self):
        for form in ('TP -- x --> S21', 'TP ==> S21', 'TP -.-> S21', 'TP --- S21', 'TP -->|x| S21'):
            self.assertTrue(health_chart.flow_problems(FLOW_GOOD + '\n  ' + form), form)

    def test_box_text_ending_in_a_bracket_keeps_it(self):
        chart = FLOW_GOOD.replace('"2.1.1 Share"', '"2.1.1 Share (high)"').replace('-->|free|', '-->|Share (high)|')
        self.assertTrue(health_chart.flow_problems(chart))

    def test_a_step_that_always_opens_a_flow(self):
        chart = FLOW_GOOD + '\n  S22["2.2 Check the CPU of the host"] -->|always| LS22(["Details: ESXi CPU slow"])\n  click LS22 "https://example.org" "x" _blank\n  class LS22 detail'
        self.assertEqual(health_chart.flow_problems(chart), [])
        self.assertEqual(health_chart.flow_problems(chart.replace('-->|always|', '-->')).__len__(), 1)
        self.assertTrue(health_chart.flow_problems(chart.replace('-->|always|', '~~~')))

    def test_always_may_repeat_on_different_steps_but_not_on_one(self):
        base = FLOW_GOOD + '\n  click LA "https://example.org" "x" _blank\n  click LB "https://example.org" "x" _blank\n  class LA,LB detail'
        two = base + '\n  S22["2.2 a"] -->|always| LA(["Details: A"])\n  S23["2.3 b"] -->|always| LB(["Details: B"])'
        self.assertEqual(health_chart.flow_problems(two), [])
        same = base + '\n  S22["2.2 a"] -->|always| LA(["Details: A"])\n  S22 -->|always| LB(["Details: B"])'
        self.assertTrue(any('always' in m for m in health_chart.flow_problems(same)))

    def test_pending_list_matches_the_charts(self):
        """A chart that breaks a rule is in chart_rules_pending, and a clean one is not (the rules check says the same)."""
        import yaml
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'harness'))
        import flow_files
        import knowledge_loader
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules_check_values.yaml'), encoding='utf-8') as f:
            pending = set(yaml.safe_load(f).get('chart_rules_pending') or [])
        failing = set()
        for d in flow_files.flows(knowledge_loader.load()[0]):
            m = re.search(r'```mermaid\n(.*?)\n```', open(d.path, encoding='utf-8').read(), re.S)
            if m and health_chart.flow_problems(m.group(1)):
                failing.add(d.id)
        self.assertEqual(failing, pending)


if __name__ == '__main__':
    unittest.main()
