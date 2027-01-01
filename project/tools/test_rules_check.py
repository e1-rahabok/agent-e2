"""Unit tests for the flow chart check and the link check of rules_check.py. Run: python3 -m unittest project/tools/test_rules_check.py"""
import os
import sys
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rules_check  # noqa: E402

CHART = """```mermaid
flowchart TD
  S1[1. Ready high?] -->|yes| S2[2. Limit?]
  S1 -->|no| F[Other flow]
  F --> S3[3. Placement]
  S2 --> E2[Cause: limit]
```
"""
STEPS = [('1', 'Ready. High → step 2. Low → the other flow, then → step 3.'), ('2', 'Limit found → cause.'), ('3', 'Placement.')]


class SiblingStepTest(unittest.TestCase):  # T-E2-103a
    VM = 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow'
    HOST = 'vsphere/technology/cpu/troubleshooting/esxi-cpu-slow'
    FLOWS = {VM, HOST}
    ASK = f'Am I alone? (VirtualMachine).\n- Other VMs affected: → `{HOST}`.'
    PHASES = [('1', 'Problem', ''), ('2', 'Cause', '')]

    def check(self, steps, phases=None, flow=None):
        return rules_check.sibling_step_problems(flow or self.VM, steps, phases or self.PHASES, self.FLOWS)

    def test_follow_up_passes(self):
        self.assertEqual(self.check([('1.1', 'Ready.'), ('1.1.1', self.ASK)]), [])

    def test_own_phase_passes(self):
        self.assertEqual(self.check([('1.1', 'Ready.'), ('2.1', self.ASK)], [('1', 'Problem', ''), ('2', 'Am I alone?', '')]), [])

    def test_first_scope_step_of_level_2_passes(self):
        level_2 = 'vsphere/object-types/vm/vm-slow'
        scope = [('1', 'Metrics', ''), ('2', 'Scope', '')]
        self.assertEqual(self.check([('1.1', 'Alerts.'), ('2.1', self.ASK), ('2.2', 'Limit.')], scope, flow=level_2), [])

    def test_guest_os_flow_names_its_object_in_two_words_and_opens_the_folder_flow(self):
        folder = 'vsphere/object-types/vm-folder/vm-folder-slow'
        windows = 'guest-os/system/troubleshooting/ms-windows-slow'
        ask = f'Am I alone? (Guest OS).\n- Other servers affected: → `{folder}`.'
        got = rules_check.sibling_step_problems(windows, [('1.1', 'Quantify.'), ('1.1.1', ask)], self.PHASES, {windows, folder})
        self.assertEqual(got, [])
        got = rules_check.sibling_step_problems(windows, [('1.1', 'Quantify.'), ('1.1.1', ask)], self.PHASES, {windows})
        self.assertTrue(got)  # the folder flow does not exist

    def test_follow_up_fails_when_the_flow_is_not_on_the_follow_up_list(self):  # option B of R-E2-103
        steps = [('1.1', 'Ready.'), ('1.1.1', self.ASK)]
        self.assertEqual(rules_check.sibling_step_problems(self.VM, steps, self.PHASES, self.FLOWS, True), [])
        self.assertTrue(rules_check.sibling_step_problems(self.VM, steps, self.PHASES, self.FLOWS, False))

    def test_own_phase_passes_without_the_list(self):
        steps = [('1.1', 'Ready.'), ('2.1', self.ASK), ('3.1', 'Limit.')]
        phases = [('1', 'Problem', ''), ('2', 'Am I alone?', ''), ('3', 'Cause', '')]
        self.assertEqual(rules_check.sibling_step_problems(self.VM, steps, phases, self.FLOWS, False), [])

    def test_level_2_flow_needs_the_first_scope_step(self):
        level_2 = 'vsphere/object-types/vm/vm-slow'
        first = [('1.1', 'Alerts.'), ('2.1', self.ASK), ('2.2', 'Limit.')]
        scope = [('1', 'Metrics', ''), ('2', 'Scope', '')]
        self.assertEqual(rules_check.sibling_step_problems(level_2, first, scope, self.FLOWS, False), [])
        self.assertTrue(rules_check.sibling_step_problems(level_2, first, self.PHASES, self.FLOWS, False))  # the section is named Cause
        follow_up = [('1.1', 'Ready.'), ('1.1.1', self.ASK)]
        self.assertTrue(rules_check.sibling_step_problems(level_2, follow_up, scope, self.FLOWS, False))

    def test_follow_up_list(self):
        got = rules_check.sibling_list_problems({'a', 'b'}, [], [], lambda i: True, ['a', 'gone', 'b'], lambda i: i == 'b')
        self.assertEqual(sorted(i for i, _ in got), ['b', 'gone'])

    def test_missing_and_double(self):
        self.assertTrue(self.check([('1.1', 'Ready.')]))
        self.assertTrue(self.check([('1.1', 'Ready.'), ('1.1.1', self.ASK), ('1.1.2', self.ASK)]))

    def test_wrong_place(self):
        self.assertTrue(self.check([('1.1', 'Ready.'), ('1.2', self.ASK)]))
        self.assertTrue(self.check([('1.1', 'Ready.'), ('2.1', self.ASK)]))  # a Level 3 flow, a phase with another name
        self.assertTrue(self.check([('1.1', 'Ready.'), ('2.1', self.ASK), ('2.2', 'Limit.')], [('2', 'Am I alone?', '')]))

    def test_no_parent_flow(self):
        for text in ('Am I alone? (VirtualMachine). Look.', f'Am I alone? (VirtualMachine). → `{self.VM}`.'):
            self.assertTrue(self.check([('1.1', 'Ready.'), ('1.1.1', text)]), text)

    def test_object_type_in_the_name(self):
        self.assertTrue(self.check([('1.1', 'Ready.'), ('1.1.1', f'Am I alone? → `{self.HOST}`.')]))

    def test_lists(self):
        got = rules_check.sibling_list_problems({'a', 'b'}, ['a', 'gone'], ['b', 'typo'], lambda i: i == 'a')
        self.assertEqual(sorted(i for i, _ in got), ['a', 'gone', 'typo'])
        self.assertEqual(rules_check.sibling_list_problems({'a', 'b'}, ['a'], ['b'], lambda i: False), [])

    def test_planted_flow_without_the_step_fails_and_exempt_passes(self):
        flow = 'vsphere/technology/cpu/troubleshooting/pod-cpu-slow'
        body = '# Pod CPU slow\n\n## Checks\n\n### 1. Problem\n\n1.1 Ready (VirtualMachine).\n\n1.2 Usage (VirtualMachine).\n'
        docs = {flow: ({'retriever_guide': 'troubleshooting', 'pillar': ['performance']}, body)}
        flow_docs = {flow: rules_check._FlowDoc(flow, docs[flow][0], body)}
        for exempt, want in (([], 1), ([flow], 0)):
            seen = []
            rules_check.check_sibling_steps(docs, flow_docs, [], exempt, lambda p, m: seen.append(m))
            self.assertEqual(len(seen), want, seen)


class SiblingReadingTest(unittest.TestCase):  # T-E2-103f: the group test and the six readings live in one shared file
    VM = SiblingStepTest.VM
    HOST = SiblingStepTest.HOST
    FLOWS = {VM, HOST}
    PHASES = [('1', 'Problem', ''), ('2', 'Am I alone?', ''), ('3', 'Cause', '')]
    PHRASES = [r'(?i)\bbackground\b', r'(?i)more than half', r'(?i)share alone', r'(?i)small set']
    LINK = f'[`{rules_check.SIBLING_FILE}`](../../../sp5-framework/performance/am-i-alone.md)'
    SHORT = f'Am I alone? (VirtualMachine).\n- Reading: {LINK}.\n- A group on the host, most VMs, or an outlier: → `{HOST}`.'

    def check(self, text, own_reading_ok=False):
        steps = [('1.1', 'Ready.'), ('2.1', text), ('3.1', 'Limit.')]
        return rules_check.sibling_step_problems(self.VM, steps, self.PHASES, self.FLOWS, False, own_reading_ok, self.PHRASES)

    def test_short_step_with_the_link_passes(self):
        self.assertEqual(self.check(self.SHORT), [])

    def test_step_without_the_link_fails_unless_listed(self):
        text = self.SHORT.replace(self.LINK, 'the file')
        self.assertTrue(self.check(text))
        self.assertEqual(self.check(text, own_reading_ok=True), [])

    def test_step_that_restates_the_reading_fails(self):
        for phrase in ('More than half are above the first level.', 'A share alone is no group.', 'Up to five: a small set.', 'Excess over the background.'):
            self.assertTrue(self.check(self.SHORT + '\n- ' + phrase), phrase)
        self.assertEqual(self.check(self.SHORT + '\n- Excess over the background.', own_reading_ok=True), [])

    def test_listed_flow_that_links_the_file_is_reported(self):
        got = rules_check.sibling_list_problems({'a', 'b'}, [], [], lambda i: True, (), lambda i: False, ['a', 'gone'], lambda i: i == 'a')
        self.assertEqual(sorted(i for i, _ in got), ['a', 'gone'])

    def test_shared_file(self):
        good = '# Am I alone\n\n## The group test\n- x\n\n## The six readings\n' + '\n'.join(f'- {r}: y' for r in rules_check.SIBLING_READINGS)
        self.assertEqual(rules_check.sibling_file_problems(({}, good + '\n\n## Metadata\n```yaml\nid: z\n```')), [])
        self.assertTrue(rules_check.sibling_file_problems(None))
        self.assertTrue(rules_check.sibling_file_problems(({}, good.replace('## The group test', '## Test'))))
        self.assertTrue(rules_check.sibling_file_problems(({}, good.replace('Most siblings', 'Many'))))
        self.assertTrue(rules_check.sibling_file_problems(({}, good + '\n' + 'x' * rules_check.SIBLING_FILE_MAX)))


class FlowChartCheckTest(unittest.TestCase):
    def test_matching_chart_passes(self):
        self.assertEqual(rules_check.flow_chart_problems(CHART, STEPS), [])

    def test_arrow_through_other_flow_counts(self):
        edges, boxes = rules_check.chart_edges(CHART.split('\n', 1)[1].rsplit('```', 1)[0])
        self.assertIn(('1', '3'), edges)
        self.assertEqual(boxes, {'1', '2', '3'})

    def test_missing_chart(self):
        self.assertIn('without a Mermaid flowchart', rules_check.flow_chart_problems('no chart', STEPS)[0])

    def test_step_without_box(self):
        msgs = rules_check.flow_chart_problems(CHART, STEPS + [('4', 'Log.')])
        self.assertTrue(any('step 4 has no box' in m for m in msgs))

    def test_arrow_missing_from_text(self):
        steps = [('1', 'Ready. High → step 2.'), STEPS[1], STEPS[2]]
        self.assertTrue(any('chart arrow 1 → 3' in m for m in rules_check.flow_chart_problems(CHART, steps)))

    def test_branch_missing_from_chart(self):
        steps = [STEPS[0], ('2', 'Limit found → cause. None → step 3.'), STEPS[2]]
        self.assertTrue(any('no arrow 2 → 3' in m for m in rules_check.flow_chart_problems(CHART, steps)))

    def test_lettered_steps_and_ampersand(self):
        chart = "```mermaid\nflowchart TD\n  Sa[a. Ballooning] --> Sb[b. Consumed] & Sc[c. Swap]\n```"
        steps = [('a', 'Ballooning → step b; swap → step c.'), ('b', 'x'), ('c', 'y')]
        self.assertEqual(rules_check.flow_chart_problems(chart, steps), [])

    def test_hand_off_needs_a_click(self):
        steps = [('1', 'Ready high → `a/other-flow`. → step 2.'), ('2', 'x.')]
        chart = "```mermaid\nflowchart TD\n  S1[1. Ready] --> S2[2. x]\n  S1 --> O[Other]\n```"
        msgs = rules_check.flow_chart_problems(chart, steps, {'a/other-flow'})
        self.assertTrue(any('has no box with a click line' in m for m in msgs))
        linked = chart.replace('\n```', '\n  click O "https://x/blob/main/ai-knowledge/a/other-flow.md" "Other" _blank\n```')
        self.assertEqual(rules_check.flow_chart_problems(linked, steps, {'a/other-flow'}), [])

    def test_click_without_hand_off(self):
        chart = '```mermaid\nflowchart TD\n  S1[1. x]\n  click S1 "https://x/blob/main/ai-knowledge/a/b.md" "B" _blank\n```'
        msgs = rules_check.flow_chart_problems(chart, [('1', 'x.')], {'a/b'})
        self.assertTrue(any('no step hands off' in m for m in msgs))


MAIN = 'https://github.com/e1-rahabok/agent-e2/blob/main/'
PATHS = {'benchmark/design.md', 'benchmark/questions', 'benchmark/questions/0001/chart.png', 'project/plan.md',
         'project/Object relationships.json', 'ai-knowledge/a.md'}


def links(path, text, waiting=()):
    return rules_check.link_problems(path, text, exists=PATHS.__contains__, waiting=waiting)


class ReturnLineTest(unittest.TestCase):  # T-E2-068a
    PARENT = 'vsphere/object-types/vm/vm-slow'
    CHILD = 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow'
    FLOWS = {PARENT, CHILD}
    LINE = 'Return to the parent flow: [`' + PARENT + '`](x.md), the VM slow flow.'

    def test_line_present_passes(self):
        self.assertEqual(rules_check.return_line_problems(self.CHILD, 'text\n\n' + self.LINE + '\n', self.FLOWS), [])

    def test_line_missing_fails(self):
        self.assertTrue(rules_check.return_line_problems(self.CHILD, 'text', self.FLOWS))

    def test_line_twice_fails(self):
        self.assertTrue(rules_check.return_line_problems(self.CHILD, self.LINE + '\n' + self.LINE, self.FLOWS))

    def test_parent_must_be_a_level_2_flow(self):
        body = 'Return to the parent flow: [`' + self.CHILD + '`](x.md).'
        self.assertTrue(rules_check.return_line_problems(self.CHILD, body, self.FLOWS))

    def test_continue_step_is_the_one_after_the_parallel_group(self):  # T-E2-068c
        meta = {'steps': [{'step': 1, 'phase': 'entry', 'then': {'cpu': 2}}, {'step': 2, 'phase': 'problem', 'then': {'done': 3}}]}
        name = rules_check.step_after_parallel(meta, [('1', 'Active alerts (X).'), ('2', 'CPU slow (X).'), ('3', 'Known bugs (X, Y).\n   - Search.')])
        self.assertEqual(name, 'Known bugs')
        line = self.LINE + ' Continue there at {}, the step after its parallel checks.'
        nexts = {self.PARENT: name}
        self.assertEqual(rules_check.return_line_problems(self.CHILD, line.format('Known bugs'), self.FLOWS, nexts), [])
        self.assertTrue(rules_check.return_line_problems(self.CHILD, line.format('Active alerts'), self.FLOWS, nexts))
        self.assertTrue(rules_check.return_line_problems(self.CHILD, self.LINE, self.FLOWS, nexts))

    def test_level_2_flow_needs_no_line(self):
        self.assertEqual(rules_check.return_line_problems(self.PARENT, 'text', self.FLOWS), [])


class StepCitationTest(unittest.TestCase):  # T-E2-061d
    STEPS = {'vm/vm-slow': [
        {'step': 2, 'flow': 'guest/windows', 'handoffs': [{'flow': 'guest/linux'}]},
        {'step': 3, 'metric': 'VM Performance (%)'},
        {'step': 4, 'flow': 'tech/vm-cpu'}, {'step': 5, 'flow': 'tech/vm-memory'}, {'step': 6, 'flow': 'tech/vm-storage'},
        {'step': 7, 'flow': 'tech/vm-network'}]}

    def check(self, doc_id, text):
        return rules_check.step_citation_problems(doc_id, text, self.STEPS)

    def test_an_origin_line_citing_the_step_that_opens_the_flow_passes(self):
        self.assertEqual(self.check('guest/linux', 'Started from [`vm/vm-slow`](../vm-slow.md), step 2, or from a folder.'), [])
        self.assertEqual(self.check('guest/windows', 'Entered from [`vm/vm-slow`](x.md) (step 2), an alert.'), [])
        self.assertEqual(self.check('tech/vm-memory', 'Entered from [`vm/vm-slow`](x.md) (step 5), an alert.'), [])

    def test_the_four_stale_origin_lines_of_the_old_flows_fail(self):  # as they stood before the step order changed
        self.assertTrue(self.check('guest/windows', 'Started from [`vm/vm-slow`](x.md), step 7, or from a folder.'))
        self.assertTrue(self.check('guest/linux', 'Started from [`vm/vm-slow`](x.md), step 7, or from a folder.'))
        self.assertTrue(self.check('tech/vm-memory', 'Entered from [`vm/vm-slow`](x.md) (step 3), a health check.'))
        self.assertTrue(self.check('tech/vm-storage', 'Entered from [`vm/vm-slow`](x.md) (step 4), a health check.'))

    def test_a_missing_step_fails_on_any_line(self):
        self.assertTrue(self.check('a', 'See [`vm/vm-slow`](x.md), step 12.'))

    def test_another_citation_needs_only_an_existing_step(self):
        self.assertEqual(self.check('a', 'Read [`vm/vm-slow`](x.md), step 4, first.'), [])

    def test_a_flow_with_no_steps_data_and_a_citation_with_no_number_pass(self):
        self.assertEqual(self.check('a', 'Entered from [`other/flow`](x.md), step 4.'), [])
        self.assertEqual(self.check('a', 'Entered from [`vm/vm-slow`](x.md) for the order.'), [])


class TermMapRowTest(unittest.TestCase):  # T-E2-095a
    def test_a_row_with_three_files_fails_and_two_pass(self):
        self.assertTrue(rules_check.term_row_too_long({'files': ['a', 'b', 'c']}, 2))
        self.assertFalse(rules_check.term_row_too_long({'files': ['a', 'b']}, 2))
        self.assertFalse(rules_check.term_row_too_long({'id': 'label row'}, 2))

    def test_the_limit_is_the_lower_of_the_two_configurations(self):
        self.assertEqual(rules_check.TERM_MAP_FILES(), 2)


class LinkCheckTest(unittest.TestCase):
    """The link search of R-REPO-004 (test T-REPO-004b): no file links to a path that does not exist."""

    def test_relative_links_resolve_from_the_file(self):
        self.assertEqual(links('project/x.md', '[plan](plan.md#open-work), [design](../benchmark/design.md)'), [])
        msgs = links('project/x.md', 'Old: [judge](../benchmark/runner/judge.py).')
        self.assertEqual(len(msgs), 1)
        self.assertIn('benchmark/runner/judge.py, which does not exist', msgs[0])

    def test_main_branch_links_in_every_file_type(self):
        for path in ('README.md', 'benchmark/runner/runner_config.yaml', 'harness/x.py'):
            self.assertEqual(len(links(path, f'# see {MAIN}project/archive/legacy/judge.py')), 1, path)
        self.assertEqual(links('README.md', f'[d]({MAIN}benchmark/design.md#L70) and ({MAIN.replace("blob", "tree")}benchmark/questions)'), [])

    def test_permanent_links_are_left_alone(self):
        self.assertEqual(links('README.md', '[j](https://github.com/e1-rahabok/agent-e2/blob/ebbc7dc/project/archive/judge.py)'), [])

    def test_code_and_web_links_are_not_links(self):
        text = 'A link is written ``[`id`](path.md)``; [web](https://example.com/x) [top](#mission)\n```\n[x](missing.md)\n```'
        self.assertEqual(links('project/x.md', text), [])

    def test_relative_links_in_python_and_templates_are_not_read(self):
        self.assertEqual(links('harness/x.py', "s = '[x](missing.md)'"), [])
        self.assertEqual(links('project/templates/alerts.md', '[c](../../../catalog/thresholds-alerts.yaml)'), [])
        self.assertEqual(len(links('project/templates/alerts.md', f'[c]({MAIN}ai-knowledge/missing.md)')), 1)

    def test_encoded_names_and_waiting_attachments(self):
        self.assertEqual(links('project/plan.md', '[o](sources/../Object%20relationships.json)'), [])
        q = 'benchmark/questions/L3-001-x.md'
        self.assertEqual(len(links(q, '[the chart](0002/chart.png)')), 1)
        self.assertEqual(links(q, '[the chart](0002/chart.png)', waiting={'0002/chart.png'}), [])
        self.assertEqual(links(q, '[the chart](0001/chart.png)'), [])


FORMS = ['how-it-works', 'metric-meaning', 'term-meaning', 'what-to-set', 'health-check', 'troubleshooting', 'decision-tree']
LENSES = """### Four lenses as a completeness check

| Lens | Question | Forms |
|---|---|---|
| How it works | Inside | `how-it-works` |
| How it is measured | Counter | `metric-meaning`, the catalog |
| How it is managed | KPIs | `what-to-set`, `health-check`, `decision-tree` |
| How it fails | Diagnosis | `troubleshooting` |

- `term-meaning`, the glossary, serves search and sits under no lens.
"""


class LensCheckTest(unittest.TestCase):  # T-E2-028a
    def test_every_form_under_one_lens_passes(self):
        self.assertEqual(rules_check.lens_problems(LENSES, FORMS), [])

    def test_a_form_under_no_lens_fails_and_is_named(self):
        text = LENSES.replace('`troubleshooting`', 'the flows')
        self.assertEqual(rules_check.lens_problems(text, FORMS), ['form "troubleshooting" is under no lens'])

    def test_a_form_under_two_lenses_fails(self):
        text = LENSES.replace('`how-it-works`', '`how-it-works`, `decision-tree`')
        self.assertEqual(rules_check.lens_problems(text, FORMS), ['form "decision-tree" is under 2 lenses: name it under one'])

    def test_the_glossary_under_a_lens_fails(self):
        text = LENSES.replace('`how-it-works`', '`how-it-works`, `term-meaning`')
        self.assertTrue(any('term-meaning' in m for m in rules_check.lens_problems(text, FORMS)))

    def test_a_new_form_fails_until_a_lens_names_it(self):
        self.assertEqual(rules_check.lens_problems(LENSES, FORMS + ['workload-footprint']), ['form "workload-footprint" is under no lens'])

    def test_the_real_document_passes(self):
        text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'KNOWLEDGE-ENGINEERING.md'), encoding='utf-8').read()
        self.assertEqual(rules_check.lens_problems(text, FORMS), [])


class DateCheckTest(unittest.TestCase):
    def test_a_date_in_a_sentence_fails(self):
        self.assertEqual(len(rules_check.date_problems("The author's drawing of 2026-12-23 sets two times.")), 1)

    def test_a_cited_reference_date_in_parentheses_passes(self):
        self.assertEqual(rules_check.date_problems('The type has no field (list read in the 8.0 U3 reference on 2026-12-22).'), [])

    def test_a_sentence_without_a_date_passes(self):
        self.assertEqual(rules_check.date_problems("The drawing sets two times."), [])


class AttributionCheckTest(unittest.TestCase):
    """T-E2-061c. The failing lines stood in the rule files."""
    FAIL = [
        "  - The author's rule (2026-12-21, R-E2-058): a Level 2 flow is for one instance of its object.",
        'The box shows the link, and the author ruled on 2026-12-23 that a dotted line is unnecessary.',
        'No dotted arrow, no legend (the author, 2026-12-23).',
        "Look for what the affected children share (the author's second ruling).",
        'The Guest OS is a separate layer. Author correction.',
        "Claude's reading of it, open to the author's correction:",
        "This is Claude's recommendation.",
        'The pillar is named Security, as the author ruled.',
        "Cluster Risk has no memory consumed row, by the author's decision.",
        'Decided by the author: solid arrows.', 'Solid arrows, as ruled by the author.', 'Approved by the author.',
        "The author's decision: solid arrows.", "Solid arrows (author's ruling).", "The layer is separate. Author's correction.",
        "| VM | A VM has no OS of its own. Author's book. |", "VM CPU slow follows the author's order: consumption, contention.",
        'The author asked for solid arrows.', 'Per the author, arrows are solid.', "Iwan's rule: solid arrows.", 'Claude decided the order.',
        "- Claude's reading of the two classes: known events first.", "Claude's reading of it is one step each.",
        "This order is Claude's own design.", "The closing order and the marker are Claude's design, open to correction.",
        'Solid arrows (ruling of 2026-12-21).', 'Ruled on 2026-12-21: solid arrows.',
    ]
    PASS = [
        'The author edits the chart; Claude then updates the numbered steps to match.',
        'When the author corrects a wording mistake, add it here.',
        'The note waits for the author\'s review of its facts.',
        "Reference numbers for the author's release decision.",
        "Needs the author's decision before it enters a milestone.",
        'To check on a tiered host (author, with the live lab).',
        'Wait until the author has answered the question.', 'When the author has approved the file, set status: reviewed.',
        'Leave the line until the author has confirmed the number.', 'If the author said yes in the review, delete the note.',
        "The author's answers go in the Answer line.", "Copy the author's words into spec/author-input.",
        "Apply the author's corrections to the file.", "The author's definition of a pillar is the glossary entry.",
        'Every file must be approved by the author.', "Built, waiting for QA and the author's review: five linked flows.",
        'Done when the flows are confirmed by the author.',
        'A Level 2 flow is for one instance of its object (R-E2-058).',
        '[the record](https://example.com/spec/author-input/2026-12-23-solid-lines-in-flows.md)',
    ]

    def test_a_line_that_says_who_ruled_fails(self):
        for line in self.FAIL:
            with self.subTest(line=line):
                self.assertEqual(len(rules_check.attribution_problems(line, False)), 1)

    def test_a_line_on_what_the_author_does_passes(self):
        for line in self.PASS:
            with self.subTest(line=line):
                self.assertEqual(rules_check.attribution_problems(line, True), [])

    def test_a_date_fails_in_a_rule_file_only(self):
        for line in ('The round of 2026-11-16 stays the record.', 'The round of 2026-11-16 answered 291 questions.',
                     'Release level decided after the round of 2026-11-16.'):
            with self.subTest(line=line):
                self.assertEqual(len(rules_check.attribution_problems(line, True)), 1)
                self.assertEqual(rules_check.attribution_problems(line, False), [])


class FlowChartListTest(unittest.TestCase):
    """T-E2-100c: the rules check enforces chart_rules_pending."""

    def setUp(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'harness'))
        import knowledge_loader
        self.docs = knowledge_loader.load()[0]
        self.bodies = {i: open(d.path, encoding='utf-8').read() for i, d in self.docs.items()}
        self.vm = 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow'
        self.clean = 'vsphere/technology/cpu/troubleshooting/cluster-cpu-slow'

    def run_check(self, pending):
        out = []
        rules_check.check_flow_charts(self.bodies, self.docs, pending, lambda path, msg: out.append((path, msg)))
        return out

    def test_a_chart_off_the_list_fails(self):
        import yaml
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules_check_values.yaml'), encoding='utf-8') as f:
            pending = yaml.safe_load(f)['chart_rules_pending']
        self.assertEqual(self.run_check(pending), [])
        # the chart broken in memory, so the test holds when the last file leaves the list
        good = 'TE(["Next object: ESXi CPU slow"])'
        self.assertIn(good, self.bodies[self.vm])
        self.bodies[self.vm] = self.bodies[self.vm].replace(good, 'TE[ESXi CPU slow]')
        self.assertNotIn(self.vm, pending)
        self.assertTrue(self.run_check(pending))
        self.assertEqual(self.run_check(pending + [self.vm]), [])

    def test_a_clean_chart_on_the_list_fails(self):
        import yaml
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules_check_values.yaml'), encoding='utf-8') as f:
            pending = yaml.safe_load(f)['chart_rules_pending']
        self.assertTrue(any('remove it from the list' in m for _, m in self.run_check(pending + [self.clean])))
        self.assertTrue(any('not a performance flow' in m for _, m in self.run_check(pending + ['no/such/file'])))


if __name__ == '__main__':
    unittest.main()


class TroubleshootingMisconceptionsTest(unittest.TestCase):  # T-E2-102a
    BODY = '# Flow\n\n## Checks\n- x\n\n## Misconceptions\n- "a" → b.\n'

    def test_a_planted_section_in_a_troubleshooting_flow_fails(self):
        self.assertTrue(rules_check.troubleshooting_misconceptions_problems({'retriever_guide': 'troubleshooting'}, self.BODY))

    def test_a_decision_tree_and_a_health_check_keep_the_section(self):
        for kind in ('decision-tree', 'health-check'):
            self.assertEqual(rules_check.troubleshooting_misconceptions_problems({'retriever_guide': kind}, self.BODY), [])

    def test_a_troubleshooting_flow_without_it_passes(self):
        self.assertEqual(rules_check.troubleshooting_misconceptions_problems({'retriever_guide': 'troubleshooting'}, '# Flow\n\n## Checks\n- x\n'), [])


class MetricFileFlowTest(unittest.TestCase):  # T-E2-104a
    META = {'retriever_guide': 'metric-meaning'}

    def test_a_chart_in_a_metric_file_fails(self):
        self.assertTrue(rules_check.metric_file_flow_problems(self.META, '# M\n\n## Sub-metrics\n```mermaid\nflowchart TD\n  A-->B\n```\n'))

    def test_a_reading_order_in_a_metric_file_fails(self):
        self.assertTrue(rules_check.metric_file_flow_problems(self.META, '# M\n\n## Reading order when the score is not green\n- x\n'))

    def test_a_flow_with_a_chart_and_a_clean_metric_file_pass(self):
        chart = '# F\n\n```mermaid\nflowchart TD\n  A-->B\n```\n'
        self.assertEqual(rules_check.metric_file_flow_problems({'retriever_guide': 'troubleshooting'}, chart), [])
        self.assertEqual(rules_check.metric_file_flow_problems(self.META, '# M\n\n## Routes to the slow flows\n- x\n'), [])


class FlowSectionTest(unittest.TestCase):  # T-E2-093b
    META = {'retriever_guide': 'troubleshooting', 'pillar': ['performance']}
    TREE = {'retriever_guide': 'decision-tree', 'pillar': ['capacity', 'performance']}
    CLEAN = '# Flow\n\n## Symptom\n- x\n\n## Flow\n\n## Checks\n\n## Misconceptions\n- y\n'

    def problems(self, meta, body, pending=()):
        return rules_check.flow_section_problems('x/y', meta, body, pending)

    def test_a_flow_with_the_four_sections_passes(self):
        self.assertEqual(self.problems(self.META, self.CLEAN), [])

    def test_a_planted_order_rationale_fails(self):
        self.assertTrue(self.problems(self.META, self.CLEAN + '\n## Order rationale\n- z\n'))

    def test_a_planted_interpretation_fails(self):
        self.assertTrue(self.problems(self.META, self.CLEAN + '\n## Interpretation\n- z\n'))

    def test_a_decision_tree_with_verdicts_passes(self):
        self.assertEqual(self.problems(self.TREE, self.CLEAN.replace('## Misconceptions', '## Verdicts\n- v\n\n## Misconceptions')), [])

    def test_a_decision_tree_with_interpretation_fails(self):
        self.assertTrue(self.problems(self.TREE, self.CLEAN + '\n## Interpretation\n- z\n'))

    def test_a_comparison_file_keeps_its_interpretation(self):
        meta = {'retriever_guide': 'metric-meaning', 'pillar': ['performance']}
        self.assertEqual(self.problems(meta, self.CLEAN + '\n## Interpretation\n- z\n'), [])

    def test_another_pillar_is_not_checked(self):
        meta = {'retriever_guide': 'troubleshooting', 'pillar': ['availability']}
        self.assertEqual(self.problems(meta, self.CLEAN + '\n## Order rationale\n- z\n'), [])

    def test_a_pending_file_passes_until_it_is_converted(self):
        self.assertEqual(self.problems(self.META, self.CLEAN + '\n## Order rationale\n- z\n', ['x/y']), [])
        self.assertTrue(self.problems(self.META, self.CLEAN, ['x/y']))


class VagueInstructionTest(unittest.TestCase):  # T-E2-101d
    CLEAN = ('# Flow\n\n## Checks\n\n1.1 Limit.\n   - Read the limit of the VM. If it is above 0, the limit is a possible cause. '
             'Advise the VMware admin to raise it, or to remove it.\n   - Do not recommend CPU affinity.\n   - Power-off deletes the file.\n')

    def problems(self, body, kind='troubleshooting'):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules_check_values.yaml'), encoding='utf-8') as f:
            values = yaml.safe_load(f)
        return rules_check.vague_instruction_problems({'retriever_guide': kind}, body, values['vague_instructions'], values['change_verbs'])

    def test_a_reading_with_advice_passes(self):
        self.assertEqual(self.problems(self.CLEAN), [])

    def test_each_vague_instruction_or_order_fails(self):
        for line in ('Find why. CPU Hot Add is on.', 'Find out if it is on.', 'If it is flat, look for a limit.', 'If it is flat, suspect a limit.',
                     'Check these causes:', 'Action: raise the limit.', 'Read the load. Remove the load.', 'If it is not 0, set it to 0.',
                     'Turn CPU Hot Add off.', 'Solve the memory first.'):
            with self.subTest(line=line):
                self.assertTrue(self.problems(self.CLEAN + f'   - {line}\n'), line)

    def test_a_health_check_and_a_decision_tree_are_read(self):
        for kind in ('health-check', 'decision-tree'):
            with self.subTest(kind=kind):
                self.assertEqual(self.problems(self.CLEAN, kind), [])
                for line in ('Find why.', 'Look for a pool with a limit.', 'If it is on, turn it off.', 'Read the load. Spread the load.'):
                    self.assertTrue(self.problems(self.CLEAN + f'   - {line}\n', kind), line)
                self.assertTrue(self.problems(self.CLEAN + '\n## Verdicts\n- Raise the limit.\n', kind))

    def test_another_kind_is_not_read(self):
        self.assertEqual(self.problems(self.CLEAN + '   - Find why.\n', 'concept'), [])

    def test_the_name_of_a_step_is_no_order(self):
        step = '8. Balance (ClusterComputeResource). '
        self.assertEqual(self.problems(self.CLEAN + step + 'Read the imbalance.\n', 'decision-tree'), [])
        self.assertTrue(self.problems(self.CLEAN + step + 'Balance the hosts.\n', 'decision-tree'))

    def test_another_section_is_not_read(self):
        self.assertEqual(self.problems('# F\n\n## Symptom\n- The steps look for why.\n\n' + self.CLEAN[8:]), [])


class ReasonLineTest(unittest.TestCase):  # T-E2-101a
    META = {'retriever_guide': 'troubleshooting', 'pillar': ['performance']}
    CLEAN = '# Flow\n\n## Checks\n\n1.1 Step.\n   - Read the metric. See [x](x.md).\n\n## Misconceptions\n- y\n'

    def problems(self, body, pending=(), meta=None):
        return rules_check.reason_line_problems('x/y', meta or self.META, body, pending)

    def plant(self, line):
        return self.CLEAN.replace('## Misc', line + '\n\n## Misc')

    def test_a_flow_without_a_theory_line_passes(self):
        self.assertEqual(self.problems(self.CLEAN), [])

    def test_each_form_of_theory_line_fails(self):
        for form in ('   - Reason: because.', '   - Reasons: a, b.', '   - Reason to start here: x.', '   - Example: 3 of 4.',
                     '   - Examples: x.', '   - For example: x.', '   - why: x.', '   - Because the host waits.', '   - Why do we read it?',
                     '   - REASON: x.', '1. Example: x.', 'Reason: x.'):
            with self.subTest(form=form):
                self.assertTrue(self.problems(self.plant(form)), form)

    def test_an_inline_reason_fails(self):
        self.assertTrue(self.problems(self.CLEAN.replace('the metric.', 'the metric. Reason: it hides the VM.')))

    def test_an_example_heading_fails(self):
        self.assertTrue(self.problems(self.CLEAN.replace('## Misc', '## Example: busy host\n- x\n\n## Misc')))

    def test_a_line_in_a_step_section_fails(self):
        body = '# F\n\n## Step a\n- Reason: x.\n\n## Misconceptions\n- y\n'
        self.assertTrue(self.problems(body))

    def test_a_clean_step_flow_passes(self):
        self.assertEqual(self.problems('# F\n\n## Step a\n- Read x.\n\n## Misconceptions\n- y\n'), [])

    def test_a_reason_in_misconceptions_passes(self):
        self.assertEqual(self.problems(self.CLEAN.replace('- y', '- Reason: it is not a step here. The flow x checks it.')), [])

    def test_a_flow_without_checks_step_or_verdicts_fails(self):
        self.assertTrue(self.problems('# F\n\n## Procedure\n- Read x.\n\n## Misconceptions\n- y\n'))

    def test_a_decision_tree_with_verdicts_passes(self):
        tree = {'retriever_guide': 'decision-tree', 'pillar': ['performance']}
        self.assertEqual(self.problems('# T\n\n## Verdicts\n- Stop -> add vCPUs.\n\n## Misconceptions\n- y\n', meta=tree), [])

    def test_a_listed_flow_with_a_line_passes(self):
        self.assertEqual(self.problems(self.plant('   - Reason: x.'), ['x/y']), [])

    def test_a_listed_flow_without_a_line_fails(self):
        self.assertTrue(self.problems(self.CLEAN, ['x/y']))

    def test_a_file_that_is_no_performance_flow_passes(self):
        self.assertEqual(self.problems('## Checks\n- Reason: x\n', meta={'retriever_guide': 'metric', 'pillar': ['performance']}), [])

    def test_a_pending_id_that_matches_no_flow_fails(self):
        import knowledge_loader
        docs = knowledge_loader.load()[0]
        real = next(i for i, d in docs.items() if 'performance' in d.tags('pillar') and 'troubleshooting' in d.tags('retriever_guide'))
        self.assertEqual(rules_check.unmatched_pending([real, 'no/such-flow'], docs), ['no/such-flow'])
