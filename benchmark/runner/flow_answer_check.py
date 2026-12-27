"""What does the flow executor cost, and does it keep the answers right? (R-E2-096, T-E2-096e in project/requirements/flow-structure.md)

    python3 benchmark/runner/flow_answer_check.py --check     # the questions are complete: no model call
    python3 benchmark/runner/flow_answer_check.py             # 14 questions, executor on and off, 3 answers each; stops at US$5
    python3 benchmark/runner/flow_answer_check.py --only ds   # the questions whose id starts with this

Inputs: flow_answer_check.yaml (the questions with their keys), harness/service_config.yaml (the shipped service) and the grader of the
answer set (answer_grader.py, free-text-rubric.md). The two settings run side by side, so a slow gateway slows both. When Agent E2 asks
the user for a reading, the scripted reply follows and the time of both answers counts.
A question that scores lower with the executor is answered again, up to 10 times each way, before it counts.
Output: a line for each question, then for each setting the median time of an answer, the median and the longest number of model calls, and
the mean credit; and the report benchmark/results/flow-answer-check-<date>/report.md with every answer. Exit code: 1 when the credit
is lower with the executor or its median time is above --max-ratio or --max-seconds, 9 when the spending limit stopped the check.
"""
import argparse
import copy
import datetime
import os
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(HERE, '..', '..', 'harness')
sys.path.insert(0, HERE)
sys.path.insert(0, HARNESS)
import answer_grader  # noqa: E402
import flow_steps_check  # noqa: E402

SET_FILE = os.path.join(HERE, 'flow_answer_check.yaml')
RUNS, MORE_RUNS = 3, 10
MAX_COST_USD = 5
MAX_RATIO = 1.5
GROUPS = {'vm-cpu-slow': 4, 'steps-data': 4}   # at least this many questions
NEEDED = ('id', 'group', 'reads', 'question', 'key_points', 'likely_wrong', 'knowledge')


def load(path=SET_FILE):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)['questions']


def problems(questions, docs):
    """What is missing in the set: T-E2-096e names the size of each group, and every key names files that exist."""
    out = [f'{q.get("id")}: no {k}' for q in questions for k in NEEDED if not q.get(k)]
    out += [f'{q["id"]}: {i} is no knowledge file' for q in questions for i in [q.get('reads'), *(q.get('knowledge') or [])] if i not in docs]
    out += [f'{q["id"]}: {q["reads"]} has no `steps` data' for q in questions
            if q.get('group') == 'steps-data' and q.get('reads') in docs and not docs[q['reads']].meta.get('steps')]
    out += [f'{g}: fewer than {n} questions' for g, n in GROUPS.items() if sum(q.get('group') == g for q in questions) < n]
    if sum(bool(q.get('code')) for q in questions) < 4:
        out.append('fewer than 4 questions with a value that code compares')
    if len(questions) < 12 or len({q['id'] for q in questions}) < len(questions):
        out.append('fewer than 12 questions, or an id used twice')
    return out


def one(service, grader, q, rubric):
    """One graded answer: its credit (0 to 1), seconds, model calls, the flow that the plan chose, and its text."""
    calls, flows, asked = [], [], []

    class Counted:
        def answer(self, body):
            out = service.answer(body)
            calls.append((out.get('usage') or {}).get('model_calls', 0))
            asked.append(out.get('type') == 'clarify')
            trace = service.traces.get(out.get('trace_id')) or {}
            flows.extend(i for s in trace.get('steps') or [] if s['action'] == 'plan' for i in (s['output'].get('flow') or []))
            return out
    a = answer_grader.answer_question(Counted(), q, 1)
    g = answer_grader.grade(grader, q, a['content'], rubric, exchange=a['exchange'])
    return {'id': q['id'], 'credit': g['score'] / 3, 'seconds': a['elapsed_s'], 'calls': sum(calls), 'asked': any(asked),
            'right_flow': q['reads'] in flows, 'answer': a['content'], 'exchange': a['exchange'], 'reason': g['reason'], 'missed': g['missed']}


def figures(rows):
    """The figures of one setting. The mean credit weighs every question the same, also one that was answered more often."""
    by_id = {}
    for r in rows:
        by_id.setdefault(r['id'], []).append(r['credit'])
    return {'answers': len(rows), 'median_seconds': round(statistics.median(r['seconds'] for r in rows), 1), 'max_seconds': round(max(r['seconds'] for r in rows), 1),
            'median_calls': statistics.median(r['calls'] for r in rows), 'max_calls': max(r['calls'] for r in rows),
            'credit': round(statistics.mean(statistics.mean(c) for c in by_id.values()), 3)}


def lower(rows):
    """The ids of the questions whose mean credit is lower with the executor. rows: {True: [...], False: [...]}."""
    def mean(on, i):
        return statistics.mean(r['credit'] for r in rows[on] if r['id'] == i)
    return [i for i in dict.fromkeys(r['id'] for r in rows[True]) if mean(True, i) < mean(False, i) - 1e-9]


def verdict(on, off, max_ratio=MAX_RATIO, max_seconds=None):
    """The limits that the executor misses."""
    out = []
    if on['credit'] < off['credit']:
        out.append(f'credit {on["credit"]} is lower than {off["credit"]}')
    if max_seconds is not None and on['median_seconds'] > max_seconds:
        out.append(f'median time {on["median_seconds"]} s is above {max_seconds} s')
    if max_seconds is None and on['median_seconds'] > max_ratio * off['median_seconds']:
        out.append(f'median time {on["median_seconds"]} s is above {max_ratio} times {off["median_seconds"]} s')
    return out


def report(rows, sums, missed, spent):
    out = [f'# Flow answer check, {datetime.date.today().isoformat()}', '', f'- Result: {"FAIL: " + "; ".join(missed) if missed else "PASS"}', f'- Spent: US${spent:.2f}', '',
           '| Executor | Answers | Median seconds | Longest | Median model calls | Most calls | Credit |', '|---|---|---|---|---|---|---|']
    out += [f'| {"on" if on else "off"} | ' + ' | '.join(str(sums[on][k]) for k in ('answers', 'median_seconds', 'max_seconds', 'median_calls', 'max_calls', 'credit')) + ' |' for on in (True, False)]
    for on in (True, False):
        out += ['', f'## Answers with the executor {"on" if on else "off"}', '']
        for r in rows[on]:
            out += [f'### {r["id"]}, credit {r["credit"]:.2f}, {r["seconds"]:.1f} s, {r["calls"]} calls', '', f'Grader: {r["reason"]} Missed: {r["missed"] or "-"}', '']
            out += [f'Asked: {t}' for t in r['exchange']] + ([''] if r['exchange'] else []) + [r['answer'].strip(), '']
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--config', default=os.path.join(HARNESS, 'service_config.yaml'))
    ap.add_argument('--runs', type=int, default=RUNS)
    ap.add_argument('--only', help='only the questions whose id starts with this')
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--max-cost-usd', type=float, default=MAX_COST_USD, help='stop at this much spending')
    ap.add_argument('--max-ratio', type=float, default=MAX_RATIO, help='the median time with the executor, at most this many times the time without it')
    ap.add_argument('--max-seconds', type=float, help='a limit on the median time in seconds, in place of --max-ratio')
    ap.add_argument('--check', action='store_true', help='check the questions and stop: no model call')
    a = ap.parse_args()
    import answer_service
    import knowledge_loader
    from model_client import GatewayClient
    questions = [q for q in load() if not a.only or q['id'].startswith(a.only)]
    if not a.only:
        found = problems(questions, knowledge_loader.load()[0])
        print(f'{len(questions)} questions, {len(found)} problems', *found, sep='\n')
        if found or a.check:
            return 1 if found else 0
    with open(a.config, encoding='utf-8') as f:
        cfg = yaml.safe_load(f)
    gateway, rubric, services = GatewayClient(cfg['gateway']), answer_grader.rubric(), {}
    grader, stop = flow_steps_check.priced(gateway, gateway, a.max_cost_usd)
    for on in (True, False):
        services[on] = answer_service.Service({**copy.deepcopy(cfg), 'flow_executor': on})
        services[on]._client = flow_steps_check.Priced(services[on]._client, grader.prices)
    stop.list_price = lambda: grader.cost + sum(s._client.cost for s in services.values())
    rows = {True: [], False: []}

    def answer(jobs):
        with ThreadPoolExecutor(a.workers) as pool:
            done = pool.map(lambda j: None if stop.reached() else one(services[j[0]], grader, j[1], rubric), jobs)
            for (on, _), r in zip(jobs, done):
                if r:
                    rows[on].append(r)
        return len(jobs)
    answer([(on, q) for _ in range(a.runs) for q in questions for on in (True, False)])
    again = lower(rows) if a.runs < MORE_RUNS and not stop.reached() else []
    if again:
        print('scored lower with the executor, answered again:', ', '.join(again))
        answer([(on, q) for _ in range(MORE_RUNS - a.runs) for q in questions if q['id'] in again for on in (True, False)])
    for q in questions:
        own = {on: [r for r in rows[on] if r['id'] == q['id']] for on in rows}
        if all(own.values()):
            print(f'{q["id"]}: ' + '; '.join(f'{"on" if on else "off"} credit {statistics.mean(r["credit"] for r in own[on]):.2f}, {statistics.median(r["seconds"] for r in own[on]):.1f} s, '
                  f'{statistics.median(r["calls"] for r in own[on]):g} calls' for on in (True, False))
                  + ('' if all(r['right_flow'] for on in own for r in own[on]) else f'; another flow in {sum(not r["right_flow"] for on in own for r in own[on])} answers')
                  + (f'; asked {sum(r["asked"] for r in own[True])} on, {sum(r["asked"] for r in own[False])} off' if any(r['asked'] for on in own for r in own[on]) else ''))
    print(f'spent: US${stop.spent():.3f} of US${a.max_cost_usd:g}')
    if stop.reached() or not all(rows.values()):
        print('STOPPED at the spending limit')
        return 9
    sums = {on: figures(rows[on]) for on in rows}
    missed = verdict(sums[True], sums[False], a.max_ratio, a.max_seconds)
    folder = os.path.join(answer_grader.RESULTS_DIR, f'flow-answer-check-{datetime.date.today().isoformat()}')
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, 'report.md'), 'w', encoding='utf-8') as f:
        f.write(report(rows, sums, missed, stop.spent()))
    for on in (True, False):
        print(f'executor {"on " if on else "off"}:', ', '.join(f'{k} {v}' for k, v in sums[on].items()))
    print('ratio of the median times:', round(sums[True]['median_seconds'] / sums[False]['median_seconds'], 2))
    for m in missed:
        print('MISSED:', m)
    return 1 if missed else 0


if __name__ == '__main__':
    sys.exit(main())
