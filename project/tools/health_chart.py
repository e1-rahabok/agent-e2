"""R-E2-100: the five-step chart of an object health check names a thing once and draws its link boxes apart from the steps."""
import re

EDGE = re.compile(r'^\s*(\w+)\s*(-->|---|-\.->)(\|[^|]*\|)?\s*(\w+)')
CLASS = re.compile(r'^\s*class\s+([\w,]+)\s+detail\s*$')
BOX = re.compile(r'(\w+)\(\["([^"]*)"\]\)')


def problems(chart):
    """The faults of one chart, as sentences. The chart is the text of the Mermaid block."""
    lines = chart.split('\n')
    out = []
    detail = set(c for l in lines for m in [CLASS.match(l)] if m for c in m.group(1).split(','))
    if not any(l.strip().startswith('classDef detail') for l in lines):
        out.append('the chart has no `classDef detail` for its link boxes (R-E2-100)')
    boxes = {m.group(1): m.group(2) for l in lines for m in BOX.finditer(l)}
    for l in lines:
        m = EDGE.match(l)
        if not m:
            continue
        if m.group(3):
            out.append(f'the arrow {m.group(1)} to {m.group(4)} has a label; the box says it (R-E2-100)')
        if m.group(2) != '-->':
            out.append(f'the arrow {m.group(1)} to {m.group(4)} is not solid (R-E2-067)')
        if m.group(1) in boxes:
            out.append(f'the link box {m.group(1)} has an arrow out; a link box leads nowhere (R-E2-100)')
    for name, text in boxes.items():
        if name not in detail:
            out.append(f'the link box {name} is not in class detail (R-E2-100)')
        if not re.match(r'(Details|Next object): ', text):
            out.append(f'the link box {name} does not start with "Details:" or "Next object:" (R-E2-100)')
    return out
