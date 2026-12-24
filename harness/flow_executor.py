"""Flow executor: health checks, troubleshooting flows and decision trees (retriever_guide health-check,
troubleshooting or decision-tree, wherever the file sits), served one step at a time.

The markdown file is the single source. Three step formats are read:
  - the dotted form (project/knowledge-rules/flow-standard.md): a '## Checks' section with one '### 2. <phase>' heading for each phase
    and lines that start with a dotted number (2.1, 2.2, 2.2.1). The steps of one phase are independent; 2.2.1 follows 2.2 only;
  - a '## Checks, in order' section with numbered lines (1. 2. 3. ...), continuation lines kept with their step;
  - '## Step a: <title>' sections (one step per section).
A step that names another step ('step 4', '→ step 2.2.1') gets that step number in 'refers_to'. A number has any length (R-E2-083).
Today read by lint (every flow parses) and the unit tests; the agent reads flow files whole (tier 1 of reading_plan.py) and
will call this module when flow steps become executable (Q-E2-166, harness/AGENT.md, section 4.3).
"""
import functools
import re

STEP_LINE = re.compile(r'^(\d+)\.\s+(.*)$')
DOTTED = r'\d+(?:\.\d+)+'  # 2.1, 2.4.1, of any length
DOTTED_LINE = re.compile(rf'^({DOTTED})\.?\s+(.*)$')  # at the start of the line, never indented
PHASE_LINE = re.compile(r'^### (\d+)\.\s+(.*)$')
STEP_HEAD = re.compile(r'^Step\s+([0-9a-z]+)\s*[:.]\s*(.*)$', re.I)
STEP_NUMBER = r'\d+(?:\.\w+)*\w*'  # the whole number as written, so "step 2.4.1" and "step 2.4.1a" are never step 2 or 2.4
STEP_KEY = rf'{STEP_NUMBER}|[a-h]'


def steps_of(doc):
    """Return [(key, text)] for a flow doc, or [] if it has no steps."""
    for head, text in doc.sections:
        if head.lower().startswith('checks'):
            out = []
            for line in text.split('\n')[1:]:
                if line.startswith('### '):
                    out.append(None)  # a phase heading ends the step above it; phases_of reads the phase
                    continue
                m = DOTTED_LINE.match(line) or STEP_LINE.match(line.strip())
                if m:
                    out.append([m.group(1), m.group(2).strip()])
                elif out and out[-1] and line.strip() and not line.startswith('## '):
                    out[-1][1] += '\n' + line.rstrip()
            return [tuple(s) for s in out if s]
    out = []
    for head, text in doc.sections:
        m = STEP_HEAD.match(head)
        if m:
            body = text.split('\n', 1)[1].strip() if '\n' in text else ''
            out.append((m.group(1).lower(), f'{m.group(2).strip()}\n{body}'.strip()))
    return out


def phases_of(doc):
    """[(number, name, text)] of the phases of a flow in the dotted form: the '### 2. <name>' headings and the lines before their first step."""
    out = []
    for head, text in doc.sections:
        if not head.lower().startswith('checks'):
            continue
        in_step = False
        for line in text.split('\n')[1:]:
            m = PHASE_LINE.match(line)
            if m:
                out.append([m.group(1), m.group(2).strip(), ''])
                in_step = False
            elif DOTTED_LINE.match(line):
                in_step = True
            elif out and not in_step and line.strip():
                out[-1][2] = f'{out[-1][2]}\n{line.rstrip()}'.strip()
    return [tuple(p) for p in out]


# A list of steps: "step 1.2", "steps 2.1, 2.3 and 2.4", "step 2.1 or step 2.9". After "step" a later number needs a dot or its own "step".
# "steps 2.1-2.4", "steps 2.1 & 2.4", "step 2.1/2.4" and "step **2.4**" read the same way.
_SEP = r'(?:\s*,\s*(?:(?:and|or|&)\s+)?|\s+(?:and|or|to|through)\s+|\s*[-–&/]\s*)'
_MARK = r'[*_`]*'
_WITH_WORD = rf'steps?\s+{_MARK}(?:{STEP_KEY})\b{_MARK}'
STEP_LIST = (rf'\b(?:steps\s+(?:such\s+as\s+)?{_MARK}(?:{STEP_KEY})\b{_MARK}(?:{_SEP}(?:{_WITH_WORD}|{_MARK}{STEP_NUMBER}\b{_MARK}))*'
             rf'|step\s+{_MARK}(?:{STEP_KEY})\b{_MARK}(?:{_SEP}(?:{_WITH_WORD}|{_MARK}\d+\.{STEP_NUMBER}\b{_MARK}))*)')
_LIST_ITEM = re.compile(rf'steps?\s+{_MARK}({STEP_KEY})\b|(?<![\w.])({STEP_NUMBER})', re.I)


def step_numbers(text):
    """Every step that a text names, each number whole: 'steps 2.1 and 2.2.1a' gives 2.1 and 2.2.1a."""
    return [(a or b).lower() for m in re.finditer(STEP_LIST, text, re.I) for a, b in _LIST_ITEM.findall(m.group(0))]


@functools.lru_cache(maxsize=None)
def _citation(names):
    """The pattern of a step list that belongs to one of the flows `names` ((id, title), ...), before or after the name of the flow."""
    ids = '|'.join(re.escape(i) for i, _ in names)
    titles = '|'.join(re.escape(t) for _, t in sorted(names, key=lambda n: -len(n[1])) if t)
    name = rf'(?:\[?`(?:{ids})`(?:\]\([^)]*\))?' + (rf'|\b(?:{titles})\b' if titles else '') + ')'
    return re.compile(rf'(?P<before>(?i:{STEP_LIST}))\s+of\s+(?:the\s+flow\s+)?(?:→\s*)?(?P<name1>{name})|(?P<name2>{name}),?\s+\(?(?P<after>(?i:{STEP_LIST}))')


def cited_steps(text, names):
    """[(start, flow id, [step numbers])] of the steps of other flows that a text names: "step 1.2 of VM CPU slow", "`id`, step 1.2",
    "steps 2.1 and 2.2 of the flow → [`id`](path)". `names` maps the id of each flow to its title. Only a known id in backticks or a
    known title counts, so a step number beside any other word is a step of the flow that the text belongs to."""
    if not names:
        return []
    by_title = {t: i for i, t in names.items() if t}
    out = []
    for m in _citation(tuple(sorted(names.items()))).finditer(text):
        name = m.group('name1') or m.group('name2')
        ticks = re.search(r'`([^`]+)`', name)
        out.append((m.start(), ticks.group(1) if ticks else by_title[name], step_numbers(m.group('before') or m.group('after'))))
    return out


def own_text(text, names):
    """The text of a step without the numbers that belong to another flow of `names`, so that they are not read as steps of this one."""
    return _citation(tuple(sorted(names.items()))).sub(lambda m: m.group('name1') or m.group('name2'), text) if names else text


def names_of(docs, without=None):
    """{id: title} of the flows, for cited_steps and own_text. `without`: the flow whose own text is read."""
    return {i: docs[i].title for i in flow_ids(docs) if i != without}


def is_dotted(steps):
    """A flow is in the dotted form when any of its step numbers has a dot."""
    return any('.' in k for k, _ in steps)


def parent_of(key):
    """The step that opens a follow-up: 2.2 for 2.2.1. None for a step of a phase, such as 2.2."""
    up = key.rpartition('.')[0]
    return up if '.' in up else None


FLOW_KINDS = ('health-check', 'troubleshooting', 'decision-tree')  # retriever_guide values: the kind is metadata, not a folder


def is_flow(doc):
    return bool(doc) and doc.meta.get('retriever_guide') in FLOW_KINDS


def flow_ids(docs):
    return sorted(i for i, d in docs.items() if is_flow(d))


def run(docs, flow_id, step=None):
    """Steps of one flow. step None: all steps in order. step N: that step and where to go next."""
    d = docs.get(flow_id or '')
    if not d or not is_flow(d):
        return {'error': f'unknown flow {flow_id!r}', 'flows': {i: docs[i].title for i in flow_ids(docs)}}
    steps = steps_of(d)
    if not steps:
        return {'error': f'{flow_id} has no numbered steps', 'flows': {i: docs[i].title for i in flow_ids(docs)}}
    keys = [k for k, _ in steps]
    dotted = is_dotted(steps)
    if dotted and step in (None, '', 'all'):
        return {'flow': d.id, 'title': d.title, 'steps': [f'{k} {t}' for k, t in steps],
                'phases': [{'phase': n, 'name': name, 'text': text} for n, name, text in phases_of(d)],
                'rule': 'The steps of one phase, such as 2.1 and 2.2, are independent: read them together. A longer number is a follow-up: '
                        '2.2.1 follows 2.2 only. Go through the numbers one by one, and do a phase or a follow-up only when its condition holds. '
                        'Read the metric files a step names before deciding it.'}
    if step in (None, '', 'all'):
        return {'flow': d.id, 'title': d.title, 'steps': [f'{k}. {t}' for k, t in steps],
                'rule': 'Work through the steps in order. Do not skip a step whose condition you have not ruled out. '
                        'Read the metric files a step names before deciding it.'}
    k = str(step).strip().lower()
    if k not in keys:
        return {'error': f'no step {step!r} in {flow_id}', 'steps_available': keys}
    i = keys.index(k)
    text = steps[i][1]
    refs = [r for r in step_numbers(own_text(text, names_of(docs, flow_id))) if r in keys and r != k]
    if dotted:  # no next step: the number shows which steps run together and which step opens a follow-up
        level = k.rpartition('.')[0]
        return {'flow': d.id, 'title': d.title, 'step': k, 'of': len(steps), 'text': text, 'phase': k.split('.')[0], 'opened_by': parent_of(k),
                'runs_beside': [x for x in keys if x != k and x.rpartition('.')[0] == level],
                'follow_ups': [x for x in keys if x.rpartition('.')[0] == k], 'refers_to': list(dict.fromkeys(refs)),
                'metrics_to_read': list(d.meta.get('internal_derive') or [])}
    return {'flow': d.id, 'title': d.title, 'step': k, 'of': len(steps), 'text': text,
            'next': keys[i + 1] if i + 1 < len(keys) else None, 'refers_to': list(dict.fromkeys(refs)),
            'metrics_to_read': list(d.meta.get('internal_derive') or [])}


def check(docs):
    """Problems for project/tools/rules_check.py: flow files without steps, or step references that do not exist."""
    problems = []
    for i in flow_ids(docs):
        steps = steps_of(docs[i])
        if len(steps) < 2:
            problems.append((i, 'flow file (health-check/, troubleshooting/, decision-tree/) needs "## Checks" with dotted steps, "## Checks, in order" with numbered steps, or "## Step a:" sections'))
            continue
        keys = {k for k, _ in steps}
        for k, t in steps:
            for r in step_numbers(own_text(t, names_of(docs, i))):
                if r not in keys:
                    problems.append((i, f'step {k} refers to step {r}, which does not exist'))
    return problems
