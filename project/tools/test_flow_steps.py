"""Unit tests for the `steps` block lint. Run: python3 -m unittest project/tools/test_flow_steps.py"""
import re
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'harness'))
import flow_executor  # noqa: E402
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

    def test_siblings_kind(self):  # R-E2-103
        step = {'step': 3, 'kind': 'siblings', 'object': 'VirtualMachine', 'counters': ['CPU Ready'], 'siblings': ['HostSystem'],
                'handoffs': [{'flow': 'esxi-flow', 'relationship': 'vm-esxi'}]}
        self.assertEqual(run(steps=STEPS[:2] + [step]), [])
        for field in ('counters', 'siblings', 'handoffs'):
            self.assertIn(f'steps: step 3 (kind siblings) lacks {field}', run(steps=STEPS[:2] + [{k: v for k, v in step.items() if k != field}]))

    def test_catalog_rows(self):
        rows = flow_steps.catalog_rows([[{'id': 'a'}, {'object': 'VirtualMachine', 'key': 'CPU Ready'}]])
        self.assertEqual(rows, {'a', 'VirtualMachine/CPU Ready'})


PHASED = [
    {'step': 1, 'phase': 'entry', 'kind': 'alarm', 'alarm': 'any', 'object': 'VirtualMachine', 'then': {'a': 2, 'b': 3}},
    {'step': 2, 'phase': 'problem', 'kind': 'metric', 'object': 'VirtualMachine', 'metric': 'CPU Ready', 'test': 'row-1', 'then': {'done': 4}},
    {'step': 3, 'phase': 'problem', 'kind': 'metric', 'object': 'VirtualMachine', 'metric': 'CPU Ready', 'test': 'row-1', 'then': {'done': 4}},
    {'step': 4, 'phase': 'cause', 'kind': 'setting', 'object': 'VirtualMachine', 'path': 'p', 'expected': 'e', 'then': {'any': 5}},
    {'step': 5, 'phase': 'closing', 'kind': 'event', 'object': 'VirtualMachine', 'window': 'w', 'search': 'x', 'then': {'any': 6}},
    {'step': 6, 'phase': 'closing', 'kind': 'log', 'file': 'f', 'object': 'VirtualMachine', 'keywords': 'k', 'unlikely': True, 'then': {'any': 7}},
    {'step': 7, 'phase': 'closing', 'kind': 'known-bug', 'terms': 't', 'source': 's', 'then': {'none': 'end'}},
]
PHASED_CHART = """flowchart TD
  S1[1. Alerts] --> S2[2. CPU Ready A]
  S1 --> S3[3. CPU Ready B]
  S2 & S3 --> S4[4. Setting]
  S4 --> S5[5. Events]
  S5 --> S6[6. Log]
  S6 --> S7[7. Known bug]
"""
PHASED_TEXT = [('1', 'Alerts. → step 2 and → step 3.'), ('2', 'CPU Ready (VirtualMachine). → step 4.'), ('3', 'CPU Ready (VirtualMachine). → step 4.'),
               ('4', 'Setting. → step 5.'), ('5', 'Events. → step 6.'), ('6', 'Log. → step 7.'), ('7', 'Known bug.')]


class PhaseTest(unittest.TestCase):  # T-E2-059b, T-E2-060a
    def run_phased(self, steps):
        return run(steps, text=PHASED_TEXT, chart=PHASED_CHART)

    def fails_with(self, steps, words):
        msgs = self.run_phased(steps)
        self.assertTrue(any(words in m for m in msgs), msgs)

    def test_phased_flow_passes(self):
        self.assertEqual(self.run_phased(copy.deepcopy(PHASED)), [])

    def test_step_1_must_be_the_alerts(self):
        s = copy.deepcopy(PHASED)
        s[0].update({'kind': 'metric', 'metric': 'CPU Ready', 'test': 'row-1'})
        self.fails_with(s, 'step 1 reads the active alerts')

    def test_metrics_before_the_alerts_fail(self):  # the order the seven flows had
        s = [dict(PHASED[1], step=1, then={'done': 3}), dict(PHASED[2], step=2, then={'done': 3}),
             dict(PHASED[0], step=3, phase='cause', then={'any': 4})] + copy.deepcopy(PHASED[3:])
        self.fails_with(s, 'step 1 reads the active alerts')

    def test_alerts_lead_to_every_problem_step(self):
        s = copy.deepcopy(PHASED)
        s[0]['then'] = {'a': 2}
        self.fails_with(s, 'lead to every problem step')

    def test_problem_steps_lead_to_one_next_step(self):
        s = copy.deepcopy(PHASED)
        s[1]['then'] = {'done': 5}
        self.fails_with(s, 'the same next step')

    def test_problem_step_must_be_metric(self):
        s = copy.deepcopy(PHASED)
        s[2].update({'kind': 'event', 'search': 'x', 'object': 'VirtualMachine', 'window': 'w'})
        self.fails_with(s, 'problem phase')

    def test_problem_step_may_be_a_handoff_to_a_technology_flow(self):  # R-E2-061
        s = copy.deepcopy(PHASED)
        s[2] = {'step': 3, 'phase': 'problem', 'kind': 'handoff', 'flow': 'esxi-flow', 'relationship': 'vm-esxi', 'then': {'done': 4}}
        text = list(PHASED_TEXT)
        text[2] = ('3', 'CPU slow. Open the flow → `esxi-flow`. → step 4.')
        self.assertEqual(run(s, text=text, chart=PHASED_CHART), [])

    def test_setting_in_problem_phase_fails_in_every_flow(self):  # T-E2-066a, T-E2-105a
        s = copy.deepcopy(PHASED)
        s[2] = {'step': 3, 'phase': 'problem', 'kind': 'setting', 'object': 'VirtualMachine', 'path': 'p', 'compare': 'c', 'then': {'done': 4}}
        self.fails_with(s, 'problem phase')
        self.assertTrue(any('problem phase' in m for m in flow_steps.phase_problems(flow_steps.VM_SLOW, s)))  # the settings of VM slow are its cause phase (R-E2-105)

    def test_entry_phase_holds_only_the_alerts(self):
        s = copy.deepcopy(PHASED)
        s[1]['phase'] = 'entry'
        self.fails_with(s, 'entry phase')
        s[1]['kind'] = 'handoff'
        self.assertFalse(any('entry phase' in m for m in flow_steps.phase_problems(flow_steps.VM_SLOW, s)))  # the Guest OS step of VM slow

    def test_entry_phase_of_vm_slow_takes_no_event(self):
        s = copy.deepcopy(PHASED)
        s[1].update({'phase': 'entry', 'kind': 'event'})
        self.assertTrue(any('entry phase' in m for m in flow_steps.phase_problems(flow_steps.VM_SLOW, s)))

    def test_vm_slow_closes_with_the_known_then_the_unknown(self):  # R-E2-066
        s = copy.deepcopy(PHASED)
        self.assertTrue(any('three closing steps' in m for m in flow_steps.phase_problems(flow_steps.VM_SLOW, s)))
        s[4:] = [{'step': n, 'phase': 'closing', 'kind': k} for n, k in enumerate(('known-bug', 'log', 'unknown'), 5)]
        self.assertEqual(flow_steps.phase_problems(flow_steps.VM_SLOW, s), [])
        self.assertTrue(flow_steps.phase_problems('vm-flow', s))

    def test_cause_before_problem_fails(self):
        s = copy.deepcopy(PHASED)
        s[1]['phase'] = 'cause'
        self.fails_with(s, 'problem, then cause')

    def test_closing_order(self):
        s = copy.deepcopy(PHASED)
        s[5]['kind'], s[6]['kind'] = 'known-bug', 'log'
        self.fails_with(s, 'the last step (7) is the known-bug search')
        self.fails_with(s, 'the step before the last (6) is the log search')

    def test_phase_on_some_entries_only(self):
        s = copy.deepcopy(PHASED)
        del s[1]['phase']
        self.fails_with(s, 'phase "None"')


class VmSlowEntryTest(unittest.TestCase):  # T-E2-066c
    WINDOWS, LINUX = 'guest-os/system/troubleshooting/ms-windows-slow', 'guest-os/system/troubleshooting/linux-os-slow'

    def setUp(self):
        self.steps = [
            {'step': 1, 'phase': 'entry', 'kind': 'alarm', 'then': {'guest-os': 2, 'vm': 3}},
            {'step': 2, 'phase': 'entry', 'kind': 'handoff', 'flow': self.WINDOWS, 'handoffs': [{'flow': self.LINUX}], 'then': {'result': 'end'}},
            {'step': 3, 'phase': 'problem', 'kind': 'metric', 'then': {'cpu': 4, 'tools': 5}},
            {'step': 4, 'phase': 'problem', 'kind': 'handoff', 'flow': 'vm-cpu-slow', 'then': {'done': 6}},
            {'step': 5, 'phase': 'cause', 'kind': 'setting', 'then': {'done': 6}},
            {'step': 6, 'phase': 'closing', 'kind': 'known-bug', 'then': {'otherwise': 'end'}},
        ]

    def fails_with(self, words):
        found = flow_steps.vm_slow_entry_problems(flow_steps.VM_SLOW, self.steps)
        self.assertTrue(any(words in m for m in found), found)

    def test_guest_os_step_that_opens_the_two_flows_passes(self):
        self.assertEqual(flow_steps.vm_slow_entry_problems(flow_steps.VM_SLOW, self.steps), [])

    def test_guest_os_step_leads_to_no_step(self):
        for step in (4, 5, 6):
            self.steps[1]['then'] = {'result': 'end', 'other': step}
            self.fails_with(f'leads to step {step}')

    def test_guest_os_step_opens_no_third_flow(self):
        self.steps[1]['handoffs'].append({'flow': 'vm-cpu-slow'})
        self.fails_with('no other')

    def test_guest_os_step_opens_both_flows(self):
        self.steps[1]['handoffs'] = []
        self.fails_with('the Windows and the Linux flow')

    def test_guest_os_step_is_present(self):
        del self.steps[1]
        self.fails_with('one Guest OS step')

    def test_vm_performance_is_present(self):
        del self.steps[2]
        self.fails_with('VM Performance (%) as a metric step of its problem phase')

    def test_other_flows_are_not_checked(self):
        self.steps[1]['then'] = {'cpu': 4}
        self.assertEqual(flow_steps.vm_slow_entry_problems('vm-flow', self.steps), [])

    def test_the_check_runs_in_the_lint(self):  # problems() calls it, so rules_check.py fails too
        self.steps[1]['then'] = {'cpu': 4}
        ctx = {'flows': {}, 'level1': {}, 'rows': set(), 'titles': set()}
        found = flow_steps.problems(flow_steps.VM_SLOW, {'steps': self.steps}, [], set(), set(), ctx)
        self.assertTrue(any('separate realm' in m for m in found), found)


class VmSlowChartTest(unittest.TestCase):  # T-E2-066c: the two arrows of the Guest OS box
    CLICK = '  click {} "https://github.com/e1-rahabok/agent-e2/blob/main/ai-knowledge/{}.md" "x" _blank\n'
    CHART = ('flowchart TD\n  S1[1. Active alerts] --> S2\n  S2[2. Guest OS flows]\n  S2 --> H5[Windows is slow]\n  S2 --> H6[Linux is slow]\n'
             + CLICK.format('H5', VmSlowEntryTest.WINDOWS) + CLICK.format('H6', VmSlowEntryTest.LINUX))
    STEPS = [{'step': 1, 'phase': 'entry', 'kind': 'alarm'}, {'step': 2, 'phase': 'entry', 'kind': 'handoff'}]

    def check(self, chart):
        return flow_steps.vm_slow_chart_problems(flow_steps.VM_SLOW, self.STEPS, chart)

    def without(self, *lines):
        chart = self.CHART
        for line in lines:
            self.assertIn(line, chart)
            chart = chart.replace(line, line.replace('S2 --> ', ''))  # the box stays, the arrow goes
        return chart

    def test_two_arrows_pass(self):
        self.assertEqual(self.check(self.CHART), [])

    def test_missing_windows_arrow_fails(self):
        self.assertTrue(any('ms-windows-slow' in m for m in self.check(self.without('S2 --> H5[Windows is slow]'))))

    def test_missing_linux_arrow_fails(self):
        self.assertTrue(any('linux-os-slow' in m for m in self.check(self.without('S2 --> H6[Linux is slow]'))))

    def test_both_arrows_missing_fails(self):
        self.assertEqual(len(self.check(self.without('S2 --> H5[Windows is slow]', 'S2 --> H6[Linux is slow]'))), 2)

    def test_third_arrow_fails(self):
        self.assertTrue(self.check(self.CHART + '  S2 --> S4[4. CPU slow]\n'))
        self.assertTrue(self.check(self.CHART + '  S2 --> X[Application]\n'))

    def test_swapped_flow_fails(self):
        self.assertTrue(self.check(self.CHART.replace('linux-os-slow', 'ms-windows-slow')))

    def test_other_flows_are_not_checked(self):
        self.assertEqual(flow_steps.vm_slow_chart_problems('vm-flow', self.STEPS, 'flowchart TD\n'), [])


class VmSlowDottedChartTest(VmSlowChartTest):  # the same cases in the dotted form (R-E2-081)
    CHART = ('flowchart TD\n  subgraph Entry["1. Alerts"]\n    S11["1.1 Active alerts"]\n  end\n  subgraph Overall["2. Guest OS and score"]\n'
             '    S21["2.1 Guest OS flows"]\n  end\n  S2 --> H5[Windows is slow]\n  S2 --> H6[Linux is slow]\n').replace('S2 -->', 'S21 -->') + (
             VmSlowChartTest.CLICK.format('H5', VmSlowEntryTest.WINDOWS) + VmSlowChartTest.CLICK.format('H6', VmSlowEntryTest.LINUX))
    STEPS = [{'step': '1.1', 'phase': 'entry', 'kind': 'alarm'}, {'step': '2.1', 'phase': 'entry', 'kind': 'handoff'}]

    def without(self, *lines):
        chart = self.CHART
        for line in lines:
            line = line.replace('S2 -->', 'S21 -->')
            self.assertIn(line, chart)
            chart = chart.replace(line, line.replace('S21 --> ', ''))
        return chart

    def test_third_arrow_fails(self):
        self.assertTrue(self.check(self.CHART + '  S21 -->|bad| S31["3.1 CPU slow"]\n'))
        self.assertTrue(self.check(self.CHART + '  S21 -->|bad| X[Application]\n'))


class GuestOsReopenTest(unittest.TestCase):  # T-E2-066c: the Windows and the Linux flow do not start VM slow again
    OPEN = f'Verdict.\n   - Open the VM flow → [`{flow_steps.VM_SLOW}`](x.md).'

    def test_open_without_the_line_fails(self):
        for flow in flow_steps.GUEST_OS_FLOWS:
            self.assertTrue(flow_steps.guest_os_reopen_problems(flow, [('7', self.OPEN)]))

    def test_open_with_the_line_passes(self):
        text = f'{self.OPEN}\n   - {flow_steps.NOT_AGAIN}: it already runs.'
        self.assertEqual(flow_steps.guest_os_reopen_problems(VmSlowEntryTest.LINUX, [('7', text)]), [])

    def test_other_flows_are_not_checked(self):
        self.assertEqual(flow_steps.guest_os_reopen_problems('vm-folder-slow', [('7', self.OPEN)]), [])


def real_steps(flow_id):
    meta, _ = knowledge_loader.split(os.path.join(HERE, '..', '..', knowledge_loader.KNOWLEDGE_DIR, flow_id + '.md'))
    return meta['steps']


def settings_missing(steps, vm):
    """R-E2-071: what the VM slow (vm=True) or the Cluster is slow flow lacks of the EVC, Fault Tolerance and disk extension checks."""
    def has(phase, kind, field, word):
        return any(e.get('phase') == phase and e.get('kind') == kind and word in str(e.get(field)) for e in steps)
    if not vm:
        return [] if has('cause', 'setting', 'path', 'EVCModeKey') else ['EVC']
    checks = {'no EVC': not any('EVC' in str(e.get('path')) for e in steps), 'Fault Tolerance': has('cause', 'setting', 'path', 'faultToleranceState'),
              'disk extension': has('cause', 'event', 'search', 'disk extension')}
    return [k for k, ok in checks.items() if not ok]


def numa_problems(vm_steps, technology_texts):
    """R-E2-066, T-E2-066e: NUMA is read once, in VM slow. vm_steps: {number: text}; technology_texts: {flow id: {number: text}}."""
    names = {n: t.split('(')[0] for n, t in vm_steps.items()}
    at = [n for n, name in names.items() if re.search(r'\bNUMA\b', name) and re.fullmatch(r'5\.\d+', n)]
    if len(at) != 1:
        return [f'VM slow needs one NUMA step in section 5: {at}']
    out = [f'VM slow has no follow-up "{word}"' for word in ('NUMA migration', 'Virtual NUMA layout')
           if not any(n.startswith(at[0] + '.') and word in name for n, name in names.items())]
    for flow, steps in technology_texts.items():
        if any(re.search(r'\bNUMA\b', t.split('(')[0]) for n, t in steps.items() if n != 'text'):
            out.append(f'{flow} has a NUMA step')
        if not re.search(rf'step {re.escape(at[0])} of [^.]*vm-slow', steps['text']):
            out.append(f'{flow} does not name the NUMA step of VM slow')
    return out


class NumaStepTest(unittest.TestCase):  # T-E2-066e
    @classmethod
    def setUpClass(cls):
        docs, _ = knowledge_loader.load()
        cls.vm = dict(flow_executor.steps_of(docs['vsphere/object-types/vm/vm-slow']))
        ids = ('vsphere/technology/cpu/troubleshooting/vm-cpu-slow', 'vsphere/technology/memory/vm-memory-slow')
        cls.tech = {i: {**dict(flow_executor.steps_of(docs[i])), 'text': docs[i].body} for i in ids}

    def test_the_real_flows_pass(self):
        self.assertEqual(numa_problems(self.vm, self.tech), [])

    def test_a_missing_step_or_follow_up_fails(self):
        self.assertTrue(numa_problems({n: t for n, t in self.vm.items() if n != '5.3'}, self.tech))
        self.assertTrue(numa_problems({n: t for n, t in self.vm.items() if n != '5.3.2'}, self.tech))

    def test_a_numa_step_or_no_pointer_in_a_technology_flow_fails(self):
        for i, steps in self.tech.items():
            self.assertTrue(numa_problems(self.vm, {i: {**steps, '3.9': 'VM size and NUMA (VirtualMachine).'}}))
            self.assertTrue(numa_problems(self.vm, {i: {**steps, 'text': steps['text'].replace('step 5.3 of', 'a step of')}}))


class PerformanceHealthCheckTest(unittest.TestCase):  # T-E2-086a, T-E2-086b
    HEALTH = 'vsphere/object-types/vm/vm-performance-health-check'
    CPU = 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow'

    @classmethod
    def setUpClass(cls):
        docs, _ = knowledge_loader.load()
        cls.flows = {i: d.meta for i, d in docs.items()}
        cls.phases = {i: [f'{n}. {name}' for n, name, _ in flow_executor.phases_of(docs[i])] for i in flow_executor.flow_ids(docs)}
        cls.text = dict(flow_executor.steps_of(docs[cls.HEALTH]))

    def messages(self, change=None, flows=None, dotted=True):
        meta = copy.deepcopy(self.flows[self.HEALTH])
        if change:
            meta['steps'] = change(meta['steps']) or meta['steps']
        ctx = {'flows': flows or self.flows, 'phases': self.phases}
        out = flow_steps.health_problems(self.HEALTH, meta, meta['steps'], dotted, ctx)
        for e in meta['steps']:
            if e.get('kind') == 'flow-phase':
                out += flow_steps.flow_phase_problems(e['step'], e, self.text.get(e['step'], ''), ctx)
        return out

    def fails_with(self, words, change=None, **kw):
        msgs = self.messages(change, **kw)
        self.assertTrue(any(words in m for m in msgs), msgs)

    @staticmethod
    def entry(steps, number):
        return next(e for e in steps if e['step'] == number)

    def test_the_real_flow_passes(self):
        self.assertEqual(self.messages(), [])

    def test_a_missing_phase_fails(self):
        self.fails_with('phase 2 of a performance health check is "early-sign"; it has no step', lambda s: [e for e in s if e['phase'] != 'early-sign'])

    def test_phases_out_of_order_fail(self):
        self.fails_with('the phases must run', lambda s: [e for e in s if e['phase'] != 'early-sign'] + [e for e in s if e['phase'] == 'early-sign'])

    def test_an_unknown_phase_fails(self):
        self.fails_with('has phase "cause"', lambda s: self.entry(s, '3.1').update(phase='cause'))

    def test_the_first_step_is_the_alerts(self):
        self.fails_with('the first step reads the active alerts', lambda s: s[1:])

    def test_a_first_phase_step_that_opens_another_flow_fails(self):
        self.fails_with('step 1.3 opens', lambda s: self.entry(s, '1.3').update(handoffs=[{'flow': self.CPU}]))

    def test_a_first_phase_step_that_opens_no_flow_fails(self):
        self.fails_with('step 1.2 opens no flow', lambda s: self.entry(s, '1.2').pop('handoffs') and None)

    def test_a_left_out_technology_flow_fails(self):
        self.fails_with(f'opens {self.CPU}, and no step of phase 1 reads', lambda s: [e for e in s if e['step'] != '1.3'])

    def test_a_wrong_kind_in_a_later_phase_fails(self):
        for number, kind in (('2.1', 'event'), ('3.1', 'metric'), ('4.1', 'setting')):
            self.fails_with(f'step {number} is in phase', lambda s, n=number, k=kind: self.entry(s, n).update(kind=k))

    def test_a_later_phase_that_opens_a_flow_fails(self):
        self.fails_with('only the steps that rule out a problem open a flow', lambda s: self.entry(s, '3.1').update(handoffs=[{'flow': flow_steps.VM_SLOW}]))

    def test_the_last_step_is_the_known_bug(self):
        self.fails_with('the last step is the known-bug search', lambda s: s[:-1])

    def test_the_last_phase_reads_tasks_events_and_logs(self):
        for number in ('4.1', '4.2'):
            self.fails_with('one step for the vCenter tasks and one for the vCenter events', lambda s, n=number: [e for e in s if e['step'] != n])
        self.fails_with('one step for the vCenter tasks and one for the vCenter events', lambda s: self.entry(s, '4.2').update(search=self.entry(s, '4.1')['search']))
        self.fails_with('no step for the logs', lambda s: [e for e in s if e['step'] != '4.3'])
        self.fails_with('the tasks and events, then the logs', lambda s: s[:-4] + [s[-2], s[-4], s[-3], s[-1]])

    def test_the_two_flows_name_each_other(self):
        flows = copy.deepcopy(self.flows)
        flows[flow_steps.VM_SLOW]['related'].remove(self.HEALTH)
        self.fails_with(f'the metadata of {flow_steps.VM_SLOW} does not name', flows=flows)

    def test_the_numbered_form_fails(self):
        self.fails_with('has the dotted form', dotted=False)

    def test_no_steps_data_fails(self):
        self.assertTrue(flow_steps.problems(self.HEALTH, {}, [], set(), set(), CTX))

    def test_a_phase_that_does_not_exist_fails(self):
        self.fails_with('reads phase "1. Alerts"', lambda s: self.entry(s, '1.3').update(flow_phase='1. Alerts'))

    def test_a_later_phase_of_a_technology_flow_fails(self):
        self.fails_with('reads the first phase only', lambda s: self.entry(s, '1.3').update(flow_phase='2. Cause'))

    def test_a_flow_that_does_not_exist_fails(self):
        self.fails_with('which is no flow', lambda s: self.entry(s, '1.3').update(flow='vsphere/technology/cpu/vm-cpu-gone'))

    def test_the_text_names_the_flow(self):
        self.assertTrue(flow_steps.flow_phase_problems('1.3', {'flow': self.CPU, 'flow_phase': '1. Problem'}, 'CPU problem', {'flows': self.flows, 'phases': self.phases}))

    def test_objects_without_a_health_check_are_listed(self):  # R-E2-088
        missing = flow_steps.without_health_check(self.flows)
        self.assertEqual(missing, [])
        without = {i: m for i, m in self.flows.items() if i != self.HEALTH}
        self.assertEqual(flow_steps.without_health_check(without), sorted(missing + [flow_steps.VM_SLOW]))


class EvcFaultToleranceDiskExtensionTest(unittest.TestCase):  # T-E2-071a
    CLUSTER_SLOW = 'vsphere/object-types/cluster/cluster-slow'

    def test_real_flows_hold_the_checks(self):
        self.assertEqual(settings_missing(real_steps(flow_steps.VM_SLOW), True), [])
        self.assertEqual(settings_missing(real_steps(self.CLUSTER_SLOW), False), [])

    def test_a_removed_check_is_named(self):
        steps = real_steps(flow_steps.VM_SLOW)
        self.assertEqual(settings_missing([e for e in steps if 'faultToleranceState' not in str(e.get('path'))], True), ['Fault Tolerance'])
        evc = next(e for e in real_steps(self.CLUSTER_SLOW) if 'EVCModeKey' in str(e.get('path')))
        self.assertEqual(settings_missing(steps + [dict(evc, phase='problem')], True), ['no EVC'])
        event = copy.deepcopy(steps)
        for e in event:
            if e.get('search'):
                e['search'] = e['search'].replace('disk extension, ', '')
        self.assertEqual(settings_missing(event, True), ['disk extension'])
        cluster = [e for e in real_steps(self.CLUSTER_SLOW) if 'EVCModeKey' not in str(e.get('path'))]
        self.assertEqual(settings_missing(cluster, False), ['EVC'])

class SectionOrderTest(unittest.TestCase):  # T-E2-105a
    VM = 'vsphere/object-types/vm/vm-slow'
    HOST = 'vsphere/object-types/esxi/esxi-slow'
    POOL = 'vsphere/object-types/resource-pool/resource-pool-slow'
    SWITCH = 'vsphere/object-types/distributed-switch/distributed-switch-slow'
    DATASTORE = 'vsphere/object-types/datastore/datastore-slow'
    PORT_GROUP = 'vsphere/object-types/distributed-port-group/port-group-slow'
    FOLDER = 'vsphere/object-types/vm-folder/vm-folder-slow'
    VM_SECTIONS = ['Alerts', 'Guest OS', 'Performance (%)', 'Metrics', 'Configuration', 'Events, logs and known bugs']
    HOST_SECTIONS = ['Alerts', 'Performance (%)', 'Metrics', 'Scope', 'Configuration', 'Events, logs and known bugs']

    @staticmethod
    def phases(names, numbers=None):
        return [(str(n), name, '') for n, name in zip(numbers or range(1, len(names) + 1), names)]

    def check(self, flow, names, numbers=None):
        return flow_steps.section_problems(flow, self.phases(names, numbers))

    def test_the_sections_of_each_object_pass(self):
        self.assertEqual(self.check(self.VM, self.VM_SECTIONS), [])
        self.assertEqual(self.check(self.HOST, self.HOST_SECTIONS), [])
        self.assertEqual(self.check(self.SWITCH, ['Alerts', 'Metrics', 'Configuration', 'Events, logs and known bugs']), [])
        self.assertEqual(self.check(self.FOLDER, ['Alerts', 'Performance (%)', 'Scope', 'Events, logs and known bugs']), [])

    def test_a_resource_pool_a_datastore_a_port_group_and_a_switch_have_no_performance_section(self):
        names = [n for n in self.HOST_SECTIONS if n != 'Performance (%)']
        self.assertEqual(self.check(self.POOL, names), [])
        self.assertEqual(self.check(self.DATASTORE, names), [])
        self.assertEqual(self.check(self.PORT_GROUP, names), [])
        self.assertEqual(self.check(self.SWITCH, ['Alerts', 'Metrics', 'Configuration', 'Events, logs and known bugs']), [])
        self.assertTrue(any('has a section "Performance (%)"' in m for m in self.check(self.HOST, names)))
        for flow in (self.POOL, self.DATASTORE, self.PORT_GROUP):
            self.assertTrue(any('no section "Performance (%)"' in m for m in self.check(flow, self.HOST_SECTIONS)), flow)
        self.assertTrue(any('no section "Performance (%)"' in m for m in self.check(self.SWITCH, ['Alerts', 'Performance (%)', 'Metrics', 'Configuration', 'Events, logs and known bugs'])))

    def test_a_name_that_differs_fails(self):
        names = list(self.VM_SECTIONS)
        names[2] = 'VM Performance (%)'
        self.assertTrue(any('is named "VM Performance (%)"' in m for m in self.check(self.VM, names)))
        names = list(self.HOST_SECTIONS)
        names[0] = 'Problem'
        self.assertTrue(self.check(self.HOST, names))

    def test_sections_out_of_order_fail(self):
        names = list(self.VM_SECTIONS)
        names[1], names[2] = names[2], names[1]
        self.assertTrue(any('order' in m for m in self.check(self.VM, names)))
        names = list(self.HOST_SECTIONS)
        names[3], names[4] = names[4], names[3]
        self.assertTrue(any('order' in m for m in self.check(self.HOST, names)))

    def test_a_gap_in_the_numbers_fails(self):
        self.assertTrue(any('no gap' in m for m in self.check(self.VM, self.VM_SECTIONS, [1, 2, 3, 4, 6, 7])))
        self.assertTrue(any('no gap' in m for m in self.check(self.HOST, self.HOST_SECTIONS, [2, 3, 4, 5, 6, 7])))

    def test_vm_slow_with_a_scope_section_fails(self):
        names = self.VM_SECTIONS[:4] + ['Scope'] + self.VM_SECTIONS[4:]
        self.assertTrue(any('no section "Scope"' in m for m in self.check(self.VM, names)))

    def test_a_distributed_switch_with_a_scope_section_fails(self):
        self.assertTrue(any('no section "Scope"' in m for m in self.check(self.SWITCH, self.HOST_SECTIONS)))

    def test_a_flow_with_no_scope_fails_but_a_vm_and_a_switch(self):
        names = [n for n in self.HOST_SECTIONS if n != 'Scope']
        self.assertTrue(any('has a section "Scope"' in m for m in self.check(self.HOST, names)))
        self.assertTrue(any('has a section "Scope"' in m for m in self.check(self.FOLDER, ['Alerts', 'Performance (%)', 'Events, logs and known bugs'])))

    def test_a_flow_with_no_configuration_fails_but_a_folder(self):
        names = [n for n in self.HOST_SECTIONS if n != 'Configuration']
        self.assertTrue(any('has a section "Configuration"' in m for m in self.check(self.HOST, names)))
        self.assertEqual(self.check(self.FOLDER, ['Alerts', 'Performance (%)', 'Scope', 'Events, logs and known bugs']), [])

    def test_only_a_vm_has_a_guest_os_section(self):
        names = ['Alerts', 'Guest OS'] + self.HOST_SECTIONS[1:]
        self.assertTrue(any('no section "Guest OS"' in m for m in self.check(self.HOST, names)))
        names = [n for n in self.VM_SECTIONS if n != 'Guest OS']
        self.assertTrue(any('has a section "Guest OS"' in m for m in self.check(self.VM, names)))

    def test_other_files_are_not_checked(self):
        self.assertEqual(flow_steps.section_problems('vsphere/technology/cpu/troubleshooting/vm-cpu-slow', self.phases(['Problem', 'Cause'])), [])

    def test_every_level_2_flow_passes(self):
        docs, _ = knowledge_loader.load()
        every = [i for i in flow_executor.flow_ids(docs) if flow_steps.is_level_2(i)]
        self.assertEqual(len(every), 8)
        for i in every:
            self.assertEqual(flow_steps.section_problems(i, flow_executor.phases_of(docs[i])), [], i)


if __name__ == '__main__':
    unittest.main()
