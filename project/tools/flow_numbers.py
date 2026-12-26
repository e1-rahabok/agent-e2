"""The dotted form of a flow: the lint of R-E2-081 and R-E2-082 (project/knowledge-rules/flow-standard.md).

A flow is in this form when its steps have dotted numbers. The first number is the phase, the steps of one phase (2.1, 2.2) are
independent, and a follow-up adds one part to the number of the step that opens it (2.2.1). In the chart each phase is a subgraph
whose title starts with its number, and an arrow means that a result leads to a follow-up, to a later phase or to another flow.
A flow in the numbered form (1, 2, 3) is not checked here. rules_check.py runs problems() and flags() on every flow.

GitHub places boxes with no arrow between them in any order. The links A ~~~ B, which draw no line, put the phases from top to bottom
and the steps of a phase in the order of their numbers, one below the other. Code writes them:
    python3 project/tools/flow_numbers.py --write   # after every change of a chart; without --write it names the charts to write
"""
import argparse
import re
import sys

import flow_map_diagram  # it puts harness/ on the path
import flow_executor

KEY = flow_executor.DOTTED
PHASE_BRANCH = re.compile(r'→\s*(?:go to\s+)?phase\s+(\d+)\b', re.I)
STEP_BRANCH = re.compile(rf'→\s*(?:go to\s+)?step\s+({flow_executor.STEP_KEY})\b', re.I)
BOX_ID = re.compile(r'^[A-Za-z_]\w*$')
STEP_START = re.compile(rf'^{KEY}\.?\s|^### \d+\.\s')  # the right start of a step and of a phase heading
LIKE_A_STEP = re.compile(r'^(?:\s*(?:#+\s*)?|\s?[-*]\s+)(?:\*\*|__)?\d[\w.]*[):]*\s')  # a line that starts with a number, and so looks like one
ARROW = re.compile(r'\s*(--[>-]|-\.->|==>)\s*(?:\|([^|]*)\|)?\s*')
BOX = re.compile(r'^([A-Za-z_]\w*)\s*[\[({>]+(.*?)[\])}]+$')
BOX_STEP = re.compile(rf'^({KEY})\.?\s')
SUBGRAPH = re.compile(r'^subgraph\s+(?:\w+\s*\[\s*)?(.*?)\]?$')
SUBGRAPH_ID = re.compile(r'^subgraph\s+(\w+)')
CLICK = re.compile(r'^click\s+(\w+)\s+"[^"]*/ai-knowledge/([^"]+)\.md"')
SKIP = ('%%', 'classDef', 'class ', 'style', 'direction', 'linkStyle')
LINK = '~~~'  # a link that draws no line
LONG = 4  # a number of this many parts gets a flag: the model loses track of follow-ups of follow-ups


def order(key):
    return tuple(int(p) for p in key.split('.'))


def name_of(text):
    """The name of a step: its first line without the object type, 'Host Thread Utilization (HostSystem).' -> 'Host Thread Utilization'."""
    return re.sub(r'\s*(?:\([^()]*\))?\.?$', '', text.split('\n')[0].strip())


class Chart:
    """A Mermaid flowchart: box texts, arrows [(from, arrow, label, to)], the phase box each box stands in, and the flow each box opens."""

    def __init__(self, text):
        self.text, self.arrows, self.inside, self.opens, self.phase, self.title = {}, [], {}, {}, {}, {}
        self.unread = []  # lines that this class cannot read: they fail the check, so no arrow is lost without a message
        stack = []
        for line in text.split('\n')[1:]:
            line = line.strip()
            click = CLICK.match(line)
            if click:
                self.opens[click.group(1)] = click.group(2)
            if not line or line.startswith(SKIP) or line.startswith('click') or LINK in line:
                continue
            if line == 'end':
                if stack:
                    stack.pop()
                continue
            if line.startswith('subgraph'):
                box = SUBGRAPH_ID.match(line)
                title = SUBGRAPH.match(line).group(1).strip().strip('"')
                number = re.match(r'(\d+)\.\s+(.*)', title)
                stack.append(box.group(1) if box else title)
                if number:
                    self.phase[stack[-1]], self.title[stack[-1]] = number.group(1), number.group(2)
                continue
            self._statement(line, next((s for s in reversed(stack) if s in self.phase), stack[-1] if stack else None))  # a group inside a phase
        self.key = {b: m.group(1) for b, t in self.text.items() for m in [BOX_STEP.match(t)] if m}
        self.key.update(self.phase)

    def _statement(self, line, within):
        quoted = []

        def hide(m):  # a box text or a label in quotes may hold '&' or '|'
            quoted.append(m.group(0)[1:-1])
            return f'\x00{len(quoted) - 1}\x00'

        def show(s):
            return re.sub(r'\x00(\d+)\x00', lambda m: quoted[int(m.group(1))], s or '').strip()
        parts = ARROW.split(re.sub(r'"[^"]*"', hide, line))
        groups = []
        for part in parts[::3]:
            ids = []
            for p in part.split('&'):
                m = BOX.match(p.strip())
                box = m.group(1) if m else (re.match(r'[A-Za-z_]\w*', p.strip()) or [None])[0]
                if not box or not (m or BOX_ID.match(p.strip())):
                    self.unread.append(re.sub(r'\x00(\d+)\x00', lambda q: f'"{quoted[int(q.group(1))]}"', line))
                    return
                if m:
                    self.text[box] = show(m.group(2))
                if within:
                    self.inside[box] = within
                ids.append(box)
            groups.append(ids)
        for n, (a, b) in enumerate(zip(groups, groups[1:])):
            self.arrows += [(x, parts[3 * n + 1], show(parts[3 * n + 2]), y) for x in a for y in b]

    def step_edges(self):
        """{(step, follow-up or phase number)} of the arrows."""
        return {(self.key[a], self.key[b]) for a, _, _, b in self.arrows if a in self.key and b in self.key}

    def steps(self):
        return {k for b, k in self.key.items() if b not in self.phase}


def layout(chart_text):
    """The line that puts the steps in the order of their numbers, one below the other. Follow-ups are left out: their arrow places
    them. Steps beside each other would need less height, but Mermaid 12, as GitHub draws, does not keep their order."""
    chart = Chart(chart_text)
    box = {k: b for b, k in chart.key.items() if b not in chart.phase and k.count('.') == 1}
    return ['  ' + f' {LINK} '.join(box[k] for k in sorted(box, key=order))] if len(box) > 1 else []


def with_layout(chart_text):
    """The chart with the lines of layout() after its last phase box, in place of the ones it has."""
    lines = [line for line in chart_text.split('\n') if LINK not in line]
    end = max((i for i, line in enumerate(lines) if line.strip() == 'end'), default=0)
    return '\n'.join(lines[:end + 1] + layout(chart_text) + lines[end + 1:]) if end else chart_text


def layout_problems(chart_text):
    return [] if with_layout(chart_text) == chart_text else [
        'the chart does not hold the links that put its boxes in order: run python3 project/tools/flow_numbers.py --write']


def text_edges(steps):
    """{(step, follow-up or phase number)} that the text of the steps names with '→ step 2.2.1' or '→ phase 2'."""
    return {(k, x) for k, t in steps for x in STEP_BRANCH.findall(t) + PHASE_BRANCH.findall(t) if x != k}


def problems(flow_id, chart_text, steps, phases, flows):
    """Messages for one flow in the dotted form. steps: [(number, text)]; phases: [(number, name, text)]; flows: the ids of all flows."""
    out = [f'step {k} has no dotted number: a flow does not mix 1, 2, 3 with 1.1, 1.2' for k, _ in steps if '.' not in k]
    if out:
        return out
    return (number_problems(steps, phases) + reference_problems(steps, phases, flows) + arrow_problems(flow_id, Chart(chart_text), steps, flows)
            + condition_problems(Chart(chart_text), steps, phases) + title_problems(Chart(chart_text), steps, phases))


OBJECT_OF = (  # the object of the Level 1 chart that a flow is about, from its id
    ('folder', r'/vm-folder-'), ('vm', r'/vm-'), ('esxi', r'/(?:esxi-|is-memory-tiering-slowing-host$)'), ('cluster', r'/cluster-'),
    ('rp', r'/resource-pool-'), ('ds', r'/datastore-'), ('pg', r'/port-group-'), ('dvs', r'/distributed-switch-'), ('gos', r'^guest-os/'))


def object_of(flow_id):
    return next((o for o, pattern in OBJECT_OF if re.search(pattern, flow_id)), None)


def relationship_problems(flow_id, chart, pairs):
    """An arrow to another flow needs a relationship between the two objects in the Level 1 chart, or one object for both flows.
    pairs: {(from, to)} of the `relationships` list of the Level 1 file."""
    out, own = [], object_of(flow_id)
    for x in sorted(set(chart.opens.values())):
        other = object_of(x)
        if not own or not other:
            out.append(f'the object of {x if own else flow_id} is unknown: add it to OBJECT_OF in flow_numbers.py')
        elif own != other and not {(own, other), (other, own)} & pairs:
            out.append(f'the chart has an arrow to {x}, and the Level 1 chart draws no relationship between {own} and {other}: name the flow in words, with no "→" and no arrow')
    return out


def intro_problems(text, keys, names):
    """The lines of the section Checks before its first phase name only steps that exist: "Steps such as 3.1 and 3.2"."""
    intro = flow_executor.own_text(text.split('\n### ', 1)[0], names if isinstance(names, dict) else dict.fromkeys(names, ''))
    return [f'the first lines of Checks name step {x}, which does not exist' for x in dict.fromkeys(flow_executor.step_numbers(intro)) if x not in keys]


def line_problems(text):
    """The section Checks as it is written. A line that starts with a number is a step (2.3) or a phase heading (### 2.), written the one way
    that the code reads, so no step is lost in the text above it. An empty line stands before each step: GitHub otherwise joins the lines."""
    out, lines = [], text.split('\n')
    for above, line in zip([''] + lines, lines):
        if STEP_START.match(line):
            if above.strip() and not line.startswith('#'):
                out.append(f'step {line.split()[0]} needs an empty line before it')
        elif LIKE_A_STEP.match(line):
            out.append(f'a line starts like a step and is not written as one ("2.3 Name (ObjectType).", or "### 2. Name" for a phase): "{line.strip()[:50]}"')
    return out


def number_problems(steps, phases):
    out, keys, numbers = [], [k for k, _ in steps], [n for n, _, _ in phases]
    out += [f'step {k} stands twice' for k in sorted({k for k in keys if keys.count(k) > 1}, key=order)]
    if numbers != [str(n) for n in range(1, len(numbers) + 1)]:
        out.append(f'the phases are {", ".join(numbers) or "missing"}: they have the headings "### 1. <name>", "### 2. <name>" and on, with no gap')
    if keys != sorted(keys, key=order):
        out.append('the steps are not in the order of their numbers')
    for n in sorted({k.split('.')[0] for k in keys} ^ set(numbers), key=int):
        out.append(f'phase {n} has steps and no heading "### {n}. <name>"' if n not in numbers else f'phase {n} has no step')
    for k in dict.fromkeys(keys):
        up, _, last = k.rpartition('.')
        if '.' in up and up not in keys:
            out.append(f'step {k} follows step {up}, which does not exist')
        if last != '1' and f'{up}.{int(last) - 1}' not in keys:
            out.append(f'step {k} leaves a gap: there is no step {up}.{int(last) - 1}')
        if last != str(int(last)) or last == '0':
            out.append(f'step {k}: the numbers of one level are 1, 2, 3')
    return out


def reference_problems(steps, phases, flows):
    """'steps 2.1, 2.3 and 2.4' in the text of a phase and 'phase 3' name what exists. flow_executor.check reads the text of the steps.
    `flows` maps the ids of the flows to their titles."""
    keys, numbers = {k for k, _ in steps}, {n for n, _, _ in phases}
    names = flows if isinstance(flows, dict) else dict.fromkeys(flows, '')
    texts = [(f'step {k}', t) for k, t in steps] + [(f'phase {n}', t) for n, _, t in phases]
    out = []
    for where, t in texts:
        if where.startswith('phase'):
            out += [f'{where} names step {x}, which does not exist' for x in dict.fromkeys(flow_executor.step_numbers(flow_executor.own_text(t, names))) if x not in keys]
        out += [f'{where} names phase {x}, which does not exist' for x in sorted(set(re.findall(r'\bphase (\d+)\b', t)) - numbers, key=int)]
    return out


def arrow_problems(flow_id, chart, steps, flows):
    out, keys = [], {k for k, _ in steps}
    out += [f'step {k} has no box in the chart (box text starts "{k} ")' for k in sorted(keys - chart.steps(), key=order)]
    out += [f'chart box {k} has no step {k}' for k in sorted(chart.steps() - keys, key=order)]
    out += [f'the check cannot read this line of the chart: "{x}". Write an arrow as -->|result|' for x in chart.unread]
    numbers = [k for b, k in chart.key.items() if b not in chart.phase]
    out += [f'two boxes of the chart have the number {k}' for k in sorted({k for k in numbers if numbers.count(k) > 1}, key=order)]
    out += [f'the box "{chart.text.get(b, b)}" stands in phase {chart.phase[p]} and has no step number' for b, p in chart.inside.items()
            if p in chart.phase and b not in chart.key and b in chart.text]
    drawn = set()  # (step, follow-up, phase or flow id)
    for box, k in chart.key.items():
        if box in chart.phase:
            continue
        phase = chart.phase.get(chart.inside.get(box))
        if flow_executor.parent_of(k) is None and phase != k.split('.')[0]:
            out.append(f'step {k} stands outside the box of its phase (a subgraph with the title "{k.split(".")[0]}. <name>")')
        elif phase not in (None, k.split('.')[0]):
            out.append(f'step {k} stands in the box of phase {phase}')
        if box in chart.opens:
            drawn.add((k, chart.opens[box]))
    reached = set()
    for a, arrow, label, b in chart.arrows:
        reached.add(b)
        ka, kb = chart.key.get(a), chart.key.get(b)
        what = f'the arrow from {ka or a} to {kb or b}'
        if arrow != '-->':
            out.append(f'{what} is not solid (R-E2-067)')
        if not label:
            out.append(f'{what} has no result on it. An arrow means that a result leads there; steps that run together have no arrow between them')
        if a in chart.phase or not ka:
            out.append(f'{what} does not start at a step')
            continue
        if b in chart.phase:
            if int(kb) <= int(ka.split('.')[0]):
                out.append(f'{what} goes back: an arrow goes to a later phase')
            drawn.add((ka, kb))
        elif kb:
            if flow_executor.parent_of(kb) != ka:
                same = ka.rpartition('.')[0] == kb.rpartition('.')[0]
                out.append(f'{what} joins two steps of one level, which are independent' if same else
                           f'{what} goes to a step that is not its follow-up; a follow-up of {ka} is {ka}.1')
            drawn.add((ka, kb))
        elif b in chart.opens:
            drawn.add((ka, chart.opens[b]))
        else:
            out.append(f'{what} ends at a box that opens no flow: it needs a click line')
    out += [f'the box {b}, which opens {f}, has no arrow to it' for b, f in chart.opens.items() if b not in reached and b not in chart.key]
    written = text_edges(steps) | {(k, x) for k, t in steps for x in flow_map_diagram.HAND_OFF.findall(t) if x in flows and x != flow_id}
    out += [f'the chart leads from step {k} to {x}, but the text of step {k} has no "→" to it' for k, x in sorted(drawn - written)]
    out += [f'the text of step {k} leads to {x}, but the chart has no arrow for it' for k, x in sorted(written - drawn)]
    for k in sorted(keys, key=order):
        up = flow_executor.parent_of(k)
        if up and (up, k) not in drawn:
            out.append(f'step {k} is a follow-up of step {up}, but no arrow leads from {up} to it. If no result opens it, it is a step of the phase')
    return out


def condition_problems(chart, steps, phases):
    """A follow-up and a phase state their condition by name: with the number alone, the model loses track of which steps to do."""
    out, names = [], {k: name_of(t) for k, t in steps}
    for k, t in steps:
        up = flow_executor.parent_of(k)
        if not up:
            continue
        first = (t.split('\n') + [''])[1].strip()
        if not first.startswith('- Do this step only when '):
            out.append(f'step {k} does not start with its condition: "- Do this step only when {names.get(up, up)} ..."')
        elif names.get(up, up).lower() not in first.lower():
            out.append(f'the condition of step {k} does not name step {up}, "{names.get(up, up)}", which opens it')
    into = {}
    for a, b in chart.step_edges():
        if '.' not in b:
            into.setdefault(b, set()).add(a)
    for n, _, t in phases:
        line = next((x for x in t.split('\n') if x.startswith('Do this phase ')), '')
        if n in into:
            if not line.startswith('Do this phase only when '):
                out.append(f'phase {n} does not state its condition: "Do this phase only when ..."')
            else:
                out += [f'the condition of phase {n} does not name step {a}, "{names.get(a, a)}", which leads to it'
                        for a in sorted(into[n], key=order) if names.get(a, a).lower() not in line.lower()]
        elif n != '1' and not line.startswith('Do this phase in every case'):
            out.append(f'phase {n} has no arrow to it, so its text says "Do this phase in every case."')
    return out


def title_problems(chart, steps, phases):
    """The boxes say what the text says, so a swapped box does not pass on its number alone. Each phase has one box, whose title starts
    with the heading of the phase. A step box may use its own words, but does not start with the name of another step."""
    out, headings, numbers = [], {n: name for n, name, _ in phases}, list(chart.phase.values())
    out += [f'two phase boxes of the chart have the number {n}' for n in sorted({n for n in numbers if numbers.count(n) > 1}, key=int)]
    for box, n in chart.phase.items():
        if n not in headings:
            out.append(f'the chart has a box for phase {n}, and the text has no heading "### {n}. <name>"')
        elif not chart.title[box].lower().startswith(headings[n].lower()):
            out.append(f'phase {n} is "{headings[n]}" in the text and "{chart.title[box]}" in the chart')
    names = {k: name_of(t).lower() for k, t in steps}
    for box, k in chart.key.items():
        if box in chart.phase or k not in names:
            continue
        shown = BOX_STEP.sub('', chart.text[box]).lower()
        other = [x for x, name in names.items() if name and re.match(rf'{re.escape(name)}(?!\w)', shown) and name != names[k]]
        if other and not shown.startswith(names[k]):
            out.append(f'the box of step {k} has the name of step {other[0]}, "{name_of(dict(steps)[other[0]])}"')
    return out


def round_step(chart, steps, phases, key):
    """Why a reader can finish the flow without step `key`, or []. For the tests of a flow whose step must run on every path."""
    out, phase = [], key.split('.')[0]
    text = dict(steps)[key]
    if key.count('.') > 1 or '- Do this step only when ' in text:
        out.append(f'step {key} runs only on a condition')
    if phase != '1' and not any(n == phase and t.startswith('Do this phase in every case') for n, _, t in phases):
        out.append(f'phase {phase} runs only on a condition')
    level = key.rpartition('.')[0]
    if sum(k.rpartition('.')[0] == level for k, _ in steps) > 1 and not any(n == phase and 'Do all the steps' in t for n, _, t in phases):
        out.append(f'phase {phase} does not say to do all the steps')
    for a, b in sorted(chart.step_edges()):
        past = int(a.split('.')[0]) <= int(phase) < int(b.split('.')[0])  # an arrow to a later phase, or to a step of it
        if past or b.rpartition('.')[0] == level:
            out.append(f'an arrow leads from step {a} to {b}')
    if key not in chart.steps():
        out.append(f'step {key} has no box')
    return out


def flags(steps):
    """A number of four or more parts is allowed and gets a flag (R-E2-082)."""
    return [f'step {k} has {k.count(".") + 1} parts. Look for an order that was numbered as a follow-up, or move the branch to its own flow'
            for k, _ in steps if k.count('.') + 1 >= LONG]


def as_data(steps, flows):
    """The steps of a flow with no `steps` data, for the check of citations: the number, and the flows that its text opens. The text
    of a flow in the numbered form can name such a flow with no arrow, so there `handoffs` is None: not known."""
    if not flow_executor.is_dotted(steps):
        return [{'step': k, 'handoffs': None} for k, _ in steps]
    return [{'step': k, 'handoffs': [{'flow': x} for x in flow_map_diagram.HAND_OFF.findall(t) if x in flows]} for k, t in steps]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--write', action='store_true', help='write the links into the charts')
    a = ap.parse_args()
    docs, _ = flow_map_diagram.knowledge_loader.load()
    old = []
    for d in docs.values():
        if not flow_executor.is_dotted(flow_executor.steps_of(d)):
            continue
        with open(d.path, encoding='utf-8') as f:
            text = f.read()
        chart = re.search(r'```mermaid\n(.*?)\n```', text, re.S).group(1)
        if layout_problems(chart):
            old.append(d.id)
            if a.write:
                with open(d.path, 'w', encoding='utf-8') as f:
                    f.write(text.replace(chart, with_layout(chart), 1))
    print(f'{len(old)} charts {"written" if a.write else "to write"}' + ''.join(f'\n  {i}' for i in old))
    return 1 if old and not a.write else 0


if __name__ == '__main__':
    sys.exit(main())
