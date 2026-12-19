"""Tests of project/tools/flow_closure.py and of the ARCHITECTURE.md lint that reads it (R-E2-042, T-E2-042a, T-E2-042b).
Run: python3 -m unittest project/tools/test_flow_closure.py"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import flow_closure  # noqa: E402
import rules_check  # noqa: E402

COMMIT = '63913bb'


def has_commit(rev):
    return subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', rev + '^{commit}'], capture_output=True).returncode == 0


def page(name, guide, links=None, text='text'):
    meta = 'id: ' + name + '\nretriever_guide: ' + guide + '\n' + ''.join(f'{k}: [{", ".join(v)}]\n' for k, v in (links or {}).items())
    return f'# {name}\n\n{text}\n\n## Metadata\n```yaml\n{meta}```\n'


class MeasureTest(unittest.TestCase):
    """A small tree: two flows that link each other reach one block through mechanism links, a third flow stands alone."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        kb = os.path.join(self.tmp.name, 'ai-knowledge')
        os.makedirs(os.path.join(kb, 'catalog'))
        os.makedirs(os.path.join(self.tmp.name, 'benchmark', 'questions'))
        pages = {
            'f1': page('f1', 'troubleshooting', {'internal_derive': ['m1', 'f2']}, 'See row-one.'),
            'f2': page('f2', 'health-check', {'same_name': ['m1', 'f1']}),
            'f3': page('f3', 'decision-tree', {'related': ['c1']}),
            'm1': page('m1', 'metric-meaning', {'internal_derive': ['m2']}),
            'm2': page('m2', 'how-it-works'),
            'c1': page('c1', 'how-it-works'),
        }
        for n, text in pages.items():
            with open(os.path.join(kb, n + '.md'), 'w') as f:
                f.write(text)
        with open(os.path.join(kb, 'catalog', 'thresholds-x.yaml'), 'w') as f:
            f.write('rows:\n  - {id: row-one, key: Key One}\n')
        with open(os.path.join(self.tmp.name, 'benchmark', 'questions', 'q1.md'), 'w') as f:
            f.write('# q\n\n## Metadata\n```yaml\nid: q1\nknowledge_main: f2\n```\n')
        self.m = flow_closure.measure(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_counts(self):
        self.assertEqual(self.m['knowledge files'], 6)
        self.assertEqual(self.m['flow files'], 3)

    def test_all_links_reach_from_each_flow(self):
        self.assertEqual(self.m['files each flow reaches, all links, fewest'], 2)
        self.assertEqual(self.m['files each flow reaches, all links, most'], 4)
        self.assertEqual(self.m['files all flows reach together, all links'], 6)

    def test_mechanism_block_is_shared_by_two_flows(self):
        self.assertEqual(self.m['flows in the largest group with the same mechanism-link block'], 2)
        self.assertEqual(self.m['files in that block'], 4)
        self.assertEqual(self.m['flows that reach at least one file of that block'], 2)

    def test_flow_as_main_file_and_names(self):
        self.assertEqual(self.m['benchmark questions with a flow file as main file'], 1)
        self.assertEqual(self.m['flow files that name a threshold id'], 1)
        self.assertEqual(self.m['flow files that name a metric key'], 0)


class SectionTest(unittest.TestCase):
    OUTPUT = 'flow files: 22\nbenchmark questions: 299\n'
    TEXT = ('## Embedding Agent E2 in a larger system\n- a\n\n### Cutting Agent E2 into skills and answer quality\n'
            '- Measured at commit 63913bb with the tool.\n- 22 flows and 299 questions.\n\n## Repository\n')

    def test_numbers_that_the_tool_prints_pass(self):
        self.assertEqual(rules_check.embedding_problems(self.TEXT, self.OUTPUT), [])

    def test_a_number_the_tool_does_not_print_fails(self):
        self.assertEqual(len(rules_check.embedding_problems(self.TEXT.replace('299', '300'), self.OUTPUT)), 1)

    def test_a_missing_section_fails(self):
        self.assertTrue(rules_check.embedding_problems('## Repository\n', self.OUTPUT))

    def test_a_missing_subsection_fails(self):
        self.assertTrue(rules_check.embedding_problems('## Embedding Agent E2 in a larger system\n- a\n\n## Repository\n', self.OUTPUT))


class ShippedSectionTest(unittest.TestCase):
    def numbers(self, output):
        return {k: int(v) for k, v in re.findall(r'^(.*): (\d+)$', output, re.M)}

    def test_the_shipped_section_passes_against_the_tool(self):
        text = open(os.path.join(ROOT, 'ARCHITECTURE.md'), encoding='utf-8').read()
        self.assertEqual(rules_check.embedding_problems(text, flow_closure.run_tool(COMMIT)), [])

    @unittest.skipUnless(has_commit(COMMIT), f'commit {COMMIT} is not in this clone')
    def test_the_tool_at_the_measured_commit_prints_the_numbers_of_the_section(self):
        out = self.numbers(subprocess.run([sys.executable, os.path.join(HERE, 'flow_closure.py'), '--commit', COMMIT],
                                          capture_output=True, text=True, check=True).stdout)
        text = open(os.path.join(ROOT, 'ARCHITECTURE.md'), encoding='utf-8').read()
        sub = text.split('### Cutting Agent E2 into skills and answer quality', 1)[1].split('\n### ', 1)[0]
        for key in ('files each flow reaches, all links, most', 'files in that block', 'flows in the largest group with the same mechanism-link block',
                    'benchmark questions with a flow file as main file', 'benchmark questions'):
            self.assertRegex(sub, rf'\b{out[key]}\b', key)


if __name__ == '__main__':
    unittest.main()
