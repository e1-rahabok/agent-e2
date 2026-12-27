"""Does Agent E2 find which steps of a flow to do? (R-E2-085, T-E2-085b; R-E2-096, T-E2-096d in project/requirements/flow-structure.md)

    python3 benchmark/runner/flow_steps_check.py             # 80 made-up flows for each depth, the instruction and the executor; stops at US$1
    python3 benchmark/runner/flow_steps_check.py --settings none instruction   # the comparison of T-E2-085b
    python3 benchmark/runner/flow_steps_check.py --offline   # build the flows and print one: no model call

Inputs: harness/service_config.yaml (the model and its settings), the shipped prompts (harness/answer_prompts.py) and the shipped executor
(harness/flow_decisions.py). A made-up flow has 20 steps with invented names, so the model cannot know the answer from its training:
2 in phase 1, 16 in phase 2, 2 in phase 3. Phases 2 and 3 each start with a condition on a step of phase 1. The longest number has 3, 5
or 7 parts. Each follow-up states its condition as the real flows do. One step opens another flow. Some steps have `steps` data with a
catalog row, and a reading in percent that code compares; the others have none. The question gives a reading for every step, also for the
steps that the flow does not reach. Code works out which steps to do, and the reply is right only when it names exactly these.
Settings: none (the flow alone), instruction (the model writes its steps, R-E2-085), executor (code runs the phases, R-E2-096).
Output: one line for each setting and depth, and for the executor how often its decided steps were right. The exit code is 1 when a
setting gives fewer right answers than the one before it, and 9 when the spending limit stopped the check.
"""
import argparse
import json
import os
import random
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import yaml

HARNESS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'harness')
sys.path.insert(0, HARNESS)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import answer_prompts  # noqa: E402
import answer_writing  # noqa: E402
import flow_decisions  # noqa: E402
import knowledge_loader  # noqa: E402
import model_client  # noqa: E402
import spending_stop  # noqa: E402

DEPTHS = (3, 5, 7)
STEPS = 16          # of phase 2
OTHER = ('1.1', '1.2', '3.1', '3.2')
LIMIT = 80          # percent: the row of a step that code decides
MAX_COST_USD = 1    # T-E2-096d
SETTINGS = ('none', 'instruction', 'executor')
NEXT = 'made-up/next-flow'
WORDS = ('Amber Basil Cedar Delta Ember Fjord Grove Hazel Ivory Jade Karst Lotus Maple Nylon Ochre Pearl Quartz Raven Slate '
         'Topaz').split()
KINDS = ('Load', 'Queue', 'Wait', 'Limit', 'Drop', 'Share')


def parent(key):
    return key.rpartition('.')[0]


def numbers(rng, depth):
    """STEPS step numbers of phase 2, the longest with `depth` parts."""
    keys, children = [], {}

    def add(above):
        children[above] = children.get(above, 0) + 1
        keys.append(f'{above}.{children[above]}')
        return keys[-1]
    for _ in range(4):
        add('2')
    key = rng.choice(keys)
    while key.count('.') + 1 < depth:
        key = add(key)
    while len(keys) < STEPS:
        above = rng.choice([k for k in keys if k.count('.') + 1 < depth] + ['2'])
        if children.get(above, 0) < 4:
            add(above)
    return sorted(keys, key=lambda k: [int(n) for n in k.split('.')])


def made_up(depth, seed):
    """One made-up flow: {'text', 'question', 'todo', 'names', 'steps' (the `steps` data), 'metrics' (what the case holds for them)}.
    The same seed gives the same flow."""
    rng = random.Random(f'{depth}-{seed}')
    keys = [*OTHER[:2], *numbers(rng, depth), *OTHER[2:]]
    name = dict(zip(keys, (f'{w} {rng.choice(KINDS)}' for w in rng.sample(WORDS, len(keys)))))
    result = {k: 'busy' if rng.random() < 0.65 else 'free' for k in keys}
    needs = {k: None if '.' not in parent(k) else rng.choice(('busy', 'busy', 'free')) for k in keys}
    opens = {'2': ('1.1', rng.choice(('busy', 'busy', 'free'))), '3': ('1.2', rng.choice(('busy', 'free')))}   # the condition of each phase
    if rng.random() < 0.75:   # most flows reach phase 2, which holds the long numbers
        result['1.1'] = opens['2'][1]
    row = {k: rng.random() < 0.35 for k in keys}
    row[keys[2]], row[keys[3]] = True, False   # some steps have a row, and some have none
    percent = {k: rng.randint(LIMIT + 3, 99) if result[k] == 'busy' else rng.randint(5, LIMIT - 5) for k in keys if row[k]}
    hand_off = rng.choice(keys)
    runs = {p: p not in opens or result[opens[p][0]] == opens[p][1] for p in '123'}
    lines, todo, phase = [], set(), None
    for k in keys:
        if k[0] != phase:
            phase = k[0]
            when = f'only when {name[opens[phase][0]]} is {opens[phase][1]}' if phase in opens else 'in every case'
            lines += [f'### {phase}. {("Problem", "Cause", "Closing")[int(phase) - 1]}', f'Do this phase {when}. Do all its steps.', '']
        lines.append(f'{k} {name[k]} (HostSystem).')
        if needs[k]:
            lines.append(f'   - Do this step only when {name[parent(k)]} is {needs[k]}.')
        lines.append(f'   - Read {name[k]} of the host in the slow period'
                     + (f'. It is busy above {LIMIT}%, and free at or below {LIMIT}%.' if row[k] else ', and compare it with its row in the catalog.'))
        lines += [f'   - If {name[k]} is {needs[c]}, → step {c}.' for c in keys if parent(c) == k]
        lines += [f'   - If {name[k]} is busy, open the flow → `{NEXT}`.'] if k == hand_off else []
        lines.append('')
        if runs[phase] and (needs[k] is None or (parent(k) in todo and result[parent(k)] == needs[k])):
            todo.add(k)
    text = '## Checks\nThe steps of one level are independent: do them together.\n\n' + '\n'.join(lines)
    shown = rng.sample(keys, len(keys))
    question = ('The flow above is for this host. These are the readings of the slow period: '
                + '; '.join(f'{name[k]} {percent[k]}%' if row[k] else f'{name[k]} {result[k]}' for k in shown)
                + '. Which steps of the flow do I do on this host? End with the names of all the steps to do, on one last line that '
                  'starts with "STEPS:", comma separated.')
    return {'text': text, 'question': question, 'todo': {name[k] for k in todo}, 'names': set(name.values()),
            'steps': [{'step': k, 'kind': 'metric', 'test': name[k]} for k in keys if row[k]],
            'metrics': [{'name': name[k], 'object': 'ESXi', 'value': percent[k], 'unit': '%'} for k in shown if row[k]]}


def made_up_flow(depth, seed):
    """(the text of the flow, the question, the names of the steps to do, all the names)."""
    f = made_up(depth, seed)
    return f['text'], f['question'], f['todo'], f['names']


class MadeUpCatalog:
    """The rows of the made-up steps: every one is busy above LIMIT percent."""
    @staticmethod
    def step_test(test):
        return {'metric': test, 'key': None, 'object': 'HostSystem', 'unit': '%', 'limit': f'> {LIMIT} %', 'holds': lambda v: (v > LIMIT, 'busy' if v > LIMIT else 'free')}


def named_steps(reply, names):
    """The step names on the last STEPS line of the reply."""
    lines = re.findall(r'STEPS:\**\s*(.*)', reply)
    return {n for n in names if lines and n in lines[-1]}


def executor_block(client, cfg, flow):
    """(the text of the decided steps, the names of the steps that are not left out), from the shipped executor."""
    meta = {'retriever_guide': 'troubleshooting'}
    doc = knowledge_loader.Doc('made-up.md', {**meta, 'id': 'made-up/flow', 'steps': flow['steps']}, f'# Made up slow\n\n{flow["text"]}')
    docs = {doc.id: doc, NEXT: knowledge_loader.Doc('next.md', {**meta, 'id': NEXT}, '# Next flow\n\n## Checks\n1.1 Read.')}
    case = {'kind': 'troubleshooting', 'metrics': flow['metrics']}
    out = flow_decisions.run(client, cfg['model'], doc, flow['question'], case, json.dumps(case), None, docs, MadeUpCatalog, [], {})
    return flow_decisions.block(doc, out), {r['name'] for r in out['steps'] if r['state'] in (flow_decisions.KNOWN, flow_decisions.TO_READ)}


def right(client, cfg, setting, depth, seed):
    """(the reply names exactly the steps to do, the executor decided exactly these or None)."""
    flow = made_up(depth, seed)
    decided, steps = executor_block(client, cfg, flow) if setting == 'executor' else ('', None)
    order = {'none': '', 'instruction': answer_prompts.FLOW_STEPS, 'executor': answer_prompts.FLOW_DECIDED}[setting]
    request = (f'{decided}\n\n' if decided else '') + f'Knowledge base:\n{flow["text"]}\n\nQuestion:\n{flow["question"]}{order}'
    msgs = [{'role': 'system', 'content': answer_prompts.PROMPTS['open']['kb'] + answer_prompts.ANSWER_RULES + order}, {'role': 'user', 'content': request}]
    res = client.chat(cfg['model'], msgs, temperature=cfg.get('temperature'), max_tokens=cfg['max_tokens'])
    named = named_steps(answer_writing.without_steps(res, [], msgs).get('content') or '', flow['names'])
    return named == flow['todo'], None if steps is None else steps == flow['todo']


class Priced:
    """A model client that adds up the list price of its calls. prices: {model: {'input', 'output'}} in US$ for one token."""

    def __init__(self, inner, prices):
        self.inner, self.prices, self.cost, self.lock = inner, prices, 0.0, threading.Lock()

    def chat(self, model, *args, **kw):
        res = self.inner.chat(model, *args, **kw)
        p = self.prices.get(model) or {}
        with self.lock:
            self.cost += float(res.get('prompt_tokens') or 0) * float(p.get('input') or 0) + float(res.get('completion_tokens') or 0) * float(p.get('output') or 0)
        return res

    def __getattr__(self, name):
        return getattr(self.inner, name)


def priced(gateway, client, limit):
    """(the client with its cost, the spending stop of a run). gateway: the client that reads the prices and the balance."""
    prices = {m: v.get('pricing') or {} for m, v in gateway.models().items()}
    counted = Priced(client, prices)
    return counted, spending_stop.SpendingStop(limit, lambda: counted.cost, gateway.credits(), gateway.credits)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', default=os.path.join(HARNESS, 'service_config.yaml'))
    ap.add_argument('--flows', type=int, default=80, help='made-up flows for each depth')
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--settings', nargs='+', choices=SETTINGS, default=['instruction', 'executor'])
    ap.add_argument('--max-cost-usd', type=float, default=MAX_COST_USD, help='stop at this much spending')
    ap.add_argument('--offline', action='store_true', help='print one made-up flow and stop: no model call')
    a = ap.parse_args()
    if a.offline:
        flow = made_up(5, 0)
        print(f'{flow["text"]}\n{flow["question"]}\n\nTo do: {", ".join(sorted(flow["todo"]))}\nDecided by code: {", ".join(e["step"] for e in flow["steps"])}')
        return 0
    with open(a.config, encoding='utf-8') as f:
        cfg = yaml.safe_load(f)
    gateway = model_client.GatewayClient(cfg['gateway'])
    client, stop = priced(gateway, model_client.ParamClient(gateway, cfg.get('model_params') or {}, cfg.get('sampling')), a.max_cost_usd)
    jobs = [(setting, depth, seed) for seed in range(a.flows) for depth in DEPTHS for setting in a.settings]
    with ThreadPoolExecutor(a.workers) as pool:
        results = dict(zip(jobs, pool.map(lambda j: None if stop.reached() else right(client, cfg, *j), jobs)))
    whole = [(d, s) for d in DEPTHS for s in range(a.flows) if all(results[k, d, s] for k in a.settings)]   # a flow counts when every setting answered it
    total = []
    for setting in a.settings:
        n = {d: [results[setting, d, s] for e, s in whole if e == d] for d in DEPTHS}
        total.append(sum(r[0] for rows in n.values() for r in rows))
        print(f'{setting}: ' + ', '.join(f'{d} parts {sum(r[0] for r in rows)} of {len(rows)}' for d, rows in n.items()) + f', all {total[-1]} of {len(whole)}'
              + (f'; decided steps right {sum(r[1] for rows in n.values() for r in rows)}' if setting == 'executor' else ''))
    print(f'spent: US${stop.spent():.3f} of US${a.max_cost_usd:g}')
    if len(whole) < a.flows * len(DEPTHS):
        print('STOPPED at the spending limit')
        return 9
    return 1 if any(later < earlier for earlier, later in zip(total, total[1:])) else 0


if __name__ == '__main__':
    sys.exit(main())
