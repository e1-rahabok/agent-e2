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
import re

STEP_LINE = re.compile(r'^(\d+)\.\s+(.*)$')
DOTTED = r'\d+(?:\.\d+)+'  # 2.1, 2.4.1, of any length
DOTTED_LINE = re.compile(rf'^({DOTTED})\.?\s+(.*)$')  # at the start of the line, never indented
PHASE_LINE = re.compile(r'^### (\d+)\.\s+(.*)$')
STEP_HEAD = re.compile(r'^Step\s+([0-9a-z]+)\s*[:.]\s*(.*)$', re.I)
STEP_KEY = r'\d+(?:\.\d+)*|[a-h]'  # the whole number: "step 2.4.1" is never step 2
STEP_REF = re.compile(rf'\bsteps?\s+({STEP_KEY})\b', re.I)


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


# "step 1.2 of VM CPU slow", "step 2 of the flow → `id`", "`id`, step 1.2": a step of another flow. "step 2 of this flow" is not.
_KEY = rf'(?:{STEP_KEY})\b'
_STEP_LIST = rf'\bsteps?\s+{_KEY}(?:(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or|to)\s+)(?:step\s+)?{_KEY})*'
OTHER_FLOW_STEP = re.compile(rf'{_STEP_LIST}\s+of\s+(?:the\s+flow\s+)?(?:→\s*)?(?=\[?`|[A-Z])|(`[^`]+`(?:\]\([^)]*\))?),?\s+\(?{_STEP_LIST}')


def own_text(text):
    """The text of a step without the numbers that belong to another flow, so that they are not read as steps of this one."""
    return OTHER_FLOW_STEP.sub(lambda m: m.group(1) or '', text)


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
    refs = [r.lower() for r in STEP_REF.findall(own_text(text)) if r.lower() in keys and r.lower() != k]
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
            for r in STEP_REF.findall(own_text(t)):
                if r.lower() not in keys:
                    problems.append((i, f'step {k} refers to step {r}, which does not exist'))
    return problems
