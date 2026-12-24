"""Unit tests for the dotted form of a flow (flow_numbers.py, R-E2-081 to R-E2-083). Run: python3 -m unittest project/tools/test_flow_numbers.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules_check  # noqa: E402  (it puts harness/ on the path)
import flow_executor  # noqa: E402
import flow_numbers  # noqa: E402
import flow_steps  # noqa: E402

FLOW = """# VM CPU

## Flow
```mermaid
flowchart TD
  subgraph Problem["1. Problem: read both"]
    A["1.1 Consumption: Usage & Run"]
    B[1.2 Contention]
  end
  subgraph Cause["2. Cause: do all"]
    C[2.1 Limit]
    D["2.2 Host"]
  end
  A ~~~ C
  B ~~~ D
  A -->|Usage far below Run| T[ESXi CPU]
  B -->|not green| Cause
  D -->|busy| E["2.2.1 Share"]
  D -->|busy| T
  click T "https://x/blob/main/ai-knowledge/x/esxi-cpu.md" "ESXi CPU" _blank
```

## Checks
Steps of one phase are independent.

### 1. Problem
Do both steps.

1.1 Consumption (VirtualMachine).
   - If Usage is far below Run, open the flow → [`x/esxi-cpu`](esxi-cpu.md).

1.2 Contention (VirtualMachine).
   - If Ready is not green, → phase 2.

### 2. Cause
Do this phase only when Contention finds a metric that is not green.
Do steps 2.1 and 2.2, also when one of them finds a cause.

2.1 Limit (VirtualMachine).
   - Read the limit.

2.2 Host (HostSystem).
   - If the host is busy, open the flow → [`x/esxi-cpu`](esxi-cpu.md). Then → step 2.2.1.

2.2.1 Share (VirtualMachine).
   - Do this step only when Host is busy.
   - Read the shares.
"""
FLOWS = {'x/vm-cpu', 'x/esxi-cpu'}


def doc(text, i='x/vm-cpu', meta=None):
    return rules_check._FlowDoc(i, {'retriever_guide': 'troubleshooting', **(meta or {})}, text)


def check(text=FLOW):
    d = doc(text)
    return ([m for _, m in flow_executor.check({'x/vm-cpu': d})]
            + rules_check.flow_chart_problems(text, flow_executor.steps_of(d), FLOWS, 'x/vm-cpu', flow_executor.phases_of(d)))


def deep(parts):
    """The flow with a chain of follow-ups below 2.1, down to a number of `parts` parts."""
    boxes, texts, key, name = '', '', '2.1', 'Limit'
    while key.count('.') + 1 < parts:
        nxt, n = f'{key}.1', key.count('.')
        boxes += f'  {"C" if key == "2.1" else f"X{n - 1}"} -->|found| X{n}[{nxt} Deep {n}]\n'
        texts += f' → step {nxt}.\n\n{nxt} Deep {n} (VirtualMachine).\n   - Do this step only when {name} finds one.\n   - Read it.'
        key, name = nxt, f'Deep {n}'
    return FLOW.replace('  D -->|busy| T\n', '  D -->|busy| T\n' + boxes).replace('Read the limit.', 'Read the limit.' + texts)


class DottedFlowTest(unittest.TestCase):
    def fails(self, old, new, words, text=FLOW):
        self.assertIn(old, text)
        found = check(text.replace(old, new))
        self.assertTrue(any(words in m for m in found), found)

    def test_the_flow_passes(self):
        self.assertEqual(check(), [])

    # T-E2-081a
    def test_arrow_with_no_result(self):
        self.fails('D -->|busy| T', 'D --> T', 'has no result on it')

    def test_dotted_arrow(self):
        self.fails('D -->|busy| T', 'D -.->|busy| T', 'is not solid')

    def test_arrow_between_two_steps_of_one_level(self):
        self.fails('  D -->|busy| T\n', '  D -->|busy| T\n  C -->|any| D\n', 'two steps of one level')

    def test_a_line_that_the_check_cannot_read(self):
        for line in ('C ---->|any| D', 'D <-->|busy| T', 'C --o D', 'C -- any --> D', 'C --> D["2.2 Host"]:::hot'):
            self.fails('  D -->|busy| T\n', f'  D -->|busy| T\n  {line}\n', 'cannot read this line')

    def test_a_number_stands_once_in_the_chart(self):
        self.fails('    D["2.2 Host"]\n', '    D["2.2 Host"]\n    D2["2.1 Affinity"]\n', 'two boxes of the chart have the number 2.1')
        self.fails('    D["2.2 Host"]\n', '    D["2.2 Host"]\n    D2["2.3a Affinity"]\n', 'has no step number')

    def test_a_phase_box_has_the_name_of_its_phase(self):
        self.fails('"2. Cause: do all"', '"2. Closing"', 'in the text and')
        self.fails('  A -->', '  subgraph Again["2. Cause"]\n    T\n  end\n  A -->', 'two phase boxes of the chart have the number 2')
        self.fails('  A -->', '  subgraph Third["3. Closing"]\n    T\n  end\n  A -->', 'the chart has a box for phase 3')

    def test_a_step_box_has_not_the_name_of_another_step(self):
        swapped = FLOW.replace('2.1 Limit]', '2.1 Host]').replace('2.2 Host"]', '2.2 Limit"]')
        self.assertTrue(any('box of step 2.1 has the name of step 2.2' in m for m in check(swapped)))
        self.assertEqual(check(FLOW.replace('2.1 Limit]', '2.1 Is a cap set?]')), [])

    def test_a_group_inside_a_phase(self):
        inside = FLOW.replace('    D["2.2 Host"]\n', '    subgraph Others["Others, in this file"]\n      D["2.2 Host"]\n    end\n')
        self.assertNotEqual(inside, FLOW)
        self.assertEqual(check(inside), [])

    def test_arrow_to_a_step_that_is_no_follow_up(self):
        self.fails('  D -->|busy| T\n', '  D -->|busy| T\n  B -->|high| C\n', 'not its follow-up')

    def test_arrow_back(self):
        self.fails('  D -->|busy| T\n', '  D -->|busy| T\n  D -->|free| Problem\n', 'goes back')

    def test_arrow_from_a_phase(self):
        self.fails('  D -->|busy| T\n', '  D -->|busy| T\n  Problem -->|done| Cause\n', 'does not start at a step')

    def test_arrow_to_a_box_that_opens_nothing(self):
        self.fails('  D -->|busy| T\n', '  D -->|busy| T\n  D -->|free| Z[Stop]\n', 'opens no flow')

    def test_place_in_the_text_with_no_arrow(self):
        self.fails('  B -->|not green| Cause\n', '', 'the text of step 1.2 leads to 2')
        self.fails('  A -->|Usage far below Run| T[ESXi CPU]\n  B', '  T[ESXi CPU]\n  B', 'the text of step 1.1 leads to x/esxi-cpu')

    def test_arrow_with_no_place_in_the_text(self):
        self.fails('→ phase 2', 'do phase 2', 'the text of step 1.2 has no')

    def test_step_outside_its_phase(self):
        self.fails('    C[2.1 Limit]\n', '', 'step 2.1 has no box')
        self.fails('    C[2.1 Limit]\n    D["2.2 Host"]\n  end\n', '    D["2.2 Host"]\n  end\n  C[2.1 Limit]\n', 'outside the box of its phase')

    def test_phase_that_does_not_say_when_it_runs(self):
        self.fails('Do this phase only when Contention finds a metric that is not green.\n', '', 'phase 2 does not state its condition')
        self.fails('only when Contention finds', 'only when something finds', 'does not name step 1.2')
        text = FLOW.replace('  B -->|not green| Cause\n', '').replace('→ phase 2', 'note it')
        self.assertTrue(any('in every case' in m for m in check(text)))
        self.assertEqual(check(text.replace('Do this phase only when Contention finds a metric that is not green.', 'Do this phase in every case.')), [])

    def test_arrow_to_an_object_with_no_relationship(self):
        chart = flow_numbers.Chart(rules_check.MERMAID_BLOCK.findall(FLOW)[0])
        self.assertEqual(flow_numbers.relationship_problems('x/vm-cpu', chart, {('vm', 'esxi')}), [])
        self.assertEqual(flow_numbers.relationship_problems('x/vm-cpu', chart, {('esxi', 'vm')}), [])
        self.assertEqual(flow_numbers.relationship_problems('x/esxi-memory', chart, set()), [])  # one object
        self.assertIn('no relationship between cluster and esxi', flow_numbers.relationship_problems('x/cluster-cpu', chart, {('vm', 'esxi')})[0])
        self.assertIn('unknown', flow_numbers.relationship_problems('x/rack-slow', chart, set())[0])
        self.assertEqual(flow_numbers.object_of('vsphere/object-types/vm-folder/vm-folder-slow'), 'folder')

    def test_the_first_lines_name_steps_that_exist(self):
        old = 'Steps of one phase are independent.'
        self.assertEqual(check(FLOW.replace(old, 'Steps such as 2.1 and 2.2 are independent.')), [])
        self.assertIn('name step 2.3', check(FLOW.replace(old, 'Steps such as 2.1 and 2.3 are independent.'))[0])

    def test_the_two_forms_do_not_mix(self):
        self.fails('2.1 Limit (V', '2. Limit (V', 'does not mix')

    # T-E2-082a
    def test_gap_missing_parent_and_order(self):
        self.fails('2.2.1', '2.2.2', 'leaves a gap')
        self.fails('2.2.1', '2.3.1', 'follows step 2.3, which does not exist')
        self.fails('### 2. Cause', '### 3. Cause', 'no gap')
        self.fails('### 2. Cause\n', '', 'no heading')
        swapped = FLOW.replace('2.1 Limit (V', '9.9 (V').replace('2.2 Host (H', '2.1 Limit (H').replace('9.9 (V', '2.2 Host (V')
        self.assertTrue(any('order of their numbers' in m for m in check(swapped)))

    def test_a_step_with_a_wrong_number_is_not_swallowed(self):
        for number in ('2.3a', '2.2.1b', '3', '2.3a)', '2.3)', '2.3:', '### 2.3', '#### 2.3', '### 2.3.', '**2.3', ' 2.3', '   2.3', '- 2.3'):
            self.fails('   - Read the shares.\n', f'   - Read the shares.\n\n{number} Affinity (VirtualMachine).\n   - Read.\n', 'starts like a step')
        self.fails('1.1 Consumption (V', '1.0a First (VirtualMachine).\n\n1.1 Consumption (V', 'starts like a step')

    def test_an_empty_line_before_each_step(self):
        self.fails('\n\n2.2 Host (H', '\n2.2 Host (H', 'step 2.2 needs an empty line')

    def test_follow_up_without_arrow(self):
        self.fails('  D -->|busy| E["2.2.1 Share"]', '  E["2.2.1 Share"]', 'no arrow leads from 2.2 to it')

    def test_follow_up_without_its_condition(self):
        self.fails('   - Do this step only when Host is busy.\n', '', 'does not start with its condition')
        self.fails('only when Host is busy', 'only when Limit is set', 'does not name step 2.2')

    # T-E2-082b
    def test_long_numbers_get_a_flag_and_pass(self):
        for parts, flagged in ((3, 0), (4, 1), (7, 4)):
            text = deep(parts)
            self.assertEqual(check(text), [], parts)
            found = flow_numbers.flags(flow_executor.steps_of(doc(text)))
            self.assertEqual(len(found), flagged, found)
        self.assertIn('step 2.1.1.1.1.1.1 has 7 parts', found[-1])

    def test_flags_reach_the_rules_check_and_do_not_fail(self):
        bad, flag = [], []
        meta = {'retriever_guide': 'troubleshooting'}
        rules_check.check_flows({'x/vm-cpu': (meta, deep(4)), 'x/esxi-cpu': (meta, FLOW.replace('x/esxi-cpu', 'x/vm-cpu').replace('esxi-cpu.md', 'vm-cpu.md'))},
                                lambda p, m: bad.append(m), lambda p, m: flag.append(m))
        self.assertEqual(bad, [])
        self.assertEqual(len(flag), 1)

    # T-E2-083b
    def test_a_long_number_that_names_no_step_fails(self):
        self.fails('Read the shares.', 'Read the shares. See step 2.1.9.', 'refers to step 2.1.9')
        self.fails('Read the shares.', 'Read steps 2.1 and 2.9.1.', 'refers to step 2.9.1')
        self.fails('Do steps 2.1 and 2.2,', 'Do steps 2.1 and 2.9.1,', 'phase 2 names step 2.9.1')
        self.fails('Read the shares.', 'Read `numa.nodeAffinity`, step 2.9.1.', 'refers to step 2.9.1')
        self.fails('Read the shares.', 'Read step 2.9.1 of Host things.', 'refers to step 2.9.1')
        self.fails('Read the shares.', 'See step 2.2.1a.', 'refers to step 2.2.1a')
        for text in ('steps 2.1-2.9', 'steps 2.1 & 2.9', 'step 2.1/2.9', 'step **2.9**'):
            self.fails('Read the shares.', f'See {text}.', 'refers to step 2.9')
        self.fails('Read the shares.', 'See phase 7.', 'names phase 7')
        self.fails('→ step 2.2.1', '→ step 2.2.9', 'leads to 2.2.9')

    def test_citation_in_another_file(self):
        docs = {'x/vm-cpu': ({'retriever_guide': 'troubleshooting'}, FLOW)}

        def cited(line):
            bad = []
            rules_check.check_step_citations({**docs, 'x/esxi-cpu': ({'retriever_guide': 'troubleshooting'}, FLOW), 'x/other': ({}, line)}, lambda p, m: bad.append(m))
            return bad
        self.assertEqual(cited('See [`x/vm-cpu`](vm-cpu.md), step 2.2.1.'), [])
        self.assertTrue(cited('See [`x/vm-cpu`](vm-cpu.md), step 2.9.1.'))
        self.assertTrue(cited('Entered from [`x/vm-cpu`](vm-cpu.md), step 2.2.'))
        for text in ('steps 2.1 and 2.9.1', 'step 2.1 or step 2.9.1', 'Step 2.9.1', 'steps 2.1, 2.2 and 2.9.1', 'step 2.2.1a'):
            self.assertTrue(cited(f'See [`x/vm-cpu`](vm-cpu.md), {text}.'), text)
            self.assertTrue(cited(f'See {text} of the flow [`x/vm-cpu`](vm-cpu.md).'), text)
            self.assertEqual(cited(f'See [`x/vm-cpu`](vm-cpu.md), {text}.'.replace('2.9.1', '2.2.1').replace('1a', '1')), [], text)
        self.assertTrue(cited('Started from step 1.1 or step 2.9 of [`x/vm-cpu`](vm-cpu.md).'))

    def test_steps_data(self):
        steps = flow_executor.steps_of(doc(FLOW))
        chart = flow_numbers.Chart(rules_check.MERMAID_BLOCK.findall(FLOW)[0])
        ctx = {'flows': {i: {'object': ['VirtualMachine']} for i in FLOWS}, 'level1': {'performance': {'relationships': [{'id': 'vm-esxi', 'from': 'vm', 'to': 'esxi'}]}},
               'rows': set(), 'titles': set()}
        host = [{'flow': 'x/esxi-cpu', 'relationship': 'vm-esxi'}]

        def data(**change):
            e = [{'step': '1.1', 'kind': 'setting', 'object': 'v', 'path': 'p', 'expected': 'e', 'handoffs': host, 'then': {'done': 'end'}},
                 {'step': '1.2', 'kind': 'setting', 'object': 'v', 'path': 'p', 'expected': 'e', 'then': {'not green': '2'}},
                 {'step': '2.1', 'kind': 'setting', 'object': 'v', 'path': 'p', 'expected': 'e'},
                 {'step': '2.2', 'kind': 'setting', 'object': 'v', 'path': 'p', 'expected': 'e', 'handoffs': host, 'then': {'busy': '2.2.1'}},
                 {'step': '2.2.1', 'kind': 'setting', 'object': 'v', 'path': 'p', 'expected': 'e'}]
            e[3].update(change)
            return flow_steps.problems('x/vm-cpu', {'object': ['VirtualMachine'], 'pillar': ['performance'], 'steps': e}, steps, chart.step_edges(), chart.steps(), ctx)
        self.assertEqual(data(), [])
        self.assertTrue(any('step 2.9.1, which does not exist' in m for m in data(then={'busy': '2.9.1'})))
        self.assertTrue(any('in quotes' in m for m in data(step=2.10)))
        self.assertTrue(any('from the object of this flow to the object of the next one, vm-esxi' in m
                            for m in data(handoffs=[{'flow': 'x/esxi-cpu', 'relationship': 'vm-ds'}])))
        self.assertTrue(any('names no relationship' in m for m in data(handoffs=[{'flow': 'x/esxi-cpu'}])))

    def test_two_flows_of_one_object_name_no_relationship(self):  # R-E2-057
        ctx = {'flows': {'x/vm-slow': {'object': ['VirtualMachine']}, 'x/vm-storage-slow': {'object': ['VirtualMachine', 'Datastore']}}, 'level1': {}}

        def found(**more):
            entry = {'step': '3.3', 'kind': 'handoff', 'flow': 'x/vm-storage-slow', **more}
            return flow_steps.handoff_problems('x/vm-slow', {'object': ['VirtualMachine']}, [entry], [('3.3', 'Open the flow → [`x/vm-storage-slow`](a.md).')], ctx)
        self.assertEqual(found(), [])
        self.assertTrue(any('two flows of one object need no relationship' in m for m in found(relationship='vm-ds')))

    # T-E2-081c
    def test_the_links_that_put_the_boxes_in_order(self):
        words = 'links that put its boxes in order'
        self.fails('  A ~~~ C\n', '', words)
        self.fails('  B ~~~ D\n', '  B ~~~ C\n', words)
        chart = 'flowchart TD\n  subgraph P["1. Alerts"]\n    A["1.1 Alerts"]\n  end\n  subgraph Q["2. Problem"]\n' + ''.join(
            f'    B{n}["2.{n} Metric {n}"]\n' for n in range(1, 12)) + '  end\n  B2 -->|high| T[Other]'
        ordered = flow_numbers.with_layout(chart)
        self.assertEqual([x.strip() for x in ordered.split('\n') if '~~~' in x],
                         ['B1 ~~~ B4 ~~~ B7 ~~~ B10', 'B2 ~~~ B5 ~~~ B8 ~~~ B11', 'B3 ~~~ B6 ~~~ B9', 'A ~~~ B1'])
        self.assertEqual(flow_numbers.with_layout(ordered), ordered)
        self.assertEqual(flow_numbers.Chart(ordered).arrows, flow_numbers.Chart(chart).arrows)

    # T-E2-084f
    def test_a_cited_step_of_a_flow_in_the_numbered_form(self):
        steps = flow_numbers.as_data([('1', 'Quantify.'), ('2', 'Queue.')], {})
        for n, wrong in ((2, False), ('2.1', True)):
            found = rules_check.step_citation_problems('x/queue', f'- Started from step {n} of [`x/linux-slow`](a.md).', {'x/linux-slow': steps})
            self.assertEqual(bool(found), wrong, found)

    def test_catalog_row(self):
        row = {'id': 'flow-x', 'metric': 'm', 'object': 'HostSystem', 'unit': '%', 'step': '2.2', 'kb': 'x/vm-cpu'}

        def row_problems(step):
            bad = []
            rules_check.flow_row_step_problems({**row, 'step': step}, {'x/vm-cpu': FLOW}, bad.append)
            return bad
        self.assertEqual(row_problems('2.2'), [])
        self.assertEqual(row_problems('2.2.1'), [])
        self.assertTrue(row_problems('2.9.1'))
        self.assertTrue(row_problems(2))
        for text, wrong in (('busy (step 2.2.1)', False), ('busy (steps 2.2 and 2.2.1)', False), ('busy (step 2.2.1a)', True), ('busy (steps 2.2 and 2.9)', True)):
            bad = []
            rules_check.flow_row_step_problems({**row, 'meaning': text}, {'x/vm-cpu': FLOW}, bad.append)
            self.assertEqual(bool(bad), wrong, text)
        self.assertTrue(any('quotes' in m for m in row_problems(2.10)))


class PhaseDataTest(unittest.TestCase):
    """The phases of a Level 2 flow in the dotted form (R-E2-060): no arrow from the alerts, the same kinds and order."""
    STEPS = [{'step': '1.1', 'phase': 'entry', 'kind': 'alarm'}, {'step': '2.1', 'phase': 'problem', 'kind': 'metric'},
             {'step': '2.2', 'phase': 'problem', 'kind': 'handoff'}, {'step': '3.1', 'phase': 'cause', 'kind': 'setting'},
             {'step': '4.1', 'phase': 'closing', 'kind': 'event'}, {'step': '4.2', 'phase': 'closing', 'kind': 'log'},
             {'step': '4.3', 'phase': 'closing', 'kind': 'known-bug'}]

    def test_phases_pass_with_no_arrow_from_the_alerts(self):
        self.assertEqual(flow_steps.phase_problems('x', self.STEPS, True), [])
        self.assertTrue(flow_steps.phase_problems('x', self.STEPS))

    def test_alerts_first_and_one_name_for_a_phase(self):
        self.assertTrue(flow_steps.phase_problems('x', self.STEPS[1:], True))
        mixed = [dict(e, phase='cause') if e['step'] == '2.2' else e for e in self.STEPS]
        self.assertTrue(any('two phase names' in m for m in flow_steps.phase_problems('x', mixed, True)))

    def test_step_after_the_parallel_group(self):
        text = [('1.1', 'Alerts.'), ('2.1', 'CPU slow.'), ('2.2', 'Memory slow.'), ('3.1', 'Known bugs (VirtualMachine).')]
        self.assertEqual(rules_check.step_after_parallel({'steps': self.STEPS}, text), 'Known bugs')


if __name__ == '__main__':
    unittest.main()
