#!/usr/bin/env python3
"""The performance flow files, in the batches of their conversion to the flow sections (R-E2-094).

A performance flow file is a knowledge file whose `retriever_guide` is troubleshooting, health-check or decision-tree and whose
`pillar` holds performance. The list comes from the metadata, so a new or moved flow is in it with no change here. The batch
comes from the folder: a technology folder (cpu, memory, storage, network) is its own batch, and every other flow is in objects.

A file is pending while it still has `## Order rationale` or `## Interpretation`. Its size is the text the model reads (the body
without the chart and the metadata), counted as the reading plan counts it.

    python3 project/tools/flow_files.py                              # every file: batch, state, size
    python3 project/tools/flow_files.py --batch memory --commit REV  # one batch, with the size at REV next to today's
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import knowledge_loader  # noqa: E402
from reading_plan import _tok  # noqa: E402  (the count the reading budget uses)

FLOW_KINDS = ('troubleshooting', 'health-check', 'decision-tree')
BATCHES = ('cpu', 'memory', 'storage', 'network', 'objects')
REMOVED = ('Order rationale', 'Interpretation')


def is_flow(doc):
    return any(k in FLOW_KINDS for k in doc.tags('retriever_guide')) and 'performance' in doc.tags('pillar')


def batch_of(doc_id):
    m = re.match(r'(?:vsphere/technology|guest-os)/([^/]+)/', doc_id)
    return m.group(1) if m and m.group(1) in BATCHES else 'objects'


def pending(doc):
    return any(heading in REMOVED for heading, _ in doc.sections)


def flows(docs):
    """The performance flow files, by batch and then by id."""
    return sorted((d for d in docs.values() if is_flow(d)), key=lambda d: (BATCHES.index(batch_of(d.id)), d.id))


def size_at(rev, doc):
    """The size of the file at a commit, or None when it was not there under this path."""
    path = os.path.relpath(doc.path, ROOT).replace(os.sep, '/')
    r = subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:{path}'], capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        return None
    return _tok(knowledge_loader.Doc(doc.path, doc.meta, r.stdout.split('\n## Metadata')[0]).body)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--batch', choices=BATCHES)
    ap.add_argument('--commit', metavar='REV', help='also print the size of each file at this commit')
    a = ap.parse_args()
    if a.commit and subprocess.run(['git', '-C', ROOT, 'rev-parse', '-q', '--verify', a.commit + '^{commit}'], capture_output=True).returncode:
        sys.exit(f'no commit {a.commit} in this clone')
    rows = [d for d in flows(knowledge_loader.load()[0]) if a.batch in (None, batch_of(d.id))]
    print('| File | Batch | State | Tokens |' + (f' Tokens at {a.commit} |' if a.commit else ''))
    print('|---|---|---|---|' + ('---|' if a.commit else ''))
    for d in rows:
        before = f' {size_at(a.commit, d) or "-"} |' if a.commit else ''
        print(f'| {d.id} | {batch_of(d.id)} | {"pending" if pending(d) else "converted"} | {_tok(d.body)} |{before}')
    print(f'\n{len(rows)} files, {sum(pending(d) for d in rows)} pending')


if __name__ == '__main__':
    main()
