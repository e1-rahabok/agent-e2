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
