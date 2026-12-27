"""Tests of project/tools/flow_files.py (R-E2-094). Run: python3 -m unittest project/tools/test_flow_files.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import flow_files  # noqa: E402
import knowledge_loader  # noqa: E402
import yaml  # noqa: E402


def doc(doc_id, guide='troubleshooting', pillar=('performance',), body='# T\n\n## Symptom\n- x\n'):
    return knowledge_loader.Doc(os.path.join(ROOT, 'ai-knowledge', doc_id + '.md'), {'id': doc_id, 'retriever_guide': guide, 'pillar': list(pillar)}, body)


class FlowFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = knowledge_loader.load()[0]

    def test_a_flow_is_named_by_its_metadata(self):
        self.assertTrue(flow_files.is_flow(doc('a/b')))
        self.assertTrue(flow_files.is_flow(doc('a/b', 'decision-tree', ('capacity', 'performance'))))
        self.assertFalse(flow_files.is_flow(doc('a/b', 'metric-meaning')))
        self.assertFalse(flow_files.is_flow(doc('a/b', pillar=('capacity',))))

    def test_the_batch_comes_from_the_folder(self):
        for doc_id, batch in (('vsphere/technology/memory/vm-memory-slow', 'memory'), ('guest-os/cpu/guest-os-cpu-queue-high', 'cpu'),
                              ('vsphere/technology/storage/troubleshooting/x', 'storage'), ('vsphere/object-types/vm/vm-health-check', 'objects'),
                              ('guest-os/system/troubleshooting/linux-os-slow', 'objects')):
            self.assertEqual(flow_files.batch_of(doc_id), batch, doc_id)

    def test_a_file_with_a_removed_section_is_pending(self):
        self.assertFalse(flow_files.pending(doc('a/b')))
        for heading in flow_files.REMOVED:
            self.assertTrue(flow_files.pending(doc('a/b', body=f'# T\n\n## Symptom\n- x\n\n## {heading}\n- y\n')))

    def test_the_pending_files_are_the_list_of_the_rules_check(self):
        with open(os.path.join(HERE, 'rules_check_values.yaml'), encoding='utf-8') as f:
            listed = yaml.safe_load(f).get('flow_sections_pending') or []
        self.assertEqual(sorted(d.id for d in flow_files.flows(self.docs) if flow_files.pending(d)), sorted(listed))


if __name__ == '__main__':
    unittest.main()
