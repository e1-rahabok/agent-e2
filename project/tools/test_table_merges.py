"""Fixture runs for the converter's merged cells (T-E2-033d) and header rows (T-E2-033e).

  python3 -m unittest project.tools.test_table_merges   (from the repository root; needs python-docx)
"""
import importlib.util, os, sys, tempfile, unittest

from docx import Document

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tm = load('table_merges')
th = load('table_headers')


def td(text=''):
    return f'<td>{text}</td>'


def table(*rows):
    return '<table><tbody>' + ''.join('<tr>' + ''.join(r) + '</tr>' for r in rows) + '</tbody></table>\n'


def word_file(build):
    path = os.path.join(tempfile.mkdtemp(), 'fixture.docx')
    d = Document()
    build(d)
    d.save(path)
    return path


def merged_column(d):
    t = d.add_table(rows=4, cols=2)
    for r, (a, b) in enumerate([('Choices', 'one'), ('', 'two'), ('', 'three'), ('Volumes', 'four')]):
        t.cell(r, 0).text = a
        t.cell(r, 1).text = b
    t.cell(0, 0).merge(t.cell(2, 0))
    t.cell(0, 0).text = 'Choices'


def run(md, path):
    stats = tm.new_stats()
    return tm.apply_to_markdown(md, tm.docx_merge_tables(path), stats), stats


class VerticalMerge(unittest.TestCase):
    def setUp(self):
        self.path = word_file(merged_column)
        self.md = table([td('Choices'), td('one')], [td(), td('two')], [td(), td('three')], [td('Volumes'), td('four')])

    def test_three_rows_become_one_cell_with_a_rowspan(self):
        out, stats = run(self.md, self.path)
        self.assertEqual(out, table([td('Choices').replace('<td>', '<td rowspan="3">'), td('one')], [td('two')], [td('three')], [td('Volumes'), td('four')]))
        self.assertEqual((stats['merged'], stats['removed']), (1, 2))

    def test_a_second_run_changes_nothing(self):
        once, _ = run(self.md, self.path)
        twice, stats = run(once, self.path)
        self.assertEqual(once, twice)
        self.assertEqual(stats['merged'], 0)

    def test_a_cell_below_that_holds_text_is_left_alone(self):
        md = table([td('Choices'), td('one')], [td('stray'), td('two')], [td(), td('three')], [td('Volumes'), td('four')])
        # the sketch keeps the Word text as the signature, so build the Word twin with the same stray text
        path = word_file(lambda d: self._with_text(d))
        out, stats = run(md, path)
        self.assertEqual(out, md)

    @staticmethod
    def _with_text(d):
        merged_column(d)

    def test_report_exits_1_while_a_merge_is_pending(self):
        folder = tempfile.mkdtemp()
        md = os.path.join(folder, 'book.md')
        open(md, 'w', encoding='utf-8').write(self.md)
        manifest = os.path.join(folder, 'books.json')
        open(manifest, 'w').write('[{"id": "exec-summary", "file": %s}]' % repr(md).replace("'", '"'))
        os.rename(self.path, os.path.join(folder, tm.DOCX['exec-summary']))
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(tm.fix_all(report_only=True, books_dir=folder, manifest=manifest), 1)
            self.assertEqual(tm.fix_all(books_dir=folder, manifest=manifest), 0)
            self.assertEqual(tm.fix_all(report_only=True, books_dir=folder, manifest=manifest), 0)


class HorizontalMerge(unittest.TestCase):
    def test_empty_cells_that_pandoc_spread_fold_into_a_colspan(self):
        def build(d):
            t = d.add_table(rows=2, cols=3)
            for c in range(3):
                t.cell(0, c).text = ['A', 'B', 'C'][c]
            t.cell(1, 0).text = 'Wide'
            t.cell(1, 1).merge(t.cell(1, 2))
            t.cell(1, 1).text = 'Spans two'
            t.cell(0, 0).merge(t.cell(1, 0))
            t.cell(0, 0).text = 'A'
        path = word_file(build)
        md = table([td('A'), td('B'), td('C')], [td(), td('Spans two'), td()])
        out, _ = run(md, path)
        self.assertIn('<td colspan="2">Spans two</td>', out)
        self.assertIn('<td rowspan="2">A</td>', out)


class HeaderRow(unittest.TestCase):
    def keys(self, style):
        def build(d):
            t = d.add_table(rows=2, cols=2)
            for r in range(2):
                for c in range(2):
                    p = t.cell(r, c).paragraphs[0]
                    p.add_run(f'cell{r}{c}')
                    if r == 0:
                        p.style = d.styles.add_style(style, 1) if style not in [s.name for s in d.styles] else d.styles[style]
        return th.real_header_keys(word_file(build))

    def test_a_first_row_styled_table_heading_is_a_header(self):
        self.assertEqual(self.keys('Tableheading'), {'cell00cell01'})

    def test_a_first_row_styled_table_content_is_not(self):
        self.assertEqual(self.keys('Tablecontent'), set())


class PromoteFirstRow(unittest.TestCase):
    KEYS = {'layerowner'}
    BODY = '<table><tbody><tr><td>Layer</td><td>Owner</td></tr><tr><td>Guest</td><td>App</td></tr></tbody></table>'

    def run_it(self, md):
        return th.promote_first_rows(md, self.KEYS, {})

    def test_a_heading_styled_first_row_without_a_header_becomes_one(self):
        out = self.run_it(self.BODY)
        self.assertEqual(out, '<table><thead><tr><th>Layer</th><th>Owner</th></tr></thead><tbody><tr><td>Guest</td><td>App</td></tr></tbody></table>')

    def test_a_second_run_changes_nothing(self):
        once = self.run_it(self.BODY)
        self.assertEqual(self.run_it(once), once)

    def test_another_first_row_is_left_alone(self):
        md = self.BODY.replace('Layer', 'Guest')
        self.assertEqual(self.run_it(md), md)


if __name__ == '__main__':
    unittest.main()
