"""Tests of the knowledge export (R-E2-027): T-E2-027a, T-E2-027b, T-E2-027c.

  python3 -m unittest project/tools/test_knowledge_export.py

A fixture repository holds three knowledge files, a catalog, a glossary, two notes, a Word book's Markdown, one evidence file and
files in project/sources/ and project/sources/future/ that must stay out. The last class runs the tool on this repository.
"""
import filecmp, json, os, shutil, tempfile, unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import knowledge_export as ke  # noqa: E402

FIELDS = ['id', 'title', 'sections', 'misconceptions', 'retriever_guide', 'technology', 'pillar', 'product', 'object', 'layer',
          'metric_class', 'related', 'internal_derive', 'images', 'source_path', 'catalog_rows', 'fingerprint', 'changed']


def knowledge_file(fid, title, body, meta_extra=''):
    return (f'# {title}\n\n{body}\n\n## Misconceptions\n- "wrong" → right.\n\n## Metadata\n```yaml\nid: {fid}\nretriever_guide: metric-meaning\n'
            f'scope: vsphere\ntechnology:\n- cpu\npillar:\n- performance\nproduct:\n- vsphere\nobject:\n- HostSystem\nmetric_class: consumption\n'
            f'source:\n  document: Knowledge base\n  path: Some chapter > Some section\ncorrections: []\nreview_notes: []\nstatus: draft\n{meta_extra}```\n')


def make_repo(root):
    def w(path, text, mode='w'):
        p = os.path.join(root, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as f:
            f.write(text)
    w('ai-knowledge/vsphere/cpu/demand.md', knowledge_file('vsphere/cpu/demand', 'Demand', 'Demand is the CPU a VM would use.',
      'related:\n- vsphere/cpu/usage\ninternal_derive:\n- vsphere/cpu/usage\nimages:\n  - path: ../images/chart.png\n    product: [vsphere]\n    image_type: timeline\n'))
    w('ai-knowledge/vsphere/cpu/usage.md', knowledge_file('vsphere/cpu/usage', 'Usage', 'Usage is the CPU a VM used.', 'related: []\ninternal_derive: []\n'))
    w('ai-knowledge/glossary.md', '# Terminology\n\n### CPU\n\n- **Demand**: What a VM would use.\n  - Also called: want\n  - File: [`vsphere/cpu/demand`](vsphere/cpu/demand.md)\n\n'
      '## Metadata\n```yaml\nid: glossary\nretriever_guide: term-meaning\nscope: vsphere\ntechnology: []\npillar: []\nproduct: []\nsource:\n  document: Knowledge base\n  path: x\n'
      'corrections: []\nreview_notes: []\nstatus: draft\n```\n')
    w('ai-knowledge/vsphere/images/chart.png', 'PNG', 'w')
    w('ai-knowledge/catalog/thresholds-performance.yaml', 'meta:\n  id: catalog/thresholds-performance\n  title: Performance thresholds\nkpi:\n- metric: Demand\n  kb: vsphere/cpu/demand\n  object: HostSystem\n')
    w('ai-knowledge/catalog/user-terms.yaml', 'meta:\n  id: catalog/user-terms\n  title: User terms\nrows:\n- id: want\n  match: [want]\n  means: [Demand]\n  files: [vsphere/cpu/demand]\n')
    w('human-knowledge/README.md', 'Readme, not copied.\n')
    w('human-knowledge/notes/numa.md', '# NUMA\n\nThe note text.\n\n## Evidence\n- E2: evidence/numa-screen.png (vCenter 9.1)\n')
    w('human-knowledge/notes/capacity.xlsx', 'XLSXBYTES')
    w('human-knowledge/books/part-1.md', '# Part 1\n\nThe book text.\n')
    w('project/sources/evidence/numa-screen.png', 'EVIDENCE')
    w('project/sources/evidence/unnamed-screen.png', 'UNNAMED')
    w('project/sources/vendor-document.md', 'Broadcom text.')
    w('project/sources/future/later-note.md', 'After release 1.0.')


def export_of(root, out=None):
    out = out or os.path.join(root, 'export')
    ke.export(root, out, commit='a' * 40)
    return out


def load(out, rel):
    with open(os.path.join(out, rel), encoding='utf-8') as f:
        return json.load(f)


class FixtureExport(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        make_repo(self.root)

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_every_knowledge_file_has_one_record_with_every_field(self):  # T-E2-027a
        out = export_of(self.root)
        records = load(out, 'ai-knowledge/records.json')['records']
        self.assertEqual(sorted(r['id'] for r in records), ['glossary', 'vsphere/cpu/demand', 'vsphere/cpu/usage'])
        for r in records:
            self.assertEqual(sorted(r), sorted(FIELDS), r['id'])
        demand = next(r for r in records if r['id'] == 'vsphere/cpu/demand')
        self.assertEqual(demand['retriever_guide'], ['metric-meaning'])
        self.assertEqual(demand['metric_class'], ['consumption'])
        self.assertEqual(demand['source_path'], 'Some chapter > Some section')
        self.assertIn('wrong', demand['misconceptions'])
        self.assertEqual(demand['catalog_rows'][0]['catalog'], 'thresholds-performance')
        self.assertEqual(demand['images'][0]['image_type'], ['timeline'])

    def test_a_file_changed_by_one_word_gets_a_new_fingerprint(self):  # T-E2-027a
        first = {r['id']: r['fingerprint'] for r in load(export_of(self.root), 'ai-knowledge/records.json')['records']}
        path = os.path.join(self.root, 'ai-knowledge/vsphere/cpu/usage.md')
        text = open(path).read().replace('used.', 'used today.')
        open(path, 'w').write(text)
        second = {r['id']: r['fingerprint'] for r in load(export_of(self.root), 'ai-knowledge/records.json')['records']}
        self.assertNotEqual(first['vsphere/cpu/usage'], second['vsphere/cpu/usage'])
        self.assertEqual(first['vsphere/cpu/demand'], second['vsphere/cpu/demand'])

    def test_catalog_glossary_and_user_terms_are_written(self):  # T-E2-027a
        out = export_of(self.root)
        self.assertIn('thresholds-performance', load(out, 'ai-knowledge/catalog.json'))
        self.assertEqual(load(out, 'ai-knowledge/glossary.json')['entries'][0]['term'], 'Demand')
        self.assertEqual(load(out, 'ai-knowledge/user-terms.json')['rows'][0]['id'], 'want')
        self.assertEqual(load(out, 'manifest.json')['commit'], 'a' * 40)

    def test_every_link_and_image_resolves(self):  # T-E2-027b
        out = export_of(self.root)
        resolve_all(self, out)

    def test_a_link_to_a_missing_record_is_found(self):  # T-E2-027b
        path = os.path.join(self.root, 'ai-knowledge/vsphere/cpu/usage.md')
        open(path, 'w').write(knowledge_file('vsphere/cpu/usage', 'Usage', 'x', 'related:\n- vsphere/cpu/missing\n'))
        out = export_of(self.root)
        with self.assertRaises(AssertionError):
            resolve_all(self, out)

    def test_every_file_of_human_knowledge_is_copied_byte_for_byte_with_one_record(self):  # T-E2-027c
        out = export_of(self.root)
        records = {r['name']: r for r in load(out, 'human-knowledge/records.json')['records']}
        self.assertEqual(sorted(records), ['books/part-1.md', 'evidence/numa-screen.png', 'notes/capacity.xlsx', 'notes/numa.md'])
        for name in records:
            src = os.path.join(self.root, 'project/sources/evidence/numa-screen.png' if name.startswith('evidence/') else 'human-knowledge/' + name)
            self.assertTrue(filecmp.cmp(src, os.path.join(out, 'human-knowledge', name), shallow=False), name)
            self.assertEqual(records[name]['fingerprint'], ke.fingerprint(open(src, 'rb').read()))
        self.assertFalse(os.path.exists(os.path.join(out, 'human-knowledge', 'README.md')))

    def test_a_note_changed_by_one_word_gets_a_new_fingerprint(self):  # T-E2-027c
        first = {r['name']: r['fingerprint'] for r in load(export_of(self.root), 'human-knowledge/records.json')['records']}
        path = os.path.join(self.root, 'human-knowledge/notes/numa.md')
        open(path, 'w').write(open(path).read().replace('The note text.', 'The note words.'))
        second = {r['name']: r['fingerprint'] for r in load(export_of(self.root), 'human-knowledge/records.json')['records']}
        self.assertNotEqual(first['notes/numa.md'], second['notes/numa.md'])
        self.assertEqual(first['books/part-1.md'], second['books/part-1.md'])

    def test_nothing_of_project_sources_is_exported_but_the_evidence_a_note_names(self):  # T-E2-027c
        out = export_of(self.root)
        files = [os.path.relpath(os.path.join(d, f), out).replace(os.sep, '/') for d, _, fs in os.walk(out) for f in fs]
        for banned in ('vendor-document.md', 'later-note.md', 'unnamed-screen.png'):
            self.assertFalse([f for f in files if f.endswith(banned)], banned)
        self.assertIn('human-knowledge/evidence/numa-screen.png', files)

    def test_a_named_evidence_file_that_is_missing_stops_the_export(self):  # T-E2-027c
        os.remove(os.path.join(self.root, 'project/sources/evidence/numa-screen.png'))
        with self.assertRaises(SystemExit):
            export_of(self.root)


def resolve_all(test, out):
    """Every related, internal_derive and image path of every record resolves to a record or an image file of the export."""
    records = load(out, 'ai-knowledge/records.json')['records']
    ids = {r['id'] for r in records}
    for r in records:
        for field in ('related', 'internal_derive'):
            for target in r[field]:
                test.assertIn(target, ids, f"{r['id']}: {field} {target}")
        for im in r['images']:
            test.assertTrue(os.path.isfile(os.path.join(out, 'ai-knowledge', im['path'])), f"{r['id']}: image {im['path']}")


class ThisRepository(unittest.TestCase):
    """The same checks on the repository's own files (T-E2-027a to T-E2-027c)."""

    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp()
        ke.export(ke.ROOT, cls.out, commit='b' * 40)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out)

    def test_every_knowledge_file_has_a_record_and_every_link_resolves(self):
        folder = ke.knowledge_folder(ke.ROOT)
        files = [os.path.join(d, f) for d, _, fs in os.walk(os.path.join(ke.ROOT, folder)) for f in fs if f.endswith('.md')]
        records = load(self.out, 'ai-knowledge/records.json')['records']
        self.assertEqual(len(records), len(files))
        for r in records:
            self.assertEqual(sorted(r), sorted(FIELDS), r['id'])
        resolve_all(self, self.out)

    def test_every_file_of_human_knowledge_but_its_readme_is_in_the_export(self):
        base = os.path.join(ke.ROOT, 'human-knowledge')
        names = {os.path.relpath(os.path.join(d, f), base).replace(os.sep, '/') for d, _, fs in os.walk(base) for f in fs} - {'README.md'}
        records = {r['name'] for r in load(self.out, 'human-knowledge/records.json')['records']}
        self.assertTrue(names <= records)
        for name in names:
            self.assertTrue(filecmp.cmp(os.path.join(base, name), os.path.join(self.out, 'human-knowledge', name), shallow=False), name)


    def test_the_export_holds_the_four_cost_and_price_rows_and_the_method_file(self):  # T-E2-037b
        catalog = load(self.out, 'ai-knowledge/catalog.json')['thresholds-capacity']['sections']['rules']
        rows = {r['id']: r for r in catalog}
        want = {'class-price-gold': 1, 'class-price-silver': 0.5, 'class-price-bronze': 0.33, 'vcf-minimum-cores-per-cpu': 16}
        for rid, value in want.items():
            self.assertIn(rid, rows, rid)
            self.assertEqual(rows[rid]['value'], value, rid)
            self.assertTrue(rows[rid]['kb'] and rows[rid]['source'], rid)
        records = {r['id']: r for r in load(self.out, 'ai-knowledge/records.json')['records']}
        rec = records['sp5-framework/concepts/cost-and-price']
        self.assertTrue(rec['fingerprint'])
        self.assertEqual(rec['retriever_guide'], ['how-it-works'])
        for rid in want:
            self.assertIn(rows[rid]['kb'], records, rid)
        for other in ('sp5-framework/concepts/class-of-service', 'sp5-framework/capacity/host-spec-from-class-of-service',
                      'sp5-framework/capacity/overcommit', 'sp5-framework/concepts/iaas-business'):
            self.assertIn(other, rec['related'], other)
            self.assertIn('sp5-framework/concepts/cost-and-price', records[other]['related'], other)

    def test_the_cost_and_price_file_names_no_vendor_price_and_no_workbook_figure(self):  # T-E2-037a
        path = os.path.join(ke.ROOT, ke.knowledge_folder(ke.ROOT), 'sp5-framework', 'concepts', 'cost-and-price.md')
        text = open(path, encoding='utf-8').read().split('## Metadata')[0]
        self.assertNotRegex(text, r'[$€£]|\bUS\$|\bUSD\b')
        for word in ('workbook', 'spreadsheet', 'AWS', 'Azure', 'GCP', 'Google'):
            self.assertNotIn(word, text)


def question_file(scenario_words, know=('vsphere/cpu/demand',), attachments=(), main=None, letters='ABCD', answers='A, C', option='An option of five words.'):
    prompt = '- ' + ' '.join(['word'] * scenario_words) + '\n\nWhich are correct?\n\n' + '\n'.join(f'- {c}. {option}' for c in letters)
    kn = ''.join(f'  - {k}\n' for k in know)
    meta = 'id: "0001"\n' + ('attachments:\n' + ''.join(f'  - {a}\n' for a in attachments) if attachments else 'attachments: []\n') + (f'knowledge:\n{kn}' if know else '') + (f'knowledge_main: {main}\n' if main else '') + 'level: 400\n'
    return f'# A question\n\n## Prompt\n{prompt}\n\n## Answers\n{answers}\n\n## Explanation\n- A is right.\n\n## Metadata\n```yaml\n{meta}```\n'


class QuestionExport(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        make_repo(self.root)
        self.dir = os.path.join(self.root, 'benchmark', 'questions')
        os.makedirs(self.dir)

    def tearDown(self):
        shutil.rmtree(self.root)

    def put(self, name, text):
        with open(os.path.join(self.dir, name), 'w', encoding='utf-8') as f:
            f.write(text)

    def records(self):
        return {r['id']: r for r in load(export_of(self.root), 'questions/records.json')['records']}

    def test_level_4_questions_are_listed_with_their_counts_and_their_text_byte_for_byte(self):  # T-E2-036a
        texts = {'L4-001-a': question_file(120), 'L4-002-b': question_file(30, letters='ABCDE', answers='B'), 'L4-003-c': question_file(10)}
        for n, t in texts.items():
            self.put(n + '.md', t)
        self.put('L3-001-x.md', question_file(5))
        recs = self.records()
        self.assertEqual(sorted(recs), sorted(texts))
        self.assertEqual(recs['L4-001-a']['scenario_words'], 123)  # 120 + "Which are correct?"
        self.assertEqual((recs['L4-002-b']['options'], recs['L4-002-b']['correct']), (5, 1))
        self.assertEqual(recs['L4-001-a']['longest_option_words'], 5)
        for n, t in texts.items():
            self.assertEqual(recs[n]['text'], t)
        demand = [r for r in load(os.path.join(self.root, 'export'), 'ai-knowledge/records.json')['records'] if r['id'] == 'vsphere/cpu/demand'][0]
        self.assertEqual(recs['L4-001-a']['knowledge'], [{'id': 'vsphere/cpu/demand', 'fingerprint': demand['fingerprint']}])

    def test_a_question_without_a_knowledge_list_is_marked_and_a_missing_file_stops_the_export(self):  # T-E2-036b
        self.put('L4-001-a.md', question_file(10, know=()))
        r = self.records()['L4-001-a']
        self.assertTrue(r['cites_no_file'])
        self.assertEqual(r['knowledge'], [])
        self.put('L4-002-b.md', question_file(10, know=('vsphere/cpu/missing',)))
        with self.assertRaises(SystemExit) as e:
            export_of(self.root)
        self.assertIn('L4-002-b', str(e.exception))

    def test_main_knowledge_is_the_named_file_else_the_first_listed_and_a_stray_name_stops_the_export(self):  # T-E2-036e
        two = ('vsphere/cpu/demand', 'vsphere/cpu/usage')
        self.put('L4-001-a.md', question_file(5, know=two, main='vsphere/cpu/usage'))
        self.put('L4-002-b.md', question_file(5, know=two))
        self.put('L4-003-c.md', question_file(5, know=()))
        recs = self.records()
        self.assertEqual(recs['L4-001-a']['main_knowledge'], 'vsphere/cpu/usage')
        self.assertEqual(recs['L4-002-b']['main_knowledge'], 'vsphere/cpu/demand')
        self.assertNotIn('main_knowledge', recs['L4-003-c'])
        self.put('L4-004-d.md', question_file(5, main='vsphere/cpu/usage'))
        with self.assertRaises(SystemExit) as e:
            export_of(self.root)
        self.assertIn('L4-004-d', str(e.exception))

    def test_a_dash_inside_a_line_is_a_word_and_only_the_list_marker_is_dropped(self):  # T-E2-036c
        self.put("L4-001-a.md", question_file(3).replace("- word word word", "- a - b * c"))
        self.assertEqual(self.records()["L4-001-a"]["scenario_words"], 5 + 3)

    def test_the_number_of_attachments_is_exported(self):  # T-E2-036d
        self.put('L4-001-a.md', question_file(5, attachments=('0001/a.csv', '0001/b.webp')))
        self.put('L4-002-b.md', question_file(5))
        recs = self.records()
        self.assertEqual((recs['L4-001-a']['attachments'], recs['L4-002-b']['attachments']), (2, 0))

    def test_list_markers_and_lettered_options_are_not_counted(self):  # T-E2-036c
        # 68 words plus "Which are correct?" (3): the marker "-" and the options are left out.
        self.put('L4-001-a.md', question_file(68, option='Option text that is longer than the stem would be.'))
        r = self.records()['L4-001-a']
        self.assertEqual(r['scenario_words'], 71)
        self.assertEqual(r['longest_option_words'], 10)


if __name__ == '__main__':
    unittest.main()
