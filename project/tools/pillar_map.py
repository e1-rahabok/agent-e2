"""The pillar map: the Level 1 file of a pillar holds its relationships as a chart, a table and a list (R-E2-057).

A relationship has an id (the id of its from box, a hyphen, the id of its to box), a from box, a to box and the question.
This check fails when the chart, the table and the `relationships` list of the Metadata differ, and when the `nodes` list
differs from the boxes of the chart. A flow's hand-off names a relationship id; project/tools/flow_steps.py reads them from here.

Run: python3 project/tools/pillar_map.py   (rules_check.py runs the same check)
"""
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'harness'))

LEVEL_1 = 'sp5-framework/{pillar}/{pillar}-level-1'
NODE = re.compile(r'^\s+(\w+)\["<b>(.*?)</b>', re.M)
ARROW = re.compile(r'^\s+(\w+) -->(?:\|"(.*?)"\|)? (\w+)\s*$', re.M)
LINK_STYLE = re.compile(r'^\s+linkStyle ([\d,]+) stroke:#c62828', re.M)
TABLE_ROW = re.compile(r'^\| `([^`]+)` \| (.*?) \| (.*?) \| (.*?) \| (yes|no) \|$', re.M)
FIELDS = ('id', 'from', 'to', 'question', 'host_only')


def chart_of(body):
    m = re.search(r'```mermaid\n(.*?)\n```', body, re.S)
    return m.group(1) if m else None


def chart_nodes(chart):
    """{box id: name}, without the title box of the chart."""
    return {k: v for k, v in NODE.findall(chart) if k != 'pillar'}


def chart_arrows(chart):
    """[(from, to, question, host_only)] in the order drawn; red arrows are the host-only ones."""
    arrows = ARROW.findall(chart)
    red = {int(i) for m in LINK_STYLE.findall(chart) for i in m.split(',')}
    return [(a, b, q, i in red) for i, (a, q, b) in enumerate(arrows)]


def level_1_id(pillar):
    return LEVEL_1.format(pillar=pillar)


def relationships(meta):
    """{relationship id: entry} of a Level 1 file's Metadata."""
    return {r.get('id'): r for r in meta.get('relationships') or [] if isinstance(r, dict)}


def problems(meta, body):
    """Messages for one Level 1 file: chart, table and list must agree."""
    chart = chart_of(body)
    if not chart:
        return ['the Level 1 file has no Mermaid chart']
    out = []
    nodes = chart_nodes(chart)
    listed = {n.get('id'): n for n in meta.get('nodes') or [] if isinstance(n, dict)}
    for k in sorted(set(nodes) - set(listed)):
        out.append(f'chart box {k} is not in the `nodes` list')
    for k in sorted(set(listed) - set(nodes)):
        out.append(f'`nodes` entry {k} has no box in the chart')
    for k in sorted(set(nodes) & set(listed)):
        if listed[k].get('name') != nodes[k]:
            out.append(f'box {k} is named "{nodes[k]}" in the chart and "{listed[k].get("name")}" in `nodes`')
    rels = meta.get('relationships') or []
    ids = [r.get('id') for r in rels if isinstance(r, dict)]
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        out.append(f'relationship id {i} is used twice')
    for r in rels:
        miss = [f for f in FIELDS if f not in r]
        if miss:
            out.append(f'relationship {r.get("id")} lacks {", ".join(miss)}')
            continue
        if r['id'] != f'{r["from"]}-{r["to"]}':
            out.append(f'relationship {r["id"]} must be named {r["from"]}-{r["to"]} (from box id, hyphen, to box id)')
        for end in ('from', 'to'):
            if r[end] not in nodes:
                out.append(f'relationship {r["id"]}: {end} box {r[end]} is not in the chart')
    listed_rel = [(r.get('from'), r.get('to'), r.get('question'), bool(r.get('host_only'))) for r in rels if isinstance(r, dict)]
    drawn = chart_arrows(chart)
    for a in sorted(set(drawn) - set(listed_rel), key=str):
        out.append(f'chart arrow {a[0]} → {a[1]} "{a[2]}"{" (red)" if a[3] else ""} is not in the `relationships` list')
    for a in sorted(set(listed_rel) - set(drawn), key=str):
        out.append(f'`relationships` entry {a[0]} → {a[1]} "{a[2]}"{" (host only)" if a[3] else ""} is not an arrow of the chart')
    if len(drawn) != len(set(drawn)):
        out.append('the chart draws one arrow twice')
    table = {i: (f, t, q, h == 'yes') for i, f, t, q, h in TABLE_ROW.findall(body)}
    by_id = {r.get('id'): r for r in rels if isinstance(r, dict)}
    for i in sorted(set(by_id) - set(table)):
        out.append(f'relationship {i} is not a row of the Relationships table')
    for i in sorted(set(table) - set(by_id)):
        out.append(f'the Relationships table has a row {i} that is not in the `relationships` list')
    for i in sorted(set(by_id) & set(table)):
        r, (f, t, q, h) = by_id[i], table[i]
        want = (nodes.get(r.get('from')), nodes.get(r.get('to')), r.get('question'), bool(r.get('host_only')))
        got = (f, t.removesuffix(' (loop)'), q, h)
        if want != got:
            out.append(f'row {i} of the Relationships table reads {got} and the list says {want}')
    return out


def main():
    import knowledge_loader
    bad = 0
    for pillar in sorted(os.listdir(os.path.join(ROOT, knowledge_loader.KNOWLEDGE_DIR, 'sp5-framework'))):
        path = os.path.join(ROOT, knowledge_loader.KNOWLEDGE_DIR, level_1_id(pillar) + '.md')
        if not os.path.exists(path):
            continue
        meta, body = knowledge_loader.split(path)
        for m in problems(meta or {}, body):
            bad += 1
            print(f'{path}: {m}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
