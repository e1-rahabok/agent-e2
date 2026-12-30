"""T-E2-103 for the six flows of batches 3 to 6 of project/sibling-check-plan.md: Guest OS memory pressure holds the check "Am I alone?" as the
only step of the phase "2. Am I alone?"; Windows slow, Linux slow, Datastore slow, Port group slow and VM starved in a DRS cluster keep the
check where it stands. In all six the step links the shared reading and holds none of it, names its hand-offs, and the flow is off the lists
`sibling_text_pending` (and, for Guest OS memory pressure, `sibling_follow_up`). Each fault is planted in a copy of the text.
Run: python3 -m unittest project/tools/test_guest_os_object_siblings.py"""
import os
import re
import unittest

KB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge')
VALUES = os.path.join(KB, '..', 'project', 'tools', 'rules_check_values.yaml')
LINK = 'sp5-framework/performance/am-i-alone'
NOT_IN_STEP = ('background', 'more than half', 'share alone', 'small set', 'concentration', 'one window')
# flow id -> (step number and object, flows its step opens)
FLOWS = {
    'guest-os/memory/guest-os-memory-pressure': ('2.1 Am I alone? (Guest OS).', ('vm-folder-slow',)),
    'guest-os/system/troubleshooting/ms-windows-slow': ('1.1.1 Am I alone? (Guest OS).', ('vm-folder-slow',)),
    'guest-os/system/troubleshooting/linux-os-slow': ('1.1.1 Am I alone? (Guest OS).', ('vm-folder-slow',)),
    'vsphere/object-types/datastore/datastore-slow': ('3.1 Am I alone? (Datastore).', ('esxi-storage-slow', 'cluster-storage-slow')),
    'vsphere/object-types/distributed-port-group/port-group-slow': ('3.1 Am I alone? (DistributedVirtualPortgroup).', ('distributed-switch-slow',)),
    'vsphere/object-types/vm/troubleshooting/vm-insufficient-resources-in-drs-cluster': ('2.1 Am I alone? (VirtualMachine).', ('esxi-slow', 'resource-pool-slow')),
}


def read(flow_id):
    with open(os.path.join(KB, flow_id + '.md'), encoding='utf-8') as f:
        return f.read()


def step(text, head):
    found = re.search(re.escape(head) + r'\n(.*?)(?=^\d+\.\d+(?:\.\d+)? |^### |^## )', text, re.M | re.S)
    return found.group(1) if found else ''


def problems(flow_id, text):
    head, opens = FLOWS[flow_id]
    st, out = step(text, head), []
    if not st:
        return ['no step "' + head + '"']
    if LINK not in st:
        out.append('the step does not link the shared reading')
    out += [f'the step restates "{w}"' for w in NOT_IN_STEP if w in st.lower()]
    out += [f'the step does not open {f}' for f in opens if f'/{f}`' not in st and f'`{f}`' not in st]
    if flow_id.startswith('guest-os/memory') and '### 2. Am I alone?' not in text:
        out.append('no phase "2. Am I alone?"')
    return out


class GuestOsObjectSiblings(unittest.TestCase):
    def test_every_flow_is_right(self):
        for flow_id in FLOWS:
            self.assertEqual(problems(flow_id, read(flow_id)), [], flow_id)

    def test_a_planted_fault_fails(self):
        for flow_id, (head, opens) in FLOWS.items():
            text, st = read(flow_id), step(read(flow_id), FLOWS[flow_id][0])
            self.assertTrue(problems(flow_id, text.replace(LINK, 'x')), flow_id)
            self.assertTrue(problems(flow_id, text.replace(st, st + '   - A share alone is no group.\n')), flow_id)
            for f in opens:
                self.assertTrue(problems(flow_id, text.replace(st, st.replace(f, 'x'))), (flow_id, f))

    def test_the_memory_flow_has_the_phase_in_order(self):
        text = read('guest-os/memory/guest-os-memory-pressure')
        order = [text.index(h) for h in ('### 1. Problem', '### 2. Am I alone?', '### 3. Below the guest', '### 4. Inside the guest')]
        self.assertEqual(order, sorted(order))
        self.assertIsNone(re.search(r'^1\.1\.1 Am I alone', text, re.M))

    def test_the_flows_are_off_the_lists(self):
        with open(VALUES, encoding='utf-8') as f:
            values = f.read()
        pending = values.split('sibling_text_pending:')[1].split('\n\n')[0]
        for flow_id in FLOWS:
            self.assertNotIn(flow_id, pending)
        follow_up = values.split('sibling_follow_up:')[1].split('\n\n')[0]
        self.assertNotIn('guest-os/memory/guest-os-memory-pressure', follow_up)
        self.assertIn('ms-windows-slow', follow_up)   # Windows slow and Linux slow stay for good
        self.assertIn('linux-os-slow', follow_up)


if __name__ == '__main__':
    unittest.main()
