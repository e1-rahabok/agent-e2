"""Tests of the flow executor (flow_executor.py). Run: python3 -m unittest harness/test_flow_executor.py (from the repository root)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import flow_executor  # noqa: E402
from test_support import DOCS  # noqa: E402


class FlowTest(unittest.TestCase):
    def test_every_flow_parses(self):
        self.assertEqual(flow_executor.check(DOCS), [])
        self.assertGreaterEqual(len(flow_executor.flow_ids(DOCS)), 12)

    def test_step_and_reference(self):
        out = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high', '2')
        self.assertEqual((out['of'], out['next'], out['refers_to']), (7, '3', ['3']))
        first = flow_executor.run(DOCS, 'vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high', '1')
        self.assertEqual(first['refers_to'], ['6', '2', '4', '7'])  # branch by the part of Contention that is not green (Q-E2-144)

    def test_mermaid_left_out_of_model_text(self):
        d = DOCS['vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high']
        self.assertIn('```mermaid', open(d.path).read())
        self.assertNotIn('```mermaid', d.body)
        self.assertIn('## Checks, in order', d.body)

    def test_file_links_reduced_to_id(self):
        d = DOCS['vsphere/technology/cpu/troubleshooting/vm-cpu-contention-high']
        self.assertIn('](', open(d.path).read().split('## Metadata')[0])
        self.assertNotIn('.md)', d.body)
        self.assertIn('`vsphere/object-types/vm/troubleshooting/vm-slow`', d.body)

    def test_lettered_steps(self):
        out = flow_executor.run(DOCS, 'vsphere/technology/memory/decision-tree/is-overcommit-affecting-vm')
        self.assertEqual(len(out['steps']), 4)
        self.assertTrue(out['steps'][0].startswith('a. '))

    def test_unknown(self):
        self.assertIn('flows', flow_executor.run(DOCS, 'vsphere/technology/cpu/metrics/virtual-motherboard/ready'))
