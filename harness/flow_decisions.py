"""The decisions of a flow, phase by phase: code decides a step with a catalog row, the model decides the others (R-E2-096).

Runs between stage 3 and stage 5 (expert_agent.prepare), when the plan chose a troubleshooting flow in the dotted form that holds `steps`
data. Any other flow keeps the instruction of R-E2-085. Inputs: the flow, the question, the case, the retriever, the model client.
Output of `run`: the rows of the steps, one dict each (step, name, state, by, value, result, row), kept in the trace, and the question to
the user when a reading is missing in a conversation. `block` turns the rows into the text the answer is written from.

The states of a step:
  known    the step is to do, and its reading is there
  to read  the step is to do, and its reading is not given
  open     its condition depends on a reading that is not given
  left out its condition does not hold, or the step or the phase above it is left out
Each phase costs at most one model call, whatever the number of its steps. The model judges each condition by itself, and code follows the
numbers: a step under a left-out step is left out, whatever the model says of it.
"""
import re

import answer_progress
import arithmetic_calculator
import flow_executor
import reading_plan

KNOWN, TO_READ, OPEN, LEFT_OUT = 'known', 'to read', 'open', 'left out'
METRIC_TOKENS = 200   # of each metric file that a step names, in the call of its phase
MAX_TOKENS = 1200     # one short line for each step of a phase

DECIDE = (
    'You decide the steps of one phase of a troubleshooting flow, for the question of a VMware administrator. Use only what the question, '
    'the case and the results so far show. Never guess a reading. The steps marked "decided" are exact: do not decide them again.\n'
    'Reply with one line for the phase and one line for each step to decide, in this form, and nothing else:\n'
    '<number> | <condition> | <reading>\n'
    '- condition: "yes" when the condition of the phase or step ("only when") holds, or when it has none; "no" when it does not hold; '
    '"unknown" when it needs a reading that is not given. Judge only the condition written in that step, not the steps above it.\n'
    '- reading: what the question already shows for this step, in at most 10 words, also when the condition does not hold; "-" when it shows '
    'nothing for it. For the phase write "-".\n'
    'Example:\n2 | yes | -\n2.1 | yes | busy\n2.1.1 | no | -')

CONDITION = re.compile(r'\bonly (?:when|if)\b', re.I)
LINE = re.compile(r'^\W*(\d+(?:\.\d+)*)\W*\|\s*\W*(yes|no|unknown)\b[^|]*\|\s*(.*?)\s*\|?\s*$', re.I)
NOTHING = re.compile(r'^\W*(?:none|not given|not shown|nothing|unknown|n/?a)?\W*$', re.I)
OBJECT = re.compile(r'\s*\([A-Z][A-Za-z]*(?:, [A-Z][A-Za-z]*)*\)\s*$')   # "(HostSystem)" at the end of the first line of a step
# Words that do not change which metric a name means.
NEUTRAL = frozenset('vm vms virtual machine esxi host hosts guest os datastore datastores cluster the of a an in on for per all among any and '
                    'peak highest worst maximum max average avg value reading real time collection cycle within'.split())
CLASSES = (('HostSystem', r'\b(?:esxi|hosts?|hostsystem)\b'), ('VirtualMachine', r'\b(?:vms?|virtual ?machines?)\b'),
           ('Guest OS', r'\bguest\b|\bwindows\b|\blinux\b'), ('ClusterComputeResource', r'\bcluster'), ('Datastore', r'\bdatastores?\b'))


def flow_for(docs, tiers):
    """The flow to run: the troubleshooting flow the plan chose, when it is in the dotted form and holds `steps` data; else None.
    tiers: the tier of each file of the reading set, in its order."""
    for i, t in tiers.items():
        d = docs.get(i)
        if t == 'flow' and d and d.meta.get('retriever_guide') == 'troubleshooting':
            return d if d.meta.get('steps') and flow_executor.phases_of(d) and flow_executor.is_dotted(flow_executor.steps_of(d)) else None
    return None


def title_of(text):
    """'Kernel latency (KAVG)' of a step that starts with 'Kernel latency (KAVG) (HostSystem).'"""
    return OBJECT.sub('', text.split('\n', 1)[0].strip().rstrip('.')).strip()


def _words(name):
    return frozenset(w for w in re.findall(r'[a-z0-9]+', str(name or '').lower()) if w not in NEUTRAL)


def _aliases(*names):
    """The word sets that mean the metric: each name without its brackets, and an abbreviation in brackets, such as KAVG."""
    out = set()
    for n in filter(None, names):
        out.add(_words(re.sub(r'\([^)]*\)', ' ', n)))
        out |= {_words(b) for b in re.findall(r'\(([A-Z]{3,})\)', n)}
    return out - {frozenset()}


def _object(text):
    return next((o for o, p in CLASSES if re.search(p, str(text or ''), re.I)), None)


def _readings(case, row, title):
    """[(value as written, value in the unit of the row)] of the case's metrics that are the metric of a catalog row. A metric counts only
    when its name is the name of the row or of the step, its object is not another one, and its unit converts: anything else is no reading."""
    names, out = _aliases(row['metric'], row.get('key'), title), []
    for m in case.get('metrics') or []:
        v, unit = m.get('value'), str(m.get('unit') or '').strip()
        whose = _object(m.get('object')) or _object(m['name'])
        if isinstance(v, bool) or not isinstance(v, (int, float)) or whose not in (None, row['object']) or not _aliases(m['name']) & names:
            continue
        if unit != row['unit']:
            try:
                v = arithmetic_calculator.Evaluator().convert(v, unit, row['unit'])
            except (arithmetic_calculator.CalcError, KeyError, TypeError):
                continue
        out.append((f"{m['value']:g}{'' if unit == '%' else ' '}{unit}", v))
    return out


def decide_by_code(entry, title, case, cat):
    """A step with a catalog row: its row dict when code decides it, or when code would and the case lacks the value (state `to read`).
    None: a step for the model. `holds` tells whether its value is past the limit, which opens its follow-ups."""
    row = cat.step_test(entry.get('test')) if entry.get('kind') == 'metric' else None
    if not row:
        return None
    found = [(shown, row['holds'](v)) for shown, v in _readings(case, row, title)]
    base = {'by': 'code', 'row': entry['test']}
    if not found:
        return {**base, 'state': TO_READ, 'value': None, 'result': 'the question does not give this reading', 'holds': None}
    return {**base, 'state': KNOWN, 'value': ', '.join(shown for shown, _ in found), 'holds': any(h for _, (h, _) in found),
            'result': '; '.join(f'{shown}: {words}' for shown, (_, words) in found)}


def parse(reply):
    """{number: (condition, reading)} of the lines of a reply. A line in another form is no decision."""
    out = {}
    for line in (reply or '').split('\n'):
        m = LINE.match(line.strip())
        if m:
            out.setdefault(m.group(1), (m.group(2).lower(), '' if NOTHING.match(m.group(3)) else m.group(3).strip()))
    return out


def _phase_messages(doc, phase, steps, code, question, case_text, done, retriever):
    """The one call of a phase: its text, its steps with the results of the code steps, and the metric files its steps name."""
    number, name, text = phase
    parts = [f'### {number}. {name}\n{text}'.strip()]
    for k, t in steps:
        parts.append(f'{k} {title_of(t)}\ndecided: {code[k]["result"]}' if k in code else f'{k} {t}')
    docs = retriever.docs if retriever else {}
    ids = dict.fromkeys(i for k, t in steps if k not in code for i in re.findall(r'`([^`\s]+)`', t)
                        if i in docs and docs[i].meta.get('retriever_guide') == 'metric-meaning')
    files = '\n\n'.join(reading_plan.sections_of(retriever, i, name, METRIC_TOKENS) for i in ids)
    user = ((f'Metric files the steps name:\n{files}\n\n' if files else '')
            + f'Flow: {doc.title}\n\n' + '\n\n'.join(parts)
            + f'\n\nResults so far:\n{lines(done) or "none"}\n\nCase (how the question was read):\n{case_text}\n\nQuestion:\n{question}\n\n'
            + f'Decide phase {number} and these steps: ' + ', '.join(k for k, _ in steps if k not in code) + '.')
    return [{'role': 'system', 'content': DECIDE}, {'role': 'user', 'content': user}]


def _state(key, said, above):
    """The state of a model step. above: the state of the step or phase that opens it. No line for a step leaves it open: never a guess."""
    condition, reading = said.get(key, ('unknown', ''))
    if above == LEFT_OUT or condition == 'no':
        return LEFT_OUT, reading
    if above == OPEN or condition == 'unknown':
        return OPEN, reading
    return (KNOWN if reading else TO_READ), reading


def _ask(missing):
    """The one question to the user, written by code: the readings a catalog row needs and the question does not give."""
    names = [r['name'] for r in missing]
    listed = names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]
    return (f'CLARIFY:\n1. What {"is" if len(names) == 1 else "are"} the {listed} in the slow period, with the unit? Say so if you cannot read '
            f'{"it" if len(names) == 1 else "one of them"}, because {"this reading decides" if len(names) == 1 else "these readings decide"} where to look next.')


def run(client, model, doc, question, case, case_text, retriever, cat, trace, kw, may_ask=False):
    """Go through the phases of a flow in order. Returns (rows, the question to the user or None). A question ends the run: the reply starts
    a new one. may_ask: the conversation has not asked yet. kw: what every model call gets (provider_order)."""
    entries = {str(e['step']): e for e in doc.meta.get('steps') or []}
    all_steps, rows, ask = flow_executor.steps_of(doc), [], None
    for phase in flow_executor.phases_of(doc):
        number = phase[0]
        steps = [(k, t) for k, t in all_steps if k.split('.')[0] == number]
        code, shut = {}, set()
        for k, t in steps:
            up = flow_executor.parent_of(k)
            if up in shut or (up in code and code[up]['holds'] is False):
                shut.add(k)   # the step above it is decided by code and does not hold: the model is not asked
                continue
            decided = decide_by_code(entries.get(k) or {}, title_of(t), case, cat)
            if decided:
                code[k] = decided
        for_model = [k for k, _ in steps if k not in code and k not in shut]
        missing = [{'name': title_of(t)} for k, t in steps if k in code and code[k]['state'] == TO_READ]
        conditional = bool(CONDITION.search(phase[2]))
        said = {}
        if for_model and not (missing and may_ask and not conditional):
            msgs = _phase_messages(doc, phase, [s for s in steps if s[0] not in shut], code, question, case_text, rows, retriever)
            res = client.chat(model, msgs, max_tokens=MAX_TOKENS, deterministic=True, **kw)
            said = parse(res.get('content'))
            answer_progress.step(trace, 'flow_phase', number, (res.get('content') or '').strip().split('\n'), res)
        # A phase with no condition is always done. One whose steps code decided alone is done too: its results are facts.
        first = _state(number, said, None)[0] if conditional and for_model else KNOWN
        first = first if first in (LEFT_OUT, OPEN) else KNOWN
        state, now = {number: first}, []
        for k, t in steps:
            above = state.get(flow_executor.parent_of(k) or number, first)
            if k in shut:
                r = {'state': LEFT_OUT, 'by': 'code', 'value': None, 'result': 'the step above it does not hold'}
            elif k in code:
                r = dict(code[k])
                if above in (LEFT_OUT, OPEN):
                    r['state'] = above
            else:
                s, reading = _state(k, said, above)
                r = {'state': s, 'by': 'code' if above == LEFT_OUT else 'model', 'value': reading or None, 'result': reading or 'the question does not give this reading'}
            state[k] = r['state']
            now.append({'step': k, 'name': title_of(t), **{f: v for f, v in r.items() if f != 'holds'}})
        rows += now
        if may_ask and missing and first == KNOWN:
            ask = _ask(missing)
            break
    answer_progress.step(trace, 'flow_executor', doc.id, rows)
    return rows, ask


def lines(rows):
    """The rows as text for the model: a left-out step only by its state."""
    return '\n'.join(f"[{r['step']}] {r['name']}: {r['state']}" + ('' if r['state'] == LEFT_OUT else f"; {r['result']}") for r in rows)


def block(doc, rows):
    """The text the answer is written from, in the user message below the computed facts."""
    return f'Decided steps of the flow {doc.title} (`{doc.id}`):\n{lines(rows)}'

