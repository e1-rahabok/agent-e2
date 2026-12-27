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
OPS = re.compile(r'\s*(-->|---|-\.->|==>|~~~)\s*(\|[^|]*\|)?\s*')
STEP_NUMBER = re.compile(r'^\d+(\.\d+)*\.?\s')
PREFIX = re.compile(r'^(Details|Next object):\s*')


def _pipe_text_label(line):
    """Write the label of `A -- text --> B` as `A -->|text| B`, with string search only."""
    arrow = '--' + '>'
    start = line.find(' -- ')
    end = line.find(' ' + arrow + ' ', start + 4) if start >= 0 else -1
    if start < 0 or end < 0:
        return line
    return line[:start] + ' ' + arrow + '|' + line[start + 4:end].strip() + '| ' + line[end + len(arrow) + 2:]


def _plain(text):
    return re.sub(r'\s+', ' ', text.strip().strip('"').strip()).lower()


def _node_text(raw):
    return re.sub(r'^[\[\(\{>"]+|[\]\)\}"]+$', '', raw).strip()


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
            if line.strip().startswith('subgraph'):
                pass
            continue
        for m in NODE.finditer(line):
            texts.setdefault(m.group(1), _node_text(m.group(2)))
        bare = NODE.sub(lambda m: m.group(1), line)
        bare = _pipe_text_label(bare)
        parts = OPS.split(bare.strip())
        # parts: id, op, label, id, op, label, id ...
        ids = parts[0::3]
        ops = parts[1::3]
        labels = parts[2::3]
        for i, op in enumerate(ops):
            if op == '~~~' or i + 1 >= len(ids):
                continue
            label = (labels[i] or '').strip('|').strip()
            edge_list.append((ids[i].strip(), ids[i + 1].strip(), label))
    for name in sorted(links):
        text = texts.get(name, '')
        if name not in detail:
            out.append(f'the link box {name} is not in class detail (R-E2-100)')
        if not PREFIX.match(text):
            out.append(f'the link box {name} ("{text}") does not start with "Details:" or "Next object:" (R-E2-100)')
        if STEP_NUMBER.match(PREFIX.sub('', text)) or STEP_NUMBER.match(text):
            out.append(f'the link box {name} ("{text}") carries a step number (R-E2-100)')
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
        boxes.setdefault(_plain(text), name)
        boxes.setdefault(_plain(PREFIX.sub('', text)), name)
        boxes.setdefault(_plain(STEP_NUMBER.sub('', PREFIX.sub('', text))), name)
    for src, dst, label in edge_list:
        if label and _plain(label) in boxes:
            out.append(f'the arrow from {src} to {dst} carries the label "{label}", which is the text of box {boxes[_plain(label)]} (R-E2-100)')
    return out
