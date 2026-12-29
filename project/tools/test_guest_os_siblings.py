"""T-E2-103c for the Guest OS flows (batch 5 of project/sibling-check-plan.md): each of the four flows asks "Am I alone?" once, opens
VM folder slow for several affected servers, does not open it again when it opened the flow, and VM folder slow reads the counters that
send a reader there and does not send a reader back for the same counter. Each fault is planted in a copy of the text.
Run: python3 -m unittest project/tools/test_guest_os_siblings.py"""
import os
import re
import unittest

KB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge')
FOLDER = 'vsphere/object-types/vm-folder/vm-folder-slow'
FLOWS = {
    'guest-os/system/troubleshooting/ms-windows-slow': 'Guest CPU Run Queue per vCPU',
    'guest-os/system/troubleshooting/linux-os-slow': 'Guest CPU Run Queue per vCPU',
    'guest-os/cpu/guest-os-cpu-queue-high': 'Guest CPU Run Queue per vCPU',
    'guest-os/memory/guest-os-memory-pressure': 'Pages Input/sec',
}


def read(flow_id):
    with open(os.path.join(KB, flow_id + '.md'), encoding='utf-8') as f:
        return f.read()


def ask_step(text):
    found = re.search(r'^(\d+\.\d+(?:\.\d+)?) Am I alone\? \(Guest OS\)\.\n(.*?)(?=^\d+\.\d+ |^### |^## )', text, re.M | re.S)
    return (found.group(1), found.group(2)) if found else (None, '')


def problems(flow_id, text, counter):
    out = []
    number, body = ask_step(text)
    if not number:
        return ['no step "Am I alone? (Guest OS)."']
    if len(re.findall(r'^\d+\.\d+(?:\.\d+)? Am I alone\?', text, re.M)) != 1:
        out.append('the step is not asked once')
    if f'→ [`{FOLDER}`]' not in body:
        out.append('the step does not open VM folder slow')
    if flow_id.endswith('guest-os-cpu-queue-high'):   # built with the shared reading (R-E2-103); the other flows keep their own until their batch
        if 'sp5-framework/performance/am-i-alone' not in body:
            out.append('the step does not link the shared reading, which holds the loop line')
    else:
        if 'opened this flow' not in body or 'do not open it again' not in body.replace('do not open the folder flow again', 'do not open it again'):
            out.append('the step does not use the result of the flow that opened this one')
        if 'Leave out an idle server' not in body:
            out.append('the step does not leave out an idle server')
    if counter not in body:
        out.append(f'the step does not read {counter}')
    if 'business-applications' not in body:
        out.append('the step does not say how to find the sibling servers')
    return out


class GuestOsSiblings(unittest.TestCase):
    def test_each_flow_asks_once(self):
        for flow_id, counter in FLOWS.items():
            self.assertEqual(problems(flow_id, read(flow_id), counter), [], flow_id)

    def test_a_missing_part_fails(self):
        for flow_id, counter in FLOWS.items():
            text = read(flow_id)
            number, body = ask_step(text)
            for old, new in ((f'→ [`{FOLDER}`]', '→ [`x`]'), ('Leave out an idle server' if not flow_id.endswith('guest-os-cpu-queue-high') else 'sp5-framework/performance/am-i-alone', 'x'),
                             ('business-applications', 'x'), (counter, 'x')):
                self.assertTrue(problems(flow_id, text.replace(body, body.replace(old, new)), counter), (flow_id, old))
            self.assertTrue(problems(flow_id, text.replace(f'{number} Am I alone? (Guest OS).', f'{number} Look (Guest OS).'), counter))

    def test_the_folder_flow_reads_guest_os_counters_and_does_not_send_a_reader_back(self):
        text = read(FOLDER)
        for word in ('Guest OS Performance (%)', 'Guest CPU Run Queue per vCPU', 'Guest Page-Out Rate', 'page-in of each guest'):
            self.assertIn(word, text)
        self.assertIn('If a Guest OS flow opened this flow, do not open it again for the same counter', text)

    def test_the_folder_flow_is_still_exempt_and_the_guest_os_flows_are_not_pending(self):
        values = open(os.path.join(KB, '..', 'project', 'tools', 'rules_check_values.yaml'), encoding='utf-8').read()
        pending = values.split('sibling_pending:', 1)[1].split('\n\n', 1)[0]
        for flow_id in FLOWS:
            self.assertNotIn(flow_id, pending)
        self.assertIn(FOLDER, values.split('sibling_exempt:', 1)[1])


if __name__ == '__main__':
    unittest.main()
