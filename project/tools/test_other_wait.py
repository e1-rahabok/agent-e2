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
        found = re.search(rf'^{re.escape(n)} .*?(?=^\d+(?:\.\d+)+ |^#|\Z)', checks, re.M | re.S)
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
    ask = step(text, '2.1')  # R-E2-103: the check is a phase of its own between step 1.2 and phases 3 and 4
    if not any('Other Wait is above its row' in b and '→ phase 2' in b for b in bullets(two)) or ('a counter is not green', 'Alone') not in arrows(text, 'S12'):
        out.append('a counter that is not green does not lead from step 1.2 to the check')
    own = [b for b in bullets(ask) if '→ phase 3' in b]
    if not own or any('Other Wait leads → phase 3' in b for b in own) or not any('Other Wait leads → phase 4' in b for b in own) \
            or [t for l, t in arrows(text, 'S21') if 'Ready, Co-stop or Overlap' in l and 'own cause' in l] != ['Cause']:
        out.append('Other Wait leads to phase 3, or nothing does')
    if not any('Other Wait' in label and target == 'Wait' for label, target in arrows(text, 'S21')):
        out.append('the chart has no arrow from the check to phase 4, Other Wait')
    if '### 4. Other Wait' not in text:
        out.append('VM CPU slow has no phase 4, Other Wait')
    return out


def other_wait_problems(text):
    """R-E2-080 in its place since R-E2-090: what is wrong with phase 4 of VM CPU slow."""
    out = []
    if '### 4. Other Wait' not in text:
        return ['VM CPU slow has no phase 4, Other Wait']
    one, two, snap = step(text, '4.1'), step(text, '4.1.1'), step(text, '4.2')
    if '5-minute averages' not in one:
        out.append('step 4.1 does not read 5-minute averages')
    if {t for _, t in arrows(text, 'S41')} != {'S411'} or [l for l, _ in arrows(text, 'S41')] != ['any Run'] \
            or not any('any Run' in b and '→ step 4.1.1' in b for b in bullets(one)) or 'Run is not low' in one:
        out.append('step 4.1 can end the flow, or the build check is reached only for a low Run (R-E2-080)')
    if 'every time phase 4 runs, at any Run' not in two:
        out.append('step 4.1.1 is not done at every Run')
    if not any('not affected' in b and 'wait is real, whatever Run shows' in b for b in bullets(two)):
        out.append('a build that is not affected does not read the wait as real')
    if not re.search(r'before ESXi 8\.0 Update 3j', two) or 'ESXi 7.0 Update 2 and later' not in two:
        out.append('the affected range differs from ESXi 7.0 Update 2 up to, not including, 8.0 Update 3j')
    judged = [b for b in bullets(two) if 'affected and Run is not low' in b]
    if len(judged) != 1 or 'size of the real wait is unknown' not in judged[0] or 'snapshot or a vMotion' not in judged[0] \
            or 'Do not say the VM is blocked' not in judged[0] or 'judgement' not in judged[0] \
            or 'clear' in judged[0] or 'no issue' in judged[0]:
        out.append('an affected build with a Run that is not low does not say the size is unknown, or clears or blames the VM')
    esxi9 = [b for b in bullets(two) if 'ESXi 9' in b]
    if len(esxi9) != 1 or 'Do not clear the VM' not in esxi9[0]:
        out.append('ESXi 9 clears the VM')
    low = [b for b in bullets(two) if 'affected and Run is low' in b]
    if len(low) != 1 or 'Read Other Wait as clear in step 1.2' not in low[0]:
        out.append('an affected build with a low Run does not read Other Wait as clear')
    if 'ESXi build' not in two or '338438' not in two or 'step 4.1' not in two:
        out.append('step 4.1.1 does not check the ESXi build of a low Run')
    if 'step 1.2' not in two or not any('affected' in b and 'Guest OS flow' in b for b in bullets(two)):
        out.append('an idle VM does not read Other Wait as clear in step 1.2 and continue with the Guest OS flow')
    if not re.search(r'^Return to the parent flow: .*vm-slow', text, re.M):
        out.append('no return line to VM slow')
    if 'vm-storage-slow' not in snap or 'step 3.4 of the flow' not in snap or ('S42', 'TS') not in {(a, b) for a, b in re.findall(r'(\w+) -->(?:\|[^|]*\|)? (\w+)', text.split('```mermaid', 1)[1].split('```', 1)[0])}:
        out.append('the snapshot step does not hand off to step 3.4 of VM Storage slow')
    if 'vm-other-wait-high' in text:
        out.append('the retired Other Wait flow is still named')
    return out


class OtherWaitTest(unittest.TestCase):
    def setUp(self):
        self.cpu = read(CPU + 'vm-cpu-slow.md')
        self.wait = self.cpu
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
        self.breaks(c, self.cpu, '  S21 -->|own cause: Other Wait| Wait\n', '', self.rows)
        self.breaks(c, self.cpu, '  S12 -->|a counter is not green| Alone\n', '', self.rows)
        self.breaks(c, self.cpu, 'or Other Wait is above its row, → phase 2', 'or Other Wait is above its row, → phase 3', self.rows)
        self.breaks(c, self.cpu, 'Other Wait leads → phase 4', 'Other Wait leads → phase 3', self.rows)
        self.assertNotEqual(c(self.cpu, {}), [])

    def test_other_wait_flow(self):
        self.assertEqual(other_wait_problems(self.wait), [])

    def test_other_wait_flow_broken(self):
        c = other_wait_problems
        self.breaks(c, self.wait, '  S41 -->|any Run| S411["4.1.1 ESXi build"]\n', '')
        self.breaks(c, self.wait, '  S41 -->|any Run| S411', '  S41 -->|Run low| S411')
        self.breaks(c, self.wait, 'At any Run, → step 4.1.1.', 'If Run is low, → step 4.1.1.')
        self.breaks(c, self.wait, 'every time phase 4 runs, at any Run', 'only when Run is low')
        self.breaks(c, self.wait, 'the wait is real, whatever Run shows', 'the wait is real')
        self.breaks(c, self.wait, 'before ESXi 8.0 Update 3j (Broadcom', 'before ESXi 8.0 Update 3a (Broadcom')
        self.breaks(c, self.wait, 'the size of the real wait is unknown', 'the VM is blocked')
        self.breaks(c, self.wait, 'Do not say the VM is blocked.', 'Read Other Wait as clear.')
        self.breaks(c, self.wait, 'Do not clear the VM on this step.', 'Clear the VM on this step.')
        self.breaks(c, self.wait, '338438, legacy', '000000, legacy')
        self.breaks(c, self.wait, 'Return to the parent flow:', 'See')
        self.breaks(c, self.wait, '5-minute averages', 'peaks')
        self.breaks(c, self.wait, 'continue with the Guest OS flow that step 1.2 names', 'continue with VM slow')
        self.breaks(c, self.wait, 'Do step 3.4 of the flow', 'Do step 1 of the flow')
        self.breaks(c, self.wait, '  S42 -->|snapshot| TS(["Details: VM Storage slow"])\n', '')
        self.breaks(c, self.wait, '### 4. Other Wait', '### 4. Waiting')

    def test_host_check_reads_each_counter_on_the_other_hosts(self):  # R-E2-103
        read_line = bullets(step(read(CPU + 'esxi-cpu-slow.md'), '2.1'))[1]   # the first bullet links the shared reading
        for counter in ('other hosts', 'Ready', 'Co-Stop', 'Overlap', 'Other Wait', 'host speed'):
            self.assertIn(counter, read_line)

    def test_busy_host_is_entered_at_its_check(self):  # R-E2-103: phase 2 of the host flow is "Am I alone?"
        self.assertIn('(esxi-cpu-slow.md), at phase 2', step(self.cpu, '3.2'))
        self.assertIn('step 3.2 of VM CPU slow', read(CPU + 'esxi-cpu-slow.md').split('### 2. Am I alone?')[1].split('\n')[1])

    def test_score_leaves_other_wait_out(self):
        kpi = yaml.safe_load(read('catalog/thresholds-performance.yaml'))['kpi']
        self.assertEqual([r['metric'] for r in kpi if 'Other Wait' in r['metric']], [])


if __name__ == '__main__':
    unittest.main()
