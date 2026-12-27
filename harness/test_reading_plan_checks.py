"""Tests of the steps that a long Checks section gives in a reading set (R-E2-097, T-E2-097a and T-E2-097c).
Run: python3 -m unittest harness/test_reading_plan_checks.py (from the repository root)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import knowledge_loader  # noqa: E402
import reading_plan  # noqa: E402
from knowledge_search import Retriever  # noqa: E402
from test_support import DOCS, CHUNKS  # noqa: E402

PHASES = ('Problem', 'Cause', 'Fix')


def flow_text(steps=20, per_phase=7):
    """A planted flow in the dotted form: phases of steps with distinct words, one follow-up (2.2.1) of step 2.2."""
    body = ['# Planted flow', '', '## Checks', 'Steps such as 2.1 and 2.2 are independent: do them together.']
    for p, name in enumerate(PHASES, 1):
        body += ['', f'### {p}. {name}', f'Do this phase only when phase {p} applies.', '']
        for s in range(1, per_phase + 1):
            n = (p - 1) * per_phase + s
            if n > steps:
                break
            body += [f'{p}.{s} Check number {n} reads gizmo{n} and compares it with the limit.',
                     f'   - Read the counter widget{n}. Reason: the widget{n} shows the wait of part {n}.']
            if (p, s) == (2, 2):
                body += ['', '2.2.1 Follow-up of the second step reads sprocket.', '   - Read the counter sprocket.']
    return '\n'.join(body)


def planted(text, guide='troubleshooting'):
    meta = {'id': 'planted/flow', 'retriever_guide': guide, 'status': 'reviewed'}
    doc = knowledge_loader.Doc('/planted/flow.md', meta, text)
    return Retriever({**DOCS, doc.id: doc}, CHUNKS + [knowledge_loader.Chunk(doc, h, t) for h, t in doc.sections]), doc


class ChecksStepsTest(unittest.TestCase):
    def given(self, text, question, cap=400):
        ret, doc = planted(text)
        return reading_plan._sections(ret, doc.id, ret.bm25.scores(question), cap, question), ret, doc

    def test_the_matching_steps_with_their_phase_headings(self):
        out, _, _ = self.given(flow_text(), 'Does gizmo8 or widget15 explain it?', cap=150)
        self.assertIn('8 reads gizmo8', out)
        self.assertIn('15 reads gizmo15', out)
        self.assertIn('### 2. Cause', out)
        self.assertIn('### 3. Fix', out)
        self.assertNotIn('gizmo9', out)
        self.assertNotIn('gizmo1 ', out)
        self.assertLess(out.index('gizmo8'), out.index('gizmo15'))   # file order
        self.assertLessEqual(reading_plan._tok(out.split('Checks', 1)[1]), 150 + 40)

    def test_a_follow_up_keeps_the_line_of_its_parent(self):
        out, _, _ = self.given(flow_text(), 'What does sprocket show?', cap=150)
        self.assertIn('2.2.1 Follow-up of the second step reads sprocket.', out)
        self.assertIn('2.2 Check number 9 reads gizmo9', out)
        self.assertNotIn('widget9', out)   # only the first line of the parent

    def test_two_follow_ups_print_their_parent_once(self):
        text = flow_text().replace('2.2.1 Follow-up of the second step reads sprocket.', '2.2.1 Follow-up of the second step reads sprocket.\n   - Read sprocket.\n\n2.2.2 Second follow-up reads sprocket too.')
        out, _, _ = self.given(text, 'sprocket', cap=150)
        self.assertIn('2.2.1 Follow-up', out)
        self.assertIn('2.2.2 Second follow-up', out)
        self.assertEqual(out.count('2.2 Check number 9'), 1)

    def test_a_flow_read_whole_is_unchanged(self):
        ret, doc = planted(flow_text())
        cfg = {'plan_section_tokens': 400, 'context_tokens': 30000}
        tiers = {'flow': [doc.id], 'named': [], 'search': [], 'mechanism': [], 'claims': [], 'search_rest': [], 'more': []}
        real = reading_plan.plan
        reading_plan.plan = lambda *a, **k: (tiers, [], [])
        try:
            text, ids, _, _ = reading_plan.reading_set(ret, 'Does gizmo8 explain it?', cfg)
        finally:
            reading_plan.plan = real
        self.assertIn(doc.body, text)

    def test_the_line_below_a_phase_heading_stays_with_its_phase(self):
        out, _, _ = self.given(flow_text(), 'Does gizmo8 or widget15 explain it?', cap=150)
        self.assertIn('### 2. Cause\nDo this phase only when phase 2 applies.', out)
        self.assertNotIn('phase 1 applies', out)

    def test_a_flow_found_by_the_questions_words_keeps_its_checks_whole(self):
        ret, doc = planted(flow_text())
        cfg = {'plan_section_tokens': 400, 'context_tokens': 30000}
        for tier in ('claims', 'search_rest', 'second'):
            tiers = reading_plan.Tiers({'flow': [], 'named': [], 'search': [], 'mechanism': [], 'claims': [], 'search_rest': [], 'more': []})
            tiers['more' if tier == 'second' else tier] = [doc.id]
            tiers.by_words = frozenset([doc.id])
            real = reading_plan.plan
            reading_plan.plan = lambda *a, tiers=tiers, **k: (tiers, [], [])
            try:
                text, _, _, _ = reading_plan.reading_set(ret, 'Does gizmo8 explain it?', cfg)
            finally:
                reading_plan.plan = real
            self.assertIn('gizmo1 ', text, tier)
            self.assertIn('gizmo20', text, tier)

    def test_at_least_one_step_and_the_first_line_of_checks(self):
        out, _, _ = self.given(flow_text(), 'gizmo5', cap=50)
        self.assertIn('## Checks\nSteps such as 2.1 and 2.2 are independent', out)
        self.assertIn('Check number 5 reads gizmo5', out)

    def test_the_same_question_gives_the_same_steps(self):
        a, _, _ = self.given(flow_text(), 'gizmo8 gizmo9 gizmo10 widget3', cap=150)
        b, _, _ = self.given(flow_text(), 'gizmo8 gizmo9 gizmo10 widget3', cap=150)
        self.assertEqual(a, b)

    def test_a_short_checks_section_is_unchanged(self):
        text = flow_text(steps=3)
        out, ret, doc = self.given(text, 'gizmo2', cap=400)
        self.assertIn(dict(doc.sections)['Checks'], out)

    def test_a_section_other_than_checks_is_unchanged(self):
        text = flow_text() + '\n\n## Notes\n' + 'A long note about gizmo3. ' * 200
        out, ret, doc = self.given(text, 'gizmo3', cap=2000)
        self.assertIn(dict(doc.sections)['Notes'], out)

    def test_a_file_that_is_not_a_flow_is_unchanged(self):
        ret, doc = planted(flow_text(), guide='concept')
        out = reading_plan._sections(ret, doc.id, ret.bm25.scores('gizmo8'), 400, 'gizmo8')
        self.assertIn('gizmo1 ', out)
        self.assertIn('gizmo20', out)

    def test_a_flow_with_no_steps_is_given_as_before(self):
        text = '# Planted flow\n\n## Checks\n' + 'Look at gizmo. ' * 400
        out, _, doc = self.given(text, 'gizmo')
        self.assertIn(dict(doc.sections)['Checks'], out)

    def test_the_numbered_form_works(self):
        text = '# Planted flow\n\n## Checks, in order\n' + '\n'.join(f'{n}. Read gizmo{n} and widget{n}. ' + 'filler ' * 60 for n in range(1, 21))
        out, _, _ = self.given(text, 'gizmo7')
        self.assertIn('7. Read gizmo7', out)
        self.assertNotIn('gizmo8', out)

    def test_a_reading_set_holds_the_steps_of_a_flow_that_is_not_the_main_one(self):
        ret, doc = planted(flow_text())
        cfg = {'plan_section_tokens': 400, 'context_tokens': 30000}
        tiers = {'flow': [], 'named': [], 'search': [], 'mechanism': [doc.id], 'claims': [], 'search_rest': [], 'more': []}   # reached by a link
        real = reading_plan.plan
        reading_plan.plan = lambda *a, **k: (tiers, [], [])
        try:
            text, ids, _, _ = reading_plan.reading_set(ret, 'Does gizmo8 explain it?', cfg)
        finally:
            reading_plan.plan = real
        self.assertEqual(ids, [doc.id])
        self.assertIn('gizmo8', text)
        self.assertNotIn('gizmo9', text)

    def test_esxi_memory_slow_checks_is_back_near_its_size_before_the_clean_up(self):
        """T-E2-097c: Checks of ESXi Memory slow is 1,283 tokens whole, and at most 400 plus the heading lines as a non-main flow."""
        i = 'vsphere/technology/memory/esxi-memory-slow'
        ret = Retriever(DOCS, CHUNKS)
        d = DOCS[i]
        whole = reading_plan._tok(dict(d.sections)['Checks'])
        q = 'The host shows ballooned and swapped memory and the DIMM may be failing. What do I check?'
        out = reading_plan._sections(ret, i, ret.bm25.scores(q), 400, q)
        given = reading_plan._tok(out.split('## Checks', 1)[1])
        self.assertGreater(whole, 1000)
        self.assertLessEqual(given, 400 + 60)


class PlanByWordsTest(unittest.TestCase):
    """plan() records which files the question's own words found (R-E2-097): the claim searches and their second hits, and not a link."""
    CFG = {'search_k': 6, 'plan_claims_max': 10, 'plan_derive_n': 3, 'plan_related_n': 2, 'term_map': True}

    def test_second_hits_of_the_claim_searches_are_found_by_words_and_a_link_is_not(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'benchmark', 'runner'))
        import question_files
        ret = Retriever(DOCS, CHUNKS)
        checked_second = checked_link = 0
        for c in question_files.load('0443,0212,0350,0353'):
            q = c.prompt if hasattr(c, 'prompt') else c.text
            tiers, _, _ = reading_plan.plan(ret, q, self.CFG)
            stem = reading_plan._stem(q)
            for claim in reading_plan.claims(q)[:self.CFG['plan_claims_max']]:
                query = claim if len(claim.split()) >= 8 or not stem else f'{stem} {claim}'
                for h in reading_plan._search(ret, query, 2)[1:2]:
                    self.assertIn(h['id'], tiers.by_words)
                    checked_second += 1
            words = set(tiers['flow'] + tiers['named'] + tiers['search'] + tiers['claims'] + tiers['search_rest'])
            self.assertTrue(words <= tiers.by_words)
            only_link = [i for i in tiers['mechanism'] + tiers['more'] if i not in tiers.by_words]
            checked_link += len(only_link)
            self.assertFalse(set(only_link) & words)
        self.assertGreater(checked_second, 0)
        self.assertGreater(checked_link, 0)


if __name__ == '__main__':
    unittest.main()
