"""T-E2-070a: VM slow checks Windows virtualization-based security (VBS) in its parallel group, and Windows slow does not. Each fault is
planted in a copy of the text, so the test proves that the check finds it."""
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

KNOWLEDGE = os.path.join(ROOT, 'ai-knowledge')
VM_SLOW = os.path.join(KNOWLEDGE, 'vsphere', 'object-types', 'vm', 'troubleshooting', 'vm-slow.md')
WINDOWS_SLOW = os.path.join(KNOWLEDGE, 'guest-os', 'system', 'troubleshooting', 'ms-windows-slow.md')
VBS = 'Virtualization-based security'
NEEDED = ('only when the Guest OS is Windows', 'msinfo32', 'VM Options > Virtualization Based Security', 'Skylake-EP', 'Zen 2',
          'It is not proof', 'sched.mem.enableNestedTiering', 'does not support VBS with memory tiering')


def parts(text):
    """The chart and the numbered steps {number: text} of a flow."""
    chart = flow_numbers.Chart(re.search(r'```mermaid\n(.*?)```', text, re.S).group(1))
    return chart, dict(flow_executor.steps_of(knowledge_loader.Doc('x.md', {'id': 'x'}, text)))


def problems(vm, windows):
    """The faults of the VBS check in the text of VM slow and of Windows slow."""
    out = []
    if re.search(r'\bVBS\b|virtualization.based security', windows, re.I):
        out.append('Windows slow names VBS')
    chart, steps = parts(vm)
    number = {key: [n for n, t in steps.items() if t.startswith(key)] for key in (VBS, 'VMware Tools', 'Fault Tolerance')}
    if any(len(v) != 1 for v in number.values()):
        return out + [f'VM slow needs one step for each of {", ".join(number)}: {number}']
    at = {key: v[0] for key, v in number.items()}
    if len({n.split('.')[0] for n in at.values()}) != 1 or at[VBS].count('.') != 1:
        out.append('the VBS step is not in the parallel group of VMware Tools and Fault Tolerance')
    if at[VBS] not in chart.steps():
        out.append('the VBS step is not in the chart')
    data = re.search(rf"^- step: '{re.escape(at[VBS])}'\n(.*?)(?=^- step|^\w)", vm, re.M | re.S)
    if not data or 'phase: problem' not in data.group(1) or 'kind: setting' not in data.group(1) or 'vbsEnabled' not in data.group(1):
        out.append('the steps data has no VBS setting in the parallel group')
    text = steps[at[VBS]]
    out += [f'the VBS step does not name "{x}"' for x in NEEDED if x not in text]
    turn_off = next((x for x in text.splitlines() if 'To turn VBS off' in x), '')
    if not 0 <= turn_off.find('in Windows') < turn_off.find('in vSphere'):
        out.append('the order to turn VBS off does not put Windows before vSphere')
    return out


class VbsStepTest(unittest.TestCase):
    def setUp(self):
        with open(VM_SLOW, encoding='utf-8') as f:
            self.vm = f.read()
        with open(WINDOWS_SLOW, encoding='utf-8') as f:
            self.windows = f.read()

    def planted(self, old, new):
        """The faults after `old` is replaced by `new` in VM slow, where it must stand."""
        self.assertIn(old, self.vm)
        return ' '.join(problems(self.vm.replace(old, new), self.windows))

    def step(self):
        """The number and the full text of the VBS step."""
        match = re.search(rf'^(\d+\.\d+) {VBS}.*?(?=^\d+\.\d+ |^##)', self.vm, re.M | re.S)
        return match.group(1), match.group(0)

    def test_the_real_flows_pass(self):
        self.assertEqual(problems(self.vm, self.windows), [])

    def test_a_missing_step_fails(self):
        self.assertIn('needs one step', self.planted(self.step()[1], ''))

    def test_a_step_in_another_phase_fails(self):
        number, step = self.step()
        moved = self.vm.replace(step, '')
        end = re.search(r'\n## Checks.*?(\n## )', moved, re.S).start(1)  # the section after Checks
        moved = moved[:end] + '\n' + step.replace(number, '4.4', 1) + moved[end:]
        self.assertIn('not in the parallel group', ' '.join(problems(moved, self.windows)))

    def test_a_step_outside_the_chart_or_the_data_fails(self):
        self.assertIn('not in the chart', self.planted(f'["{self.step()[0]} ', '["'))
        self.assertIn('no VBS setting', self.planted('config.flags.vbsEnabled', 'x'))

    def test_a_missing_reading_fails(self):
        for reading in NEEDED:
            self.assertIn(f'does not name "{reading}"', self.planted(reading, 'x'))

    def test_vsphere_before_windows_fails(self):
        line = next(x for x in self.vm.splitlines() if 'To turn VBS off' in x)
        self.assertIn('Windows before vSphere', self.planted(line, '   - To turn VBS off, clear the setting in vSphere, then turn it off in Windows.'))

    def test_a_vbs_step_in_windows_slow_fails(self):
        planted = self.windows.replace('\n### 3. Verdict', '\n' + self.step()[1].replace(self.step()[0], '2.7', 1) + '\n### 3. Verdict')
        self.assertNotEqual(planted, self.windows)
        self.assertIn('Windows slow names VBS', problems(self.vm, planted))


if __name__ == '__main__':
    unittest.main()
