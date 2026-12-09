# Carry each Word table's vertically merged cells onto the converted books as HTML rowspan.
#
# Why: a label that Word merges down several rows (the "Choices" cell of the Naming Complexity table
# spans three rows) is one cell in the Word file. pandoc 3.1 keeps the merge in some tables and drops
# it in others: it writes the label on the first row and an empty cell on each row below, so a reader
# sees the label once and blank cells under it. Word marks the merge with <w:vMerge w:val="restart"/>
# on the first cell and a bare <w:vMerge/> on each cell below it, in the same grid column.
#
# This pass pairs each Word table with its Markdown twin by the text of its cells, the way
# table_alignment.py does, and applies the merge only when the two tables have the same rows and the
# same number of cells in each row, and every cell to remove is empty. A table that does not match is
# left as it is and named in the report; a wrong merge would be worse than none.
#
# Runs standalone (python3 project/tools/table_merges.py [--report]) and is called by book_conversion.py
# after table_alignment.py. Idempotent: a table that already carries the rowspan has fewer cells in
# its rows than Word, so the shapes differ and it is left alone.
import io, json, os, re, sys, zipfile
from collections import Counter

from table_alignment import DOCX, balanced_ranges, norm, cell_text, W_TEXT

TR_OPEN, TR_CLOSE = r'<tr(?=[\s>])[^>]*>', r'</tr>'
TC_OPEN, TC_CLOSE = r'<(?:td|th)(?=[\s>])[^>]*>', r'</(?:td|th)>'


def docx_merge_tables(path: str):
    """[{ 'sig', 'rows': [[{'col','span','merge'}]] }] for each top-level Word table that has a merged cell.
    merge is 'restart', 'cont' or None."""
    with zipfile.ZipFile(path) as z:
        doc = z.read('word/document.xml').decode('utf-8')
    out = []
    for ts, te in balanced_ranges(doc, r'<w:tbl(?: [^>]*)?>', r'</w:tbl>'):
        tbl = doc[ts:te]
        parts, rows, has_merge = [], [], False
        for rs, re_ in balanced_ranges(tbl, r'<w:tr(?: [^>]*)?>', r'</w:tr>'):
            tr = tbl[rs:re_]
            before = re.search(r'<w:gridBefore w:val="(\d+)"', tr)
            col = int(before.group(1)) if before else 0
            row = []
            for cs, ce in balanced_ranges(tr, r'<w:tc(?: [^>]*)?>', r'</w:tc>'):
                cell = tr[cs:ce]
                parts.append(norm(''.join(t.group(1) for t in re.finditer(W_TEXT, cell))))
                gs = re.search(r'<w:gridSpan w:val="(\d+)"', cell)
                span = int(gs.group(1)) if gs else 1
                vm = re.search(r'<w:vMerge(?: w:val="([^"]+)")?\s*/?>', cell)
                merge = None
                if vm:
                    merge = 'restart' if vm.group(1) == 'restart' else 'cont'
                    has_merge = True
                row.append({'col': col, 'span': span, 'merge': merge})
                col += span
            rows.append(row)
        if has_merge:
            out.append({'sig': ''.join(parts), 'rows': rows})
    return out


def rowspans(rows):
    """{(row, cell): n} for each restart cell, n the rows it covers; and the set of (row, cell) to remove."""
    spans, remove = {}, set()
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            if cell['merge'] != 'restart':
                continue
            n = 1
            while r + n < len(rows):
                below = next(((i, x) for i, x in enumerate(rows[r + n]) if x['col'] == cell['col']), None)
                if below is None or below[1]['merge'] != 'cont':
                    break
                remove.add((r + n, below[0]))
                n += 1
            if n > 1:
                spans[(r, c)] = n
    return spans, remove


def md_rows(block: str):
    """The table's own rows as lists of (start, end) cell ranges in block, nested tables left whole."""
    open_end = re.match(r'<table\b[^>]*>', block).end()
    inner = block[open_end:block.rfind('</table>')]
    rows = []
    for rs, re_ in balanced_ranges(inner, TR_OPEN, TR_CLOSE):
        tr = inner[rs:re_]
        cells = [(open_end + rs + a, open_end + rs + b) for a, b in balanced_ranges(tr, TC_OPEN, TC_CLOSE)]
        rows.append(cells)
    return rows


def place(docx_rows, md_row_lengths):
    """For each Word row, [(own, covered)] md cell positions per Word cell, or None when the shapes differ.
    A row whose Markdown twin has one cell for each Word cell maps one to one (pandoc kept the colspan).
    A row whose Markdown twin has one cell for each grid column maps by column: pandoc spread a
    horizontally merged cell over empty cells, which then fold back into one cell with a colspan."""
    if len(docx_rows) != len(md_row_lengths):
        return None
    placed = []
    for row, n in zip(docx_rows, md_row_lengths):
        width = sum(c['span'] for c in row)
        if n == len(row):
            placed.append([(i, []) for i in range(len(row))])
        elif n == (row[0]['col'] if row else 0) + width:
            placed.append([(c['col'], list(range(c['col'] + 1, c['col'] + c['span']))) for c in row])
        else:
            return None
    return placed


def apply_to_markdown(md: str, tables, stats):
    by_sig = {}
    for t in tables:
        by_sig.setdefault(t['sig'], []).append(t)

    def inner_of(block, a, b):
        return re.sub(r'^<[^>]+>|</(?:td|th)>$', '', block[a:b])

    def do_table(block):
        rows = md_rows(block)
        sig = ''.join(norm(cell_text(inner_of(block, a, b))) for r in rows for a, b in r)
        cands = by_sig.get(sig)
        if not cands:
            return block  # no Word table with merged cells has this text: nothing to do
        table = placed = None
        for cand in cands:
            placed = place(cand['rows'], [len(r) for r in rows])
            if placed is not None:
                table = cand
                break
        if table is None:
            stats['shape_differs'] += 1
            return block
        spans, remove = rowspans(table['rows'])
        gone = set()  # (row, md cell) to remove
        for r, row in enumerate(table['rows']):
            for c, cell in enumerate(row):
                own, covered = placed[r][c]
                if (r, c) in remove:
                    gone.add((r, own))
                gone.update((r, k) for k in covered)
        for (r, k) in gone:
            a, b = rows[r][k]
            inner = inner_of(block, a, b)
            if cell_text(inner) or '<table' in inner or '<img' in inner:
                stats['cell_not_empty'] += 1
                return block
        edits = []  # (start, end, replacement), applied from the end
        for r, row in enumerate(table['rows']):
            for c, cell in enumerate(row):
                own, covered = placed[r][c]
                n = spans.get((r, c), 1)
                cols = cell['span'] if covered else 1
                if n == 1 and not covered:
                    continue
                a, b = rows[r][own]
                tag = re.match(r'<(td|th)(?=[\s>])([^>]*)>', block[a:b])
                attrs = re.sub(r'\s+(?:rowspan|colspan)="\d+"', '', tag.group(2))
                extra = (f' colspan="{cols}"' if cols > 1 else '') + (f' rowspan="{n}"' if n > 1 else '')
                edits.append((a, a + tag.end(), f'<{tag.group(1)}{extra}{attrs}>'))
                stats['merged'] += 1
        for (r, k) in gone:
            a, b = rows[r][k]
            edits.append((a, b, ''))
            stats['removed'] += 1
        for a, b, text in sorted(edits, reverse=True):
            block = block[:a] + text + block[b:]
        return block

    spans = balanced_ranges(md, r'<table\b', r'</table>')
    out, last = [], 0
    for s, e in spans:
        out.append(md[last:s])
        out.append(do_table(md[s:e]))
        last = e
    out.append(md[last:])
    return ''.join(out)


def new_stats():
    return Counter({'merged': 0, 'removed': 0, 'shape_differs': 0, 'cell_not_empty': 0})


def fix_all(report_only: bool = False, books_dir: str = 'Books', manifest: str = 'human-knowledge/books/books.json') -> int:
    """Apply the merges to every book. Report mode writes nothing and returns 1 when any merge is still to apply."""
    pending = 0
    for b in json.load(open(manifest, encoding='utf-8')):
        bid = b['id']
        tables = docx_merge_tables(os.path.join(books_dir, DOCX[bid]))
        md = io.open(b['file'], encoding='utf-8').read()
        stats = new_stats()
        out = apply_to_markdown(md, tables, stats)
        print(f"  {bid}: word tables with merged cells={len(tables)} | rowspans set={stats['merged']} empty cells removed={stats['removed']} "
              f"| left alone: shape differs={stats['shape_differs']} cell not empty={stats['cell_not_empty']}")
        if out != md:
            pending += 1
            if not report_only:
                io.open(b['file'], 'w', encoding='utf-8', newline='\n').write(out)
    if report_only:
        print('report: FAIL, a merged Word cell is still unmerged' if pending else 'report: pass')
    return 1 if (report_only and pending) else 0


if __name__ == '__main__':
    sys.exit(fix_all(report_only='--report' in sys.argv))
