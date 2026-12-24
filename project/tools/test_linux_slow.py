"""Tests of the Linux slow flow and the two flows that share its causes (R-E2-075 to R-E2-078).
Run: python3 -m unittest project/tools/test_linux_slow.py"""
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

LINUX = 'guest-os/system/troubleshooting/linux-os-slow'
MEMORY = 'guest-os/memory/guest-os-memory-pressure'
ESXI = 'vsphere/object-types/esxi/esxi-slow'
STEP = re.compile(r'^(\d+(?:\.\d+)+|\d+(?=\. ))\.? (.*)$')  # 2.3 in the dotted form, 2. in the numbered form
EVERY = 'Do this phase in every case.'

# Step name: what its text must hold.
CAUSES = {
    'Huge page compaction': ['`compact_stall` increases', '`compact_stall` does not increase, compaction is not the cause', 'two times', '`avg10`',
                             '/sys/kernel/mm/transparent_hugepage/enabled', '/sys/kernel/mm/transparent_hugepage/defrag'],
    'Network interrupt work': ['%soft', 'each vCPU', 'Do not read the average of all vCPUs', 'NET_RX',
                               'Do not compare `NET_RX` with another row', '/proc/net/softnet_stat'],
    'Audit rules': ['%sys', 'auditctl -l', 'no proof', 'security team'],
    'Clock source': ['current_clocksource', '`tsc`', 'unstable', ESXI],
}
AFTER = {'Huge page compaction': 'Memory', 'Network interrupt work': 'Network receive drops', 'Audit rules': 'Network interrupt work'}


def read(flow):
    with open(os.path.join(ROOT, knowledge_loader.KNOWLEDGE_DIR, flow + '.md'), encoding='utf-8') as f:
        return f.read()


def steps(text):
    """[(number, name, text)] of the section Checks."""
    body = re.split(r'^## Checks.*\n', text, maxsplit=1, flags=re.M)[1].split('\n## ', 1)[0]
    out = []
    for line in body.split('\n'):
        m = STEP.match(line)
        if m:
            out.append([m.group(1), m.group(2).split(' (')[0].rstrip('.'), line])
        elif out and not line.startswith('### '):
            out[-1][2] += '\n' + line
    return [tuple(s) for s in out]


def round_step(text, key):
    """Why a reader can reach the verdict without the step: a condition on it or on its phase, or an arrow of the chart round it."""
    doc = knowledge_loader.Doc('x.md', {'id': 'x'}, text)
    chart = flow_numbers.Chart(re.search(r'```mermaid\n(.*?)```', text, re.S).group(1))
    return flow_numbers.round_step(chart, flow_executor.steps_of(doc), flow_executor.phases_of(doc), key)


def linux_problems(text):
    found = steps(text)
    names = [n for _, n, _ in found]
    problems = []
    if names[-1:] != ['Verdict']:
        problems.append('the verdict is not the last step')
    for name, needed in CAUSES.items():
        if name not in names:
            problems.append(f'no step {name}')
            continue
        key, _, body = found[names.index(name)]
        problems += [f'step {name} lacks {w}' for w in needed if w not in body]
        if round_step(text, key):
            problems.append(f'a path goes round step {name}')
        before = names[names.index(name) - 1]
        if name in AFTER and before != AFTER[name]:
            problems.append(f'step {name} follows {before}')
    if names[-2:-1] != ['Clock source']:
        problems.append('the clock source is not the last step before the verdict')
    if re.search(r'io[-_ ]?uring', text, re.I):
        problems.append('the flow names io_uring')
    return problems


def memory_problems(text):
    lines = steps(text)[0][2].split('\n')
    stop = next((i for i, x in enumerate(lines) if '→ stop' in x), -1)
    pressure = next((i for i, x in enumerate(lines) if '`some` line of `/proc/pressure/memory`' in x), len(lines))
    if pressure > stop:
        return ['step 1 can stop before it reads the Linux memory pressure']
    return [] if '`avg10` above 0 → step 2' in lines[pressure] else ['the Linux memory pressure does not lead to step 2']


def esxi_problems(text):
    log = [body for _, name, body in steps(text) if name == 'Log']
    return [] if log and 'TSC disabled as reference timer' in log[0] else ['the log step does not search for the TSC line']


class LinuxSlow(unittest.TestCase):
    def setUp(self):
        self.text = read(LINUX)

    def broken(self, old, new, problem):
        self.assertIn(old, self.text)
        self.assertIn(problem, linux_problems(self.text.replace(old, new)))

    def test_flow_is_right(self):
        self.assertEqual(linux_problems(self.text), [])

    def test_missing_step(self):
        for name in CAUSES:
            self.broken(f' {name} (Guest OS).', ' Another check (Guest OS).', f'no step {name}')

    def test_missing_reading(self):
        for name, needed in CAUSES.items():
            for word in needed:
                self.broken(word, 'x', f'step {name} lacks {word}')

    def test_path_round_a_step(self):
        for name in CAUSES:
            key = next(k for k, n, _ in steps(self.text) if n == name)
            phase, _, last = key.partition('.')
            before, box = f'S{phase}{int(last) - 1}', f'S{phase}{last}'
            problem = f'a path goes round step {name}'
            self.broken('  S31 -->|', f'  {before} -->|clear| Verdict\n  S31 -->|', problem)  # an arrow past the step
            for start in (before, 'S11'):  # an arrow straight to the verdict step
                self.broken('  S31 -->|', f'  {start} -->|clear| S31\n  S31 -->|', problem)
            self.broken('  S31 -->|', f'  {before} -->|clear| {box}\n  S31 -->|', problem)  # the step waits for a result
            self.broken('Do all the steps, also when one of them finds a cause.', 'Stop at the first step that finds a cause.', problem)
            self.broken(EVERY + ' Do all', 'Do this phase only when Quantify shows a wait. Do all', problem)
            self.broken(f'{key} {name} (Guest OS).\n', f'{key} {name} (Guest OS).\n   - Do this step only when Memory is short.\n', problem)

    def test_order(self):
        self.broken('2.2 Memory (Guest OS).', '2.2 Other (Guest OS).', 'step Huge page compaction follows Other')
        self.broken('2.5 Network receive drops (Guest OS).', '2.5 Other (Guest OS).', 'step Network interrupt work follows Other')
        self.broken('2.6 Network interrupt work (Guest OS).', '2.6 Other (Guest OS).', 'step Audit rules follows Other')
        self.broken('3.1 Verdict.', '3.1 Setting (Guest OS).\n\n3.2 Verdict.', 'the clock source is not the last step before the verdict')

    def test_audit_rules_before_the_waits(self):
        """T-E2-077a: the audit step moved before the disk step, with the steps numbered again."""
        head, rest = self.text.split('### 2. ', 1)
        tail = rest.split('\n### 3. ', 1)[1]
        found = [s for s in steps(self.text) if s[0].startswith('2.') and s[0].count('.') == 1]
        audit = next(s for s in found if s[1] == 'Audit rules')
        found.remove(audit)
        found.insert(next(i for i, s in enumerate(found) if s[1] == 'Disk'), audit)
        body = '\n'.join(re.sub(r'^2\.\d+', f'2.{i}', text) for i, (_, _, text) in enumerate(found, 1))
        self.assertIn('step Audit rules follows Huge page compaction', linux_problems(f'{head}### 2. Inside Linux\n{EVERY}\n\n{body}\n### 3. {tail}'))

    def test_io_uring(self):
        for name in ('io_uring', 'IO_URING', 'io-uring'):
            self.broken('## Misconceptions', name + '\n## Misconceptions', 'the flow names io_uring')


class SharedCauses(unittest.TestCase):
    def test_memory_flow(self):
        text = read(MEMORY)
        self.assertEqual(memory_problems(text), [])
        for word in ('/proc/pressure/memory', '`avg10` above 0 → step 2'):
            self.assertIn(word, text)
            self.assertTrue(memory_problems(text.replace(word, 'x')))

    def test_esxi_log(self):
        text = read(ESXI)
        self.assertEqual(esxi_problems(text), [])
        self.assertTrue(esxi_problems(text.replace('TSC disabled as reference timer', 'x')))


if __name__ == '__main__':
    unittest.main()
