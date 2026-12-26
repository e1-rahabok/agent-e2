"""Tests of Other Wait in the VM CPU flows (R-E2-079, R-E2-080). Run: python3 -m unittest project/tools/test_other_wait.py"""
import os
import re
import unittest

import yaml

KB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ai-knowledge')
CPU = 'vsphere/technology/cpu/troubleshooting/'
ROW = 'flow-vm-cpu-other-wait'


def read(path):
    with open(os.path.join(KB, path), encoding='utf-8') as f:
        return f.read()


def step(text, n):
    """The text of step n: a dotted number ('1.2') in '## Checks', a whole one in '## Checks, in order'."""
    if '.' in str(n):
        checks = text.split('\n## Checks\n', 1)[1].split('\n## ', 1)[0]
        found = re.search(rf'^{re.escape(n)} .*?(?=^\S|\Z)', checks, re.M | re.S)
    else:
        checks = text.split('## Checks, in order', 1)[1].split('\n## ', 1)[0]
        found = re.search(rf'^{n}\. .*?(?=^\d+\. |^\S(?!\. )[^\n]*flow|\Z)', checks, re.M | re.S)
    return found.group(0) if found else ''


def bullets(text):
    return [line.strip()[2:] for line in text.split('\n') if line.strip().startswith('- ')]


def arrows(text, box):
    """[(label, target box)] of the arrows that leave a box of the chart."""
    chart = text.split('```mermaid', 1)[1].split('```', 1)[0]
    return re.findall(rf'^\s*{box}(?:\[[^\]]*\])? -->(?:\|([^|]*)\|)? (\w+)', chart, re.M)


def contention_problems(text, rows):
    """R-E2-079: what is wrong with step 1.2 of VM CPU slow."""
    out, two = [], step(text, '1.2')
    if ROW not in two:
        out.append('step 1.2 does not name the catalog row')
    if ROW not in rows:
        out.append('the catalog has no row')
    if not any(b.startswith('Read') and 'VM CPU Other Wait' in b for b in bullets(two)):
        out.append('step 1.2 does not read Other Wait')
    clear = [b for b in bullets(two) if 'no issue at the VM level' in b]
    if not clear or not all(w in clear[0] for w in ('Ready', 'Co-stop', 'Overlap', 'Other Wait')):
        out.append('step 1.2 clears the VM without all four waits')
    causes = [b for b in bullets(two) if '→ phase 2' in b]
    if not causes or any('Other Wait' in b for b in causes) or [t for l, t in arrows(text, 'S12') if 'Ready' in l] != ['Cause']:
        out.append('Other Wait leads to phase 2, or nothing does')
    if not any('Other Wait' in label and target == 'TO' for label, target in arrows(text, 'S12')):
        out.append('the chart has no arrow from step 1.2 to the Other Wait flow')
    if not re.search(r'click TO "[^"]*/vm-other-wait-high\.md"', text):
        out.append('the Other Wait box does not open its flow')
    return out


def other_wait_problems(text):
    """R-E2-080: what is wrong with the Other Wait flow."""
    out, one, two = [], step(text, 1), step(text, 2)
    if '5-minute averages' not in one:
        out.append('step 1 does not read 5-minute averages')
    if {t for _, t in arrows(text, 'S1')} != {'S2', 'S3'} or not any('Run is low' in b and '→ step 2' in b for b in bullets(one)):
        out.append('step 1 can end the flow, or a low Run skips the build check')
    if 'ESXi build' not in two or '338438' not in two:
        out.append('step 2 does not check the ESXi build')
    if 'vm-cpu-slow' not in two or {t for _, t in arrows(text, 'S2')} != {'TV', 'S3'}:
        out.append('step 2 does not return to VM CPU slow')
    if not re.search(r'^When this flow ends, return to .*vm-cpu-slow', text, re.M):
        out.append('no return line to VM CPU slow')
    if not any('affected build' in b and 'Guest OS flow' in b for b in bullets(text.split('When this flow ends', 1)[-1].split('\n## ', 1)[0])):
        out.append('an idle VM does not continue with the Guest OS flow, as step 1.2 of VM CPU slow says')
    if ('', 'TV') not in arrows(text, 'E4'):
        out.append('the chart has no arrow back to VM CPU slow after the actions')
    return out


class OtherWaitTest(unittest.TestCase):
    def setUp(self):
        self.cpu = read(CPU + 'vm-cpu-slow.md')
        self.wait = read(CPU + 'vm-other-wait-high.md')
        self.rows = {r['id']: r for r in yaml.safe_load(read('catalog/thresholds-performance.yaml'))['flow']}

    def breaks(self, check, text, old, new, *args):
        self.assertIn(old, text)
        self.assertNotEqual(check(text.replace(old, new), *args), [], f'not caught: {old!r}')

    def test_contention_step(self):
        self.assertEqual(contention_problems(self.cpu, self.rows), [])
        row = self.rows[ROW]
        self.assertEqual((row['operator'], row['value'], row['unit'], row['interval'], row['step']), ('>', 1, '%', '20s', '1.2'))

    def test_contention_step_broken(self):
        c = contention_problems
        self.breaks(c, self.cpu, 'Read the 20-second peak of VM CPU Other Wait', 'Read the 20-second peak of VM CPU Wait', self.rows)
        self.breaks(c, self.cpu, ROW, 'another-row', self.rows)
        self.breaks(c, self.cpu, ' and Other Wait is not above its row, there', ', there', self.rows)
        self.breaks(c, self.cpu, '  S12 -->|Other Wait above its limit| TO[VM CPU Other Wait is high]\n', '', self.rows)
        self.breaks(c, self.cpu, 'If Ready, Co-stop or Overlap is not green, it', 'If Ready, Co-stop, Overlap or Other Wait is not green, it', self.rows)
        self.assertNotEqual(c(self.cpu, {}), [])

    def test_other_wait_flow(self):
        self.assertEqual(other_wait_problems(self.wait), [])

    def test_other_wait_flow_broken(self):
        c = other_wait_problems
        self.breaks(c, self.wait, 'S1[1. Run, Idle and Other Wait] -->|Run low| S2', 'S1[1. Run, Idle and Other Wait] -->|Run low| E1')
        self.breaks(c, self.wait, 'can be idle or blocked. → step 2.', 'is idle. Stop.')
        self.breaks(c, self.wait, '338438', '000000')
        self.breaks(c, self.wait, 'When this flow ends, return to', 'See')
        self.breaks(c, self.wait, '5-minute averages', 'peaks')
        self.breaks(c, self.wait, 'so continue with the Guest OS flow', 'so continue with VM slow')
        self.breaks(c, self.wait, '  E4 --> TV\n', '')

    def test_score_leaves_other_wait_out(self):
        kpi = yaml.safe_load(read('catalog/thresholds-performance.yaml'))['kpi']
        self.assertEqual([r['metric'] for r in kpi if 'Other Wait' in r['metric']], [])


if __name__ == '__main__':
    unittest.main()
