#!/usr/bin/env python3
"""How far the links of the flow files reach, so the facts of ARCHITECTURE.md, section "Embedding Agent E2 in a larger system",
can be measured again (R-E2-042). Run: python3 project/tools/flow_closure.py [--table] [--commit REV | --root FOLDER]

A flow file is a knowledge file whose retriever_guide is health-check, troubleshooting or decision-tree. The numbers:
  - links, all four types (related, internal_derive, same_name, same_meaning): the files each flow reaches by following links
    from file to file, and the files all flows reach together;
  - mechanism links (internal_derive, same_name, same_meaning): the largest group of flows that reach exactly the same
    files, and how many flows reach at least one file of that block;
  - core files: the files that 10 or more flows reach through mechanism links, and the most flows that reach one file;
  - benchmark questions whose main file (knowledge_main) is a flow file;
  - flow files that name a threshold id, and flow files that name a metric key (the `key` of a row), of
    ai-knowledge/catalog/thresholds-*.yaml.
The tool reads files only: knowledge text, benchmark questions and the threshold catalog. --commit measures a past commit."""
import argparse
import collections
import glob
import os
import re
import subprocess
import sys
import tempfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
from knowledge_loader import split  # noqa: E402  (the parser the harness uses)

FLOW_KINDS = ('health-check', 'troubleshooting', 'decision-tree')
ALL_LINKS = ('related', 'internal_derive', 'same_name', 'same_meaning')
MECHANISM_LINKS = ('internal_derive', 'same_name', 'same_meaning')
CORE_FLOWS = 10


def read_tree(root):
    """({file id: (metadata, body)}, the threshold catalog rows, {question id: knowledge_main})."""
    kb = os.path.join(root, 'ai-knowledge')
    files = {}
    for path in sorted(glob.glob(os.path.join(kb, '**', '*.md'), recursive=True)):
        meta, body = split(path)
        if meta is not None:
            files[meta.get('id') or os.path.relpath(path, kb)[:-3].replace(os.sep, '/')] = (meta, body)
    ids, keys = set(), set()
    for path in glob.glob(os.path.join(kb, 'catalog', 'thresholds-*.yaml')):
        with open(path, encoding='utf-8') as f:
            data = yaml.safe_load(f) or {}
        for rows in data.values():
            for r in rows if isinstance(rows, list) else []:
                if isinstance(r, dict):
                    ids |= {str(r['id'])} if r.get('id') else set()
                    keys |= {str(r['key'])} if r.get('key') else set()
    questions = {}
    for path in glob.glob(os.path.join(root, 'benchmark', 'questions', '*', '*.md')) + glob.glob(os.path.join(root, 'benchmark', 'questions', '*.md')):
        with open(path, encoding='utf-8') as f:
            text = f.read()
        i = text.rfind('\n## Metadata')
        if i >= 0:
            meta = yaml.safe_load(text[i:].split('```yaml', 1)[-1].rsplit('```', 1)[0]) or {}
            questions[str(meta.get('id', path))] = str(meta.get('knowledge_main') or '')
    return files, ids, keys, questions


def closure(start, files, types):
    """The files reached from start by following links of the given types, start included."""
    seen, todo = {start}, [start]
    while todo:
        x = todo.pop()
        for t in types:
            for y in files[x][0].get(t) or []:
                if y in files and y not in seen:
                    seen.add(y)
                    todo.append(y)
    return seen


def measure(root):
    files, ids, keys, questions = read_tree(root)
    flows = sorted(i for i, (m, _) in files.items() if m.get('retriever_guide') in FLOW_KINDS)
    every = {f: closure(f, files, ALL_LINKS) for f in flows}
    mech = {f: closure(f, files, MECHANISM_LINKS) for f in flows}
    groups = collections.Counter(frozenset(v) for v in mech.values())
    block, block_flows = groups.most_common(1)[0]
    under = collections.Counter(y for v in mech.values() for y in v)

    def names(f, words):
        pattern = re.compile(r'(?<![\w.-])(' + '|'.join(re.escape(n) for n in sorted(words, key=len, reverse=True)) + r')(?![\w-])')
        return bool(words) and bool(pattern.search(files[f][1]))
    return {
        'knowledge files': len(files),
        'flow files': len(flows),
        'files each flow reaches, all links, fewest': min(len(v) for v in every.values()),
        'files each flow reaches, all links, most': max(len(v) for v in every.values()),
        'files all flows reach together, all links': len(set().union(*every.values())),
        'flows in the largest group with the same mechanism-link block': block_flows,
        'files in that block': len(block),
        'flows that reach at least one file of that block': sum(1 for v in mech.values() if v & block),
        f'core files under {CORE_FLOWS} or more flows, mechanism links': sum(1 for n in under.values() if n >= CORE_FLOWS),
        'most flows that reach one file, mechanism links': max(under.values()),
        'benchmark questions': len(questions),
        'benchmark questions with a flow file as main file': sum(1 for m in questions.values() if m in flows),
        'flow files that name a threshold id': sum(1 for f in flows if names(f, ids)),
        'flow files that name a metric key': sum(1 for f in flows if names(f, keys)),
    }


def table(result):
    """The measures as a Markdown table: the one place ARCHITECTURE.md holds them (R-E2-042)."""
    return '\n'.join(['| Measure | Count |', '|---|---|'] + [f'| {k} | {v} |' for k, v in result.items()]) + '\n'


def run_tool(commit=None):
    """The tool's output for a commit of this clone, or for the working tree when the commit is not in the clone (a shallow
    CI checkout); the knowledge files of the two are the same until a pull request changes them."""
    if commit and subprocess.run(['git', '-C', ROOT, 'cat-file', '-e', commit + '^{commit}'], capture_output=True).returncode == 0:
        out = subprocess.run([sys.executable, os.path.join(HERE, 'flow_closure.py'), '--table', '--commit', commit], capture_output=True, text=True)
        if out.returncode == 0:
            return out.stdout
    return table(measure(ROOT))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--root', default=ROOT, help='the folder to measure (default: this repository)')
    ap.add_argument('--commit', help='measure this commit of this repository')
    ap.add_argument('--table', action='store_true', help='print the Markdown table that ARCHITECTURE.md holds, in place of one line for each measure')
    a = ap.parse_args()
    if a.commit:
        with tempfile.TemporaryDirectory() as tmp:
            tar = subprocess.run(['git', '-C', ROOT, 'archive', a.commit, 'ai-knowledge', 'benchmark/questions'], capture_output=True)
            if tar.returncode:
                sys.exit(f'commit {a.commit} not found in this clone: {tar.stderr.decode().strip()}')
            subprocess.run(['tar', '-x', '-C', tmp], input=tar.stdout, check=True)
            result = measure(tmp)
    else:
        result = measure(a.root)
    if a.table:
        print(table(result), end='')
    else:
        for k, v in result.items():
            print(f'{k}: {v}')


if __name__ == '__main__':
    main()
