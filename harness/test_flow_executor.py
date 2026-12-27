"""Tests of the flow executor (flow_executor.py). Run: python3 -m unittest harness/test_flow_executor.py (from the repository root)."""
import datetime
import json
import os
import re
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import answer_modes  # noqa: E402
import answer_jobs  # noqa: E402
import answer_progress  # noqa: E402
import answer_service  # noqa: E402
import answer_prompts  # noqa: E402
import flow_decisions  # noqa: E402
import flow_executor  # noqa: E402
import knowledge_loader  # noqa: E402
from knowledge_search import Retriever  # noqa: E402
from model_client import MockClient  # noqa: E402
from test_support import CAT, CHUNKS, DOCS  # noqa: E402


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


VM_CPU = 'vsphere/technology/cpu/troubleshooting/vm-cpu-slow'
DATASTORE = next(i for i in DOCS if i.endswith('/datastore-slow'))
KERNEL, DEVICE = 'flow-esxi-disk-kernel-latency', 'flow-esxi-disk-device-latency'   # above 0.5 ms, above 5 ms


class ByStep(MockClient):
    """A model that gives the line of each number it is asked for (phase lines too), and `answer` to every other request. `lines`:
    {number: 'yes | reading | flow'}. asked: the numbers of each phase call. sent: its text. written: the messages of the answers."""

    def __init__(self, lines, case=None, answer='Check the queue.'):
        super().__init__()
        self.lines, self.case, self.answer, self.asked, self.sent, self.written = lines, case, answer, [], [], []

    def chat(self, model, messages, **kw):
        reply = {'tool_calls': [], 'finish_reason': 'stop', 'prompt_tokens': 1, 'completion_tokens': 1, 'latency': 0}
        if messages[0]['content'] == flow_decisions.DECIDE:
            text = messages[1]['content']
            numbers = text.rsplit('Write the lines of: ', 1)[1].rstrip('.').split(', ')
            self.asked.append(numbers)
            self.sent.append(text)
            return {**reply, 'content': '\n'.join(f'{n} | {self.lines.get(n, "yes | - | -")}' for n in numbers)}
        if kw.get('deterministic'):
            return {**reply, 'content': json.dumps(self.case or {})}
        self.written.append(messages)
        return {**reply, 'content': self.answer}


def made(text, steps=None):
    return knowledge_loader.Doc('x.md', {'id': 'x/made-up-slow', 'retriever_guide': 'troubleshooting', **({'steps': steps} if steps else {})},
                                f'# Made up slow\n\n## Checks\n{text}')


def metric(name, value, unit='ms', object=None):
    return {'name': name, 'value': value, 'unit': unit, 'object': object}


class FlowRunTest(unittest.TestCase):
    """R-E2-096: code goes through the phases, with a fake model (T-E2-096a)."""
    THREE = ('### 1. Problem\n\n1.1 Load (HostSystem).\n   - Read the load.\n\n1.2 Queue (HostSystem).\n   - Read the queue.\n\n'
             '### 2. Cause\nDo this phase only when Load is high. Do all the steps.\n\n2.1 Limit (HostSystem).\n   - Read the limit.\n\n'
             '2.1.1 Share (HostSystem).\n   - Do this step only when Limit is not high.\n\n2.2 Size (HostSystem).\n   - Read the size.\n\n'
             '### 3. Rest\nDo this phase only when Queue is high.\n\n3.1 Log (HostSystem).\n   - Read the log.\n')

    def go(self, doc, lines=None, metrics=(), docs=None):
        """(the client, {step: its row}, {phase: its state}, the whole output)."""
        cli, trace = ByStep(lines or {}), []
        case = {'metrics': list(metrics)}
        out = flow_decisions.run(cli, 'mock', doc, 'Why is it slow?', case, json.dumps(case), Retriever(DOCS, CHUNKS), docs or DOCS, CAT, trace, {})
        self.assertEqual([s['action'] for s in trace], ['flow_phase'] * len(cli.asked) + ['flow_executor'])
        self.assertEqual(trace[-1]['output'], out)
        return cli, {r['step']: r for r in out['steps']}, {p['phase']: (p['state'], p['by']) for p in out['phases']}, out

    def test_every_dotted_flow_can_run(self):
        flows = [d for i, d in DOCS.items() if flow_decisions.flow_for(DOCS, {i: 'flow'})]
        self.assertGreaterEqual(len(flows), 24)
        self.assertGreater(sum(not d.meta.get('steps') for d in flows), 0)
        for d in flows:
            titles = {k: flow_decisions.title_of(t) for k, t in flow_executor.steps_of(d)}
            self.assertEqual(len(set(titles.values())), len(titles), d.id)
            for number, _, text in flow_executor.phases_of(d):   # each condition names the step that it reads
                condition = flow_decisions.condition_of(text)
                self.assertEqual(bool(condition), 'Do this phase only' in text, d.id)
                self.assertTrue(not condition or flow_decisions.steps_read(condition, titles), (d.id, number))

    def test_the_phases_run_in_order_in_one_call_each(self):
        cli, rows, phases, _ = self.go(made(self.THREE), {'1.1': 'yes | high: 90% | -', '1.2': 'yes | high | -', 'phase 2': 'yes | - | -', 'phase 3': 'yes | - | -', '2.1': 'yes | low | -'})
        self.assertEqual(cli.asked, [['1.1', '1.2', 'phase 2', 'phase 3'], ['2.1', '2.1.1', '2.2'], ['3.1']])
        self.assertEqual({p: s for p, (s, _) in phases.items()}, {'1': 'runs', '2': 'runs', '3': 'runs'})
        self.assertIn('Do this phase only when Load is high.', cli.sent[1])   # each call carries the condition of its own phase
        self.assertIn('[1.1] Load: known; high: 90%', cli.sent[1])
        self.assertEqual({r['by'] for r in rows.values()}, {'model'})

    def test_a_skipped_phase_leaves_out_its_steps(self):
        cli, rows, phases, _ = self.go(made(self.THREE), {'1.1': 'yes | low | -', '1.2': 'yes | high | -', 'phase 2': 'no | - | -', 'phase 3': 'yes | - | -'})
        self.assertEqual(cli.asked, [['1.1', '1.2', 'phase 2', 'phase 3'], ['3.1']])
        self.assertEqual([rows[k]['state'] for k in ('2.1', '2.1.1', '2.2', '3.1')], ['left out'] * 3 + ['to read'])
        self.assertEqual(phases['2'], ('left out', 'model'))

    def test_vm_cpu_slow_decides_phase_3_in_the_call_of_phase_1(self):
        cli, rows, phases, _ = self.go(DOCS[VM_CPU], {'1.2': 'yes | Other Wait 20% is above its row | -', 'phase 2': 'no | - | -', 'phase 3': 'yes | - | -'})
        self.assertEqual(cli.asked, [['1.1', '1.2', 'phase 2', 'phase 3'], ['3.1', '3.1.1', '3.2', '3.3']])
        self.assertEqual((phases['2'][0], phases['3'][0], rows['2.2.1']['state']), ('left out', 'runs', 'left out'))
        self.assertIn('\nflow-vm-cpu-other-wait: Peak CPU Other Wait (%) > 1 %', cli.sent[0])   # the call holds the limits that its steps name
        self.assertIn('VirtualMachine/Memory Wait: Peak memory wait (%) green below 0.5 %', self.go(DOCS['vsphere/technology/memory/vm-memory-slow'])[0].sent[0])

    def test_the_last_call_that_ran_decides_a_condition_that_reads_a_skipped_phase(self):
        flow = DOCS['vsphere/technology/cpu/troubleshooting/esxi-cpu-slow']   # phase 3 reads a step of phase 2, or Host speed of phase 1
        said = {'1.1': 'yes | none waits | -', '1.2': 'yes | far below the base frequency | -', 'phase 2': 'no | - | -', 'phase 3': 'yes | - | -'}
        cli, _, phases, _ = self.go(flow, said)
        self.assertIn('phase 3', cli.asked[0])
        self.assertEqual([phases[p][0] for p in '1234'], ['runs', 'left out', 'runs', 'left out'])
        cli, _, phases, _ = self.go(flow, {**said, 'phase 2': 'yes | - | -', '2.1': 'yes | high | -'})
        self.assertIn('phase 3', cli.asked[1])   # the phase ran, so its call asks again

    def test_code_decides_a_step_and_the_conditions_that_read_it(self):
        text = self.THREE.replace('Load', 'Kernel latency (KAVG)').replace('Queue', 'Device latency (DAVG)').replace('1.1 K', '1.1 K')
        text = text.replace('when Kernel latency (KAVG) is high', 'when Kernel latency is high').replace('when Device latency (DAVG) is', 'when Device latency is')
        doc = made(text, [{'step': '1.1', 'kind': 'metric', 'test': KERNEL}, {'step': '1.2', 'kind': 'metric', 'test': DEVICE}])
        cli, rows, phases, _ = self.go(doc, {}, [metric('KAVG', 3), metric('DAVG', 2)])
        self.assertEqual(cli.asked, [['2.1', '2.1.1', '2.2']])   # no call for phase 1, none for a condition, none for phase 3
        self.assertEqual((phases['2'], phases['3']), (('runs', 'code'), ('left out', 'code')))
        self.assertEqual((rows['1.1']['by'], rows['1.1']['value'], rows['1.1']['result']), ('code', '3 ms', '3 ms: above its limit (> 0.5 ms)'))
        self.assertEqual(rows['1.2']['result'], '2 ms: not above its limit (> 5 ms)')

    def test_words_of_a_condition_that_code_reads(self):
        titles = {'1.1': 'Kernel latency (KAVG)', '1.2': 'Load and queue'}
        for words, past, within in (('Kernel latency is high', 'yes', 'no'), ('Kernel latency (step 1.1) is not green', 'yes', 'no'),
                                    ('Kernel latency is not above its row', 'no', 'yes'), ('Kernel latency is green', 'no', 'yes'),
                                    ('Kernel latency shows errors or drops', 'yes', 'no'), ('step 1.1 shows no wait', 'no', 'yes')):
            self.assertEqual([flow_decisions.by_results(words, ['1.1'], titles, {'1.1': h}) for h in (True, False)], [past, within], words)
        for words, want in (('Kernel latency is high, or when Load and queue is high', 'yes'), ('Kernel latency is high and Load and queue is high', 'no')):
            self.assertEqual(flow_decisions.by_results(words, ['1.1', '1.2'], titles, {'1.1': True, '1.2': False}), want, words)

    def test_a_follow_up_goes_with_its_parent(self):
        flow = ('### 1. Problem\n\n1.1 Kernel latency (KAVG) (HostSystem).\n   - Read it.\n\n1.1.1 Queue depth (HostSystem).\n'
                '   - Do this step only when Kernel latency is high.\n\n1.2 Paths (HostSystem).\n   - Read them.\n')
        cli, rows, _, _ = self.go(made(flow), {'1.1': 'yes | low | -', '1.1.1': 'no | - | -'})   # the model decides the parent
        self.assertEqual((cli.asked, rows['1.1.1']['state']), ([['1.1', '1.1.1', '1.2']], 'left out'))
        doc = made(flow, [{'step': '1.1', 'kind': 'metric', 'test': KERNEL}])   # code decides the parent
        cli, rows, _, _ = self.go(doc, {}, [metric('kernel latency', 0.2)])
        self.assertEqual((cli.asked, rows['1.1.1']['state'], rows['1.1.1']['by']), ([['1.2']], 'left out', 'code'))
        self.assertIn('decided: 0.2 ms: not above its limit', cli.sent[0])
        self.assertEqual(self.go(doc, {}, [metric('kernel latency', 3)])[0].asked, [['1.1.1', '1.2']])

    def test_the_model_cannot_undo_a_condition_that_code_found_to_hold(self):
        doc = made('### 1. Problem\n\n1.1 Kernel latency (KAVG) (HostSystem).\n   - Read it.\n\n1.1.1 Queue depth (HostSystem).\n'
                   '   - Do this step only when Kernel latency is high.\n', [{'step': '1.1', 'kind': 'metric', 'test': KERNEL}])
        for said in ('no', 'unknown'):
            for reading, state in (('-', 'to read'), ('32', 'known')):
                cli, rows, _, _ = self.go(doc, {'1.1.1': f'{said} | {reading} | -'}, [metric('KAVG', 3)])
                self.assertEqual((cli.asked, rows['1.1.1']['state']), ([['1.1.1']], state), (said, reading))
                self.assertIn('The condition of this step holds: do not judge it again.', cli.sent[0])

    def test_two_values_of_unnamed_hosts_point_to_the_question(self):
        doc = made('### 1. Problem\n\n1.1 Kernel latency (KAVG) (HostSystem).\n   - Read it.\n', [{'step': '1.1', 'kind': 'metric', 'test': KERNEL}])
        _, rows, _, _ = self.go(doc, {}, [metric('KAVG', 3), metric('KAVG', 0.1)])
        self.assertIn('the question says which value belongs to which object', rows['1.1']['result'])
        _, rows, _, _ = self.go(doc, {}, [metric('KAVG', 3)])
        self.assertNotIn('which object', rows['1.1']['result'])

    def test_a_code_step_under_a_model_step_keeps_its_condition(self):
        doc = made('### 1. Problem\n\n1.1 Load (HostSystem).\n   - Read it.\n\n1.1.1 Kernel latency (KAVG) (HostSystem).\n   - Do this step only when Load is high.\n',
                   [{'step': '1.1.1', 'kind': 'metric', 'test': KERNEL}])
        for said, state in (('yes', 'known'), ('no', 'left out'), ('unknown', 'open')):
            cli, rows, _, _ = self.go(doc, {'1.1': 'yes | read | -', '1.1.1': f'{said} | - | -'}, [metric('KAVG', 3)])
            self.assertEqual((cli.asked, rows['1.1.1']['state'], rows['1.1.1']['value']), ([['1.1', '1.1.1']], state, '3 ms'))

    def test_a_step_under_a_left_out_step_is_left_out(self):
        _, rows, _, _ = self.go(made('### 1. Problem\n\n1.1 Load.\n   - Read.\n\n1.1.1 Share.\n   - Do this step only when Load is high.\n\n'
                                     '1.1.1.1 Pool.\n   - Do this step only when Share is low.\n'), {'1.1': 'yes | low | -', '1.1.1': 'no | - | -', '1.1.1.1': 'yes | low | -'})
        self.assertEqual((rows['1.1.1.1']['state'], rows['1.1.1.1']['by']), ('left out', 'code'))

    def test_a_reply_without_a_line_leaves_the_step_open(self):
        self.assertEqual(flow_decisions.parse('**2.1** | yes | busy | -\nI think 2.2 is fine\n- 2.3 | no | - | -\nPhase 3 | unknown'),
                         {'2.1': ('yes', 'busy', ''), '2.3': ('no', '', ''), 'phase 3': ('unknown', '', '')})
        self.assertEqual(flow_decisions._state(None, flow_decisions.KNOWN)[0], 'open')


class FlowReadingTest(unittest.TestCase):
    """The readings that the user gave, those that are missing, and the hand-offs (T-E2-096b)."""
    go = FlowRunTest.go
    THREE = FlowRunTest.THREE

    def asked(self, doc, out):
        return flow_decisions.question_for(doc, out, DOCS)

    def test_a_given_reading_is_not_asked_for_again(self):
        flow = DOCS[DATASTORE]
        for k, d in (('KAVG', 'DAVG'), ('kernel latency KAVG', 'DAVG'), ('Kernel latency', 'Device latency'), ('esxtop KAVG', 'host device latency')):
            cli, rows, _, out = self.go(flow, {}, [metric(k, 3), metric(d, 2)])
            self.assertEqual((rows['2.1']['value'], rows['2.3']['value']), ('3 ms', '2 ms'), k)
            self.assertIsNone(self.asked(flow, out))
            self.assertFalse({'2.1', '2.3'} & {n for call in cli.asked for n in call})
        _, rows, _, _ = self.go(flow, {}, [metric('KAVG', 3000, 'us')])   # the words of the user stay, the comparison converts
        self.assertEqual(rows['2.1']['result'], '3000 us: above its limit (> 0.5 ms)')

    def test_the_values_of_two_hosts_keep_their_host(self):
        _, rows, _, _ = self.go(DOCS[DATASTORE], {}, [metric('KAVG', 6, object='esx-07'), metric('KAVG', 0.1, object='esx-08')])
        self.assertEqual(rows['2.1']['result'], '6 ms (esx-07): above its limit; 0.1 ms (esx-08): not above its limit (> 0.5 ms)')

    def test_a_step_with_no_condition_is_not_open(self):
        _, rows, _, _ = self.go(made('### 1. Problem\n\n1.1 Load.\n   - Read it.\n\n1.2 Tools.\n   - Do this step only when the Guest OS is Windows.\n'),
                                {'1.1': 'unknown | - | -', '1.2': 'unknown | - | -'})
        self.assertEqual((rows['1.1']['state'], rows['1.2']['state']), ('to read', 'open'))

    def test_only_the_text_of_the_phase_can_leave_out_a_step_with_no_condition(self):
        said = {'1.1': 'yes | high | -', '1.2': 'yes | low | -', 'phase 2': 'yes | - | -', 'phase 3': 'no | - | -', '2.2': 'no | - | -'}
        cli, rows, _, _ = self.go(made(self.THREE), said)
        self.assertEqual(rows['2.2']['state'], 'to read')
        self.assertIn('The condition of this phase holds', cli.sent[1])
        _, rows, _, _ = self.go(made(self.THREE.replace('Do all the steps.', 'If only Load opens this phase, leave out the size.')), said)
        self.assertEqual(rows['2.2']['state'], 'left out')

    def test_a_value_that_code_cannot_compare_goes_to_the_model(self):
        for unit in ('', None, 'IOPS'):
            cli, rows, _, _ = self.go(DOCS[DATASTORE], {'2.1': 'yes | KAVG 3 is high | -'}, [metric('KAVG', 3, unit)])
            self.assertTrue(any('2.1' in call for call in cli.asked), unit)
            self.assertEqual((rows['2.1']['by'], rows['2.1']['value']), ('model', 'KAVG 3 is high'))

    def test_the_latency_of_another_object_is_not_taken(self):
        _, rows, _, _ = self.go(DOCS[DATASTORE], {}, [metric('Guest OS disk latency', 40, object='Guest OS')])
        self.assertEqual(rows['2.8']['state'], 'to read')

    def test_one_missing_reading_that_decides_a_branch_is_asked_once(self):
        flow = DOCS[DATASTORE]
        ask = self.asked(flow, self.go(flow, {}, [metric('KAVG', 3)])[3])
        self.assertTrue(ask.startswith('CLARIFY:\n1. Can you read the device latency in ESXi Disk (device) metrics, for each host for the slow period'), ask)
        self.assertNotIn('KAVG', ask)

    def test_a_missing_follow_up_is_answered_and_not_asked(self):
        said = {'1.1': 'yes | - | -', '1.2': 'yes | Other Wait 22% | -', 'phase 2': 'no | - | -', 'phase 3': 'yes | - | -'}
        _, rows, _, out = self.go(DOCS[VM_CPU], said)
        self.assertEqual((rows['3.1']['state'], rows['3.1.1']['state']), ('to read', 'open'))   # Run and Idle decide only step 3.1.1
        self.assertIsNone(self.asked(DOCS[VM_CPU], out))

    def test_the_reading_that_opens_a_phase_is_asked(self):
        _, _, _, out = self.go(DOCS[VM_CPU], {'1.1': 'yes | Usage 2 GHz | -'})
        ask = self.asked(DOCS[VM_CPU], out)
        self.assertIn('Can you read the 20-second peaks of VM CPU Ready, VM CPU Co-stop and VM CPU Overlap for the slow period', ask)
        self.assertTrue(ask.endswith('because Contention decides where to look next.'))

    def test_a_question_with_no_reading_gets_both_branches(self):
        flow = DOCS[DATASTORE]
        _, rows, _, out = self.go(flow)
        self.assertIsNone(self.asked(flow, out))
        self.assertEqual(rows['2.1']['state'], 'to read')
        self.assertIn('[2.1] Kernel latency (KAVG): to read; the question does not give this reading', flow_decisions.block(flow, out))

    def test_a_later_phase_runs_and_a_condition_on_the_missing_step_is_unknown(self):
        cli, rows, phases, out = self.go(made(self.THREE), {'1.2': 'yes | high | -', 'phase 2': 'unknown | - | -', 'phase 3': 'yes | - | -'})
        self.assertEqual((phases['2'][0], phases['3'][0], rows['2.1']['state'], rows['3.1']['state']), ('open', 'runs', 'open', 'to read'))
        self.assertEqual(len(cli.asked), 2)
        self.assertIn('[phase 2] Cause: open; its condition: Load is high', flow_decisions.block(made(self.THREE), out))

    def test_a_guess_on_a_missing_reading_does_not_open_a_phase(self):
        _, _, phases, _ = self.go(made(self.THREE), {'phase 2': 'yes | - | -', 'phase 3': 'no | - | -'})
        self.assertEqual((phases['2'][0], phases['3'][0]), ('open', 'open'))

    def test_a_hand_off_is_named_and_not_opened(self):
        cli, rows, _, out = self.go(DOCS[VM_CPU], {'1.1': 'yes | Usage far below Run | esxi-cpu-slow', '1.2': 'yes | green | x/not-a-flow', 'phase 2': 'no | - | -', 'phase 3': 'no | - | -'})
        self.assertEqual(rows['1.1']['next_flow'], 'vsphere/technology/cpu/troubleshooting/esxi-cpu-slow')
        self.assertIsNone(rows['1.2']['next_flow'])   # only a flow that the step names
        self.assertEqual(len(cli.asked), 1)
        self.assertIn('next flow: `vsphere/technology/cpu/troubleshooting/esxi-cpu-slow`', flow_decisions.block(DOCS[VM_CPU], out))

    def test_a_series_row_is_left_to_the_model(self):
        self.assertIsNone(CAT.step_test('change-vm-performance'))
        self.assertIsNone(CAT.step_test({'compare': 'the other hosts'}))
        doc = made('### 1. Problem\n\n1.1 VM Performance (%) (VirtualMachine).\n   - Read the change.\n', [{'step': '1.1', 'kind': 'metric', 'test': 'change-vm-performance'}])
        cli, rows, _, _ = self.go(doc, {'1.1': 'yes | 60% | -'}, [metric('VM Performance', 60, '%')])
        self.assertEqual((cli.asked, rows['1.1']['by']), ([['1.1']], 'model'))


class FlowAnswerTest(unittest.TestCase):
    """The executor in the pipeline, and its switch (T-E2-096b, T-E2-096c)."""
    CFG = {'temperature': 0.2, 'max_tokens': 100, 'search_k': 4, 'context_tokens': 6000, 'plan_section_tokens': 400, 'plan_derive_n': 8,
           'gap_followup': False, 'flow_steps': True, 'flow_executor': True, 'flow_executor_asked': True}
    SLOW = 'My datastore is slow. KAVG is 3 ms. What do I check next?'

    def answer(self, metrics=(('KAVG', 3),), kind='open', question=SLOW, answer='Check the queue.', **cfg):
        case = {'kind': 'troubleshooting', 'objects': ['datastore'], 'metrics': [metric(n, v) for n, v in metrics]}
        cli = ByStep({}, case, answer)
        res, _, trace = answer_modes.answer('agent-e2', cli, 'mock', question, [], dict(self.CFG, **cfg), Retriever(DOCS, CHUNKS), kind=kind)
        return res['content'], cli, trace

    @staticmethod
    def orders(cli):
        text = json.dumps(cli.written)
        return [json.dumps(o)[1:-1] in text for o in (answer_prompts.FLOW_STEPS, answer_prompts.FLOW_DECIDED)] + ['Decided steps of the flow' in text]

    def test_one_question_in_a_conversation_and_both_branches_in_a_single_answer(self):
        text, cli, _ = self.answer(kind='chat')
        self.assertTrue(text.startswith('CLARIFY:\n1. Can you read the device latency'), text)
        self.assertEqual(cli.written, [])
        for kind in ('open', 'chat_final'):   # after the reply of the user it never asks again
            text, cli, _ = self.answer(kind=kind)
            self.assertEqual((text, self.orders(cli)), ('Check the queue.', [False, True, True]))
            self.assertIn('[2.3] Device latency (DAVG): to read', cli.written[0][-1]['content'])

    def test_the_calls_are_the_phases_with_a_model_step_and_the_answer(self):
        _, cli, trace = self.answer()
        self.assertEqual((len(cli.asked), len(cli.written)), (4, 1))
        steps = next(s for s in trace if s['action'] == 'flow_executor')['output']['steps']
        self.assertEqual({s['by'] for s in steps}, {'code', 'model'})
        self.assertTrue(all({'step', 'by', 'value', 'result'} <= set(s) for s in steps))

    def test_the_user_reads_which_phase_runs(self):
        seen, chat, progress = [], ByStep.chat, answer_progress.Progress()

        def record(cli, model, messages, **kw):
            seen.append((progress.stage, progress.phase))
            return chat(cli, model, messages, **kw)
        ByStep.chat = record
        self.addCleanup(setattr, ByStep, 'chat', chat)
        with answer_progress.use(progress):
            self.answer()
        self.assertIn(('steps', {'number': 2, 'of': 4, 'name': 'Problem'}), seen)
        self.assertEqual([p['number'] for s, p in seen if s == 'steps'], [1, 2, 3, 4])
        self.assertEqual(seen[-1], ('write', None))

    def test_the_reader_sees_no_step_work(self):
        text, _, _ = self.answer(answer='Decided steps of the flow Datastore slow:\n[2.1] Kernel latency (KAVG): known; 3 ms\nCheck the queue.')
        self.assertEqual(text, 'Check the queue.')

    def test_only_a_request_that_asks_gets_the_executor(self):   # T-E2-096c
        written = []
        for asked, setting in ((None, True), (False, True), ('true', True), (True, False)):
            _, cli, trace = self.answer(flow_executor_asked=asked, flow_executor=setting, answer='<steps>\n1.1; do\n</steps>\nCheck the queue.')
            self.assertEqual((cli.asked, self.orders(cli)), ([], [True, False, False]), (asked, setting))
            self.assertFalse([s for s in trace if s['action'] in ('flow_phase', 'flow_executor')])
            written.append(cli.written)
        self.assertEqual(written, [written[0]] * 4)
        _, cli, _ = self.answer()
        self.assertEqual(self.orders(cli), [False, True, True])

    def test_the_request_field_reaches_the_pipeline(self):   # T-E2-096c, through the service
        case = {'kind': 'troubleshooting', 'objects': ['datastore'], 'metrics': [metric('KAVG', 3), metric('DAVG', 2)]}
        for body, setting, runs in (({'flow_executor': True}, True, True), ({}, True, False), ({'flow_executor': False}, True, False), ({'flow_executor': True}, False, False)):
            cli = ByStep({}, case)
            cfg = {**self.CFG, 'model': 'mock', 'flow_executor': setting, 'trace_dir': tempfile.mkdtemp(prefix='traces-')}
            cfg.pop('flow_executor_asked')
            answer_service.Service(cfg, cli, Retriever(DOCS, CHUNKS)).answer({'question': self.SLOW, **body})
            self.assertEqual(bool(cli.asked), runs, (body, setting))

    def test_letters_do_not_change(self):
        q = self.SLOW + '\n\nA. The queue.\nB. Nothing.'
        on, off = (self.answer(kind='choice', question=q, answer='ANSWER: A\nREASON: x', flow_executor_asked=f)[1] for f in (True, False))
        self.assertEqual((on.asked, on.written), ([], off.written))


class FlowJobTest(unittest.TestCase):
    """What the reader of a job sees while the phases run (T-E2-096g). Every model call takes 25 seconds, so the three jobs run side by side."""
    CALL_S, POLL_S = 25, 2

    @staticmethod
    def flow(second='in every case', third='in every case'):
        steps = [f'### {n}. {name}\nDo this phase {when}.\n\n{n}.1 {title} (HostSystem).\n   - Read it.\n'
                 for n, name, when, title in ((1, 'Problem', 'in every case', 'Load'), (2, 'Cause', second, 'Limit'), (3, 'Closing', third, 'Log'))]
        return made('\n'.join(steps))

    def seen(self, doc, lines):
        """Every reading of the job, polled until it ends."""
        class Slow(ByStep):
            def chat(self, model, messages, **kw):
                time.sleep(FlowJobTest.CALL_S)
                return super().chat(model, messages, **kw)
        case = {'metrics': []}

        def work(body, progress):
            """The stages of an answer that the executor stands between: the reading of the question, the phases, the writing."""
            cli, trace = answer_progress.Metered(Slow(lines), progress), []
            progress.enter('understand')
            cli.chat('mock', [{'role': 'user', 'content': 'case'}], deterministic=True)
            answer_progress.step(trace, 'understand', '', '')
            flow_decisions.run(cli, 'mock', doc, 'q', case, '{}', Retriever(DOCS, CHUNKS), DOCS, CAT, trace, {})
            cli.chat('mock', [{'role': 'user', 'content': 'write'}])
            return {'type': 'answer'}
        jobs, out = answer_jobs.JobStore(work, 1, 1, 600, 900, 5), []
        job = jobs.submit({'question': 'q'})
        job = getattr(job, 'id', job)
        while not out or out[-1]['state'] in ('queued', 'running'):
            time.sleep(self.POLL_S)
            out.append({**jobs.get(job), 'at': time.time()})
        return out

    def test_the_reader_sees_each_phase_at_work(self):
        flows = {'all': (self.flow(), {}, [1, 2, 3]),
                 'second skipped': (self.flow(second='only when Load is high'), {'1.1': 'yes | low | -', 'phase 2': 'no | - | -'}, [1, 3]),
                 'last skipped': (self.flow(third='only when Load is high'), {'1.1': 'yes | low | -', 'phase 3': 'no | - | -'}, [1, 2])}
        got, threads = {}, []
        for name, (doc, lines, _) in flows.items():
            threads.append(threading.Thread(target=lambda n=name, d=doc, s=lines: got.update({n: self.seen(d, s)})))
            threads[-1].start()
        for t in threads:
            t.join()
        names = {1: 'Problem', 2: 'Cause', 3: 'Closing'}
        for name, (_, _, order) in flows.items():
            seen = got[name]
            self.assertEqual(seen[-1]['state'], 'done', name)
            phases = [s['phase'] for s in seen if s['stage'] == 'steps' and s['state'] == 'running']
            self.assertEqual([p for i, p in enumerate(phases) if i == 0 or p != phases[i - 1]], [{'number': n, 'of': 3, 'name': names[n]} for n in order], name)
            self.assertTrue(all('phase' not in s for s in seen if s['stage'] != 'steps' or s['state'] != 'running'), name)
            self.assertTrue({'understand', 'steps', 'write'} <= {s['stage'] for s in seen}, name)
            for s in seen:
                if s['state'] == 'running':
                    self.assertLess(s['at'] - datetime.datetime.fromisoformat(s['updated_at'].replace('Z', '+00:00')).timestamp(), 10, name)
