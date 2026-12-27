"""Tests of the flow executor (flow_executor.py). Run: python3 -m unittest harness/test_flow_executor.py (from the repository root)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import flow_executor  # noqa: E402
from test_support import DOCS  # noqa: E402


class FlowTest(unittest.TestCase):
    def test_every_flow_parses(self):
        self.assertEqual(flow_executor.check(DOCS), [])
        self.assertGreaterEqual(len(flow_executor.flow_ids(DOCS)), 12)

    def test_step_and_reference(self):
        out = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow', '3.1')
        self.assertEqual((out['of'], out['follow_ups'], out['refers_to']), (11, ['3.1.1'], ['3.1.1', '3.2', '3.3']))
        back = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow', '3.1.1')
        self.assertEqual(back['refers_to'], ['3.1', '1.2'])  # step 1.2 is a step of this flow now
        snap = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow', '3.3')
        self.assertEqual(snap['refers_to'], [])  # step 2.4 is a step of VM Storage slow, not of this flow

    def test_dotted_step_and_reference(self):
        out = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow', '2.2')
        self.assertEqual((out['of'], out['runs_beside'], out['follow_ups'], out['refers_to']), (11, ['2.1', '2.3', '2.4'], ['2.2.1'], ['2.2.1']))
        first = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow', '1.1')
        self.assertEqual(first['runs_beside'], ['1.2'])  # Consumption opens the ESXi flow, and Contention is read in every case (author, 2026-12-23)

    def test_mermaid_left_out_of_model_text(self):
        d = DOCS['vsphere/technology/cpu/troubleshooting/vm-cpu-slow']
        self.assertIn('```mermaid', open(d.path).read())
        self.assertNotIn('```mermaid', d.body)
        self.assertIn('## Checks\n', d.body)

    def test_file_links_reduced_to_id(self):
        d = DOCS['vsphere/technology/cpu/troubleshooting/vm-cpu-slow']
        self.assertIn('](', open(d.path).read().split('## Metadata')[0])
        self.assertNotIn('.md)', d.body)
        self.assertIn('`vsphere/object-types/vm/troubleshooting/vm-slow`', d.body)

    def test_lettered_steps(self):
        out = flow_executor.run(DOCS, 'vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm')
        self.assertEqual(len(out['steps']), 4)
        self.assertTrue(out['steps'][0].startswith('a. '))

    def test_a_step_of_another_flow_is_not_a_step_of_this_one(self):
        names = {'x/vm-cpu-slow': 'VM CPU slow'}

        def own(t):
            return flow_executor.step_numbers(flow_executor.own_text(t, names))
        for t, cited in (('Return to step 1.2 of the flow → `x/vm-cpu-slow`, and', ['1.2']), ('the flow that step 1.2 of VM CPU slow names', ['1.2']),
                         ('See [`x/vm-cpu-slow`](vm-cpu-slow.md), step 1.2, or', ['1.2']), ('Entered from `x/vm-cpu-slow` (step 1.2)', ['1.2']),
                         ('See `x/vm-cpu-slow`, Step 1.2', ['1.2']), ('from step 2.1, step 2.2 or step 2.2.1 of [`x/vm-cpu-slow`](y.md)', ['2.1', '2.2', '2.2.1']),
                         ('Steps 2.1, 2.2 and 2.9.1 of the flow [`x/vm-cpu-slow`](y.md)', ['2.1', '2.2', '2.9.1'])):
            self.assertEqual(own(t), [], t)
            self.assertEqual([(f, n) for _, f, n in flow_executor.cited_steps(t, names)], [('x/vm-cpu-slow', cited)], t)
        for t, steps in (('→ step 2.', ['2']), ('step 2 of this flow found', ['2']), ('steps 2 and 3', ['2', '3']), ('`numa.nodeAffinity`. → step 2', ['2']),
                         ('Read `Mem.Setting`, step 99.', ['99']), ('See step 99 of Host things.', ['99']), ('step 1, 5 VMs', ['1']), ('steps 2.1-2.9', ['2.1', '2.9']), ('steps 2.1 & 2.9', ['2.1', '2.9']),
                         ('step 2.1/2.9', ['2.1', '2.9']), ('step **2.9**, then', ['2.9']), ('steps **2.1** and `2.9`', ['2.1', '2.9']), ('step 2 - 3 hosts', ['2'])):
            self.assertEqual(own(t), steps, t)
            self.assertEqual(flow_executor.cited_steps(t, names), [], t)

    def test_a_number_with_a_letter_is_never_a_shorter_number(self):  # T-E2-083a
        self.assertEqual(flow_executor.step_numbers('See step 2.2.1a, step 3b and steps 2.1 or 2.4a.'), ['2.2.1a', '3b', '2.1', '2.4a'])

    def test_a_step_beside_other_words_must_exist_in_every_flow(self):  # the checks of the numbered flows are as strict as before
        import copy
        for i in flow_executor.flow_ids(DOCS):
            for words in ('Read `Mem.Setting`, step 99.', 'See step 99 of Host things.'):
                d = copy.copy(DOCS[i])
                k = next(n for n, s in enumerate(d.sections) if s[0].lower().startswith(('checks', 'step')))
                d.sections = [(h, t.rstrip() + '\n   - ' + words if n == k else t) for n, (h, t) in enumerate(d.sections)]
                found = [m for f, m in flow_executor.check({**DOCS, i: d}) if f == i]
                self.assertTrue(any('step 99, which does not exist' in m for m in found), (i, words, found))

    LONG = ('## Checks\nSteps of one phase are independent.\n\n### 1. Problem\nRead it.\n\n1.1 Ready (VirtualMachine).\n   - If high, → phase 2.\n\n'
            '### 2. Cause\nDo this phase only when Ready is high.\n\n2.1 Limit (VirtualMachine).\n   - Set → step 2.1.1.\n\n2.1.1 Pool.\n   - Read.\n\n'
            '2.1.1.1.1.1.1 Deep.\n   - Read 2.5 GB. See step 2.1.1.\n\n2.10 Affinity.\n   - Read.\n')

    def long_flow(self):
        class Doc:
            id, title, meta = 'x', 'X', {'retriever_guide': 'troubleshooting'}
            sections = [('Checks', self.LONG)]
        return Doc()

    def test_a_number_of_seven_parts_is_read_whole(self):  # T-E2-083a
        d = self.long_flow()
        self.assertEqual([k for k, _ in flow_executor.steps_of(d)], ['1.1', '2.1', '2.1.1', '2.1.1.1.1.1.1', '2.10'])
        self.assertEqual(flow_executor.step_numbers('Go to step 2.4.1. Then step 2.1.1.1.1.1.1, step 3.'), ['2.4.1', '2.1.1.1.1.1.1', '3'])
        out = flow_executor.run({'x': d}, 'x', '2.1.1.1.1.1.1')
        self.assertEqual((out['step'], out['refers_to'], out['opened_by']), ('2.1.1.1.1.1.1', ['2.1.1'], '2.1.1.1.1.1'))

    def test_dotted_flow_names_no_next_step(self):  # T-E2-083a
        docs = {'x': self.long_flow()}
        out = flow_executor.run(docs, 'x', '2.1')
        self.assertEqual((out['phase'], out['opened_by'], out['runs_beside'], out['follow_ups']), ('2', None, ['2.10'], ['2.1.1']))
        self.assertNotIn('next', out)
        whole = flow_executor.run(docs, 'x')
        self.assertEqual(whole['phases'][1], {'phase': '2', 'name': 'Cause', 'text': 'Do this phase only when Ready is high.'})
        self.assertNotIn('in order', whole['rule'])

    def test_a_long_number_that_names_no_step_fails(self):  # T-E2-083b
        d = self.long_flow()
        d.sections = [('Checks', self.LONG.replace('See step 2.1.1.', 'See step 2.1.7.'))]
        self.assertIn(('x', 'step 2.1.1.1.1.1.1 refers to step 2.1.7, which does not exist'), flow_executor.check({'x': d}))

    def test_step_numbers_are_no_search_words(self):  # T-E2-083d
        import knowledge_search
        text = '2.2.1 Share (VirtualMachine).\n   - If Ready is above 5%, → step 2.1.1. See steps 2.1, 2.3 and 2.4.\n7. Log.'
        words = knowledge_search.tokens(knowledge_search.STEP_NUMBERS.sub('', text))
        self.assertEqual([w for w in words if w[0].isdigit()], ['5'])
        for value in ('6 months retention', 'steps 4x, 2x, 1x', 'step 5% higher'):  # numbers that name no step stay words
            self.assertEqual(knowledge_search.STEP_NUMBERS.sub('', value), value)

    def test_unknown(self):
        self.assertIn('flows', flow_executor.run(DOCS, 'vsphere/technology/cpu/metrics/virtual-motherboard/ready'))
