# Demote pandoc's fabricated table headers so the site's tables match the Word books.
#
# None of the books' tables carry a real Word header row (w:tblHeader appears zero times across all
# five docx). Pandoc still promotes every table's first row into a <thead> because Word's cosmetic
# tblLook firstRow="1" bit is set by default — so a first DATA row ("Same object, same metric,
# different name" ...) renders on the site as a bold, shaded header it never was in the book. The
# only tables whose first row LOOKS like a header in Word are the ones using a table style with
# bold firstRow conditional formatting (GridTable1Light*, PlainTable1/3 — 41 tables); the rest
# (TableGrid/TableGridLight, the vast majority) draw the first row exactly like every other row.
#
# So: extract the first-row text of every genuinely-headed docx table (bold-firstRow style AND
# tblLook firstRow != 0), and demote every markdown table whose header text does not match one of
# those keys — <thead><th> rows become leading <tbody><td> rows (inline <strong>/<em> from the
# author's own formatting is preserved, which is all Word showed anyway). Content-matching rather
# than order-matching, because pandoc splits a few irregular docx tables into multiple md tables.
#
# Fake-headed PIPE tables are rewritten as headerless HTML tables (GFM cannot express a table
# without a header row); their cell markdown is converted with the small inline set the books
# actually use. Idempotent: a second run finds nothing left to demote.
#
# Runs standalone (python3 project/tools/table_headers.py [--report]) against Books/*.docx +
# human-knowledge/books/*.md, and is called by book_conversion.py after conversion.
import io, json, os, re, sys, zipfile

# The cell-level fidelity pass owns the shared Word-parsing helpers, so both scripts key cells the
# same way (attribute-tolerant tags, XML unescaping, depth-aware ranges) and cannot drift apart.
from table_alignment import DOCX, norm, balanced_ranges, check_source_freshness, W_TEXT, W_PARA


def bold_first_row_styles(styles_xml: str) -> set:
    """Style ids whose conditional firstRow formatting includes bold — the 'real header' look."""
    out = set()
    for m in re.finditer(r'<w:style [^>]*w:styleId="([^"]+)"[\s\S]*?</w:style>', styles_xml):
        fr = re.search(r'<w:tblStylePr w:type="firstRow"[\s\S]*?</w:tblStylePr>', m.group(1) and m.group(0))
        if fr and re.search(r'<w:b/>|<w:b w:val="(?:1|true|on)"', fr.group(0)):
            out.add(m.group(1))
    return out


def first_row_is_heading_styled(row_xml: str) -> bool:
    """The author's own mark of a header: every paragraph with text in the first row has a paragraph
    style named Table heading (Tableheading, vmwtableheadingleft). 100 of the books' tables carry it
    while the Word table style alone finds 11, so the other headers lost their bold and shading."""
    texts = 0
    for p in re.finditer(W_PARA, row_xml):
        if not ''.join(t.group(1) for t in re.finditer(W_TEXT, p.group(0))).strip():
            continue
        texts += 1
        st = re.search(r'<w:pStyle w:val="([^"]+)"', p.group(0))
        if not st or 'tableheading' not in st.group(1).lower():
            return False
    return texts > 0


def real_header_keys(docx_path: str) -> set:
    """Normalized first-row text of every docx table whose first row is genuinely header-styled."""
    with zipfile.ZipFile(docx_path) as z:
        doc = z.read('word/document.xml').decode('utf-8')
        styles = z.read('word/styles.xml').decode('utf-8')
    bold_styles = bold_first_row_styles(styles)
    keys = set()
    for s, e in balanced_ranges(doc, r'<w:tbl(?: [^>]*)?>', r'</w:tbl>'):
        tbl = doc[s:e]
        row = re.search(r'<w:tr(?: [^>]*)?>[\s\S]*?</w:tr>', tbl)
        if not row:
            continue
        if not first_row_is_heading_styled(row.group(0)):
            style = re.search(r'<w:tblStyle w:val="([^"]+)"', tbl)
            if not style or style.group(1) not in bold_styles:
                continue
            look = re.search(r'<w:tblLook [^>]*w:firstRow="([^"]+)"', tbl)
            if look and look.group(1) == '0':
                continue
        key = norm(''.join(m.group(1) for m in re.finditer(W_TEXT, row.group(0))))
        if key:
            keys.add(key)
    return keys


def demote_html_tables(md: str, keys: set, stats: dict) -> str:
    """Anchor on each <thead>…</thead> block rather than on <table>…</table>: the books contain
    NESTED tables inside cells, and a lazy table-spanning regex mangles them (an inner <thead>
    swallowed by an outer match came out as <tdead>). The tempered inner pattern below cannot
    cross another thead boundary, so each match is exactly one innermost thead; the demoted rows
    merge into the tbody that immediately follows (pandoc always emits it adjacent — whitespace
    was removed by finalize_tables). Looped to a fixpoint so a thead that only becomes matchable
    after an inner one is demoted still gets processed."""
    def fix(m):
        inner = m.group(1)
        # Compare the FIRST thead row only: pandoc extends a thead over a whole rowspan group,
        # while the docx key is always the table's first row. Footnote markers exist only on the
        # markdown side, so they are stripped before comparing.
        first_tr = re.search(r'<tr>[\s\S]*?</tr>', inner)
        row_text = re.sub(r'<[^>]+>', ' ', first_tr.group(0) if first_tr else inner)
        header_text = norm(re.sub(r'\[\^[^\]]+\]', '', row_text))
        if header_text in keys:
            if header_text not in stats['html_kept']:
                stats['html_kept'].append(header_text)
            return m.group(0)
        stats['html_demoted'] += 1
        rows = inner.replace('<th', '<td').replace('</th>', '</td>')
        if m.group(2):
            return '<tbody>' + rows
        return '<tbody>' + rows + '</tbody>'

    pat = re.compile(r'<thead>((?:(?!</?thead>)[\s\S])*)</thead>(<tbody>)?')
    for _ in range(4):
        new = pat.sub(fix, md)
        if new == md:
            break
        md = new
    return md


def promote_first_rows(md: str, keys: set, stats: dict) -> str:
    """A first row the author styled Table heading is a header row, whatever the table's own look flags say.
    Pandoc writes no header for a Word table with tblLook firstRow="0", so its heading-styled first row comes out
    as a body row of td cells: wrap it in a thead of th cells. Only a table with no thead and whose first row
    equals a key is touched; a table that already has a header is left alone, so a second run changes nothing."""
    def do_table(block):
        if re.search(r'<thead>', block[:block.find('<tr')] if '<tr' in block else block):
            return block
        m = re.search(r'<tbody>(<tr(?: [^>]*)?>[\s\S]*?</tr>)', block)
        if not m:
            return block
        first = m.group(1)
        # The first row of the table itself, not of a table nested in its first cell.
        spans = balanced_ranges(block[m.start(1):], r'<tr(?: [^>]*)?>', r'</tr>')
        if not spans:
            return block
        first = block[m.start(1):m.start(1) + spans[0][1]]
        text = norm(re.sub(r'\[\^[^\]]+\]', '', re.sub(r'<[^>]+>', ' ', first)))
        if text not in keys:
            return block
        cells = re.sub(r'<(/?)td(?=[\s>])', r'<\1th', first)
        stats['promoted'] = stats.get('promoted', 0) + 1
        return block[:m.start(1)] .replace('<tbody>', '<thead>' + cells + '</thead><tbody>') + block[m.start(1) + len(first):]
    out, last = [], 0
    for s, e in balanced_ranges(md, r'<table\b', r'</table>'):
        out.append(md[last:s])
        out.append(do_table(md[s:e]))
        last = e
    out.append(md[last:])
    return ''.join(out)


def split_pipe_row(line: str):
    """Cells of one pipe-table row, honouring escaped pipes."""
    cells = re.split(r'(?<!\\)\|', line.strip())
    if cells and cells[0] == '':
        cells = cells[1:]
    if cells and cells[-1] == '':
        cells = cells[:-1]
    return [c.strip().replace('\\|', '|') for c in cells]


def cell_md_to_html(s: str) -> str:
    """The inline markdown the books' pipe cells actually use (verified by --report):
    escaped punctuation (\\<, \\>), <img> tags, bold/emphasis/code/links, and the handful of inline
    HTML tags pandoc emits inside a cell. Those tags must be stashed before the &/</> escape below,
    or a real superscript ends up printed as literal markup ("3<sup>rd</sup> party")."""
    imgs = []

    def stash(m):
        imgs.append(m.group(0))
        return f'\x00{len(imgs) - 1}\x00'

    s = re.sub(r'<img [^>]*/?>', stash, s)
    s = re.sub(r'</?(?:sup|sub|br|em|strong|code)\s*/?>', stash, s)
    s = re.sub(r'\\([\\`*_{}\[\]()#+\-.!<>|])', r'\1', s)
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    s = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', r'<a href="\2">\1</a>', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    s = re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s = re.sub(r'\x00(\d+)\x00', lambda m: imgs[int(m.group(1))], s)
    return s


def demote_pipe_tables(md: str, keys: set, stats: dict) -> str:
    lines = md.split('\n')
    out, i = [], 0
    sep = re.compile(r'^\|[\s:\-|]+\|\s*$')
    rowre = re.compile(r'^\|.*\|\s*$')
    while i < len(lines):
        if rowre.match(lines[i]) and i + 1 < len(lines) and sep.match(lines[i + 1]):
            header = split_pipe_row(lines[i])
            j = i + 2
            body = []
            while j < len(lines) and rowre.match(lines[j]) and not sep.match(lines[j]):
                body.append(split_pipe_row(lines[j]))
                j += 1
            genuine = norm(re.sub(r'\[\^[^\]]+\]', '', ' '.join(header))) in keys
            for row in [header] + body:
                for c in row:
                    if re.search(r'[<>]|!\[', c):
                        stats['pipe_flags'].append(c[:80])
            # Every pipe table becomes HTML, genuine header or not. GFM cannot express a headerless
            # table, and — the reason the genuine ones convert too — the cell-level fidelity pass
            # only walks <table> blocks, so a surviving pipe table silently kept the site default
            # instead of the book's alignment and bold.
            body_rows = ''.join(
                '<tr>' + ''.join(f'<td>{cell_md_to_html(c)}</td>' for c in row) + '</tr>'
                for row in body
            )
            head_cells = ''.join(f'<{"th" if genuine else "td"}>{cell_md_to_html(c)}</{"th" if genuine else "td"}>' for c in header)
            # A Word table with tblLook firstRow="0" has no header, but GFM REQUIRES one, so pandoc
            # emits an all-empty placeholder row. Carrying it over drew a blank bordered band above
            # the real first row on 14 Part 3 tables. Drop it: it is a syntax artefact, not content.
            if not genuine and not any(c.strip() for c in header):
                stats['pipe_blank_header_dropped'] = stats.get('pipe_blank_header_dropped', 0) + 1
                head_cells = ''
            if genuine:
                stats['pipe_kept'] += 1
                out.append(f'<table><thead><tr>{head_cells}</tr></thead><tbody>{body_rows}</tbody></table>')
            else:
                stats['pipe_demoted'] += 1
                row_html = f'<tr>{head_cells}</tr>' if head_cells else ''
                out.append(f'<table><tbody>{row_html}{body_rows}</tbody></table>')
            i = j
        else:
            out.append(lines[i])
            i += 1
    return '\n'.join(out)


def fix_all(report_only: bool = False) -> None:
    check_source_freshness()
    books = json.load(open('human-knowledge/books/books.json', encoding='utf-8'))
    for b in books:
        bid = b['id']
        keys = real_header_keys(os.path.join('Books', DOCX[bid]))
        md = io.open(b['file'], encoding='utf-8').read()
        stats = {'html_demoted': 0, 'html_kept': [], 'pipe_demoted': 0, 'pipe_kept': 0, 'pipe_flags': []}
        fixed = demote_html_tables(md, keys, stats)
        fixed = demote_pipe_tables(fixed, keys, stats)
        fixed = promote_first_rows(fixed, keys, stats)
        print(f"  {bid}: real-header keys={len(keys)} | html demoted={stats['html_demoted']} kept={len(stats['html_kept'])} "
              f"| pipe->html kept-header={stats['pipe_kept']} headerless={stats['pipe_demoted']} | promoted={stats.get('promoted', 0)}")
        if stats['pipe_flags']:
            print(f"    pipe cells with unhandled syntax: {stats['pipe_flags'][:6]}")
        if report_only:
            continue
        if fixed != md:
            io.open(b['file'], 'w', encoding='utf-8', newline='\n').write(fixed)


if __name__ == '__main__':
    fix_all(report_only='--report' in sys.argv)
