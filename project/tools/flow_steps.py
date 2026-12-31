"""The `steps` block of a flow file: the lint of R-E2-055, R-E2-056 and R-E2-057.

A flow file holds its steps as data in its Metadata, beside the Mermaid chart and the numbered steps the model reads. This check fails
when the three differ, when an entry lacks the fields of its kind, when a `test` names no catalog row, and when a hand-off names no
relationship of the pillar's Level 1 file. A flow with no `steps` block is not checked here yet (it is listed by `missing()`).

An entry:
    - step: 1                          # the number or letter of the numbered step
      kind: metric                     # metric, setting, event, log, alarm, known-bug, unknown, flow-phase, siblings or handoff
      object: VirtualMachine
      metric: CPU Ready                # kind fields: see KINDS
      test: flow-vm-vmotion-downtime   # a catalog row id, or <object>/<key> for a KPI row
      then: {high: 2, otherwise: 4}    # outcome: next step; `end` ends the flow
Any step may also carry `handoffs: [{flow: <flow id>, relationship: <relationship id>}]`; a step of kind `handoff` is one such record.
A hand-off between two flows of the same object type names no relationship; between two objects it must name one that runs from the
object of this flow to the object of the next flow.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pillar_map  # noqa: E402
import rules_check  # noqa: E402  (it puts harness/ on the path)
import flow_executor  # noqa: E402
import flow_numbers  # noqa: E402

# kind -> (required fields, groups of which one is required)
KINDS = {
    'metric': (('metric', 'test'), ()),
    'setting': (('object', 'path'), (('expected', 'compare'),)),
    'event': (('object', 'window'), (('event_type', 'search'),)),
    'log': (('file', 'object', 'keywords'), ()),
    'alarm': (('alarm', 'object'), ()),
    'known-bug': (('terms', 'source'), ()),
    'unknown': (('window', 'search'), ()),  # catch-all bugs, events, tasks and logs, presented to the VMware admin to interpret
    'flow-phase': (('flow', 'flow_phase'), ()),  # reads one phase of another flow and nothing else of it (R-E2-086)
    'siblings': (('object', 'counters', 'siblings', 'handoffs'), ()),  # "Am I alone?" of R-E2-103
    'handoff': (('flow',), ()),  # the relationship is checked with the hand-offs: it may be absent between two flows of one object
}
HAND_OFF_TEXT = re.compile(r'→[^→.;\n`]{0,30}?`([a-z0-9][a-z0-9/-]+)`')


def catalog_rows(catalog):
    """Ids a `test` may name: the `id` of a row, and `<object>/<key>` of a KPI row. catalog: {section: [rows]} merged over the files."""
    out = set()
    for rows in catalog:
        for r in rows:
            if isinstance(r, dict):
                if r.get('id'):
                    out.add(r['id'])
                if r.get('key') and r.get('object'):
                    out.add(f'{r["object"]}/{r["key"]}')
    return out


def handoff_records(entries):
    """[(step, flow, relationship)] of the entries: a step of kind handoff, and the `handoffs` list of any step."""
    out = []
    for e in entries:
        if e.get('kind') == 'handoff':
            out.append((str(e['step']), e.get('flow'), e.get('relationship')))
        for h in e.get('handoffs') or []:
            out.append((str(e['step']), h.get('flow'), h.get('relationship')))
    return out


def problems(flow_id, meta, steps_text, chart_edges, chart_boxes, ctx):
    """Messages for one flow. steps_text: [(key, text)] of the numbered steps; chart_edges and chart_boxes: from rules_check.chart_edges.
    ctx: {'flows': {id: meta}, 'level1': {pillar: meta}, 'rows': set, 'titles': set}."""
    entries = meta.get('steps')
    if entries is None:
        return ['a performance health check holds its steps as data: `steps` is missing (R-E2-086)'] if is_performance_health(flow_id) else []
    out = []
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        return ['`steps` must be a list of entries']
    text = {str(k).lower(): t for k, t in steps_text}
    dotted = flow_executor.is_dotted(steps_text)
    for e in entries:  # YAML reads 2.10 as the number 2.1
        out += [f'steps: put the dotted number {x} of step {e.get("step")} in quotes' for x in (e.get('step'), *(e.get('then') or {}).values()) if isinstance(x, float)]
    phases = {k.split('.')[0] for k in text} if dotted else set()
    keys = [str(e.get('step')).lower() for e in entries]
    for k in sorted({k for k in keys if keys.count(k) > 1}):
        out.append(f'steps: step {k} has two entries')
    for k in sorted(set(text) - set(keys)):
        out.append(f'steps: numbered step {k} has no entry in `steps` (a step code cannot run still has its kind)')
    for k in sorted(set(keys) - set(text)):
        out.append(f'steps: entry {k} has no numbered step {k}')
    edges = set()
    for e in entries:
        k = str(e.get('step')).lower()
        kind = e.get('kind')
        if kind not in KINDS:
            out.append(f'steps: step {k} has kind "{kind}"; use {", ".join(KINDS)}')
            continue
        need, groups = KINDS[kind]
        for f in need:
            if not e.get(f):
                out.append(f'steps: step {k} (kind {kind}) lacks {f}')
        for g in groups:
            if not any(e.get(f) for f in g):
                out.append(f'steps: step {k} (kind {kind}) needs one of {" or ".join(g)}')
        if kind == 'flow-phase':
            out += flow_phase_problems(k, e, text.get(k, ''), ctx)
        if kind == 'log' and e.get('unlikely') is not True:
            out.append(f'steps: step {k} (kind log) needs `unlikely: true`: a hit is unlikely and the step says so')
        if kind == 'metric':
            if e.get('metric') and k in text and e['metric'].lower() not in text[k].lower():
                out.append(f'steps: step {k} names metric "{e["metric"]}", which its numbered step does not name')
            if e.get('metric') and ctx['titles'] and e['metric'] not in ctx['titles']:
                out.append(f'steps: step {k}: "{e["metric"]}" is no metric file title')
            t = e.get('test')
            if t and not (isinstance(t, dict) and t.get('compare')) and t not in ctx['rows']:
                out.append(f'steps: step {k}: test "{t}" is no catalog row id (a number typed in the flow is not a test)')
        for key, tgt in (e.get('then') or {}).items():
            tgt = str(tgt).lower()
            if tgt == 'end':
                continue
            if tgt not in text and tgt not in phases:
                out.append(f'steps: step {k}, outcome "{key}" goes to step {tgt}, which does not exist')
            elif tgt != k:
                edges.add((k, tgt))
    chart_set = set(chart_edges)
    for a, b in sorted(edges - chart_set):
        out.append(f'steps: `then` of step {a} goes to step {b}, but the chart has no arrow {a} → {b}')
    for a, b in sorted(chart_set - edges):
        out.append(f'steps: the chart has the arrow {a} → {b}, but `then` of step {a} has no outcome to step {b}')
    text_edges = flow_numbers.text_edges(steps_text) if dotted else {(k.lower(), r.lower()) for k, t in steps_text for r in rules_check.STEP_BRANCH.findall(t) if r.lower() != k.lower()}
    for a, b in sorted(edges - text_edges):
        out.append(f'steps: `then` of step {a} goes to step {b}, but the numbered step {a} has no "→ step {b}"')
    for a, b in sorted(text_edges - edges):
        out.append(f'steps: the numbered step {a} says "→ step {b}", but `then` of step {a} has no outcome to step {b}')
    if is_performance_health(flow_id):
        out += health_problems(flow_id, meta, entries, dotted, ctx)
    else:
        out += phase_problems(flow_id, entries, dotted)
    out += vm_slow_entry_problems(flow_id, entries, dotted)
    out += handoff_problems(flow_id, meta, entries, steps_text, ctx)
    return out


PHASES = ('entry', 'problem', 'cause', 'closing')
VM_SLOW = 'vsphere/object-types/vm/vm-slow'  # R-E2-066: the Guest OS step in its entry phase, three closing steps


HEALTH_SUFFIX = '-performance-health-check'
HEALTH_PHASES = {  # R-E2-086: the phases of a performance health check, in order, and the kinds of step each one takes
    'rule-out': ('alarm', 'metric', 'flow-phase'),
    'early-sign': ('metric', 'setting'),
    'setting': ('setting',),
    'change': ('event', 'log', 'known-bug'),
}


def is_performance_health(flow_id):
    return flow_id.endswith(HEALTH_SUFFIX)


def slow_flow_of(flow_id, flows):
    """The slow flow of the object of a performance health check: vm-performance-health-check -> vm-slow. None when there is none."""
    name = flow_id.rsplit('/', 1)[-1][:-len(HEALTH_SUFFIX)] + '-slow'
    return next((f for f in sorted(flows) if f.rsplit('/', 1)[-1] == name and '/technology/' not in f), None)


def flow_phase_problems(k, entry, text, ctx):
    """T-E2-086b: a step that reads one phase of another flow names a flow and a phase that exist, and its text names the flow."""
    flow, phase = entry.get('flow'), str(entry.get('flow_phase'))
    if not flow or not entry.get('flow_phase'):
        return []  # KINDS reports the missing field
    if flow not in ctx['flows']:
        return [f'steps: step {k} reads a phase of {flow}, which is no flow']
    out = []
    known = ctx.get('phases', {}).get(flow) or []
    if phase not in known:
        out.append(f'steps: step {k} reads phase "{phase}" of {flow}, which has {", ".join(known) or "no phases"}')
    if f'`{flow}`' not in text:
        out.append(f'steps: step {k} reads a phase of {flow}, which its numbered step does not name')
    return out


def health_problems(flow_id, meta, entries, dotted, ctx):
    """R-E2-086, T-E2-086a: the shape of a performance health check. Phase 1 rules out a problem: the active alerts first, and the first
    phase of each technology flow that the slow flow opens. Each of its steps leads to the slow flow of the object and to nothing else.
    Phases 2 to 4 read the early signs, the settings, then the tasks and events, the logs and the known bugs, and lead to no other flow."""
    out, names = [], list(HEALTH_PHASES)
    if not dotted:
        out.append('steps: a performance health check has the dotted form (R-E2-081)')
    wrong = [e for e in entries if e.get('phase') not in HEALTH_PHASES]
    if wrong:
        return out + [f'steps: step {e.get("step")} has phase "{e.get("phase")}"; use {", ".join(names)}' for e in wrong]
    for number, name in enumerate(names, 1):
        numbers = {str(e.get('step')).split('.')[0] for e in entries if e['phase'] == name}
        if numbers != {str(number)}:
            out.append(f'steps: phase {number} of a performance health check is "{name}"; ' + (f'its steps stand in phase {", ".join(sorted(numbers))}' if numbers else 'it has no step'))
    rank = [names.index(e['phase']) for e in entries]
    if rank != sorted(rank):
        out.append(f'steps: the phases must run {", then ".join(names)}')
    if entries[0].get('kind') != 'alarm':
        out.append('steps: the first step reads the active alerts: phase rule-out, kind alarm')
    for e in entries:
        if e.get('kind') not in HEALTH_PHASES[e['phase']]:
            out.append(f'steps: step {e["step"]} is in phase {e["phase"]}, so its kind is {" or ".join(HEALTH_PHASES[e["phase"]])}, not {e.get("kind")}')
    if entries[-1].get('kind') != 'known-bug':
        out.append('steps: the last step is the known-bug search')
    last = [e.get('kind') for e in entries if e['phase'] == 'change']
    order = list(HEALTH_PHASES['change'])
    searches = [str(e.get('search')) for e in entries if e['phase'] == 'change' and e.get('kind') == 'event']
    if [sum(s.startswith(f'vCenter {what}') for s in searches) for what in ('tasks', 'events')] != [1, 1]:
        out.append('steps: the last phase has one step for the vCenter tasks and one for the vCenter events (kind event, `search` starts with those words)')
    if 'log' not in last:
        out.append('steps: the last phase has no step for the logs (kind log)')
    if all(k in order for k in last) and last != sorted(last, key=order.index):
        out.append('steps: the last phase reads the tasks and events, then the logs, then the known bugs')
    slow = slow_flow_of(flow_id, ctx['flows'])
    if not slow:
        return out + ['steps: the object of this performance health check has no slow flow']
    for e in entries:
        opened = {f for _, f, _ in handoff_records([e])}
        if e['phase'] == 'rule-out':
            if opened != {slow}:
                out.append(f'steps: step {e["step"]} opens {", ".join(sorted(map(str, opened))) or "no flow"}; a step that rules out a problem opens {slow} and no other flow')
        elif opened:
            out.append(f'steps: step {e["step"]} opens {", ".join(sorted(map(str, opened)))}; only the steps that rule out a problem open a flow')
    first = [e for e in entries if e.get('kind') == 'flow-phase']
    for e in first:
        if not str(e.get('flow_phase')).startswith('1. '):
            out.append(f'steps: step {e["step"]} reads phase "{e.get("flow_phase")}"; ruling out a problem reads the first phase only')
    opens = {f for _, f, _ in handoff_records(ctx['flows'][slow].get('steps') or []) if str(f).startswith('vsphere/technology/')}
    for f in sorted(opens - {e.get('flow') for e in first}):
        out.append(f'steps: {slow} opens {f}, and no step of phase 1 reads its first phase')
    for a, b, there in ((flow_id, slow, meta), (slow, flow_id, ctx['flows'][slow])):
        if b not in (there.get('related') or []):
            out.append(f'the metadata of {a} does not name {b} in `related`')
    return out


def without_health_check(flows):
    """R-E2-088: the slow flows of an object that have no performance health check. flows: {id: meta}."""
    slow = [f for f in flows if f.endswith('-slow') and '/technology/' not in f and flows[f].get('retriever_guide') == 'troubleshooting']
    have = {slow_flow_of(f, flows) for f in flows if is_performance_health(f)}
    return sorted(set(slow) - have)


def targets(entry):
    return {str(t).lower() for t in (entry.get('then') or {}).values()}


def phase_problems(flow_id, entries, dotted=False):
    """R-E2-060: the step order of a Level 2 flow (project/knowledge-rules/flow-standard.md) as data. A flow whose entries carry `phase` is
    checked; any entry with it makes it required on all. Order: entry, problem, cause, closing. Step 1 is the active alerts, the only entry
    step, and leads to every problem step. A problem step is a metric, or a hand-off to the Level 3 flow of one technology (R-E2-061); all
    lead to one next step. The closing steps end with a log step and then a known-bug step; the others are events.
    In the dotted form (R-E2-081) the box of a phase shows what runs together, so no arrow from the alerts or to one next step is needed,
    and the steps of one phase number carry one phase name.
    VM slow (R-E2-066) has the Guest OS step in its entry phase and closes with three steps, after its known events and tasks."""
    if not any('phase' in e for e in entries):
        return []
    out = []
    for e in entries:
        if e.get('phase') not in PHASES:
            out.append(f'steps: step {e.get("step")} has phase "{e.get("phase")}"; use {", ".join(PHASES)}')
    if out:
        return out
    vm_slow = flow_id == VM_SLOW
    rank = [PHASES.index(e['phase']) for e in entries]
    if rank != sorted(rank):
        out.append('steps: the phases must run entry, then problem, then cause, then closing')
    entry, problem, closing = ([e for e in entries if e['phase'] == p] for p in ('entry', 'problem', 'closing'))
    if entries[0]['phase'] != 'entry' or entries[0].get('kind') != 'alarm':
        out.append('steps: step 1 reads the active alerts: phase entry, kind alarm')
    entry_kinds = ('alarm', 'handoff') if vm_slow else ('alarm',)
    for e in entry:
        if e.get('kind') not in entry_kinds:
            out.append(f'steps: step {e["step"]} is in the entry phase, so its kind is {" or ".join(entry_kinds)}, not {e.get("kind")}')
    if not vm_slow and len(entry) > 1:
        out.append('steps: the entry phase holds one step, the active alerts')
    problem_kinds = ('metric', 'handoff')
    for e in problem:
        if e.get('kind') not in problem_kinds:
            out.append(f'steps: step {e["step"]} is in the problem phase, so its kind is {" or ".join(problem_kinds)}, not {e.get("kind")}')
    if not problem:
        out.append('steps: a flow has problem steps after the active alerts')
    if dotted:
        for n in sorted({str(e['step']).split('.')[0] for e in entries}, key=int):
            names = {e['phase'] for e in entries if str(e['step']).split('.')[0] == n}
            if len(names) > 1 and names != {'cause', 'closing'}:  # the last section holds the known events (cause), then the closing steps (R-E2-105)
                out.append(f'steps: the steps of phase {n} carry two phase names: {", ".join(sorted(names))}')
    if not dotted and len({tuple(sorted(targets(e))) for e in problem}) > 1:
        out.append('steps: the problem steps are one parallel group, so every one of them leads to the same next step')
    parallel = {str(e['step']).lower() for e in problem}
    if entry and not dotted and not vm_slow and targets(entry[0]) != parallel:
        out.append('steps: the active alerts lead to every problem step and to no other step')
    if vm_slow:
        # The known first, each in its own step (bugs, logs, events and tasks), then one step for the unknown, which the admin reads.
        if [e.get('kind') for e in closing] != ['known-bug', 'log', 'unknown']:
            out.append('steps: VM slow ends with three closing steps: the known bugs, the known logs, then the unknown (kind unknown); its known events and tasks are the cause step before them')
    elif len(closing) < 3:
        out.append('steps: a flow ends with three closing steps: catch-all events and tasks, the object log, then known bugs')
    else:
        if closing[-1].get('kind') != 'known-bug':
            out.append(f'steps: the last step ({closing[-1]["step"]}) is the known-bug search')
        if closing[-2].get('kind') != 'log':
            out.append(f'steps: the step before the last ({closing[-2]["step"]}) is the log search')
        for e in closing[:-2]:
            if e.get('kind') != 'event':
                out.append(f'steps: closing step {e["step"]} is a catch-all event and task search (kind event)')
    return out


GUEST_OS_FLOWS = {'guest-os/system/troubleshooting/ms-windows-slow', 'guest-os/system/troubleshooting/linux-os-slow'}


def vm_slow_entry_problems(flow_id, entries, dotted=False):
    """R-E2-066, T-E2-066c: the Guest OS is a separate realm, so its step in VM slow opens the Windows and the Linux flow and leads to no
    other step. VM Performance (%) is a metric step of section 3. The chart and the numbered steps are compared with
    `then` in problems(), so an arrow drawn there and not in the data fails as well."""
    if flow_id != VM_SLOW:
        return []
    out = []
    entry = [e for e in entries if e.get('phase') == 'entry']
    guest = [e for e in entry if e.get('kind') == 'handoff']
    if len(guest) != 1:
        out.append(f'steps: VM slow has one Guest OS step in its entry phase, not {len(guest)}')
    for e in guest:
        for t in sorted(targets(e) - {'end'}):
            out.append(f'steps: the Guest OS step {e["step"]} leads to step {t}; the Guest OS is a separate realm, so it opens only the Windows and Linux flows')
        opened = {f for _, f, _ in handoff_records([e])}
        if opened != GUEST_OS_FLOWS:
            out.append(f'steps: the Guest OS step {e["step"]} opens {", ".join(sorted(map(str, opened)))}; it opens the Windows and the Linux flow and no other')
    if not [e for e in entries if e.get('phase') == 'problem' and e.get('kind') == 'metric']:
        out.append('steps: VM slow has VM Performance (%) as a metric step of its problem phase (section 3)')
    return out


def vm_slow_chart_problems(flow_id, entries, chart):
    """R-E2-066, T-E2-066c: in the chart of VM slow, the box of the Guest OS step has two arrows out, to the box that opens the Windows flow
    and to the box that opens the Linux flow. problems() compares only arrows between steps, so it does not see these two."""
    if flow_id != VM_SLOW or not isinstance(entries, list):
        return []
    guest = {str(e.get('step')).lower() for e in entries if isinstance(e, dict) and e.get('phase') == 'entry' and e.get('kind') == 'handoff'}
    key, succ = rules_check.chart_graph(chart)
    if any('.' in k for k in guest):  # the dotted form (R-E2-081)
        import flow_numbers
        drawn = flow_numbers.Chart(chart)
        key, succ = drawn.key, {a: {y for x, _, _, y in drawn.arrows if x == a} for a, _, _, _ in drawn.arrows}
    opens = dict(re.findall(r'^\s*click\s+(\w+)\s+"[^"]*/ai-knowledge/([^"]+)\.md"', chart, re.M))
    out = []
    for k in sorted(guest):
        reached = [b for box, step in key.items() if step == k for b in succ.get(box, ())]
        flows = {opens.get(b) for b in reached}
        for f in sorted(GUEST_OS_FLOWS - flows):
            out.append(f'the chart has no arrow from the Guest OS step {k} to the box that opens {f}')
        for b in sorted(b for b in reached if opens.get(b) not in GUEST_OS_FLOWS):
            out.append(f'the chart has an arrow from the Guest OS step {k} to the box {b}; the step opens only the Windows and Linux flows')
        if len(reached) > len(GUEST_OS_FLOWS):
            out.append(f'the Guest OS step {k} has {len(reached)} arrows out in the chart; it has two, to Windows and to Linux')
    return out


NOT_AGAIN = 'If the VM slow flow opened this flow, do not open it again'


def guest_os_reopen_problems(flow_id, steps_text):
    """R-E2-066, T-E2-066c: a step of the Windows or the Linux flow that opens VM slow says not to open it again when VM slow opened this
    flow; without it a model goes round the two flows."""
    if flow_id not in GUEST_OS_FLOWS:
        return []
    return [f'step {k} opens the VM slow flow without the line "{NOT_AGAIN}"' for k, t in steps_text
            if VM_SLOW in HAND_OFF_TEXT.findall(t) and NOT_AGAIN not in t]


def handoff_problems(flow_id, meta, entries, steps_text, ctx):
    out = []
    recs = handoff_records(entries)
    in_text = {(k.lower(), x) for k, t in steps_text for x in HAND_OFF_TEXT.findall(t) if x in ctx['flows'] and x != flow_id}
    named = {(k.lower(), f) for k, f, _ in recs}
    for k, x in sorted(in_text - named):
        out.append(f'steps: step {k} hands off to {x} in its text, but `steps` has no hand-off record for it')
    for k, x in sorted(named - in_text):
        out.append(f'steps: step {k} has a hand-off record to {x}, but its numbered step has no "→ `{x}`"')
    pillars = meta.get('pillar') or []
    mine = set(meta.get('object') or [])
    for k, flow, rel in recs:
        k = k.lower()
        if flow not in ctx['flows']:
            out.append(f'steps: step {k} hands off to {flow}, which is no flow')
            continue
        theirs = set(ctx['flows'][flow].get('object') or [])
        objects = flow_numbers.object_of(flow_id), flow_numbers.object_of(flow)   # what the two flows are about, from their ids
        same = objects[0] == objects[1] if all(objects) else bool(mine) and mine == theirs
        if rel and all(objects) and rel != '-'.join(objects):
            out.append(f'steps: the hand-off of step {k} to {flow} names {rel}: ' + ('two flows of one object need no relationship' if same
                       else f'the relationship runs from the object of this flow to the object of the next one, {"-".join(objects)}'))
        if not rel:
            if not same:
                out.append(f'steps: the hand-off of step {k} to {flow} names no relationship (T-E2-057a): the two flows are about different objects')
            continue
        found = None
        for p in pillars:
            rels = pillar_map.relationships(ctx['level1'].get(p) or {})
            if rel in rels:
                found = (p, rels[rel], {n['id']: n for n in (ctx['level1'][p].get('nodes') or [])})
                break
        if not found:
            out.append(f'steps: the hand-off of step {k} names relationship {rel}, which the Level 1 file of {", ".join(pillars) or "no pillar"} does not list')
            continue
        _, r, nodes = found
        for end, objs, what, verb in (('from', mine, 'this flow', 'starts at'), ('to', theirs, flow, 'ends at')):
            typ = (nodes.get(r[end]) or {}).get('type')
            if typ and objs and typ not in objs:
                out.append(f'steps: relationship {rel} {verb} {typ}, but the object of {what} is {", ".join(sorted(objs))}')
    return out


# R-E2-105: the sections of a Level 2 flow, in one order, with the names that the chart and the headings of the text carry.
SECTIONS = ('Alerts', 'Guest OS', 'Performance (%)', 'Metrics', 'Scope', 'Configuration', 'Events, logs and known bugs')
LEVEL_2_OBJECTS = ('vm', 'esxi', 'cluster', 'rp', 'ds', 'pg', 'dvs', 'folder')
NO_SCOPE = ('vm', 'dvs')   # the technology flows of a VM ask "Am I alone?"; a distributed switch is no child in the table of R-E2-103
NO_CONFIGURATION = ('folder',)
NO_PERFORMANCE = ('rp', 'ds', 'pg', 'dvs')   # a resource pool, a datastore, a port group and a distributed switch have no performance score
NO_METRICS = ('folder',)   # its member sub-metrics are the follow-up of its Performance (%) step


def is_level_2(flow_id):
    return flow_id.startswith('vsphere/object-types/') and flow_id.endswith('-slow') and flow_numbers.object_of(flow_id) in LEVEL_2_OBJECTS


def section_problems(flow_id, phases):
    """R-E2-105, T-E2-105a: the sections of a Level 2 flow. phases: [(number, name, text)] of its headings. The names are those of SECTIONS,
    in that order, with numbers that run on with no gap, and a section that has no step for the object is left out: Guest OS is the VM's,
    Scope is every object's but a VM's and a distributed switch's, Configuration every object's but a VM folder's, Metrics every
    object's but a VM folder's, and Performance (%) every object's but a resource pool's, a datastore's, a port group's and a distributed switch's. The Alerts and the Events, logs and known bugs sections are every object's."""
    if not is_level_2(flow_id):
        return []
    obj = flow_numbers.object_of(flow_id)
    names = [n for _, n, _ in phases]
    out = [f'section {num} is named "{n}": the names are {", ".join(SECTIONS)} (R-E2-105)' for num, n, _ in phases if n not in SECTIONS]
    known = [n for n in names if n in SECTIONS]
    if [SECTIONS.index(n) for n in known] != sorted(SECTIONS.index(n) for n in set(known)) or len(set(known)) != len(known):
        out.append(f'the sections run in the order {", ".join(SECTIONS)}, each once (R-E2-105)')
    if [num for num, _, _ in phases] != [str(i) for i in range(1, len(phases) + 1)]:
        out.append(f'the section numbers {", ".join(num for num, _, _ in phases)} run 1 to {len(phases)} with no gap (R-E2-105)')
    for name, wanted in (('Alerts', True), ('Performance (%)', obj not in NO_PERFORMANCE), ('Events, logs and known bugs', True), ('Guest OS', obj == 'vm'),
                         ('Scope', obj not in NO_SCOPE), ('Configuration', obj not in NO_CONFIGURATION), ('Metrics', obj not in NO_METRICS)):
        if wanted and name not in names:
            out.append(f'a flow of this object has a section "{name}" (R-E2-105)')
        elif not wanted and name in names:
            out.append(f'a flow of this object has no section "{name}" (R-E2-105)')
    return out
