"""R-E2-100: the five-step chart of an object health check names a thing once and draws its link boxes apart from the steps."""
import re

NODE = re.compile(r'(\w+)(\(\["[^"]*"\]\)|\[[^\]]*\]|\(\([^)]*\)\)|\([^)]*\)|\{[^}]*\}|>[^\]]*\])')
CLICK = re.compile(r'^\s*click\s+(\w+)')
CLASS = re.compile(r'^\s*class\s+([\w,]+)\s+detail\s*$')
STADIUM = re.compile(r'\b(\w+)\(\["([^"]*)"\]\)')


def edges(lines):
    """(source, operators) of each link line of a chart: the id before the first operator and the operator tokens of the line.
    A label written `-- text -->` or `-->|text|` shows as an operator that is not a plain `-->`."""
    out = []
    for line in lines:
        if re.match(r'\s*(click|class|classDef|style|linkStyle|flowchart|graph|subgraph|end|direction)\b', line):
            continue
        bare = NODE.sub(lambda m: m.group(1), line)
        labelled = bool(re.search(r'\|[^|]*\|', bare))
        bare = re.sub(r'\|[^|]*\|', ' ', bare)
        tokens = bare.split()
        ops = [t for t in tokens if re.search(r'[-=~]', t)]
        if not ops:
            continue
        sources = [tokens[i - 1] for i, t in enumerate(tokens) if re.search(r'[-=~]', t) and i and not re.search(r'[-=~]', tokens[i - 1])]
        words = [t for t in tokens if not re.search(r'[-=~]', t)]
        bad = labelled or any(t != '-->' for t in ops) or len(words) != len(ops) + 1
        out.append((sources, ops, bad))
    return out


def problems(chart):
    """The faults of one chart, as sentences. The chart is the text of the Mermaid block."""
    lines = chart.split('\n')
    out = []
    if not any(l.strip().startswith('classDef detail') for l in lines):
        out.append('the chart has no `classDef detail` for its link boxes (R-E2-100)')
    detail = {c for l in lines for m in [CLASS.match(l)] if m for c in m.group(1).split(',')}
    links = {m.group(1) for l in lines for m in [CLICK.match(l)] if m}
    stadium = {m.group(1): m.group(2) for l in lines for m in STADIUM.finditer(l)}
    for sources, ops, bad in edges(lines):
        if bad:
            out.append(f'a link after {sources[0] if sources else "?"} ({" ".join(ops)}) is not a plain solid arrow without a label (R-E2-100, R-E2-067)')
        for src in sources:
            if src in links:
                out.append(f'the link box {src} has an arrow out; a link box leads nowhere (R-E2-100)')
    for name in sorted(links):
        if name not in stadium:
            out.append(f'the link box {name} is not a rounded box, `{name}(["Details: ..."])` (R-E2-100)')
            continue
        if name not in detail:
            out.append(f'the link box {name} is not in class detail (R-E2-100)')
        if not re.match(r'(Details|Next object): ', stadium[name]):
            out.append(f'the link box {name} does not start with "Details:" or "Next object:" (R-E2-100)')
    return out


# R-E2-100, T-E2-100c: the same rules for the chart of every performance flow (the files `flow_files.py` lists).
_HEAD = '--' + '>'          # the arrow tips are built here so that no pattern reads like an HTML comment end
_TIPS = [re.escape(t) for t in (_HEAD, '---', '==' + '>', '===', '.-' + '>', '-.-' + '>')]
_OPEN = r'(?:--|==|-\.)'
LINK = re.compile(
    r'\s*(?:' + _OPEN + r'\s+(?P<text>.+?)\s+(?:' + '|'.join(_TIPS) + r')'
    r'|(?:' + '|'.join(_TIPS) + r'|~~~))(?:\|(?P<pipe>[^|]*)\|)?\s*')
STEP_NUMBER = re.compile(r'^\d+(\.\d+)*\.?\s')
PREFIX = re.compile(r'^(Details|Next object):\s*')
PAIRS = [('(["', '"])'), ('["', '"]'), ('((', '))'), ('[', ']'), ('(', ')'), ('{', '}'), ('>', ']')]


def _plain(text):
    return re.sub(r'\s+', ' ', text.strip().strip('"').strip()).lower()


def _node_text(raw):
    """The text of a node written `["..."]`, `[...]`, `(["..."])`, `((...))`, `(...)`, `{...}` or `>...]`: its own delimiters off, its text intact."""
    for opening, closing in PAIRS:
        if raw.startswith(opening) and raw.endswith(closing):
            return raw[len(opening):len(raw) - len(closing)].strip().strip('"').strip()
    return raw.strip()


def _edges(line):
    """(source, target, label) of each arrow of a link line, with every arrow form of Mermaid; an invisible link `~~~` is left out."""
    bare = NODE.sub(lambda m: m.group(1), line)
    found = list(LINK.finditer(bare))
    out = []
    for i, m in enumerate(found):
        if m.group(0).strip() == '~~~':
            continue
        before = bare[(found[i - 1].end() if i else 0):m.start()].strip()
        after = bare[m.end():(found[i + 1].start() if i + 1 < len(found) else len(bare))].strip()
        label = (m.group('text') or m.group('pipe') or '').strip()
        for src in before.split('&'):
            for dst in after.split('&'):
                if src.strip() and dst.strip():
                    out.append((src.strip(), dst.strip(), label))
    return out


def flow_problems(chart):
    """The faults of the chart of a performance flow, as sentences (R-E2-100). The chart is the text of the Mermaid block."""
    lines = chart.split('\n')
    out = []
    detail = {c for l in lines for m in [CLASS.match(l)] if m for c in m.group(1).split(',')}
    links = {m.group(1) for l in lines for m in [CLICK.match(l)] if m}
    texts = {}
    edge_list = []
    for line in lines:
        if re.match(r'\s*(click|class|classDef|style|linkStyle|flowchart|graph|subgraph|end|direction)\b', line):
            continue
        for m in NODE.finditer(line):
            texts.setdefault(m.group(1), _node_text(m.group(2)))
        edge_list.extend(_edges(line))
    for name in sorted(links):
        text = texts.get(name, '')
        if name not in detail:
            out.append(f'the link box {name} is not in class detail (R-E2-100)')
        if not PREFIX.match(text):
            out.append(f'the link box {name} ("{text}") does not start with "Details:" or "Next object:" (R-E2-100)')
        if STEP_NUMBER.match(PREFIX.sub('', text)) or STEP_NUMBER.match(text):
            out.append(f'the link box {name} ("{text}") carries a step number (R-E2-100)')
    for src, dst, label in edge_list:
        if dst in links and src not in links and not label and re.match(r'\d+\.\d+', texts.get(src, '')):
            out.append(f'the arrow from {src} to the link box {dst} has no label: a step that always opens a flow has one arrow to its link box, labelled "always" (R-E2-100)')
    for line in lines:
        if re.match(r'\s*(click|class|classDef|style|linkStyle|flowchart|graph|subgraph|end|direction)\b', line):
            continue
        bare = NODE.sub(lambda m: m.group(1), line)
        parts = [t.strip() for t in bare.split('~~~')]
        for left, right in zip(parts, parts[1:]):
            if left.split() and right.split() and right.split()[0] in links and re.match(r'\d+\.\d+', texts.get(left.split()[-1], '')):
                out.append(f'the step {left.split()[-1]} reaches the link box {right.split()[0]} by an invisible link: use one arrow labelled "always" (R-E2-100)')
    for src, dst, label in edge_list:
        if src in links:
            out.append(f'the link box {src} has an arrow out, to {dst}; a link box leads nowhere (R-E2-100)')
    seen = {}
    for src, dst, label in edge_list:
        if not label:
            continue
        key = (src, _plain(label))
        if key in seen and seen[key] != dst:
            out.append(f'two arrows of {src} to {seen[key]} and {dst} both carry the label "{label}": each names its own outcome (R-E2-100)')
        seen.setdefault(key, dst)
    boxes = {}
    for name, text in texts.items():
        for variant in (text, PREFIX.sub('', text), STEP_NUMBER.sub('', PREFIX.sub('', text))):
            boxes.setdefault(_plain(variant), name)
    for src, dst, label in edge_list:
        if label and _plain(label) in boxes:
            out.append(f'the arrow from {src} to {dst} carries the label "{label}", which is the text of box {boxes[_plain(label)]} (R-E2-100)')
    return out
