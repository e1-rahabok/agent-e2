"""T-E2-070a, T-E2-072a and T-E2-073a: the causes that the flow Windows is slow checks between its counters and its verdict: file filter
drivers, a large cache flush, and virtualization-based security (VBS). Each fault is planted in a copy of the text, so the test proves
that the check finds it."""
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
FLOW = os.path.join(ROOT, 'ai-knowledge', 'guest-os', 'system', 'troubleshooting', 'ms-windows-slow.md')
FILTER, FLUSH, VBS = 'File filter drivers', 'Large cache flush', 'Virtualization-based security'
NEEDED = {  # what the step of each cause must name
    FILTER: ('fltmc instances', 'Avg. Disk sec/Transfer', 'the application reports slow IO', 'two times: at the start and at the end of the slow period'),
    FLUSH: ('file server', 'remote clients'),
    VBS: ('msinfo32', 'VM Options > Virtualization Based Security'),
}


def problems(text):
    """The faults of the cause steps in the text of the flow."""
    chart = text.split('```mermaid')[1].split('```')[0]
    checks = text.split('## Checks, in order')[1].split('\n## ')[0]
    steps = {int(n): (name, body) for n, name, body in re.findall(r'^(\d+)\. ([^\n]*)\n(.*?)(?=^\d+\. |\Z)', checks, re.M | re.S)}
    found = {key: [n for n, (name, _) in steps.items() if name.startswith(key)] for key in ('Disk', 'Network', *NEEDED, 'Verdict')}
    if any(len(v) != 1 for v in found.values()):
        return [f'the flow needs one step for each of {", ".join(found)}: {found}']
    at = {key: v[0] for key, v in found.items()}
    edges = {(int(a), int(b)) for a, b in re.findall(r'^\s*S(\d+)\S*.*? -->(?:\|[^|]*\|)? S(\d+)', chart, re.M)}
    out = []
    for key, needed in NEEDED.items():
        if not at['Network'] < at[key] < at['Verdict']:
            out.append(f'the step {key} does not stand after the network step and before the verdict')
        if reaches(edges, 1, at['Verdict'], without=at[key]):
            out.append(f'a path goes round the step {key}')
        if not reaches(edges, 1, at[key]) or not reaches(edges, at[key], at['Verdict']):
            out.append(f'the step {key} is on no path to the verdict')
        out += [f'the step {key} does not name "{x}"' for x in needed if x not in steps[at[key]][1]]
    for line in steps[at['Disk']][1].splitlines():
        if 'Avg. Disk sec/Transfer is high' in line and re.search(r'filter driver|antivirus|application', line):
            out.append('the disk step gives a high Avg. Disk sec/Transfer as the sign of a layer above the counter')
    order = next((x for x in steps[at[VBS]][1].splitlines() if 'To turn VBS off' in x), '')
    if not 0 <= order.find('in Windows') < order.find('in vSphere'):
        out.append('the order to turn VBS off does not put Windows before vSphere')
    return out


def reaches(edges, start, end, without=None):
    """True when the arrows of the chart lead from one step to another without the step `without`."""
    seen, todo = set(), [start]
    while todo:
        step = todo.pop()
        if step == end:
            return True
        if step not in seen and step != without:
            seen.add(step)
            todo += [b for a, b in edges if a == step]
    return False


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
        match = re.search(rf'^(\d+)\. {name}.*?(?=^\d+\. |^## )', self.text, re.M | re.S)
        return match.group(1), match.group(0)

    def test_the_flow_checks_the_three_causes(self):
        self.assertEqual(problems(self.text), [])

    def test_a_missing_step_fails(self):
        for name in NEEDED:
            self.assertIn('needs one step', self.planted(f'. {name} (Guest OS)', '. Something else (Guest OS)'))

    def test_a_step_before_the_network_or_after_the_verdict_fails(self):
        for name in NEEDED:
            number, step = self.step(name)
            rest = self.text.replace(step, '')
            before = rest.replace('\n6. Network', '\n' + step.replace(number, '0', 1) + '6. Network')
            after = rest.replace('\n## Order rationale', step.replace(number, '99', 1) + '\n## Order rationale')
            for moved in (before, after):
                self.assertIn(f'the step {name} does not stand after', ' '.join(problems(moved)))

    def test_a_path_round_a_step_fails(self):
        for name in NEEDED:
            number = int(self.step(name)[0])
            self.assertIn(f'round the step {name}', self.planted('```mermaid\nflowchart TD\n', f'```mermaid\nflowchart TD\n  S{number - 1} --> S{number + 1}\n'))

    def test_a_step_on_no_path_fails(self):
        for name in NEEDED:
            number = self.step(name)[0]
            self.assertIn(f'{name} is on no path', self.planted(f'--> S{number}', '--> X'))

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


if __name__ == '__main__':
    unittest.main()
