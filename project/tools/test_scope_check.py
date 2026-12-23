"""Tests of the scope file lint (R-E2-041, T-E2-041a, T-E2-041b). Run: python3 -m unittest project/tools/test_scope_check.py"""
import copy
import os
import sys
import tempfile
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import scope_check  # noqa: E402
import knowledge_loader  # noqa: E402

FLOWS = {'a/flow-one': 'troubleshooting', 'a/flow-two': 'decision-tree'}
IDS = {'a/flow-one', 'a/flow-two', 'a/file-x'}
GOOD = {
    'answered_with_flow': [
        {'id': 'one', 'question': 'q', 'object': 'VirtualMachine', 'kind': 'troubleshooting', 'flow': 'a/flow-one', 'examples': ['w'],
         'entered_from': [], 'hands_off_to': ['two']},
        {'id': 'two', 'question': 'q', 'object': 'VirtualMachine', 'kind': 'decision-tree', 'flow': 'a/flow-two', 'examples': ['w'],
         'entered_from': ['one'], 'hands_off_to': []},
    ],
    'answered_from_knowledge': [{'id': 'k', 'question': 'q', 'files': ['a/file-x'], 'examples': ['w']}],
    'thin': [{'id': 't', 'what': 'w', 'holds': 'h', 'source': 's'}],
    'outside_scope': [{'id': 'o', 'what': 'w', 'examples': ['w'], 'source': 's', 'answer': 'a'}],
}


def run(scope, kb=None):
    return scope_check.problems(scope, FLOWS, IDS, kb or tempfile.gettempdir())


class ScopeCheckTest(unittest.TestCase):
    def broken(self, edit):
        s = copy.deepcopy(GOOD)
        edit(s)
        return run(s)

    def test_good_scope_passes(self):
        self.assertEqual(run(GOOD), [])

    def test_flow_without_entry_fails(self):
        out = self.broken(lambda s: s['answered_with_flow'].pop())
        self.assertTrue(any('a/flow-two has no entry' in m for m in out), out)

    def test_two_entries_for_one_flow_fail(self):
        def edit(s):
            e = copy.deepcopy(s['answered_with_flow'][0])
            e['id'] = 'one-again'
            s['answered_with_flow'].append(e)
        out = self.broken(edit)
        self.assertTrue(any('a/flow-one has 2 entries' in m for m in out), out)

    def test_entry_naming_missing_flow_fails(self):
        out = self.broken(lambda s: s['answered_with_flow'][0].update(flow='a/gone'))
        self.assertTrue(any('names flow a/gone' in m for m in out), out)

    def test_entry_naming_missing_file_fails(self):
        out = self.broken(lambda s: s['answered_from_knowledge'][0].update(files=['a/gone']))
        self.assertTrue(any('names file a/gone' in m for m in out), out)

    def test_entry_naming_missing_folder_fails(self):
        out = self.broken(lambda s: s['answered_from_knowledge'][0].update(folders=['no/such/folder']))
        self.assertTrue(any('folder no/such/folder' in m for m in out), out)

    def test_thin_without_source_fails(self):
        out = self.broken(lambda s: s['thin'][0].pop('source'))
        self.assertTrue(any('thin entry t has no source' in m for m in out), out)

    def test_outside_scope_without_source_fails(self):
        out = self.broken(lambda s: s['outside_scope'][0].pop('source'))
        self.assertTrue(any('outside_scope entry o has no source' in m for m in out), out)

    def test_outside_scope_without_answer_or_example_fails(self):
        for k in ('answer', 'examples'):
            out = self.broken(lambda s: s['outside_scope'][0].pop(k))
            self.assertTrue(any(f'outside_scope entry o has no {k}' in m for m in out), out)

    def test_outside_scope_roadmap_value_is_checked(self):
        ok = self.broken(lambda s: s['outside_scope'][0].update(roadmap='after release 1.0'))
        self.assertEqual(ok, [])
        out = self.broken(lambda s: s['outside_scope'][0].update(roadmap='soon'))
        self.assertTrue(any("roadmap 'soon'" in m for m in out), out)

    def test_flow_entry_without_example_fails(self):
        out = self.broken(lambda s: s['answered_with_flow'][0].pop('examples'))
        self.assertTrue(any('has no examples' in m for m in out), out)

    def test_wrong_kind_fails(self):
        out = self.broken(lambda s: s['answered_with_flow'][0].update(kind='health-check'))
        self.assertTrue(any('has kind health-check' in m for m in out), out)

    def test_hand_off_to_a_missing_entry_fails(self):
        out = self.broken(lambda s: s['answered_with_flow'][0].update(hands_off_to=['nobody']))
        self.assertTrue(any('nobody' in m for m in out), out)

    def test_repeated_id_fails(self):
        out = self.broken(lambda s: s['thin'][0].update(id='one'))
        self.assertTrue(any('id one is in' in m for m in out), out)

    def test_unknown_top_level_key_fails(self):
        out = self.broken(lambda s: s.update(meta={'id': 'x'}))
        self.assertTrue(any('unknown list meta' in m for m in out), out)

    def test_flow_entry_without_hand_off_fields_fails(self):
        for k in ('entered_from', 'hands_off_to'):
            out = self.broken(lambda s: s['answered_with_flow'][0].pop(k))
            self.assertTrue(any(f'has no {k}' in m for m in out), out)

    def test_missing_list_fails(self):
        out = self.broken(lambda s: s.pop('thin'))
        self.assertTrue(any('list thin is missing' in m for m in out), out)


class ShippedScopeTest(unittest.TestCase):
    def test_shipped_file_passes(self):
        docs = knowledge_loader.load()[0]
        path = os.path.join(ROOT, 'ai-knowledge', 'catalog', 'scope.yaml')
        self.assertEqual(scope_check.check_file(path, docs, os.path.join(ROOT, 'ai-knowledge')), [])

    def test_shipped_file_keeps_the_open_questions_as_comments(self):
        text = open(os.path.join(ROOT, 'ai-knowledge', 'catalog', 'scope.yaml'), encoding='utf-8').read()
        self.assertNotIn('open_questions', yaml.safe_load(text))
        self.assertIn('Open questions for the author', text)


if __name__ == '__main__':
    unittest.main()
