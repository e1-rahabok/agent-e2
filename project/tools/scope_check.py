"""Lint of ai-knowledge/catalog/scope.yaml (R-E2-041): one entry for every flow file, and every name an entry gives exists.

problems(scope, flows, ids, kb) returns a list of messages; empty means the file passes.
  scope: the parsed file; flows: {flow id: kind}; ids: set of knowledge file ids; kb: the ai-knowledge folder."""
import glob
import os

LISTS = ('answered_with_flow', 'answered_from_knowledge', 'thin', 'outside_scope')
REQUIRED = {
    'answered_with_flow': ('id', 'question', 'object', 'kind', 'flow', 'entered_from', 'hands_off_to', 'examples'),
    'answered_from_knowledge': ('id', 'question', 'examples'),
    'thin': ('id', 'what', 'holds', 'source'),
    'outside_scope': ('id', 'what', 'examples', 'source', 'answer'),
}

ROADMAP_VALUE = 'after release 1.0'  # the one value of an outside_scope entry's roadmap field (R-E2-041)
LISTS_MAY_BE_EMPTY = ('entered_from', 'hands_off_to')  # a flow nothing hands off to or from writes []


def _names(entry, key):
    v = entry.get(key) or []
    return v if isinstance(v, list) else [v]


def problems(scope, flows, ids, kb):
    out = []
    if not isinstance(scope, dict):
        return ['scope.yaml: the file must hold four lists: ' + ', '.join(LISTS)]
    for name in sorted(set(scope) - set(LISTS)):
        out.append(f'scope.yaml: unknown list {name}')
    seen = {}
    for name in LISTS:
        entries = scope.get(name)
        if not isinstance(entries, list):
            out.append(f'scope.yaml: list {name} is missing')
            continue
        for n, e in enumerate(entries, 1):
            if not isinstance(e, dict):
                out.append(f'scope.yaml: {name} entry {n} is not a mapping')
                continue
            who = f'{name} entry {e.get("id", n)}'
            for k in REQUIRED[name]:
                if k in LISTS_MAY_BE_EMPTY and k in e and isinstance(e[k], list):
                    continue
                if not e.get(k):
                    out.append(f'scope.yaml: {who} has no {k}')
            if e.get('id'):
                if e['id'] in seen:
                    out.append(f'scope.yaml: id {e["id"]} is in {seen[e["id"]]} and {name}')
                seen[e['id']] = name
            if name == 'outside_scope' and 'roadmap' in e and e['roadmap'] != ROADMAP_VALUE:
                out.append(f'scope.yaml: {who} has roadmap {e["roadmap"]!r}; the only value is {ROADMAP_VALUE!r}')
            if name == 'answered_from_knowledge' and not (e.get('folders') or e.get('files')):
                out.append(f'scope.yaml: {who} names no folders or files')
            for f in _names(e, 'folders'):
                if not os.path.isdir(os.path.join(kb, f)):
                    out.append(f'scope.yaml: {who} names folder {f}, which does not exist')
            for f in _names(e, 'files'):
                if not (f in ids or glob.glob(os.path.join(kb, f + '.md'))):
                    out.append(f'scope.yaml: {who} names file {f}, which does not exist')
            if name == 'answered_with_flow' and e.get('flow'):
                if e['flow'] not in flows:
                    out.append(f'scope.yaml: {who} names flow {e["flow"]}, which does not exist')
                elif e.get('kind') and e['kind'] != flows[e['flow']]:
                    out.append(f'scope.yaml: {who} has kind {e["kind"]}, and its flow file is {flows[e["flow"]]}')
    entries = [e for e in scope.get('answered_with_flow') or [] if isinstance(e, dict)]
    for flow in sorted(flows):
        n = sum(1 for e in entries if e.get('flow') == flow)
        if n == 0:
            out.append(f'scope.yaml: flow file {flow} has no entry')
        elif n > 1:
            out.append(f'scope.yaml: flow file {flow} has {n} entries; it needs exactly one')
    for e in entries:
        for k in ('entered_from', 'hands_off_to'):
            for r in _names(e, k):
                if seen.get(r) != 'answered_with_flow':
                    out.append(f'scope.yaml: entry {e.get("id")} {k} names {r}, which is not a flow entry')
    return out


def check_file(path, docs, kb):
    """docs: {id: Doc} from the knowledge loader. Reads path, returns problems."""
    import yaml
    import flow_executor
    flows = {i: docs[i].meta.get('retriever_guide') for i in flow_executor.flow_ids(docs)}
    with open(path, encoding='utf-8') as f:
        scope = yaml.safe_load(f)
    return problems(scope, flows, set(docs), kb)
