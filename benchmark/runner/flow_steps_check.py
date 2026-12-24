"""Does Agent E2 find which steps of a flow to do? (R-E2-085, T-E2-085b in project/requirements/flow-structure.md)

    python3 benchmark/runner/flow_steps_check.py             # 80 made-up flows for each depth, instruction off and on; about US$0.20
    python3 benchmark/runner/flow_steps_check.py --offline   # build the flows and print one: no model call

Inputs: harness/service_config.yaml (the model and its settings) and the shipped prompts (harness/answer_prompts.py). A made-up
flow has 16 steps with invented names, so the model cannot know the answer from its training. Its longest number has 3, 5 or 7
parts. Each follow-up states its condition as the real flows do. The question gives a reading for every step, also for the steps
that the flow does not reach. Code works out which steps to do, and the reply is right only when it names exactly these.
Output: one line for each setting and depth; the exit code is 1 when the instruction gives fewer right answers than no
instruction.
"""
import argparse
import os
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import yaml

HARNESS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'harness')
sys.path.insert(0, HARNESS)
import answer_prompts  # noqa: E402
import answer_writing  # noqa: E402
import model_client  # noqa: E402

DEPTHS = (3, 5, 7)
STEPS = 16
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


def made_up_flow(depth, seed):
    """(the text of the flow, the question, the names of the steps to do, all the names). The same seed gives the same flow."""
    rng = random.Random(f'{depth}-{seed}')
    keys = numbers(rng, depth)
    name = dict(zip(keys, (f'{w} {rng.choice(KINDS)}' for w in rng.sample(WORDS, STEPS))))
    result = {k: 'busy' if rng.random() < 0.65 else 'free' for k in keys}
    needs = {k: None if parent(k) == '2' else rng.choice(('busy', 'busy', 'free')) for k in keys}
    lines, todo = [], set()
    for k in keys:
        lines.append(f'{k} {name[k]} (HostSystem).')
        if needs[k]:
            lines.append(f'   - Do this step only when {name[parent(k)]} is {needs[k]}.')
        lines.append(f'   - Read {name[k]} of the host in the slow period, and compare it with its row in the catalog.')
        lines += [f'   - If {name[k]} is {needs[c]}, → step {c}.' for c in keys if parent(c) == k] + ['']
        if needs[k] is None or (parent(k) in todo and result[parent(k)] == needs[k]):
            todo.add(k)
    text = ('## Checks\nThe steps of one level are independent: do them together.\n\n### 2. Cause\nDo this phase in every case.\n\n'
            + '\n'.join(lines))
    shown = rng.sample(keys, len(keys))
    question = ('The flow above is for this host. These are the readings of the slow period: '
                + '; '.join(f'{name[k]} {result[k]}' for k in shown)
                + '. Which steps of the flow do I do on this host? End with the names of all the steps to do, on one last line that '
                  'starts with "STEPS:", comma separated.')
    return text, question, {name[k] for k in todo}, set(name.values())


def named_steps(reply, names):
    """The step names on the last STEPS line of the reply."""
    lines = re.findall(r'STEPS:\**\s*(.*)', reply)
    return {n for n in names if lines and n in lines[-1]}


def right(client, cfg, on, depth, seed):
    text, question, todo, names = made_up_flow(depth, seed)
    system = answer_prompts.PROMPTS['open']['kb'] + answer_prompts.ANSWER_RULES + (answer_prompts.FLOW_STEPS if on else '')
    request = f'Knowledge base:\n{text}\n\nQuestion:\n{question}' + (answer_prompts.FLOW_STEPS if on else '')
    msgs = [{'role': 'system', 'content': system}, {'role': 'user', 'content': request}]
    res = client.chat(cfg['model'], msgs, temperature=cfg.get('temperature'), max_tokens=cfg['max_tokens'])
    return named_steps(answer_writing.without_steps(res, [], msgs).get('content') or '', names) == todo


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', default=os.path.join(HARNESS, 'service_config.yaml'))
    ap.add_argument('--flows', type=int, default=80, help='made-up flows for each depth')
    ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--offline', action='store_true', help='print one made-up flow and stop: no model call')
    a = ap.parse_args()
    if a.offline:
        text, question, todo, _ = made_up_flow(5, 0)
        print(f'{text}\n{question}\n\nTo do: {", ".join(sorted(todo))}')
        return 0
    with open(a.config, encoding='utf-8') as f:
        cfg = yaml.safe_load(f)
    client = model_client.ParamClient(model_client.GatewayClient(cfg['gateway']), cfg.get('model_params') or {}, cfg.get('sampling'))
    jobs = [(on, depth, seed) for on in (False, True) for depth in DEPTHS for seed in range(a.flows)]
    with ThreadPoolExecutor(a.workers) as pool:
        ok = dict(zip(jobs, pool.map(lambda j: right(client, cfg, *j), jobs)))
    total = {}
    for on in (False, True):
        got = {d: sum(ok[on, d, s] for s in range(a.flows)) for d in DEPTHS}
        total[on] = sum(got.values())
        print(f'instruction {"on " if on else "off"}: ' + ', '.join(f'{d} parts {n} of {a.flows}' for d, n in got.items())
              + f', all {total[on]} of {a.flows * len(DEPTHS)}')
    return 1 if total[True] < total[False] else 0


if __name__ == '__main__':
    sys.exit(main())
