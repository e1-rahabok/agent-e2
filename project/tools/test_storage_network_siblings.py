"""T-E2-103 for the four storage and network flows (batch 2 of project/sibling-check-plan.md): each has the check "Am I alone?" as the only step
of the phase "2. Am I alone?", leads in from the problem step, links the shared reading and holds none of it, names its hand-offs and the
settings of its object, and is off the lists `sibling_follow_up` and `sibling_text_pending`. Each fault is planted in a copy of the text.
Run: python3 -m unittest project/tools/test_storage_network_siblings.py"""
import os
import re
import unittest

KB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge')
VALUES = os.path.join(KB, '..', 'project', 'tools', 'rules_check_values.yaml')
ST, NW = 'vsphere/technology/storage/troubleshooting/', 'vsphere/technology/network/'
# flow id -> (object, flows its step opens, first phase after the check, the heading of that phase)
FLOWS = {
    ST + 'esxi-storage-slow': ('HostSystem', ('cluster-storage-slow',), '### 3. Cause'),
    ST + 'vm-storage-slow': ('VirtualMachine', ('esxi-storage-slow', 'datastore-slow'), '### 3. Cause'),
    NW + 'esxi-network-slow': ('HostSystem', ('cluster-network-slow',), '### 3. Errors and drops'),
    NW + 'vm-network-slow': ('VirtualMachine', ('esxi-network-slow', 'port-group-slow'), '### 3. Receive drops'),
}
LINK = 'sp5-framework/performance/am-i-alone'
NOT_IN_STEP = ('background', 'more than half', 'share alone', 'small set', 'concentration', 'one window')


def read(flow_id):
    with open(os.path.join(KB, flow_id + '.md'), encoding='utf-8') as f:
        return f.read()


def phase(text):
    found = re.search(r'^### 2\. Am I alone\?\n(.*?)(?=^### )', text, re.M | re.S)
    return found.group(1) if found else ''


def problems(flow_id, text):
    obj, opens, after = FLOWS[flow_id]
    out, ph = [], phase(text)
    if not ph:
        return ['no phase "2. Am I alone?"']
    if re.findall(r'^\d+\.\d+(?:\.\d+)? ', ph, re.M) != ['2.1 ']:
        out.append('the phase holds more than the one step')
    if f'2.1 Am I alone? ({obj}).' not in ph:
        out.append('no step 2.1 for this object')
    if after not in text or text.index('### 2. Am I alone?') > text.index(after):
        out.append('the next phase does not follow the check')
    if LINK not in ph:
        out.append('the step does not link the shared reading')
    out += [f'the step restates "{w}"' for w in NOT_IN_STEP if w in ph.lower()]
    out += [f'the step does not open {f}' for f in opens if f'/{f}`' not in ph and f'`{f}`' not in ph]
    if re.search(r'^\d+\.\d+\.\d+ Am I alone\?', text, re.M):
        out.append('a second check stands as a follow-up')
    chart = text.split('```mermaid', 1)[1].split('```', 1)[0]
    if 'subgraph Alone["2. Am I alone?"]' not in chart or 'S21["2.1 Am I alone?"]' not in chart:
        out.append('the chart has no phase 2 with step 2.1')
    if not re.search(r'S11 -->\|[^|]*\| Alone', chart):
        out.append('no arrow from step 1.1 to the phase')
    return out


class StorageNetworkSiblings(unittest.TestCase):
    def test_every_flow_has_the_phase(self):
        for flow_id in FLOWS:
            self.assertEqual(problems(flow_id, read(flow_id)), [], flow_id)

    def test_a_planted_fault_fails(self):
        for flow_id in FLOWS:
            text = read(flow_id)
            ph = phase(text)
            self.assertTrue(problems(flow_id, text.replace('### 2. Am I alone?', '### 2. Look')), flow_id)
            self.assertTrue(problems(flow_id, text.replace(LINK, 'x')), flow_id)
            self.assertTrue(problems(flow_id, text.replace(ph, ph + '   - A share alone is no group.\n')), flow_id)
            for f in FLOWS[flow_id][1]:
                self.assertTrue(problems(flow_id, text.replace(ph, ph.replace(f, 'x'))), (flow_id, f))

    def test_the_reading_line_sits_inside_the_step(self):   # at column 0 it would end the list of the step
        for flow_id in FLOWS:
            lines = [l for l in phase(read(flow_id)).split('\n') if l.strip().startswith('- ')]
            self.assertTrue(lines[0].lstrip().startswith('- Reading:'), flow_id)
            self.assertEqual({len(l) - len(l.lstrip()) for l in lines}, {len(lines[0]) - len(lines[0].lstrip())}, flow_id)

    def test_the_flows_are_off_both_lists(self):
        with open(VALUES, encoding='utf-8') as f:
            values = f.read()
        for flow_id in FLOWS:
            self.assertNotIn(flow_id, values)


if __name__ == '__main__':
    unittest.main()
