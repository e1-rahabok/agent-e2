"""Tests of project/tools/flow_closure.py and of the COPYING.md lint that reads it (R-E2-042, T-E2-042a, T-E2-042b).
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

with open(os.path.join(ROOT, 'COPYING.md'), encoding='utf-8') as copying:
    COMMIT = rules_check.measured_commit(copying.read())


def has_commit(rev):
    return subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', rev + '^{commit}'], capture_output=True).returncode == 0


def is_shallow():
    return subprocess.run(['git', '-C', ROOT, 'rev-parse', '--is-shallow-repository'], capture_output=True, text=True).stdout.strip() == 'true'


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
    TABLE = '| Measure | Count |\n|---|---|\n| flow files | 22 |\n| files in that block | 113 |\n'
    TEXT = ('# Copying Agent E2\n- a\n\n## Cutting Agent E2 into skills and answer quality\n'
            '- Measured at commit 63913bb with the tool.\n\n<!-- flow_closure:start -->\n' + TABLE + '<!-- flow_closure:end -->\n\n'
            '- Many flows reach one block.\n\n## Outside agent with Agent E2\'s tools only\n')

    def test_a_table_that_the_tool_prints_passes(self):
        self.assertEqual(rules_check.embedding_problems(self.TEXT, self.TABLE), [])

    def test_a_table_with_a_changed_number_fails(self):
        out = rules_check.embedding_problems(self.TEXT.replace('113', '290'), self.TABLE)
        self.assertEqual(len(out), 1)
        self.assertIn('differs', out[0])

    def test_a_measured_number_in_the_prose_fails(self):
        out = rules_check.embedding_problems(self.TEXT.replace('Many flows', '9 flows'), self.TABLE)
        self.assertEqual(len(out), 1)
        self.assertIn('states 9', out[0])

    def test_a_missing_table_fails(self):
        self.assertTrue(rules_check.embedding_problems(self.TEXT.replace('<!-- flow_closure:start -->', ''), self.TABLE))

    def test_a_missing_title_fails(self):
        self.assertTrue(rules_check.embedding_problems('## Repository\n', self.TABLE))

    def test_a_missing_section_fails(self):
        self.assertTrue(rules_check.embedding_problems('# Copying Agent E2\n- a\n\n## Repository\n', self.TABLE))

    def test_a_table_in_the_architecture_file_fails(self):
        out = rules_check.embedding_problems(self.TEXT, self.TABLE, '# Architecture\n<!-- flow_closure:start -->\n')
        self.assertEqual(len(out), 1)
        self.assertIn('ARCHITECTURE.md', out[0])


class ShippedSectionTest(unittest.TestCase):
    def section(self):
        with open(os.path.join(ROOT, 'COPYING.md'), encoding='utf-8') as f:
            return f.read()

    def architecture(self):
        with open(os.path.join(ROOT, 'ARCHITECTURE.md'), encoding='utf-8') as f:
            return f.read()

    def test_the_section_names_the_commit_it_measured(self):
        self.assertIsNotNone(COMMIT)

    def test_the_shipped_section_passes_against_the_tool(self):
        self.assertEqual(rules_check.embedding_problems(self.section(), flow_closure.run_tool(COMMIT), self.architecture()), [])

    @unittest.skipIf(is_shallow() and not has_commit(COMMIT), f'commit {COMMIT} is not in this shallow clone')
    def test_the_tool_at_the_measured_commit_prints_the_table_of_the_section(self):
        out = subprocess.run([sys.executable, os.path.join(HERE, 'flow_closure.py'), '--table', '--commit', COMMIT],
                             capture_output=True, text=True, check=True).stdout
        self.assertIn(out.strip(), self.section())

    def test_the_table_with_175_changed_to_290_fails(self):
        text = self.section()
        start = text.index('<!-- flow_closure:start -->')
        end = text.index('<!-- flow_closure:end -->')
        block = re.sub(r'(\| files in that block \| )\d+( \|)', r'\g<1>290\2', text[start:end], count=1)
        self.assertNotEqual(block, text[start:end])
        changed = text[:start] + block + text[end:]
        self.assertTrue(rules_check.embedding_problems(changed, flow_closure.run_tool(COMMIT)))


if __name__ == '__main__':
    unittest.main()
