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
import knowledge_loader  # noqa: E402
import rules_check  # noqa: E402

LINUX = 'guest-os/system/troubleshooting/linux-os-slow'
MEMORY = 'guest-os/memory/guest-os-memory-pressure'
ESXI = 'vsphere/object-types/esxi/esxi-slow'
STEP = re.compile(r'^(\d+(?:\.\d+)+|\d+(?=\. ))\.? (.*)$')  # 2.3 in the dotted form, 2. in the numbered form

# Step name: what its text must hold.
CAUSES = {
    'Huge page compaction': ['`compact_stall` increases', '`compact_stall` does not increase, → step 6', 'two times', '`avg10`',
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


def reaches(edges, start, end, without):
    """True when a path of the chart goes from start to end and does not pass the step `without`."""
    seen, todo = {without}, [start]
    while todo:
        n = todo.pop()
        if n == end:
            return True
        if n not in seen:
            seen.add(n)
            todo.extend(b for a, b in edges if a == n)
    return False


def linux_problems(text):
    found = steps(text)
    names = [n for _, n, _ in found]
    edges, _ = rules_check.chart_edges(re.search(r'```mermaid\n(.*?)```', text, re.S).group(1))
    problems = []
    if names[-1:] != ['Verdict']:
        problems.append('the verdict is not the last step')
    for name, needed in CAUSES.items():
        if name not in names:
            problems.append(f'no step {name}')
            continue
        key, _, body = found[names.index(name)]
        problems += [f'step {name} lacks {w}' for w in needed if w not in body]
        if reaches(edges, '1', found[-1][0], key):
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
            self.broken(f'. {name} (Guest OS).', '. Another check (Guest OS).', f'no step {name}')

    def test_missing_reading(self):
        for name, needed in CAUSES.items():
            for word in needed:
                self.broken(word, 'x', f'step {name} lacks {word}')

    def test_path_round_a_step(self):
        for name in CAUSES:
            key = next(k for k, n, _ in steps(self.text) if n == name)
            before, after = int(key) - 1, int(key) + 1
            self.broken('flowchart TD\n', f'flowchart TD\n  S{before} --> S{after}\n', f'a path goes round step {name}')

    def test_order(self):
        self.broken('4. Memory (Guest OS).', '4. Other (Guest OS).', 'step Huge page compaction follows Other')
        self.broken('7. Network receive drops (Guest OS).', '7. Other (Guest OS).', 'step Network interrupt work follows Other')
        self.broken('8. Network interrupt work (Guest OS).', '8. Other (Guest OS).', 'step Audit rules follows Other')
        self.broken('11. Verdict.', '11. Setting (Guest OS).\n12. Verdict.', 'the clock source is not the last step before the verdict')

    def test_audit_rules_before_the_waits(self):
        """T-E2-077a: the audit step moved before the disk step, with the steps numbered again."""
        head, rest = self.text.split('## Checks, in order\n', 1)
        tail = rest.split('\n## ', 1)[1]
        found = steps(self.text)
        audit = next(s for s in found if s[1] == 'Audit rules')
        found.remove(audit)
        found.insert(next(i for i, s in enumerate(found) if s[1] == 'Disk'), audit)
        body = '\n'.join(re.sub(r'^\d+', str(i), text) for i, (_, _, text) in enumerate(found, 1))
        self.assertIn('step Audit rules follows Huge page compaction', linux_problems(f'{head}## Checks, in order\n{body}\n## {tail}'))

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
