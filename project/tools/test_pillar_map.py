"""Unit tests for the pillar map check. Run: python3 -m unittest project/tools/test_pillar_map.py"""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'harness'))
import knowledge_loader  # noqa: E402
import pillar_map  # noqa: E402

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', knowledge_loader.KNOWLEDGE_DIR, 'sp5-framework/performance/performance-level-1.md')
META, BODY = knowledge_loader.split(PATH)


class PillarMapTest(unittest.TestCase):
    def test_the_real_file_passes(self):
        self.assertEqual(pillar_map.problems(META, BODY), [])

    def test_twenty_nine_arrows_twenty_nine_ids(self):
        rels = pillar_map.relationships(META)
        self.assertEqual(len(rels), 29)
        self.assertEqual(len(pillar_map.chart_arrows(pillar_map.chart_of(BODY))), 29)

    def test_host_only_arrows_are_the_red_ones(self):
        red = sorted(i for i, r in pillar_map.relationships(META).items() if r['host_only'])
        self.assertEqual(red, ['esxi-pg', 'esxi-rp', 'pg-esxi', 'rp-esxi'])

    def test_child_to_parent_labels_use_the_reasons(self):
        reasons = {'Saturation', 'Rules', 'Health', 'Contention'}
        rels = pillar_map.relationships(META)
        for i in ('esxi-cluster', 'rp-cluster', 'rp-esxi', 'vm-esxi', 'vm-rp', 'vm-ds', 'vm-pg', 'pg-dvs', 'gos-vm'):
            words = {w.strip() for w in rels[i]['question'].split(',')}
            self.assertTrue(words <= reasons, i)

    def test_arrow_missing_from_list(self):  # T-E2-057c
        meta = copy.deepcopy(META)
        meta['relationships'] = [r for r in meta['relationships'] if r['id'] != 'vm-esxi']
        msgs = pillar_map.problems(meta, BODY)
        self.assertTrue(any('chart arrow vm → esxi' in m for m in msgs))
        self.assertTrue(any('vm-esxi is not a row' in m or 'row vm-esxi' in m for m in msgs) or any('Relationships table has a row vm-esxi' in m for m in msgs))

    def test_entry_without_arrow(self):
        meta = copy.deepcopy(META)
        meta['relationships'].append({'id': 'vm-app', 'from': 'vm', 'to': 'app', 'question': 'x', 'host_only': False})
        self.assertTrue(any('vm → app' in m and 'not an arrow' in m for m in pillar_map.problems(meta, BODY)))

    def test_changed_question(self):
        meta = copy.deepcopy(META)
        meta['relationships'][0]['question'] = 'something else'
        msgs = pillar_map.problems(meta, BODY)
        self.assertTrue(any('chart arrow cluster → esxi' in m for m in msgs))

    def test_id_must_follow_boxes(self):
        meta = copy.deepcopy(META)
        meta['relationships'][0]['id'] = 'r01'
        self.assertTrue(any('must be named cluster-esxi' in m for m in pillar_map.problems(meta, BODY)))

    def test_duplicate_id(self):
        meta = copy.deepcopy(META)
        meta['relationships'].append(copy.deepcopy(meta['relationships'][0]))
        self.assertTrue(any('used twice' in m for m in pillar_map.problems(meta, BODY)))

    def test_table_row_differs(self):
        body = BODY.replace('| `cluster-esxi` | Cluster | ESXi host | Find hot spots |', '| `cluster-esxi` | Cluster | ESXi host | Find cold spots |')
        self.assertTrue(any('row cluster-esxi' in m for m in pillar_map.problems(META, body)))

    def test_red_arrow_flag(self):
        body = BODY.replace('linkStyle 2,7,15,19', 'linkStyle 2,7,15')
        self.assertTrue(any('pg → esxi' in m for m in pillar_map.problems(META, body)))

    def test_box_renamed(self):
        meta = copy.deepcopy(META)
        meta['nodes'][0]['name'] = 'Cluster 2'
        self.assertTrue(any('box cluster is named' in m for m in pillar_map.problems(meta, BODY)))


if __name__ == '__main__':
    unittest.main()
