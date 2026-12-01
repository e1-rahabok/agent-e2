# Carry each table cell's REAL look from the Word books onto the converted books: horizontal alignment,
# vertical alignment, and BOLD.
#
# Why: pandoc keeps a cell's text but loses most of its presentation. Two gaps were measured:
#   * alignment - the reader's CSS used to force centre/middle on every cell, while the books are
#     overwhelmingly left/top (horizontal left 4635 / centre 581 / right 26; vertical top 4889 /
#     centre 292 / bottom 61). The stylesheet default is now left/top and only the minority that
#     differ are stamped here.
#   * bold - Word carries a header's bold as often on the PARAGRAPH STYLE (Tableheading) as on the
#     runs, and pandoc only emits direct run formatting. That silently plain-texted whole header
#     rows AND the left label column of many two-column tables.
#
# Matching is by CELL TEXT within a table, not by position: pandoc reshapes merged cells so
# positional mapping desyncs, whereas a cell's text survives conversion. Tables are paired between
# docx and Markdown by their own text signature, again not by order.
#
# Word is read the way Word resolves it:
#   jc    direct <w:jc> -> paragraph style walked up basedOn -> docDefaults
#   vAlign <w:vAlign> on the cell, default top
#   bold  direct <w:b/> on the run -> the paragraph style's own <w:rPr><w:b/> up the basedOn chain;
#         a cell counts as bold only when EVERY text-bearing run in it is bold
#
# Three parsing rules the books actually require (each one caused real misses before):
#   1. Word tags carry attributes: <w:r w:rsidRPr="..."> is a run, so every tag pattern here is
#      attribute-tolerant. A literal `<w:r>` matched none of them and silently dropped whole rows.
#   2. Word text is XML-escaped (&lt; &gt; &amp;) while the Markdown side decodes it, so both sides
#      are normalised through the same unescape before pairing.
#   3. The books NEST tables inside cells, so <w:tbl>, <w:tc> and <table> are all walked as
#      depth-aware balanced ranges; a non-greedy regex cuts an outer element short at the inner
#      one's closing tag.
#
# Runs standalone (python3 project/tools/table_alignment.py [--report]) and is called by book_conversion.py
# after table_headers.py. Idempotent: existing stamps are rewritten, not stacked.
import hashlib, io, json, os, re, sys, zipfile
from collections import Counter

DOCX = {
  'exec-summary': 'Executive Summary.docx',
  'part-1': 'PART 1 - Concepts.docx',
  'part-2': 'PART 2 - Consumption.docx',
  'part-3': 'PART 3 - Counters.docx',
  'part-4': 'PART 4 - Miscellaneous.docx',
}

DEFAULT_H = 'left'
DEFAULT_V = 'top'
H_CSS = {'center': 'center', 'right': 'right', 'end': 'right', 'both': None, 'left': None, 'start': None}
V_CSS = {'center': 'middle', 'bottom': 'bottom', 'top': None}

# Attribute-tolerant Word tags (see rule 1 above).
W_RUN = r'<w:r(?: [^>]*)?>[\s\S]*?</w:r>'
W_PARA = r'<w:p(?: [^>]*)?>[\s\S]*?</w:p>|<w:p(?: [^>]*)?/>'
W_TEXT = r'<w:t(?: [^>]*)?>([^<]*)</w:t>'
W_BOLD_ON = r'<w:b/>|<w:b w:val="(?:1|true|on)"'
W_BOLD_OFF = r'<w:b w:val="(?:0|false|off)"'


def unescape(s: str) -> str:
    return (s.replace('&lt;', '<').replace('&gt;', '>').replace('&quot;', '"')
             .replace('&apos;', "'").replace('&#39;', "'").replace('&amp;', '&'))


def norm(s: str) -> str:
    return re.sub(r'[^a-z0-9]+', '', unescape(s).lower())


def balanced_ranges(text: str, open_re: str, close_re: str):
    """Top-level <x>…</x> spans, tracking depth (see rule 3 above)."""
    tokens = sorted(
        [(m.start(), 1, m.end()) for m in re.finditer(open_re, text)]
        + [(m.start(), -1, m.end()) for m in re.finditer(close_re, text)]
    )
    out, depth, start = [], 0, None
    for pos, kind, end in tokens:
        if kind == 1:
            if depth == 0:
                start = pos
            depth += 1
        else:
            depth -= 1
            if depth == 0 and start is not None:
                out.append((start, end))
                start = None
            if depth < 0:
                depth = 0
    return out


# ---- Word style resolution ----------------------------------------------------------------------

def style_maps(styles_xml: str):
    """styleId -> (basedOn, jc, bold) with jc from the style's <w:pPr> and bold from its <w:rPr>."""
    out = {}
    for m in re.finditer(r'<w:style [^>]*w:styleId="([^"]+)"[\s\S]*?</w:style>', styles_xml):
        sid, body = m.group(1), m.group(0)
        based = re.search(r'<w:basedOn w:val="([^"]+)"', body)
        ppr = re.search(r'<w:pPr>[\s\S]*?</w:pPr>', body)
        jc = None
        if ppr:
            j = re.search(r'<w:jc w:val="([^"]+)"', ppr.group(0))
            if j:
                jc = j.group(1)
        rpr = re.search(r'<w:rPr>[\s\S]*?</w:rPr>', re.sub(r'<w:pPr>[\s\S]*?</w:pPr>', '', body))
        b = None
        if rpr:
            if re.search(W_BOLD_ON, rpr.group(0)):
                b = True
            elif re.search(W_BOLD_OFF, rpr.group(0)):
                b = False
        out[sid] = (based.group(1) if based else None, jc, b)
    return out


def _resolve(sid, smap, idx, depth=0):
    if not sid or sid not in smap or depth > 12:
        return None
    based = smap[sid][0]
    val = smap[sid][idx]
    return val if val is not None else _resolve(based, smap, idx, depth + 1)


def doc_default_jc(styles_xml: str) -> str:
    dd = re.search(r'<w:docDefaults>[\s\S]*?</w:docDefaults>', styles_xml)
    if dd:
        ppr = re.search(r'<w:pPrDefault>[\s\S]*?</w:pPrDefault>', dd.group(0))
        if ppr:
            j = re.search(r'<w:jc w:val="([^"]+)"', ppr.group(0))
            if j:
                return j.group(1)
    return DEFAULT_H


def docx_tables(path: str):
    """[{ 'sig': <normalised text>, 'cells': {normText: (h, v, bold)} }] for each Word table."""
    with zipfile.ZipFile(path) as z:
        doc = z.read('word/document.xml').decode('utf-8')
        styles = z.read('word/styles.xml').decode('utf-8')
    smap = style_maps(styles)
    default_jc = doc_default_jc(styles)
    tables = []
    for ts, te in balanced_ranges(doc, r'<w:tbl(?: [^>]*)?>', r'</w:tbl>'):
        tbl = doc[ts:te]
        cells, parts = {}, []
        # Some cells carry no text at all and exist only to show a colour: the severity swatches in
        # Part 3's threshold tables are 0.5in cells whose whole meaning is w:shd fill. Text-keyed
        # pairing cannot see them, so record them positionally as well and let the markdown side
        # apply them only when the two tables have exactly the same shape.
        swatches = []
        for cs, ce in balanced_ranges(tbl, r'<w:tc(?: [^>]*)?>', r'</w:tc>'):
            cell = tbl[cs:ce]
            text = ''.join(t.group(1) for t in re.finditer(W_TEXT, cell))
            key = norm(text)
            if not key:
                shd = re.search(r'<w:shd[^>]*w:fill="([0-9A-Fa-f]{6})"', cell)
                fill = shd.group(1).upper() if shd else None
                # Only a SATURATED fill is carried across. A textless cell filled with a colour is
                # the book saying something (the severity swatches beside the run-queue thresholds);
                # a near-neutral grey is just Word's banding, which the site expresses through its
                # own surface tokens and which would glare as a pale block in the dark theme.
                keep = None
                if fill and fill != 'FFFFFF':
                    r, g, bl = int(fill[0:2], 16), int(fill[2:4], 16), int(fill[4:6], 16)
                    if max(r, g, bl) - min(r, g, bl) >= 40:
                        keep = f'#{fill}'
                swatches.append(keep)
                continue
            swatches.append(None)
            va = re.search(r'<w:vAlign w:val="([^"]+)"', cell)
            v = va.group(1) if va else DEFAULT_V
            pstyle = None
            h = None
            p = re.search(W_PARA, cell)
            if p:
                ppr = re.search(r'<w:pPr>[\s\S]*?</w:pPr>', p.group(0))
                if ppr:
                    j = re.search(r'<w:jc w:val="([^"]+)"', ppr.group(0))
                    if j:
                        h = j.group(1)
                    s = re.search(r'<w:pStyle w:val="([^"]+)"', ppr.group(0))
                    if s:
                        pstyle = s.group(1)
            if h is None and pstyle:
                h = _resolve(pstyle, smap, 1)
            h = h or default_jc
            # bold: every text-bearing run in the cell must be bold
            style_b = _resolve(pstyle, smap, 2)
            texts = bolds = 0
            for r in re.finditer(W_RUN, cell):
                t = ''.join(x.group(1) for x in re.finditer(W_TEXT, r.group(0)))
                if not t.strip():
                    continue
                texts += 1
                rpr = re.search(r'<w:rPr>[\s\S]*?</w:rPr>', r.group(0))
                direct = None
                if rpr:
                    if re.search(W_BOLD_ON, rpr.group(0)):
                        direct = True
                    elif re.search(W_BOLD_OFF, rpr.group(0)):
                        direct = False
                if (direct if direct is not None else style_b):
                    bolds += 1
            bold = bool(texts) and bolds == texts
            parts.append(key)
            # Twin cells (the same text twice in one table) must agree, but resolve each property
            # SEPARATELY: collapsing the whole tuple meant one twin differing in bold also threw away
            # an alignment both agreed on, silently returning those cells to left/top.
            if key in cells:
                ph, pv, pb = cells[key]
                cells[key] = (ph if ph == h else default_jc, pv if pv == v else DEFAULT_V, pb and bold)
            else:
                cells[key] = (h, v, bold)
        if cells:
            tables.append({'sig': ''.join(parts), 'cells': cells, 'swatches': swatches})
    return tables


# ---- Markdown side ------------------------------------------------------------------------------

CELL_RE = re.compile(r'<(td|th)((?:\s[^>]*)?)>([\s\S]*?)</\1>')
BLOCK_TAGS = re.compile(r'<(ul|ol|table|div|blockquote)\b', re.I)


def cell_text(inner: str) -> str:
    t = re.sub(r'<[^>]+>', ' ', inner)
    t = unescape(t).replace('&nbsp;', ' ')
    return re.sub(r'\s+', ' ', t).strip()


def strip_align(attrs: str) -> str:
    def fix_style(m):
        keep = [d.strip() for d in m.group(1).split(';')
                if d.strip() and not re.match(r'(text-align|vertical-align|background)\s*:', d.strip())]
        return f' style="{";".join(keep)}"' if keep else ''
    return re.sub(r'\s+style="([^"]*)"', fix_style, attrs)


def apply_to_markdown(md: str, tables, stats):
    by_sig = {}
    for t in tables:
        by_sig.setdefault(t['sig'], []).append(t)

    def do_table(block):
        md_cells = list(CELL_RE.finditer(block))
        sig = ''.join(norm(cell_text(c.group(3))) for c in md_cells if norm(cell_text(c.group(3))))
        table = (by_sig.get(sig) or [None])[0]
        if table is not None:
            stats['matched_exact'] += 1
        else:
            keys = {norm(cell_text(c.group(3))) for c in md_cells}
            keys.discard('')
            best, score = None, 0
            for t in tables:
                s = len(keys & set(t['cells']))
                if s > score:
                    best, score = t, s
            if best and score >= max(2, len(keys) // 2):
                table, stats['matched_fuzzy'] = best, stats['matched_fuzzy'] + 1
            else:
                stats['unmatched'] += 1
                return block

        # Colour swatches: only when this markdown table has exactly as many cells as its Word twin,
        # so the positional mapping is unambiguous (pandoc reshapes merged cells, and a wrong colour
        # would be worse than none).
        sw = table.get('swatches') or []
        sw_ok = len(sw) == len(md_cells)
        idx = {'n': -1}

        def do_cell(cm):
            tag, attrs, inner = cm.group(1), cm.group(2), cm.group(3)
            idx['n'] += 1
            attrs = strip_align(attrs)
            hv = table['cells'].get(norm(cell_text(inner)))
            if not hv:
                fill = sw[idx['n']] if sw_ok and idx['n'] < len(sw) else None
                if fill and not cell_text(inner):
                    stats['swatched'] += 1
                    ex = re.search(r'\s+style="([^"]*)"', attrs)
                    if ex:
                        merged = ';'.join([d for d in ex.group(1).split(';') if d.strip()] + [f'background:{fill}'])
                        attrs = attrs.replace(ex.group(0), f' style="{merged}"')
                    else:
                        attrs = f'{attrs} style="background:{fill}"'
                    return f'<{tag}{attrs}>{inner}</{tag}>'
                return f'<{tag}{attrs}>{inner}</{tag}>'
            h_css, v_css, want_bold = H_CSS.get(hv[0]), V_CSS.get(hv[1]), hv[2]
            decls = ([f'text-align:{h_css}'] if h_css else []) + ([f'vertical-align:{v_css}'] if v_css else [])
            if decls:
                stats['stamped'] += 1
                stats['kinds'][';'.join(decls)] += 1
                existing = re.search(r'\s+style="([^"]*)"', attrs)
                if existing:
                    merged = ';'.join([d for d in existing.group(1).split(';') if d.strip()] + decls)
                    attrs = attrs.replace(existing.group(0), f' style="{merged}"')
                else:
                    attrs = f'{attrs} style="{";".join(decls)}"'
            else:
                stats['default'] += 1
            # bold: add only where the book has it and conversion lost it; never remove bold, and
            # never wrap a cell holding block content (<ul>/<table>/… inside <strong> is invalid).
            if want_bold and tag == 'td' and cell_text(inner) and '<strong>' not in inner and not BLOCK_TAGS.search(inner):
                if re.fullmatch(r'(?:<p>[\s\S]*?</p>)+', inner.strip()):
                    inner = re.sub(r'<p>([\s\S]*?)</p>', r'<p><strong>\1</strong></p>', inner)
                else:
                    inner = f'<strong>{inner}</strong>'
                stats['bolded'] += 1
            return f'<{tag}{attrs}>{inner}</{tag}>'

        return CELL_RE.sub(do_cell, block)

    spans = balanced_ranges(md, r'<table\b', r'</table>')
    out, last = [], 0
    for s, e in spans:
        out.append(md[last:s])
        out.append(do_table(md[s:e]))
        last = e
    out.append(md[last:])
    return ''.join(out)


def check_source_freshness(books_dir: str = 'Books', version_file: str = 'human-knowledge/books/books-version.json', quiet: bool = False) -> bool:
    """The source of truth is the .docx in the media store; Books/ is a local convenience that silently
    goes stale, and a stale source means these passes stamp the wrong book. Warn loudly."""
    vf = version_file
    if not os.path.exists(vf):
        return True
    want = json.load(open(vf, encoding='utf-8'))
    ok = True
    for bid, name in DOCX.items():
        p = os.path.join(books_dir, name)
        if not os.path.exists(p):
            print(f'    WARNING: {books_dir}/{name} is missing')
            ok = False
            continue
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if want.get(bid) and h != want[bid]:
            print(f'    WARNING: {books_dir}/{name} does NOT match {version_file} '
                  f'(local {h[:12]}… vs expected {want[bid][:12]}…) — run python3 project/tools/book_refresh.py')
            ok = False
    return ok


def differing_cells(md: str, out: str):
    """The cells whose alignment or bold the pass would change: (table number, cell text) of each.
    Both strings hold the same cells in the same order; they differ only in the attributes and bold."""
    found = []
    for t, ((s1, e1), (s2, e2)) in enumerate(zip(balanced_ranges(md, r'<table\b', r'</table>'),
                                                   balanced_ranges(out, r'<table\b', r'</table>')), start=1):
        a, b = list(CELL_RE.finditer(md[s1:e1])), list(CELL_RE.finditer(out[s2:e2]))
        for ca, cb in zip(a, b):
            if ca.group(0) != cb.group(0):
                found.append((t, norm(cell_text(ca.group(3)))[:60]))
    return found


def report_all(books_dir: str = 'Books', version_file: str = 'human-knowledge/books/books-version.json',
               manifest: str = 'human-knowledge/books/books.json') -> int:
    """T-CONTENT-003a: report mode. Exit code 1 when an edition is stale (a Word file missing, or its
    fingerprint differs from the version file) or when one pairable cell differs from Word in alignment
    or bold; each is named. 0 only when every Word file is the edition of the version file and every
    pairable cell matches. Nothing is written."""
    failed = 0
    if not check_source_freshness(books_dir, version_file):
        print('FAIL stale edition: a Word file is missing or differs from its fingerprint; no result on it counts.')
        failed = 1
    for b in json.load(open(manifest, encoding='utf-8')):
        bid = b['id']
        tables = docx_tables(os.path.join(books_dir, DOCX[bid]))
        md = io.open(b['file'], encoding='utf-8').read()
        stats = {'matched_exact': 0, 'matched_fuzzy': 0, 'unmatched': 0, 'stamped': 0, 'default': 0,
                 'bolded': 0, 'swatched': 0, 'kinds': Counter()}
        out = apply_to_markdown(md, tables, stats)
        print(f"  {bid}: word tables={len(tables)} | matched exact={stats['matched_exact']} fuzzy={stats['matched_fuzzy']} "
              f"unmatched={stats['unmatched']} | aligned={stats['stamped']} left/top={stats['default']} | bolded={stats['bolded']} swatched={stats['swatched']}")
        for t, text in differing_cells(md, out):
            print(f'FAIL {bid}: table {t}, cell "{text}" differs from Word in alignment or bold')
            failed = 1
    print('report: FAIL' if failed else 'report: pass, every Word file matches its fingerprint and every pairable cell matches Word')
    return failed


def fix_all(report_only: bool = False) -> None:
    if not check_source_freshness():
        print('    (stamping against a stale local edition — results will not match the shipped books)')
    books = json.load(open('human-knowledge/books/books.json', encoding='utf-8'))
    for b in books:
        bid = b['id']
        tables = docx_tables(os.path.join('Books', DOCX[bid]))
        md = io.open(b['file'], encoding='utf-8').read()
        stats = {'matched_exact': 0, 'matched_fuzzy': 0, 'unmatched': 0, 'stamped': 0, 'default': 0,
                 'bolded': 0, 'swatched': 0, 'kinds': Counter()}
        out = apply_to_markdown(md, tables, stats)
        print(f"  {bid}: word tables={len(tables)} | matched exact={stats['matched_exact']} fuzzy={stats['matched_fuzzy']} "
              f"unmatched={stats['unmatched']} | aligned={stats['stamped']} left/top={stats['default']} | bolded={stats['bolded']} swatched={stats['swatched']}")
        if not report_only and out != md:
            io.open(b['file'], 'w', encoding='utf-8', newline='\n').write(out)


if __name__ == '__main__':
    if '--report' in sys.argv:
        sys.exit(report_all())
    fix_all()
