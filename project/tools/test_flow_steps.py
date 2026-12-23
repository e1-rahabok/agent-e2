"""Unit tests for the `steps` block lint. Run: python3 -m unittest project/tools/test_flow_steps.py"""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'harness'))
import flow_steps  # noqa: E402
import knowledge_loader  # noqa: E402
import rules_check  # noqa: E402

L1_META, _ = knowledge_loader.split(os.path.join(HERE, '..', '..', knowledge_loader.KNOWLEDGE_DIR, 'sp5-framework/performance/performance-level-1.md'))
CHART = """flowchart TD
  S1[1. CPU Ready high?] -->|yes| S2[2. Limit]
  S1 -->|no| E[Stop: not the cause]
  S2 --> S3[3. Host]
  S3 -.-> TE[ESXi CPU]
"""
TEXT = [('1', 'CPU Ready (VirtualMachine). High → step 2. Otherwise: stop.'),
        ('2', 'Limit (VirtualMachine). Read it. → step 3.'),
        ('3', 'Host (VirtualMachine). Busy → `esxi-flow`.')]
STEPS = [
    {'step': 1, 'kind': 'metric', 'object': 'VirtualMachine', 'metric': 'CPU Ready', 'test': 'row-1', 'then': {'high': 2, 'otherwise': 'end'}},
    {'step': 2, 'kind': 'setting', 'object': 'VirtualMachine', 'path': 'config.cpuAllocation.limit', 'expected': 'unlimited', 'then': {'any': 3}},
    {'step': 3, 'kind': 'handoff', 'flow': 'esxi-flow', 'relationship': 'vm-esxi'},
]
CTX = {
    'flows': {'vm-flow': {'object': ['VirtualMachine'], 'pillar': ['performance']}, 'esxi-flow': {'object': ['HostSystem'], 'pillar': ['performance']},
              'vm-flow-2': {'object': ['VirtualMachine'], 'pillar': ['performance']}},
    'level1': {'performance': L1_META},
    'rows': {'row-1'},
    'titles': {'CPU Ready'},
}
META = {'object': ['VirtualMachine'], 'pillar': ['performance'], 'steps': STEPS}


def run(steps=None, text=None, chart=CHART, meta=None, ctx=CTX):
    m = copy.deepcopy(meta or META)
    if steps is not None:
        m['steps'] = steps
    edges, boxes = rules_check.chart_edges(chart)
    return flow_steps.problems('vm-flow', m, text or TEXT, edges, boxes, ctx)


class FlowStepsTest(unittest.TestCase):
    def test_matching_flow_passes(self):
        self.assertEqual(run(), [])

    def test_solid_hand_off_arrow_passes(self):  # T-E2-067b: a hand-off drawn solid reads the same as a dotted one
        solid = CHART.replace('S3 -.-> TE', 'S3 --> TE')
        self.assertNotEqual(solid, CHART)
        self.assertEqual(run(chart=solid), [])
        self.assertEqual(rules_check.chart_edges(solid), rules_check.chart_edges(CHART))

    def test_no_block_is_not_checked(self):
        m = {k: v for k, v in META.items() if k != 'steps'}
        edges, boxes = rules_check.chart_edges(CHART)
        self.assertEqual(flow_steps.problems('vm-flow', m, TEXT, edges, boxes, CTX), [])

    def test_then_target_not_in_chart(self):  # T-E2-055a
        s = copy.deepcopy(STEPS)
        s[0]['then'] = {'high': 3, 'otherwise': 'end'}
        msgs = run(s)
        self.assertTrue(any('then` of step 1 goes to step 3, but the chart has no arrow 1 → 3' in m for m in msgs))
        self.assertTrue(any('chart has the arrow 1 → 2' in m for m in msgs))

    def test_then_target_not_in_text(self):
        text = [(TEXT[0][0], 'CPU Ready (VirtualMachine). High. Otherwise: stop.')] + TEXT[1:]
        self.assertTrue(any('numbered step 1 has no "→ step 2"' in m or 'then` of step 1 goes to step 2, but the numbered step' in m for m in run(text=text)))

    def test_text_arrow_not_in_then(self):
        s = copy.deepcopy(STEPS)
        s[1]['then'] = {}
        self.assertTrue(any('numbered step 2 says "→ step 3"' in m for m in run(s)))

    def test_step_without_entry_and_entry_without_step(self):
        msgs = run(STEPS[:2] + [{'step': 9, 'kind': 'log', 'file': 'vmware.log', 'object': 'VirtualMachine', 'keywords': ['x'], 'unlikely': True}])
        self.assertTrue(any('numbered step 3 has no entry' in m for m in msgs))
        self.assertTrue(any('entry 9 has no numbered step' in m for m in msgs))

    def test_metric_without_catalog_row(self):  # T-E2-056a
        s = copy.deepcopy(STEPS)
        del s[0]['test']
        self.assertTrue(any('step 1 (kind metric) lacks test' in m for m in run(s)))
        s[0]['test'] = 'no-such-row'
        self.assertTrue(any('no catalog row id' in m for m in run(s)))

    def test_metric_not_named_in_text(self):
        s = copy.deepcopy(STEPS)
        s[0]['metric'] = 'CPU Co-Stop'
        ctx = {**CTX, 'titles': {'CPU Co-Stop'}}
        self.assertTrue(any('numbered step does not name' in m for m in run(s, ctx=ctx)))

    def test_kind_fields(self):
        base = {'step': 2, 'object': 'VirtualMachine', 'then': {'any': 3}}
        for e, word in [({'kind': 'setting', 'path': 'p'}, 'expected or compare'), ({'kind': 'event', 'window': '1h'}, 'event_type or search'),
                        ({'kind': 'log', 'file': 'f', 'keywords': ['k']}, 'unlikely'), ({'kind': 'alarm'}, 'lacks alarm'),
                        ({'kind': 'known-bug', 'terms': 't'}, 'lacks source'), ({'kind': 'nonsense'}, 'has kind')]:
            s = [STEPS[0], {**base, **e}, STEPS[2]]
            self.assertTrue(any(word in m for m in run(s)), (e, run(s)))

    def test_handoff_without_relationship(self):  # T-E2-057a
        s = copy.deepcopy(STEPS)
        del s[2]['relationship']
        self.assertTrue(any('names no relationship' in m for m in run(s)))

    def test_handoff_unknown_relationship(self):
        s = copy.deepcopy(STEPS)
        s[2]['relationship'] = 'vm-cluster'
        self.assertTrue(any('vm-cluster, which the Level 1 file' in m for m in run(s)))

    def test_handoff_relationship_runs_the_other_way(self):
        s = copy.deepcopy(STEPS)
        s[2]['relationship'] = 'esxi-vm'
        self.assertTrue(any('esxi-vm starts at HostSystem' in m for m in run(s)))

    def test_same_object_handoff_needs_no_relationship(self):
        text = TEXT[:2] + [('3', 'Host. Busy → `vm-flow-2`.')]
        s = copy.deepcopy(STEPS)
        s[2] = {'step': 3, 'kind': 'handoff', 'flow': 'vm-flow-2'}
        self.assertEqual(run(s, text=text), [])

    def test_handoff_in_text_without_record(self):
        s = copy.deepcopy(STEPS)
        s[2] = {'step': 3, 'kind': 'known-bug', 'terms': 't', 'source': 'KB'}
        self.assertTrue(any('has no hand-off record' in m for m in run(s)))

    def test_handoffs_on_a_check_step(self):
        s = copy.deepcopy(STEPS)
        s[2] = {'step': 3, 'kind': 'setting', 'object': 'VirtualMachine', 'path': 'p', 'compare': 'peers', 'handoffs': [{'flow': 'esxi-flow', 'relationship': 'vm-esxi'}]}
        self.assertEqual(run(s), [])

    def test_catalog_rows(self):
        rows = flow_steps.catalog_rows([[{'id': 'a'}, {'object': 'VirtualMachine', 'key': 'CPU Ready'}]])
        self.assertEqual(rows, {'a', 'VirtualMachine/CPU Ready'})


PHASED = [
    {'step': 1, 'phase': 'problem', 'kind': 'metric', 'object': 'VirtualMachine', 'metric': 'CPU Ready', 'test': 'row-1', 'then': {'done': 3}},
    {'step': 2, 'phase': 'problem', 'kind': 'metric', 'object': 'VirtualMachine', 'metric': 'CPU Ready', 'test': 'row-1', 'then': {'done': 3}},
    {'step': 3, 'phase': 'cause', 'kind': 'alarm', 'alarm': 'any', 'object': 'VirtualMachine', 'then': {'any': 4}},
    {'step': 4, 'phase': 'closing', 'kind': 'event', 'object': 'VirtualMachine', 'window': 'w', 'search': 'x', 'then': {'any': 5}},
    {'step': 5, 'phase': 'closing', 'kind': 'log', 'file': 'f', 'object': 'VirtualMachine', 'keywords': 'k', 'unlikely': True, 'then': {'any': 6}},
    {'step': 6, 'phase': 'closing', 'kind': 'known-bug', 'terms': 't', 'source': 's', 'then': {'none': 'end'}},
]
PHASED_CHART = """flowchart TD
  S1[1. CPU Ready A] & S2[2. CPU Ready B] --> S3[3. Alerts]
  S3 --> S4[4. Events]
  S4 --> S5[5. Log]
  S5 --> S6[6. Known bug]
"""
PHASED_TEXT = [('1', 'CPU Ready (VirtualMachine). → step 3.'), ('2', 'CPU Ready (VirtualMachine). → step 3.'), ('3', 'Alerts. → step 4.'),
               ('4', 'Events. → step 5.'), ('5', 'Log. → step 6.'), ('6', 'Known bug.')]


class PhaseTest(unittest.TestCase):  # T-E2-060a
    def run_phased(self, steps):
        return run(steps, text=PHASED_TEXT, chart=PHASED_CHART)

    def test_phased_flow_passes(self):
        self.assertEqual(self.run_phased(copy.deepcopy(PHASED)), [])

    def test_problem_step_must_be_metric(self):
        s = copy.deepcopy(PHASED)
        s[1].update({'kind': 'event', 'search': 'x', 'object': 'VirtualMachine', 'window': 'w'})
        self.assertTrue(any('problem phase' in m for m in self.run_phased(s)))

    def test_problem_step_may_be_a_handoff_to_a_technology_flow(self):  # R-E2-061
        s = copy.deepcopy(PHASED)
        s[1] = {'step': 2, 'phase': 'problem', 'kind': 'handoff', 'flow': 'esxi-flow', 'relationship': 'vm-esxi', 'then': {'done': 3}}
        text = list(PHASED_TEXT)
        text[1] = ('2', 'CPU slow. Open the flow → `esxi-flow`. → step 3.')
        self.assertEqual(run(s, text=text, chart=PHASED_CHART), [])

    def test_setting_in_problem_phase_needs_an_entry_phase(self):  # author's ruling of 2026-12-23
        s = copy.deepcopy(PHASED)
        s[1] = {'step': 2, 'phase': 'problem', 'kind': 'setting', 'object': 'VirtualMachine', 'path': 'p', 'compare': 'c', 'then': {'done': 3}}
        self.assertTrue(any('problem phase' in m for m in self.run_phased(s)))

    def test_entry_phase_takes_only_metric_handoff_or_alarm(self):
        s = copy.deepcopy(PHASED)
        s[0]['phase'] = 'entry'
        s[0].update({'kind': 'event', 'search': 'x', 'window': 'w'})
        self.assertTrue(any('entry phase' in m for m in self.run_phased(s)))

    def test_entry_flow_closes_with_known_bug_then_unknown(self):  # author's ruling of 2026-12-23
        s = copy.deepcopy(PHASED)
        for e in s[:2]:
            e['phase'] = 'entry'
        s[0].update({'kind': 'alarm', 'alarm': 'any', 'then': {'any': 2}})
        s[0].pop('metric'); s[0].pop('test')
        self.assertTrue(any('four closing steps' in m for m in self.run_phased(s)))

    def test_cause_before_problem_fails(self):
        s = copy.deepcopy(PHASED)
        s[0]['phase'] = 'cause'
        self.assertTrue(any('problem, then cause' in m for m in self.run_phased(s)))

    def test_first_cause_must_be_alarm(self):
        s = copy.deepcopy(PHASED)
        s[2].update({'kind': 'setting', 'path': 'p', 'expected': 'e'})
        self.assertTrue(any('active alerts' in m for m in self.run_phased(s)))

    def test_closing_order(self):
        s = copy.deepcopy(PHASED)
        s[4]['kind'], s[5]['kind'] = 'known-bug', 'log'
        self.assertTrue(any('known-bug search' in m or 'log search' in m for m in self.run_phased(s)))

    def test_phase_on_some_entries_only(self):
        s = copy.deepcopy(PHASED)
        del s[0]['phase']
        self.assertTrue(any('phase "None"' in m for m in self.run_phased(s)))


if __name__ == '__main__':
    unittest.main()
