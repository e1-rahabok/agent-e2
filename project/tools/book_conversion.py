# Convert Books/*.docx -> human-knowledge/books/<id>.md, extracting the figures to <figures>/<id>/.
# The book conversion lives in Agent E2 (DESIGN-37): human-knowledge/books holds the author's Word books as text,
# and isvara.io's Book reads them through the knowledge export. The figures stay in the media store.
# Requires pypandoc (pip install pypandoc-binary). Run from the repository root:
#   python3 project/tools/book_conversion.py [--figures DIR]      (DIR defaults to Books/figures, git-ignored)
import os, re, shutil, json, sys, pypandoc
# pandoc 3.9 (the copy inside pypandoc-binary) turns a chapter's heading into a bold "Part n Chapter m"
# paragraph for some chapters of the new edition (Consumer Objects, Provider Objects, MS Windows, ...),
# so those chapters lose their page (R-CONTENT-002). Use the system pandoc (3.1.x) when there is one;
# the guard below stops the run when any chapter still lost its heading.
if not os.environ.get('PYPANDOC_PANDOC') and shutil.which('pandoc'):
    os.environ['PYPANDOC_PANDOC'] = shutil.which('pandoc')
import table_headers  # sibling modules (sys.path[0] is project/tools/ when run as a script)
import table_alignment
import table_merges

# book id (human-knowledge/books/books.json) -> source .docx filename in ./Books
# The .docx are the CONTENT source (pandoc -> markdown). User downloads are the .pdf (served
# separately; PDF->markdown is lossy, so the .docx stay the source of truth for the site text).
DOCX = {
  'exec-summary': 'Executive Summary.docx',
  'part-1': 'PART 1 - Concepts.docx',
  'part-2': 'PART 2 - Consumption.docx',
  'part-3': 'PART 3 - Counters.docx',
  'part-4': 'PART 4 - Miscellaneous.docx',
}
# Chapters of the new edition (isvara's requirements/book-structure.md): each must come out as a "## " heading, so
# each has its page (R-CONTENT-002). A new edition that renames a chapter stops the run here.
CHAPTERS = {
  'part-1': ['Your Private Cloud', 'Performance Management', 'Capacity Management', 'Configuration Management', 'Value Management'],
  'part-2': ['Proactive Operations', 'The Art of Dashboard', 'Performance', 'Capacity', 'Configuration', 'Availability', 'Role-based Contents', 'Logs Analysis', 'Reports'],
  'part-3': ['The World of Metrics', 'CPU', 'Memory', 'Storage', 'Network', 'Consumer Objects', 'Provider Objects', 'MS Windows'],
  'part-4': ['SDDC vs IaaS', 'Epilogue'],
}
scratch = os.environ.get('SCRATCH', '.tmp')
FIGURES = sys.argv[sys.argv.index('--figures') + 1] if '--figures' in sys.argv else 'Books/figures'
books = json.load(open('human-knowledge/books/books.json', encoding='utf-8'))

def strip_structure(bid, md):
    """Drop print front matter and the Part 4 Epilogue; keep real content, Terminology, footnotes."""
    lines = md.split('\n')
    # Parts: everything before the "# PART n" heading is front matter (cover image, "PART n OF 4",
    # dedication, Foreword, "this page intentionally left blank") — not web content.
    if re.match(r'^part-\d+$', bid):
        for i, ln in enumerate(lines):
            if re.match(r'^#\s+PART\s+\d+\b', ln, re.I):
                lines = lines[i:]
                break
    else:
        # Non-Part books (the Executive Summary whitepaper) open with print cover matter and have no
        # "# PART n" anchor to cut at: a full-page cover image, the title, the date, and the printer's
        # note "Back of cover page. Delete if you do not plan to print." Cut to the first heading —
        # but ONLY when that leading block really is cover furniture (an explicit print marker, or it
        # opens with the cover image), so a future edition that opens with real prose is not silently
        # truncated.
        first_heading = next((i for i, ln in enumerate(lines) if re.match(r'^#{1,6}\s+\S', ln)), None)
        if first_heading:
            head = '\n'.join(lines[:first_heading])
            looks_like_cover = (
                re.search(r'back of cover|do not plan to print|intentionally left blank', head, re.I)
                or head.lstrip().startswith('<img')
            )
            if looks_like_cover:
                lines = lines[first_heading:]
    # Part 4: drop the Super Metrics and Automation chapters (R-CONTENT-002: the author, 2026-11-30,
    # "2 entire chapters excluded"; the downloaded Word book keeps them). They run from the opening
    # of Super Metrics up to the SDDC vs IaaS chapter. The Epilogue stays (it is in the Book's
    # structure). The chapter list table at the head of the Part names both chapters and stays as
    # the author wrote it. Fails when a marker is missing, so a changed edition is noticed.
    if bid == 'part-4':
        start = next((i for i, ln in enumerate(lines)
                      if re.match(r'^##\s+Super Metrics\b', ln) or re.match(r'^\*\*Part 4 Chapter 1\*\*\s*$', ln)), None)
        end = next((i for i, ln in enumerate(lines) if re.match(r'^##\s+SDDC vs IaaS\b', ln)), None)
        if start is None or end is None or end <= start:
            sys.exit('part-4: cannot find the Super Metrics start or the SDDC vs IaaS heading to cut between')
        lines = lines[:start] + lines[end:]
    return '\n'.join(lines)

def strip_empty_emphasis(md):
    """Drop lines that are only emphasis markers.

    A docx paragraph holding nothing but a styled separator (an asterisk, a stray bold run) converts
    to a line like `**\\**` or `**\\`, which is not valid emphasis, so the reader prints the markers
    as visible text between sections.

    Matches a whole line of only `*` and `\\` that either carries a backslash (the escape that gives
    the artefact away) or is an empty bold `**`. A bare `***` thematic break has neither, so it and
    every real emphasis survive.
    """
    def junk(ln):
        s = ln.strip()
        return bool(s) and re.fullmatch(r'[\\*]+', s) is not None and ('\\' in s or s == '**')

    return '\n'.join(ln for ln in md.split('\n') if not junk(ln))

def finalize_tables(md):
    def fix(m):
        t = m.group(0)
        t = re.sub(r'<colgroup>.*?</colgroup>', '', t, flags=re.S | re.I)  # drop docx col widths
        t = re.sub(r'>\s+<', '><', t)                                      # no whitespace text nodes
        return t
    md = re.sub(r'<table\b.*?</table>', fix, md, flags=re.S | re.I)
    md = re.sub(r'\n{3,}', '\n\n', md).strip() + '\n'
    return md

os.makedirs(FIGURES, exist_ok=True)
for b in books:
    bid = b['id']
    docx = f"Books/{DOCX[bid]}"
    ext = f"{scratch}/extract/{bid}"
    if os.path.exists(ext): shutil.rmtree(ext)
    md = pypandoc.convert_file(docx, 'gfm', format='docx', extra_args=['--wrap=none', f'--extract-media={ext}'])
    # pandoc emits CRLF on Windows. Left in, the text-mode write below turns it into CR CR LF, which
    # the table passes then read back as two newlines: every line doubles and no pipe table is
    # recognised. Normalise here (a no-op on the Linux refresh runner) so a local run reproduces it.
    md = md.replace('\r\n', '\n')
    missing = [c for c in CHAPTERS.get(bid, []) if not re.search(r'^## ' + re.escape(c) + r'\s*$', md, re.M)]
    if missing:
        sys.exit(f'{bid}: no chapter heading for {missing}; pandoc {pypandoc.get_pandoc_version()} lost them. Use pandoc 3.1.x (PYPANDOC_PANDOC).')
    md = strip_structure(bid, md)
    # copy extracted media -> public/book-media/<id>/
    dest = f"{FIGURES}/{bid}"
    if os.path.exists(dest): shutil.rmtree(dest)
    os.makedirs(dest, exist_ok=True)
    media_src = os.path.join(ext, 'media')
    n_img = 0
    if os.path.isdir(media_src):
        for fn in os.listdir(media_src):
            shutil.copy2(os.path.join(media_src, fn), os.path.join(dest, fn)); n_img += 1
    # rewrite refs: src="...media/<file>"  and  ![](...media/<file>)  ->  /book-media/<id>/<file>
    md = re.sub(r'(src=")[^"]*?/media/([^"/]+)(")', rf'\g<1>/book-media/{bid}/\2\3', md)
    md = re.sub(r'(!\[[^\]]*\]\()[^)]*?/media/([^)/]+)(\))', rf'\g<1>/book-media/{bid}/\2\3', md)
    md = strip_empty_emphasis(md)
    md = finalize_tables(md)
    open(b['file'], 'w', encoding='utf-8', newline='\n').write(md)
    refs = len(re.findall(r'/book-media/'+re.escape(bid)+r'/', md))
    print(f"  {bid}: extracted {n_img} images -> {dest} | md refs={refs} | chars={len(md)}")

# Demote pandoc's fabricated table headers so tables match the Word originals (see the module
# docstring). Runs against the just-written md + the same Books/*.docx.
print("fixing table headers:")
table_headers.fix_all()

# Carry each cell's real alignment across from Word (the reader's CSS defaults to the books' own
# left/top, so only the minority that differ are stamped). Must run AFTER the header demotion,
# which rewrites <th> into <td>.
print("matching table alignment to the books:")
table_alignment.fix_all()

# Merge the vertically merged cells that pandoc drops (a label spanning three rows is one cell in Word).
# Must run AFTER the alignment pass, which pairs cells by their position in the unmerged table.
print("merging cells to match the books:")
table_merges.fix_all()
