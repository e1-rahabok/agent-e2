"""Stage 1, understand: the model reads the question (and its images) into a case, a fixed JSON shape.

Inputs: the question text (the caller's answer rules already removed), its images, the model client and the config.
Outputs: the case, a dict with kind, objects, metrics (name, object, value, unit, interval, tool), vcpus, symptom, premise,
claims, missing and images, plus `code_objects` (the objects the code finds in the text). Code keeps only what resolves; the
code-only reading of reading_plan.py always runs, so a reply that is not JSON leaves a usable case.
The model is asked at temperature 0, so the same question is read the same way every time.
"""
import json
import re

import answer_progress
import chat_messages
import reading_plan

KINDS = ('how-it-works', 'metric-meaning', 'term-meaning', 'what-to-set', 'health-check', 'troubleshooting', 'decision-tree')

UNDERSTAND = (
    'Read the question below into a JSON object. Do not answer it. Copy names exactly as the question writes them.\n'
    'Fields:\n'
    f'- "kind": one of {", ".join(KINDS)}.\n'
    '- "objects": object types named or implied: VM, ESXi host, cluster, datastore, resource pool, Guest OS.\n'
    '- "metrics": a list of {"name", "object", "value", "unit", "interval", "tool"}: every metric, counter, chart label or '
    'esxtop field in the question or the images. value as a number or null; interval as written ("real-time", "20 seconds", '
    '"past day") or null; tool: vCenter, esxtop, VCF Operations, Windows, Linux or null.\n'
    '- "vcpus": the VM\'s vCPU count as a number, or null.\n'
    '- "symptom": what the user observes, or null.\n'
    '- "premise": a belief the question takes for granted that may be wrong, or null.\n'
    '- "claims": the separate things the question asks to decide, one short line each.\n'
    '- "missing": facts the question does not give that the answer depends on (object, interval, vCPU count, version).\n'
    '- "images": per image, {"tool", "object", "shows"}: what the screen is and the values it shows.\n'
    'Reply with the JSON object only.')


def parse_case(text):
    """The first JSON object in a reply, as a dict with the expected fields; {} when there is none."""
    m = re.search(r'\{.*\}', text or '', re.S)
    if not m:
        return {}
    try:
        raw = json.loads(m.group(0))
    except json.JSONDecodeError:
        return {}
    if not isinstance(raw, dict):
        return {}
    case = {k: raw.get(k) for k in ('kind', 'objects', 'metrics', 'vcpus', 'symptom', 'premise', 'claims', 'missing', 'images')}
    if case['kind'] not in KINDS:
        case['kind'] = None
    for k in ('objects', 'metrics', 'claims', 'missing', 'images'):
        v = case[k]
        case[k] = [x for x in v if x] if isinstance(v, list) else []
    case['metrics'] = [m for m in case['metrics'] if isinstance(m, dict) and m.get('name')]
    case['vcpus'] = case['vcpus'] if isinstance(case['vcpus'], (int, float)) and case['vcpus'] > 0 else None
    return case


def understand(client, model, question, images, cfg, trace, kw):
    """Stage 1: the model's case. A reply that is not JSON leaves an empty case: the code-only reading of reading_plan.py
    runs in every case, so the plan never depends on this call. Asked at temperature 0 (deterministic), so the same
    question is read the same way every time."""
    case = {}
    if cfg.get('case_model', True):
        res = client.chat(model, [{'role': 'system', 'content': UNDERSTAND}, chat_messages.user_message(f'Question:\n{question}', images)],
                          max_tokens=cfg.get('case_max_tokens', 1200), deterministic=True, provider_order=kw['provider_order'])
        case = parse_case(res.get('content'))
        answer_progress.step(trace, 'understand', '', {k: v for k, v in case.items() if v} or 'unreadable: code-only case', res)
    case = case or {k: [] for k in ('objects', 'metrics', 'claims', 'missing', 'images')}
    case['code_objects'] = sorted(reading_plan.objects_in(question))
    return case
