"""Tests of the shared reading of "Am I alone?" in a reading set (R-E2-103, T-E2-103g).
Run: python3 -m unittest harness/test_reading_plan_shared.py (from the repository root)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import knowledge_loader  # noqa: E402
import reading_plan  # noqa: E402
from knowledge_search import Retriever  # noqa: E402
from test_support import DOCS, CHUNKS  # noqa: E402

SHARED = reading_plan.SHARED_READING
CFG = {'plan_section_tokens': 400, 'context_tokens': 30000}


def flow(name, link):
    body = [f'# {name}', '', '## Checks', '', '### 1. Problem', 'Do the first step.', '',
            f'1.1 Check zorp{name[-1]} reads the wait.', '   - Read the counter.', '',
            '### 2. Am I alone?', '', '2.1 Am I alone? (Planted).']
    if link:
        body.append(f'   - Reading: {SHARED}.')
    body.append('   - If this object is alone, → phase 3.')
    return '\n'.join(body)


def build(*flows):
    docs = dict(DOCS)
    chunks = list(CHUNKS)
    for name, link in flows:
        doc = knowledge_loader.Doc(f'/planted/{name}.md', {'id': f'planted/{name}', 'retriever_guide': 'troubleshooting', 'status': 'reviewed'}, flow(name, link))
        docs[doc.id] = doc
        chunks += [knowledge_loader.Chunk(doc, h, t) for h, t in doc.sections]
    shared = knowledge_loader.Doc('/x/am-i-alone.md', {'id': SHARED, 'retriever_guide': 'how-it-works', 'status': 'draft'},
                                  '# Am I alone: reading the siblings\n\n## The group test\n- group siblings share setting.')
    docs[shared.id] = shared
    chunks += [knowledge_loader.Chunk(shared, h, t) for h, t in shared.sections]
    return Retriever(docs, chunks)


def run(ret, tiers_flow, question='Does zorp1 explain it?', cfg=CFG):
    tiers = reading_plan.Tiers({'flow': tiers_flow, 'named': [], 'search': [], 'mechanism': [], 'claims': [], 'search_rest': [], 'more': []})
    tiers.by_words = frozenset(tiers_flow)
    real = reading_plan.plan
    reading_plan.plan = lambda *a, **k: (tiers, [], [])
    try:
        return reading_plan.reading_set(ret, question, cfg)
    finally:
        reading_plan.plan = real


class SharedReadingTest(unittest.TestCase):
    def test_two_flows_with_the_step_give_the_file_once_after_the_first(self):
        ret = build(('flow1', True), ('flow2', True))
        text, used, _, _ = run(ret, ['planted/flow1', 'planted/flow2'])
        self.assertEqual(used, ['planted/flow1', SHARED, 'planted/flow2'])
        self.assertEqual(text.count('### Am I alone: reading the siblings'), 1)
        self.assertIn('group siblings share setting', text)

    def test_a_flow_without_the_link_does_not_bring_it(self):
        ret = build(('flow1', False))
        _, used, _, _ = run(ret, ['planted/flow1'])
        self.assertNotIn(SHARED, used)

    def test_a_flow_read_by_steps_without_its_step_does_not_bring_it(self):
        ret = build(('flow1', True))
        text, used, _, _ = run(ret, [], cfg=CFG)
        self.assertNotIn(SHARED, used)

    def test_the_file_is_in_no_tier_by_itself(self):
        ret = build(('flow1', True))
        for tier in ('search', 'named', 'claims', 'search_rest', 'more', 'mechanism'):
            tiers = reading_plan.Tiers({'flow': [], 'named': [], 'search': [], 'mechanism': [], 'claims': [], 'search_rest': [], 'more': []})
            tiers[tier] = [SHARED]
            real = reading_plan.plan
            reading_plan.plan = lambda *a, tiers=tiers, **k: (tiers, [], [])
            try:
                _, used, _, _ = reading_plan.reading_set(ret, 'group siblings share setting', CFG)
            finally:
                reading_plan.plan = real
            self.assertNotIn(SHARED, used, tier)

    def test_the_file_counts_against_the_budget(self):
        ret = build(('flow1', True))
        _, used, _, _ = run(ret, ['planted/flow1'], cfg={'plan_section_tokens': 400, 'context_tokens': 30000})
        full = reading_plan._tok(run(ret, ['planted/flow1'])[0])
        small = run(ret, ['planted/flow1'], cfg={'plan_section_tokens': 400, 'context_tokens': 60})[0]
        self.assertLessEqual(reading_plan._tok(small), 60)
        self.assertGreater(full, reading_plan._tok(small))


if __name__ == '__main__':
    unittest.main()
