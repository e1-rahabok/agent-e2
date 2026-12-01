"""Fixture run for the converter's report mode (T-CONTENT-003a): project/tools/table_alignment.py --report.

  python3 -m unittest project.tools.test_table_alignment   (from the repository root; needs python-docx)

A fixture Word file with a right-aligned, bold cell and a Markdown table of the same cell.
  - the Markdown carries the alignment and bold, the fingerprint matches: exit 0;
  - the Markdown lacks the alignment and bold (a planted differing cell): exit 1 and the cell is named;
  - the fingerprint differs (a planted stale file): exit 1 and the stale edition is named.
"""
import contextlib, hashlib, importlib.util, io, json, os, tempfile, unittest

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('table_alignment', os.path.join(HERE, 'table_alignment.py'))
fta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fta)

BARE = '<table><tbody><tr><td>Label</td><td>Amount</td></tr><tr><td>Total</td><td>42</td></tr></tbody></table>\n'


def make_edition(folder, version_hash=None):
    docx = os.path.join(folder, 'Executive Summary.docx')
    d = Document()
    t = d.add_table(rows=2, cols=2)
    for r, row in enumerate([('Label', 'Amount'), ('Total', '42')]):
        for c, text in enumerate(row):
            p = t.cell(r, c).paragraphs[0]
            run = p.add_run(text)
            if c == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                run.bold = True
    d.save(docx)
    h = hashlib.sha256(open(docx, 'rb').read()).hexdigest()
    # The converter reads five Word files; the fixture holds the same file under each name.
    versions = {}
    for bid, name in fta.DOCX.items():
        if name != 'Executive Summary.docx':
            open(os.path.join(folder, name), 'wb').write(open(docx, 'rb').read())
        versions[bid] = h
    if version_hash:
        versions['exec-summary'] = version_hash
    version = os.path.join(folder, 'books-version.json')
    json.dump(versions, open(version, 'w'))
    return version


def write_manifest(folder, md):
    mdfile = os.path.join(folder, 'exec-summary.md')
    open(mdfile, 'w', encoding='utf-8').write(md)
    manifest = os.path.join(folder, 'books.json')
    json.dump([{'id': 'exec-summary', 'file': mdfile}], open(manifest, 'w'))
    return manifest


def run(folder, version, manifest):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = fta.report_all(folder, version, manifest)
    return code, out.getvalue()


class ReportMode(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.version = make_edition(self.dir)
        stats = {'matched_exact': 0, 'matched_fuzzy': 0, 'unmatched': 0, 'stamped': 0, 'default': 0,
                 'bolded': 0, 'swatched': 0, 'kinds': fta.Counter()}
        self.good = fta.apply_to_markdown(BARE, fta.docx_tables(os.path.join(self.dir, 'Executive Summary.docx')), stats)

    def test_a_matching_table_and_edition_exit_0(self):
        self.assertNotEqual(self.good, BARE, 'the fixture must need a stamp, or the test proves nothing')
        code, text = run(self.dir, self.version, write_manifest(self.dir, self.good))
        self.assertEqual(code, 0, text)

    def test_a_differing_cell_exits_1_and_is_named(self):
        code, text = run(self.dir, self.version, write_manifest(self.dir, BARE))
        self.assertEqual(code, 1)
        self.assertIn('FAIL exec-summary: table 1, cell "42"', text)

    def test_a_stale_edition_exits_1_and_is_named(self):
        version = make_edition(self.dir, version_hash='0' * 64)
        code, text = run(self.dir, version, write_manifest(self.dir, self.good))
        self.assertEqual(code, 1)
        self.assertIn('stale edition', text)
        self.assertIn('does NOT match', text)


if __name__ == '__main__':
    unittest.main()
