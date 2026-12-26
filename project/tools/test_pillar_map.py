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

    def test_nine_boxes_open_and_four_stay_plain(self):  # T-E2-069a
        chart = pillar_map.chart_of(BODY)
        opened = {k for k, _ in pillar_map.CLICK.findall(chart)}
        self.assertEqual(opened, {'cluster', 'dvs', 'esxi', 'rp', 'ds', 'pg', 'vm', 'gos', 'folder'})
        self.assertEqual(set(pillar_map.chart_nodes(chart)) - opened, {'dsc', 'app', 'k8s', 'apps'})

    def test_every_flow_opened_exists(self):  # T-E2-069a
        root = os.path.join(pillar_map.ROOT, knowledge_loader.KNOWLEDGE_DIR)
        for k, url in pillar_map.CLICK.findall(pillar_map.chart_of(BODY)):
            path = url.removeprefix(pillar_map.BLOB).split('#')[0]
            self.assertTrue(os.path.exists(os.path.join(root, path)), k)

    def click_line(self, box):
        return next(x for x in BODY.split('\n') if x.startswith(f'  click {box} '))

    def test_click_line_missing(self):  # T-E2-069b
        body = BODY.replace(self.click_line('vm') + '\n', '')
        self.assertTrue(any('box vm has a Level 2 flow and no click line' in m for m in pillar_map.problems(META, body)))

    def test_click_opens_another_flow(self):  # T-E2-069b
        body = BODY.replace(self.click_line('vm'), self.click_line('vm').replace('vm-slow.md', 'vm-old.md'))
        self.assertTrue(any('box vm opens' in m for m in pillar_map.problems(META, body)))

    def test_click_on_a_box_with_no_flow(self):  # T-E2-069b
        line = self.click_line('vm')
        body = BODY.replace(line, line + '\n' + line.replace('click vm ', 'click k8s '))
        self.assertTrue(any('chart box k8s has a click line' in m for m in pillar_map.problems(META, body)))

    def test_click_line_twice_or_malformed(self):  # T-E2-069b
        line = self.click_line('vm')
        self.assertTrue(any('two click lines' in m for m in pillar_map.problems(META, BODY.replace(line, line + '\n' + line))))
        self.assertTrue(any('is not written as' in m for m in pillar_map.problems(META, BODY.replace(line, line.replace(' _blank', '')))))

    def test_two_flows_open_the_section(self):  # T-E2-069b
        line = self.click_line('gos')
        direct = f'  click gos "{pillar_map.BLOB}guest-os/system/troubleshooting/ms-windows-slow.md" "Windows is slow" _blank'
        self.assertTrue(any('box gos opens' in m for m in pillar_map.problems(META, BODY.replace(line, direct))))


if __name__ == '__main__':
    unittest.main()
