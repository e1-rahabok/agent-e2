"""T-E2-070a, T-E2-072a and T-E2-073a: the causes that the flow Windows is slow checks between its counters and its verdict: file filter
drivers, a large cache flush, and virtualization-based security (VBS). Each fault is planted in a copy of the text, so the test proves
that the check finds it."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import flow_executor  # noqa: E402
import flow_numbers  # noqa: E402
import knowledge_loader  # noqa: E402

FLOW = os.path.join(ROOT, 'ai-knowledge', 'guest-os', 'system', 'troubleshooting', 'ms-windows-slow.md')
FILTER, FLUSH, VBS = 'File filter drivers', 'Large cache flush', 'Virtualization-based security'
NEEDED = {  # what the step of each cause must name
    FILTER: ('fltmc instances', 'Avg. Disk sec/Transfer', 'the application reports slow IO', 'two times: at the start and at the end of the slow period'),
    FLUSH: ('file server', 'remote clients'),
    VBS: ('msinfo32', 'VM Options > Virtualization Based Security', 'sched.mem.enableNestedTiering', 'does not support VBS with memory tiering'),
}


def problems(text):
    """The faults of the cause steps in the text of the flow."""
    chart = flow_numbers.Chart(re.search(r'```mermaid\n(.*?)```', text, re.S).group(1))
    doc = knowledge_loader.Doc('x.md', {'id': 'x'}, text)
    listed, phases = flow_executor.steps_of(doc), flow_executor.phases_of(doc)
    steps = {k: (t.split('\n')[0], t) for k, t in listed}
    found = {key: [n for n, (name, _) in steps.items() if name.startswith(key)] for key in ('Disk', 'Network', *NEEDED, 'Verdict')}
    if any(len(v) != 1 for v in found.values()):
        return [f'the flow needs one step for each of {", ".join(found)}: {found}']
    at = {key: v[0] for key, v in found.items()}
    order = flow_numbers.order
    out = []
    for key, needed in NEEDED.items():
        if not order(at['Network']) < order(at[key]) < order(at['Verdict']):
            out.append(f'the step {key} does not stand after the network step and before the verdict')
        if at[key] not in chart.steps():
            out.append(f'the step {key} is on no path to the verdict')
        elif flow_numbers.round_step(chart, listed, phases, at[key]):
            out.append(f'a path goes round the step {key}')
        out += [f'the step {key} does not name "{x}"' for x in needed if x not in steps[at[key]][1]]
    for line in steps[at['Disk']][1].splitlines():
        if 'Avg. Disk sec/Transfer is high' in line and re.search(r'filter driver|antivirus|application', line):
            out.append('the disk step gives a high Avg. Disk sec/Transfer as the sign of a layer above the counter')
    turn_off = next((x for x in steps[at[VBS]][1].splitlines() if 'To turn VBS off' in x), '')
    if not 0 <= turn_off.find('in Windows') < turn_off.find('in vSphere'):
        out.append('the order to turn VBS off does not put Windows before vSphere')
    return out


class WindowsSlowCausesTest(unittest.TestCase):
    def setUp(self):
        with open(FLOW, encoding='utf-8') as f:
            self.text = f.read()

    def planted(self, old, new):
        """The faults after `old` is replaced by `new`, which must stand in the flow."""
        self.assertIn(old, self.text)
        return ' '.join(problems(self.text.replace(old, new)))

    def step(self, name):
        """The number and the full text of the step."""
        match = re.search(rf'^(\d+\.\d+) {name}.*?(?=^\d+\.\d+ |^##)', self.text, re.M | re.S)
        return match.group(1), match.group(0)

    def test_the_flow_checks_the_three_causes(self):
        self.assertEqual(problems(self.text), [])

    def test_a_missing_step_fails(self):
        for name in NEEDED:
            self.assertIn('needs one step', self.planted(f' {name} (Guest OS)', ' Something else (Guest OS)'))

    def test_a_step_before_the_network_or_after_the_verdict_fails(self):
        for name in NEEDED:
            number, step = self.step(name)
            rest = self.text.replace(step, '')
            before = rest.replace('\n2.4 Network', '\n' + step.replace(number, '2.0', 1) + '2.4 Network')
            after = rest.replace('\n## Order rationale', '\n' + step.replace(number, '3.2', 1) + '\n## Order rationale')
            for moved in (before, after):
                self.assertIn(f'the step {name} does not stand after', ' '.join(problems(moved)))

    def test_a_path_round_a_step_fails(self):
        for name in NEEDED:
            number = self.step(name)[0]
            before = f'S2{int(number[2:]) - 1}'
            for old, new in ((' S31 -->|', f' {before} -->|clear| Verdict\n  S31 -->|'),  # an arrow past the step
                             (' S31 -->|', f' {before} -->|clear| S31\n  S31 -->|'),  # an arrow straight to the verdict step
                             (' S31 -->|', ' S11 -->|clear| S31\n  S31 -->|'),
                             ('Do all the steps, also when one of them finds a cause.', 'Stop at the first step that finds a cause.'),
                             (' S31 -->|', f' {before} -->|clear| S{number.replace(".", "")}\n  S31 -->|'),  # the step waits for a result
                             ('Do this phase in every case. Do all', 'Do this phase only when Quantify shows a wait. Do all'),
                             (f'{number} {name} (Guest OS).\n', f'{number} {name} (Guest OS).\n   - Do this step only when Disk is slow.\n')):
                self.assertIn(f'round the step {name}', self.planted(old, new))

    def test_a_step_on_no_path_fails(self):
        for name in NEEDED:
            number = self.step(name)[0]
            self.assertIn(f'{name} is on no path', self.planted(f'["{number} ', '["'))

    def test_a_missing_reading_fails(self):
        for name, needed in NEEDED.items():
            for reading in needed:
                self.assertIn(f'does not name "{reading}"', self.planted(reading, 'x'))

    def test_the_old_sign_in_the_disk_step_fails(self):
        for layer in ('a filter driver', 'the antivirus', 'the application'):
            new = f'the IO waits inside Windows, in {layer}'
            self.assertIn('layer above the counter', self.planted('the IO waits inside Windows, between the partition manager and the virtual disk', new))

    def test_vsphere_before_windows_fails(self):
        line = next(x for x in self.text.splitlines() if 'To turn VBS off' in x)
        self.assertIn('Windows before vSphere', self.planted(line, '   - To turn VBS off, clear the setting in vSphere, then turn it off in Windows.'))

    def test_missing_memory_tiering_statement_fails(self):
        line = next(x for x in self.text.splitlines() if 'sched.mem.enableNestedTiering' in x and x.startswith('   - '))
        self.assertIn('does not name "does not support VBS with memory tiering"', self.planted(line, '   - If the host has memory tiering, read `sched.mem.enableNestedTiering`.'))

if __name__ == '__main__':
    unittest.main()
