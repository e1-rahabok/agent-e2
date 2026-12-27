"""The decisions of a flow, phase by phase: code decides what it can compare, the model decides the rest (R-E2-096).

Runs between stage 3 and stage 5 (expert_agent.prepare), when the plan chose a troubleshooting flow in the dotted form. The phases and
steps come from the text of the flow; its `steps` data, when it has any, only adds steps that code decides. Inputs: the flow, the
question, the case, the retriever, the catalog, the model client. Output of `run`: {'phases': [...], 'steps': [...]}, one dict for each
phase and each step, kept in the trace of the answer. `block` turns it into the text the answer is written from; `question_for` gives the
one question to the user, when a conversation needs it.

The states of a step:
  known    the step is to do, and its reading is there
  to read  the step is to do, and its reading is not given
  open     its condition, or the condition of its phase, depends on a reading that is not given
  left out its condition does not hold, or the step or the phase above it is left out
A phase that runs costs at most one model call, whatever the number of its steps; a phase that is left out or open costs none. The model
judges each condition by itself, and code follows the numbers: a step under a left-out step is left out, whatever the model says of it.
"""
import re

import answer_progress
import arithmetic_calculator
import flow_executor
import reading_plan

KNOWN, TO_READ, OPEN, LEFT_OUT = 'known', 'to read', 'open', 'left out'
METRIC_TOKENS = 200   # of each metric file that a step names, in the call of its phase
MAX_TOKENS = 1200     # one short line for each step of a phase
NOT_GIVEN = 'the question does not give this reading'

DECIDE = (
    'You decide the steps of one phase of a troubleshooting flow, for the question of a VMware administrator. Use only what the question, '
    'the case and the results so far show. Never guess a reading. The reading of a step marked "decided" is exact: judge only its condition, and only when you are asked for its number.\n'
    'Reply with one line for each number you are asked for, in this form, and nothing else:\n'
    '<number> | <condition> | <reading> | <flow>\n'
    '- condition: "yes" when the condition of the step ("only when") holds, or when it has none; "no" when it does not hold, or when the '
    'text of the phase leaves this step out; "unknown" when it needs a reading that is not given. Judge only the condition of that step, '
    'not the steps above it.\n'
    '- reading: what the question already shows for this step and what it means, in at most 12 words, also when the condition does not '
    'hold; "-" when the question shows nothing for it.\n'
    '- flow: the id of the flow that this reading tells to open; "-" when the reading opens none.\n'
    'For "phase <number>", judge the condition of that later phase from the results: phase <number> | yes, no or unknown | - | -\n'
    'Example:\n2.1 | yes | busy: 90%, the host is the cause | x/y-slow\n2.1.1 | no | - | -\nphase 3 | unknown | - | -')

CONDITION = re.compile(r'\bDo this (?:phase|step) only (?:when|if)\s+(.+?)(?:\.(?=\s|$)|\n|$)', re.I)
ROW = re.compile(r'\bflow-[a-z0-9]+(?:-[a-z0-9]+)+\b|(?<=`)[A-Z]\w*(?: OS)?/[^`/]+(?=`)')   # the catalog rows that a step names
LEAVES_OUT = re.compile(r'\b(?:leave out|do only|do the steps? [A-Z0-9])')   # "If only NVMe wait opens this phase, leave out the shares."
LINE = re.compile(r'^\W*((?:phase\s+)?\d+(?:\.\d+)*)\W*\|\s*\W*(yes|no|unknown)\b[^|]*(?:\|([^|]*))?(?:\|([^|]*))?\|?\s*$', re.I)
NOTHING = re.compile(r'^\W*(?:none|not given|not shown|nothing|unknown|n/?a)?\W*$', re.I)
OBJECT = re.compile(r'\s*\([A-Z][A-Za-z]*(?:, [A-Z][A-Za-z]*)*\)\s*$')   # "(HostSystem)" at the end of the first line of a step
# Words that do not change which metric a name means.
NEUTRAL = frozenset('vm vms virtual machine esxi host hosts guest os datastore datastores cluster the of a an in on for per all among any and '
                    'peak highest worst maximum max average avg value reading real time collection cycle within'.split())
CLASSES = (('HostSystem', r'\b(?:esxi|hosts?|hostsystem)\b'), ('VirtualMachine', r'\b(?:vms?|virtual ?machines?)\b'),
           ('Guest OS', r'\bguest\b|\bwindows\b|\blinux\b'), ('ClusterComputeResource', r'\bcluster'), ('Datastore', r'\bdatastores?\b'))


def flow_for(docs, tiers):
    """The flow to run: the troubleshooting flow the plan chose, when it is in the dotted form with phases; else None.
    tiers: the tier of each file of the reading set, in its order."""
    for i, t in tiers.items():
        d = docs.get(i)
        if t == 'flow' and d and d.meta.get('retriever_guide') == 'troubleshooting':
            return d if flow_executor.phases_of(d) and flow_executor.is_dotted(flow_executor.steps_of(d)) else None
    return None


def title_of(text):
    """'Kernel latency (KAVG)' of a step that starts with 'Kernel latency (KAVG) (HostSystem).'"""
    return OBJECT.sub('', text.split('\n', 1)[0].strip().rstrip('.')).strip()


def _words(name):
    return frozenset(w for w in re.findall(r'[a-z0-9]+', str(name or '').lower()) if w not in NEUTRAL)


def _object(text):
    return next((o for o, p in CLASSES if re.search(p, str(text or ''), re.I)), None)


def _same_metric(metric, names, row_object):
    """True when a metric of the case is the metric of a row. names: the names of the row and of its step. An abbreviation, such as KAVG,
    settles it. Otherwise the words must be the same, and the object must not be another one."""
    name = metric['name']
    words = {w for w in re.findall(r'[a-z0-9]+', name.lower())}
    for n in filter(None, names):
        if any(b.lower() in words for b in re.findall(r'\(([A-Z]{3,})\)', n)):
            return True
        same = _words(re.sub(r'\([^)]*\)', ' ', n)) == _words(re.sub(r'\([^)]*\)', ' ', name))
        if same and _words(name) and (_object(metric.get('object')) or _object(name)) in (None, row_object):
            return True
    return False


def decide_by_code(entry, title, case, cat):
    """A step with a catalog row whose value the case lacks (state `to read`) or holds (state `known`; `holds`: the value is past the limit).
    None: a step for the model. That is also a value that code cannot compare, such as one with no unit: it is not lost, the model reads it."""
    row = cat.step_test(entry.get('test')) if entry.get('kind') == 'metric' else None
    if not row:
        return None
    found, names = [], (row['metric'], row['key'], title)
    for m in case.get('metrics') or []:
        v, unit = m.get('value'), str(m.get('unit') or '').strip()
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not _same_metric(m, names, row['object']):
            continue
        try:
            in_row = v if unit == row['unit'] else arithmetic_calculator.Evaluator().convert(v, unit, row['unit'])
        except (arithmetic_calculator.CalcError, KeyError, TypeError):
            return None
        found.append((f"{v:g}{'' if unit == '%' else ' '}{unit}", *row['holds'](in_row), m.get('object')))
    if not found:
        return {'state': TO_READ, 'by': 'code', 'value': None, 'result': NOT_GIVEN, 'row': entry['test'], 'holds': None}
    if len({f[3] for f in found}) > 1:   # two hosts: say which value belongs to which
        found = [(f'{f[0]} ({f[3]})' if f[3] else f[0], *f[1:]) for f in found]
    whose = '; the question says which value belongs to which object' if len(found) > len({f[3] for f in found}) else ''
    return {'state': KNOWN, 'by': 'code', 'value': ', '.join(f[0] for f in found), 'result': '; '.join(f'{f[0]}: {f[2]}' for f in found) + f" ({row['limit']}){whose}",
            'row': entry['test'], 'holds': any(f[1] for f in found)}


def condition_of(text):
    """'Ready is high' of 'Do this phase only when Ready is high. ...'; '' when the text has no condition."""
    m = CONDITION.search(text)
    return m.group(1).strip() if m else ''


def steps_read(condition, titles):
    """The steps a condition reads: those it names by title, the longest title first, or by number. titles: {step: title}."""
    left, out = condition.lower(), [n for n in flow_executor.step_numbers(condition) if n in titles]
    for k, t in sorted(titles.items(), key=lambda x: -len(x[1])):
        t = re.sub(r'\s*\([^)]*\)', '', t).lower()
        if t and re.search(rf'(?<!\w){re.escape(t)}(?!\w)', left):
            left = re.sub(rf'(?<!\w){re.escape(t)}(?!\w)', '#', left)
            out.append(k)
    return list(dict.fromkeys(out))


def by_results(condition, reads, titles, holds):
    """'yes' or 'no': a condition whose steps code decided. holds: {step: True when its value is past the limit}. Each step is judged by the
    words after its name: "is not green" and "is high" hold past the limit, "is green" and "is not high" within it. With no such word the
    condition is taken as past the limit. Several steps are joined by "or", unless the condition says only "and"."""
    said = re.sub(r'\s*\((?:step\s+)?[\d.]+\)', '', condition)
    for k in sorted(reads, key=lambda k: -len(titles[k])):
        name = re.sub(r'\s*\([^)]*\)', '', titles[k])
        said = re.sub(rf'(?<!\w)(?:{re.escape(name)}|steps?\s+{re.escape(k)})(?!\w)', f'<{k}>', said, count=1, flags=re.I)
    results = []
    for k, words in re.findall(r'<([\d.]+)>([^<]*)', said):
        within = bool(re.search(r'\b(?:no|not|without)\b', words, re.I)) != bool(re.search(r'\b(?:green|low|normal|clean|below|free)\b', words, re.I))
        results.append(holds[k] != within)
    both = re.search(r'\band\b', said) and not re.search(r'\bor\b', said)
    return 'yes' if results and (all(results) if both else any(results)) else 'no'


def parse(reply):
    """{number: (condition, reading, flow)} of the lines of a reply. A line in another form is no decision."""
    out = {}
    for line in (reply or '').split('\n'):
        m = LINE.match(line.strip())
        if m:
            reading, flow = ('' if NOTHING.match(x or '') else x.strip() for x in m.groups()[2:])
            out.setdefault(re.sub(r'\s+', ' ', m.group(1).lower()), (m.group(2).lower(), reading, flow))
    return out


def hand_offs(text, docs):
    """The flows that a step can open: '→ [`id`]' in its text."""
    return [i for i in dict.fromkeys(re.findall(r'→[^→;\n`]{0,30}?`([^`\s]+)`', text)) if flow_executor.is_flow(docs.get(i))]


def _state(said, above):
    """(state, reading) of a model step. above: the state of what opens it. No line for a step leaves it open: never a guess."""
    condition, reading, _ = said or ('unknown', '', '')
    if above == LEFT_OUT or condition == 'no':
        return LEFT_OUT, reading
    if above in (OPEN, TO_READ) or condition == 'unknown':
        return OPEN, reading
    return (KNOWN if reading else TO_READ), reading


class _Run:
    """One run of a flow for one question."""

    def __init__(self, doc, case, docs, cat):
        self.doc, self.case, self.docs, self.cat = doc, case, docs, cat
        self.phases = flow_executor.phases_of(doc)
        self.steps = flow_executor.steps_of(doc)
        self.titles = {k: title_of(t) for k, t in self.steps}
        self.entries = {str(e['step']): e for e in doc.meta.get('steps') or []}
        self.conditions = {n: condition_of(text) for n, _, text in self.phases}
        self.reads = {n: steps_read(c, self.titles) for n, c in self.conditions.items()}
        self.rows, self.judged = {}, {}   # step: its row; phase: what the model said of its condition

    def row(self, key, state, by, reading='', why='', **more):
        text = dict(self.steps)[key]
        self.rows[key] = {'step': key, 'name': self.titles[key], 'state': state, 'by': by, 'value': reading or None,
                          'result': reading or why or NOT_GIVEN, 'next_flow': None, 'can_open': hand_offs(text, self.docs), **more}
        return self.rows[key]

    def phase_state(self, number):
        """(state, who decided it) of a phase before it runs: known when it runs, left out, or open."""
        condition = self.conditions[number]
        reads = {k: self.rows[k] for k in self.reads[number] if k in self.rows}
        if not condition:
            return KNOWN, 'code'
        if reads and all(r['state'] == LEFT_OUT for r in reads.values()):
            return LEFT_OUT, 'code'
        if reads and all(r['state'] != KNOWN for r in reads.values()):
            return OPEN, 'code'   # nobody gave the reading that it needs
        given = {k: r['holds'] for k, r in reads.items() if r['state'] == KNOWN and r.get('holds') is not None}
        missing = any(r['state'] in (OPEN, TO_READ) for r in reads.values())
        if reads and all(k in given or r['state'] == LEFT_OUT for k, r in reads.items()):
            said = by_results(condition, list(given), self.titles, given)
            return (KNOWN if said == 'yes' else LEFT_OUT), 'code'
        said = self.judged.get(number, 'unknown')
        return (KNOWN if said == 'yes' else OPEN if said == 'unknown' or missing else LEFT_OUT), 'model'

    def conditions_to_ask(self, number, code):
        """The later phases whose condition the call of this phase decides. A call asks for a condition when it holds a step the condition
        reads, or when no call held one yet. A step of a phase between the two that may be skipped does not stop the question: this can be
        the last call that runs. When that phase runs, its own call asks again, and the last reply counts."""
        out = []
        for n, _, _ in self.phases:
            reads = self.reads[n]
            if int(n) <= int(number) or not self.conditions[n]:
                continue
            phase_of = {k: k.split('.')[0] for k in reads}
            if any(int(p) > int(number) and not self.conditions[p] for p in phase_of.values()):
                continue   # that phase always runs, and its call decides
            if reads and all(k in code or self.rows.get(k, {}).get('by') == 'code' for k in reads):
                continue   # code decides it
            if number in phase_of.values() or n not in self.judged:
                out.append(n)
        return out

    def messages(self, phase, given, code, ask, judge, sure, question, case_text, retriever):
        """The one call of a phase: its text, its steps with the results of the code steps, and the metric files its steps name."""
        number, name, text = phase
        parts = [f'### {number}. {name}\n{text}'.strip() + ('\nThe condition of this phase holds: do not judge it again.' if self.conditions[number] else '')]
        parts += [f'{k} {self.titles[k]}\n' + (f'Do this step only when {condition_of(t)}.\n' if k in judge else '') + f'decided: {code[k]["result"]}'
                  if k in code else f'{k} {t}' + ('\nThe condition of this step holds: do not judge it again.' if k in sure else '') for k, t in given]
        for n in ask:
            later = [k for k in self.reads[n] if int(k.split('.')[0]) > int(number)]
            parts.append(f'Later: phase {n}. Its condition: {self.conditions[n]}.'
                         + (f' Judge it without {", ".join(self.titles[k] for k in later)}, which is not read yet.' if later else ''))
        ids = dict.fromkeys(i for k, t in given if k not in code for i in re.findall(r'`([^`\s]+)`', t)
                            if i in self.docs and self.docs[i].meta.get('retriever_guide') == 'metric-meaning')
        files = '\n\n'.join(reading_plan.sections_of(retriever, i, name, METRIC_TOKENS) for i in ids)
        rows = {i: self.cat.step_test(i) for i in dict.fromkeys(i for k, t in given if k not in code for i in ROW.findall(t))}
        limits = '\n'.join(f'{i}: {r["metric"]} {r["limit"]}' for i, r in rows.items() if r)
        wanted = [k for k, _ in given if k not in code or k in judge] + [f'phase {n}' for n in ask]
        user = ((f'Metric files the steps name:\n{files}\n\n' if files else '') + (f'Limits the steps name:\n{limits}\n\n' if limits else '') + f'Flow: {self.doc.title}\n\n' + '\n\n'.join(parts)
                + f'\n\nResults so far:\n{lines(self.rows.values()) or "none"}\n\nCase (how the question was read):\n{case_text}\n\n'
                + f'Question:\n{question}\n\nWrite the lines of: {", ".join(wanted)}.')
        return [{'role': 'system', 'content': DECIDE}, {'role': 'user', 'content': user}]

    def one_phase(self, phase, call):
        """The rows of a phase that runs. call(messages) -> the reply of the model."""
        steps = [(k, t) for k, t in self.steps if k.split('.')[0] == phase[0]]
        code, given, judge, sure = {}, [], [], set()   # judge: the code steps whose own condition the model decides; sure: the steps whose condition code found to hold
        for k, t in steps:
            up = flow_executor.parent_of(k)
            if up in self.rows and self.rows[up]['step'] not in dict(given):   # the step above it is closed by code
                self.row(k, self.rows[up]['state'], 'code', why='the step above it is not done')
                continue
            if up in code:
                holds, said = code[up]['holds'], None
                if holds is not None:
                    said = by_results(condition_of(t) or self.titles[up], [up], self.titles, {up: holds})
                if said != 'yes':
                    self.row(k, LEFT_OUT if said else OPEN, 'code', why='its condition does not hold' if said else 'its condition needs the step above it')
                    continue
                sure.add(k)
            decided = decide_by_code(self.entries.get(k) or {}, self.titles[k], self.case, self.cat)
            if decided:
                code[k] = decided
                if condition_of(t) and up not in code:
                    judge.append(k)
            given.append((k, t))
        said = {}
        if judge or any(k not in code for k, _ in given):
            ask = self.conditions_to_ask(phase[0], code)
            said = parse(call(phase, given, code, ask, judge, sure))
            self.judged.update({n: said.get(f'phase {n}', ('unknown',))[0] for n in ask})
        for k, t in given:
            up = self.rows.get(flow_executor.parent_of(k))
            above = up['state'] if up and up['state'] in (LEFT_OUT, OPEN) else KNOWN
            if k in code:
                d = code[k]
                state = _state((*said.get(k, ('unknown',))[:1], 'x', ''), above)[0] if k in judge else above
                r = self.row(k, d['state'] if state == KNOWN else state, 'code', row=d['row'], holds=d['holds'] if state == KNOWN else None)
                r.update(value=d['value'], result=d['result'])
                if r['holds'] and len(r['can_open']) == 1:
                    r['next_flow'] = r['can_open'][0]
                continue
            line = said.get(k) or ('unknown', '', '')
            if k in sure:
                line = ('yes', *line[1:])   # what code found stands, whatever the model says of the condition
            elif not condition_of(t) and (line[0] == 'unknown' or line[0] == 'no' and not LEAVES_OUT.search(phase[2])):
                line = ('yes', *line[1:])   # a step with no condition of its own is to do, unless the text of the phase leaves steps out
            state, reading = _state(line, above)
            if state == TO_READ and up and up['state'] == TO_READ and condition_of(t):
                state = OPEN   # its condition reads the step above it, and that reading is not given
            r = self.row(k, state, 'code' if above == LEFT_OUT else 'model', reading)
            flow = said.get(k, ('', '', ''))[2].strip('`[] ')
            if state == KNOWN and flow:   # only a flow that the step itself names
                r['next_flow'] = next((i for i in r['can_open'] if i == flow or i.endswith('/' + flow.rsplit('/', 1)[-1])), None)


def run(client, model, doc, question, case, case_text, retriever, docs, cat, trace, kw):
    """Go through the phases of a flow in order. kw: what every model call gets (provider_order). A later phase runs also when an earlier
    one lacks a reading, unless its condition needs that reading."""
    r, phases = _Run(doc, case, docs, cat), []

    def call(phase, given, code, ask, judge, sure):
        res = client.chat(model, r.messages(phase, given, code, ask, judge, sure, question, case_text, retriever), max_tokens=MAX_TOKENS, deterministic=True, **kw)
        answer_progress.step(trace, 'flow_phase', phase[0], (res.get('content') or '').strip().split('\n'), res)
        return res.get('content')
    for phase in r.phases:
        state, by = r.phase_state(phase[0])
        phases.append({'phase': phase[0], 'name': phase[1], 'condition': r.conditions[phase[0]] or None, 'by': by,
                       'state': {KNOWN: 'runs'}.get(state, state)})
        if state == KNOWN:
            answer_progress.flow_phase(int(phase[0]), len(r.phases), phase[1])   # a phase that does not run is passed over
            r.one_phase(phase, call)
            continue
        for k in r.titles:
            if k.split('.')[0] == phase[0]:
                r.row(k, state, 'code', why='its phase is left out' if state == LEFT_OUT else 'the condition of its phase needs a reading')
    out = {'flow': doc.id, 'phases': phases, 'steps': [{f: v for f, v in r.rows[k].items() if f != 'holds'} for k, _ in r.steps if k in r.rows]}
    answer_progress.step(trace, 'flow_executor', doc.id, out)
    return out


def question_for(doc, out, docs):
    """The one question to the user, or None. It is asked only when the user gave some readings, and one reading that is not given decides
    where to look: the condition of a phase reads it, or a catalog row compares it and the step says what follows ("If ..."). With more than
    one missing the answer gives the branches. A follow-up step inside a phase is no reason to ask: its two branches fit in the answer."""
    texts = dict(flow_executor.steps_of(doc))
    titles = {k: title_of(t) for k, t in texts.items()}
    entries = {str(e['step']): e for e in doc.meta.get('steps') or []}
    opens = {k for p in out['phases'] if p['condition'] for k in steps_read(p['condition'], titles)}

    def is_reading(k):   # a known bug or a log is nothing that the user can quote
        return entries[k].get('kind') in ('metric', 'setting') if k in entries else any(
            i in docs and docs[i].meta.get('retriever_guide') == 'metric-meaning' for i in re.findall(r'`([^`\s]+)`', texts[k]))
    missing = [r for r in out['steps'] if r['state'] == TO_READ and is_reading(r['step'])
               and (r['step'] in opens or r.get('row') and re.search(r'^\s*- If ', texts[r['step']], re.M))]
    if len(missing) != 1 or not any(r['state'] == KNOWN for r in out['steps']):
        return None
    step, name = missing[0]['step'], missing[0]['name']
    read = re.search(r'^\s*- Read ([^`\n]+?)\.(?:\s|$)', texts[step], re.M)   # the words of the flow for what to read
    return (f'CLARIFY:\n1. Can you read {read.group(1) if read else name} for the slow period, and give each value with its unit? '
            f'Say so if you cannot, because {name} decides where to look next.')


def lines(steps):
    """The steps as text for the model."""
    return '\n'.join(f"[{r['step']}] {r['name']}: {r['state']}" + ('' if r['state'] == LEFT_OUT else f"; {r['result']}")
                     + (f"; next flow: `{r['next_flow']}`" if r['next_flow'] else '') for r in steps)


def block(doc, out):
    """The text the answer is written from, in the user message below the computed facts."""
    parts = [f'Decided steps of the flow {doc.title} (`{doc.id}`):']
    for p in out['phases']:
        needs = f"; its condition: {p['condition']}" if p['condition'] else ''
        parts.append(f"[phase {p['phase']}] {p['name']}: {p['state']}{needs}")
        if p['state'] == 'runs':
            parts.append(lines(s for s in out['steps'] if s['step'].split('.')[0] == p['phase']))
    return '\n'.join(parts)
