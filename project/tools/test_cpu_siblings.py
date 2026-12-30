"""T-E2-103 for the four CPU flows (batch 1 of project/sibling-check-plan.md, moved to a phase of its own by R-E2-103): each flow has the
check "Am I alone?" as the only step of the phase "2. Am I alone?", leads in from the problem steps that find a contention or a speed effect
and from no consumption step, reads every counter of the problem phase on the siblings, links the shared reading and names its hand-offs and the settings of its object, uses the result of the flow that opened it, and is off the list `sibling_follow_up`. Each fault is planted
in a copy of the text. Run: python3 -m unittest project/tools/test_cpu_siblings.py"""
import os
import re
import unittest

KB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge')
CPU = 'vsphere/technology/cpu/troubleshooting/'
VALUES = os.path.join(KB, '..', 'project', 'tools', 'rules_check_values.yaml')

# flow id -> (object of its step, counters it reads on the siblings, flows it opens)
FLOWS = {
    CPU + 'vm-cpu-slow': ('VirtualMachine', ('Ready', 'Co-stop', 'Overlap', 'Other Wait', 'VM CPU Usage below VM CPU Run'), ('esxi-cpu-slow', 'resource-pool-cpu-slow')),
    CPU + 'esxi-cpu-slow': ('HostSystem', ('Ready', 'Co-Stop', 'Overlap', 'Other Wait', 'host speed'), ('cluster-cpu-slow',)),
    CPU + 'resource-pool-cpu-slow': ('ResourcePool', ('Ready', 'Co-stop'), ('esxi-cpu-slow', 'cluster-cpu-slow')),
    'guest-os/cpu/guest-os-cpu-queue-high': ('Guest OS', ('Guest CPU Run Queue per vCPU',), ('vm-folder-slow',)),
}
WORDS = ('sp5-framework/performance/am-i-alone', 'outlier', 'setting', 'Own cause')   # what differs in the object; the reading is in the shared file (R-E2-103)
NOT_IN_STEP = ('background', 'more than half', 'share alone', 'small set', 'concentration', 'one window')   # the shared file holds them


def read(flow_id):
    with open(os.path.join(KB, flow_id + '.md'), encoding='utf-8') as f:
        return f.read()


def ask_phase(text):
    found = re.search(r'^### 2\. Am I alone\?\n(.*?)(?=^### )', text, re.M | re.S)
    return found.group(1) if found else ''


def ask_step(text):
    found = re.search(r'^2\.1 Am I alone\? \((.*?)\)\.\n(.*?)(?=^### )', ask_phase(text) + '### ', re.M | re.S)
    return (found.group(1), found.group(2)) if found else (None, '')


def chart(text):
    return text.split('```mermaid', 1)[1].split('```', 1)[0]


def problems(flow_id, text):
    obj, counters, opens = FLOWS[flow_id]
    out = []
    phase = ask_phase(text)
    kind, body = ask_step(text)
    if not phase or kind != obj:
        return ['no step 2.1 "Am I alone?" for this object in the phase "2. Am I alone?"']
    if re.findall(r'^\d+\.\d+(?:\.\d+)? ', phase, re.M) != ['2.1 ']:
        out.append('the phase holds more than the one step')
    after = '### 3. Load' if flow_id.endswith('esxi-cpu-slow') else '### 3. Cause'   # ESXi CPU slow: Load comes first, as before
    if after not in text or text.index('### 2. Am I alone?') > text.index(after):
        out.append('phase 3 does not follow the check')
    if re.search(r'^\d+\.\d+\.\d+ Am I alone\?', text, re.M):
        out.append('a second check stands as a follow-up')
    for c in counters:
        if c not in body:
            out.append(f'the step does not read {c} on the siblings')
    for w in WORDS:
        if w.lower() not in body.lower():
            out.append(f'the step lacks "{w}"')
    for w in NOT_IN_STEP:
        if w in body.lower():
            out.append(f'the step restates "{w}", which the shared file holds')
    for f in opens:
        if f'`{f}`' not in body and f'/{f}`' not in body:
            out.append(f'the step does not open {f}')
    if 'subgraph Alone["2. Am I alone?"]' not in chart(text) or 'S21["2.1 Am I alone?"]' not in chart(text):
        out.append('the chart has no phase 2 with step 2.1')
    return out


class CpuSiblings(unittest.TestCase):
    def test_every_cpu_flow_has_the_phase(self):
        for flow_id in FLOWS:
            self.assertEqual(problems(flow_id, read(flow_id)), [], flow_id)

    def test_the_reading_line_sits_inside_the_step(self):   # at column 0 it would end the step's list, and the bullets after it would nest under it
        for flow_id in FLOWS:
            _, body = ask_step(read(flow_id))
            lines = [l for l in body.split('\n') if l.strip().startswith('- ')]
            self.assertTrue(lines[0].lstrip().startswith('- Reading:'), flow_id)
            self.assertEqual({len(l) - len(l.lstrip()) for l in lines}, {len(lines[0]) - len(lines[0].lstrip())}, flow_id)

    def test_a_missing_part_fails(self):
        for flow_id in FLOWS:
            text = read(flow_id)
            _, body = ask_step(text)
            for word in WORDS:
                broken = re.sub(re.escape(word), 'x', body, flags=re.I)
                self.assertTrue(problems(flow_id, text.replace(body, broken)), (flow_id, word))
            for counter in FLOWS[flow_id][1]:
                self.assertTrue(problems(flow_id, text.replace(body, body.replace(counter, 'x'))), (flow_id, counter))
            self.assertTrue(problems(flow_id, text.replace('### 2. Am I alone?', '### 2. Look')), flow_id)

    def test_the_four_flows_are_off_the_follow_up_list(self):
        with open(VALUES, encoding='utf-8') as f:
            follow_up = f.read().split('sibling_follow_up:', 1)[1].split('\n\n', 1)[0]
        for flow_id in FLOWS:
            self.assertNotIn(flow_id, follow_up)

    def test_consumption_does_not_lead_to_the_check(self):  # R-E2-103: a parent never raises the consumption of its children
        vm = chart(read(CPU + 'vm-cpu-slow'))
        self.assertNotIn('Run above 95%| Alone', vm)
        self.assertRegex(vm, r'S11 -->\|Usage below Run[^|]*\| Alone')
        self.assertRegex(vm, r'S12 -->\|a counter is not green\| Alone')
        self.assertRegex(vm, r'Run above 95%\|\s*TN')
        phase = ask_phase(read(CPU + 'vm-cpu-slow'))
        self.assertIn('Run above 95%', phase.split('2.1 Am I alone?')[0])
        guest = chart(read('guest-os/cpu/guest-os-cpu-queue-high'))
        self.assertNotRegex(guest, r'S12 -->[^\n]*Alone')   # Per vCPU time is consumption
        self.assertRegex(guest, r'S11 -->[^\n]*Alone')

    def test_the_check_is_not_the_entry_past_its_own_phase(self):
        esxi = read(CPU + 'esxi-cpu-slow')
        self.assertIn('(esxi-cpu-slow.md), at phase 2', read(CPU + 'vm-cpu-slow'))   # a busy host is entered at its check
        self.assertIn('step 3.2 of VM CPU slow', ask_phase(esxi).split('2.1 Am I alone?')[0])

    def test_no_step_of_the_old_numbers_remains(self):
        vm = read(CPU + 'vm-cpu-slow')
        self.assertNotIn('1.2.1', vm)
        self.assertNotIn('3.1.1 ESXi build', vm)
        self.assertIn('4.1.1 ESXi build', vm)
        self.assertNotIn('1.1.1 Am I alone', read(CPU + 'resource-pool-cpu-slow'))
        self.assertNotIn('1.1.1 Am I alone', read('guest-os/cpu/guest-os-cpu-queue-high'))


if __name__ == '__main__':
    unittest.main()
