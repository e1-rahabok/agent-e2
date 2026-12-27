"""Metric catalog: ai-knowledge/catalog/*.yaml plus knowledge-file metadata, compiled to SQLite.

Exact lookups that do not depend on retrieval luck: unit, rollup and statistics level of a vCenter counter,
the esxtop field behind a name, thresholds with their source, and how managed objects relate.

Tables:
  counters    vCenter chart counters (ai-knowledge/catalog/vcenter-counters.yaml)
  api_counters  counters as the vCenter API returns them, with API units (ai-knowledge/catalog/vcenter-api-counters.yaml)
  esxtop      esxtop panel fields (ai-knowledge/catalog/esxtop-fields.yaml)
  thresholds  one-value tests, labelled by use: decision, rule (thresholds-capacity.yaml); score change (thresholds-performance.yaml,
              change); flow, with its step (thresholds-performance.yaml, flow)
  symptoms, alerts, alert_symptoms   alert definitions: one test per symptom, alerts combine them (thresholds-alerts.yaml)
  sizing      sizing ranges, two-sided with grey for wastage (thresholds-capacity.yaml, sizing)
  limits      five limits of every scored line, the one copy: sub-metrics of the performance KPIs (thresholds-performance.yaml,
              kpi), of Cluster Consumption (thresholds-capacity.yaml, model) and of Cluster Risk (thresholds-risk.yaml, model),
              and the limits of the Cluster Consumption and Cluster Risk scores (section score). Format: thresholds-performance.yaml,
              meta, limits_fields
  metrics     one row per knowledge metric file, from its metadata
  objects, relations   object model (ai-knowledge/catalog/objects.yaml)
"""
import json
import operator
import os
import re
import sqlite3
import threading
from collections import deque

import yaml

import arithmetic_calculator
from knowledge_loader import ROOT, KNOWLEDGE_DIR

CATALOG_DIR = os.path.join(ROOT, KNOWLEDGE_DIR, 'catalog')
ROLLUPS = ('average', 'summation', 'latest', 'maximum', 'minimum', 'none')
OBJECT_ALIASES = {
    'vm': 'VirtualMachine', 'virtual machine': 'VirtualMachine', 'virtualmachine': 'VirtualMachine',
    'host': 'HostSystem', 'esxi': 'HostSystem', 'esx': 'HostSystem', 'hostsystem': 'HostSystem',
    'cluster': 'ClusterComputeResource', 'clustercomputeresource': 'ClusterComputeResource',
    'datastore': 'Datastore', 'datastore cluster': 'StoragePod', 'storagepod': 'StoragePod',
    'resource pool': 'ResourcePool', 'resourcepool': 'ResourcePool', 'datacenter': 'Datacenter', 'data center': 'Datacenter',
}
BAND_HEAD = re.compile(r'^\|(.+)\|\s*Green\s*\|\s*Yellow\s*\|\s*Orange\s*\|\s*Red\s*\|\s*$')


def load_yaml(name):
    return yaml.safe_load(open(os.path.join(CATALOG_DIR, name)))


def norm_object(value):
    if not value:
        return None
    return OBJECT_ALIASES.get(value.strip().lower(), value.strip())


def bands_from_docs(docs):
    """Colour band tables (Green | Yellow | Orange | Red) in knowledge files, one row per metric."""
    out = []
    for d in docs.values():
        lines = d.body.split('\n')
        for i, line in enumerate(lines):
            m = BAND_HEAD.match(line.strip())
            if not m:
                continue
            lead = [c.strip() for c in m.group(1).split('|')]
            mcol = next((n for n, c in enumerate(lead) if c.lower() == 'metric'), len(lead) - 1)
            for row in lines[i + 2:]:
                if not row.strip().startswith('|'):
                    break
                cells = [c.strip() for c in row.strip().strip('|').split('|')]
                if len(cells) != len(lead) + 4:
                    continue
                out.append({'kb': d.id, 'group': ' / '.join(c for n, c in enumerate(cells[:len(lead)]) if n != mcol),
                            'metric': cells[mcol], 'green': cells[-4], 'yellow': cells[-3], 'orange': cells[-2], 'red': cells[-1],
                            'object': ', '.join(d.meta.get('object') or []), 'source': (d.meta.get('source') or {}).get('document', '')})
    return out


class Catalog:
    def __init__(self, docs):
        self.docs = docs
        self.lock = threading.Lock()
        self.db = sqlite3.connect(':memory:', check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self._build()

    # ---------- build ----------
    def _build(self):
        c = self.db
        c.executescript('''
          CREATE TABLE api_counters (counter TEXT, name TEXT, object TEXT, rollup TEXT, stat_type TEXT, unit TEXT, level INT,
                                     summary TEXT, kb TEXT);
          CREATE TABLE counters (counter TEXT, name TEXT, grp TEXT, object TEXT, shows TEXT, chart TEXT, label TEXT, unit TEXT,
                                 stat_type TEXT, rollup TEXT, level INT, minmax_level INT, description TEXT, page INT, kb TEXT);
          CREATE TABLE esxtop (panel TEXT, field TEXT, key TEXT, description TEXT, page INT);
          CREATE TABLE thresholds (id TEXT, use TEXT, criticality TEXT, class TEXT, pillar TEXT, metric TEXT, object TEXT, layer TEXT,
                                   instance TEXT, interval TEXT, operator TEXT, value REAL, value_high REAL, unit TEXT,
                                   condition TEXT, meaning TEXT, source TEXT, kb TEXT, step);
          CREATE TABLE sizing (kb TEXT, grp TEXT, metric TEXT, object TEXT, grey TEXT, green TEXT, yellow TEXT, orange TEXT, red TEXT, source TEXT, pillar TEXT, interval TEXT);
          CREATE TABLE metrics (id TEXT, title TEXT, object TEXT, layer TEXT, technology TEXT, metric_class TEXT, instance TEXT,
                                same_name TEXT, same_meaning TEXT, status TEXT);
          CREATE TABLE objects (type TEXT, role TEXT, layer TEXT, supplies TEXT, charts INT, note TEXT, kb TEXT);
          CREATE TABLE relations (src TEXT, dst TEXT, kind TEXT, cardinality TEXT);
          CREATE TABLE limits (object TEXT, metric TEXT, grp TEXT, direction TEXT, m5 TEXT, s20 TEXT, s2 TEXT, excluded INT, src TEXT, section TEXT, key TEXT);
          CREATE TABLE formulas (formula TEXT, source TEXT);
          CREATE TABLE symptoms (id TEXT, object TEXT, layer TEXT, metric TEXT, interval TEXT, operator TEXT, value REAL, unit TEXT,
                                 role TEXT, source TEXT, kb TEXT, test TEXT);
          CREATE TABLE alerts (id TEXT, name TEXT, criticality TEXT, pillar TEXT, object TEXT, wait INT, rule TEXT, source TEXT, kb TEXT);
          CREATE TABLE alert_symptoms (alert TEXT, symptom TEXT);
        ''')
        for r in load_yaml('vcenter-api-counters.yaml')['rows']:
            c.execute('INSERT INTO api_counters VALUES (?,?,?,?,?,?,?,?,?)',
                      (r['counter'], r['counter'].split('.', 1)[1], r['object'], r['rollup'], r['stat_type'], r['unit'],
                       r['level'], r.get('summary', ''), r.get('kb')))
        cv = load_yaml('vcenter-counters.yaml')
        for r in cv['rows']:
            grp, _, name = r['counter'].rpartition('.') if r['counter'].count('.') == 1 else (r['counter'].split('.')[0], '', '.'.join(r['counter'].split('.')[1:]))
            if '.' not in r['counter']:
                grp, name = '', r['counter']
            c.execute('INSERT INTO counters VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                      (r['counter'], name, grp, r['object'], r.get('shows'), r['chart'], r['label'], r['unit'], r['stat_type'],
                       r['rollup'], r['level'], r.get('minmax_level'), r.get('description', ''), r.get('page'), r.get('kb')))
        doc = cv['meta']['source']['document']
        es = load_yaml('esxtop-fields.yaml')
        for r in es['rows']:
            c.execute('INSERT INTO esxtop VALUES (?,?,?,?,?)', (r['panel'], r['field'], _esx_key(r['field']), r['description'], r.get('page')))
        for f in es.get('formulas') or []:
            c.execute('INSERT INTO formulas VALUES (?,?)', (f['formula'], f'esxtop {f["panel"]} panel, {doc}, p. {f["page"]}'))
        # Threshold files are split by use: the section name is the use (one place; no use field on the rows).
        perf, cap, al, risk = (load_yaml(f'thresholds-{n}.yaml') for n in ('performance', 'capacity', 'alerts', 'risk'))
        # A flow test is the number one step of a flow file compares with; kb is the flow file, step its numbered step.
        # The column step has no type: SQLite would turn the dotted step '2.10' into the number 2.1 (R-E2-083).
        tests = [(cap, 'decisions', 'capacity'), (cap, 'rules', 'capacity'), (perf, 'change', 'performance'), (perf, 'flow', 'performance')]
        for data, section, pillar in tests:
            use = {'decisions': 'decision', 'rules': 'rule'}.get(section, section)
            for r in data.get(section) or []:
                c.execute('INSERT INTO thresholds VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                          (r['id'], use, r.get('criticality'), r.get('class'), r.get('pillar') or pillar, r['metric'], r.get('object'),
                           r.get('layer'), r.get('instance'), r.get('interval'), r['operator'], r['value'], r.get('value_high'),
                           r.get('unit'), r.get('condition'), r.get('meaning'), r['source'], r['kb'], r.get('step')))
        for r in cap.get('sizing') or []:
            b = r['bands']
            c.execute('INSERT INTO sizing VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                      (r['kb'], r.get('group') or '', r['metric'], r.get('object') or '', b.get('grey'), b['green'], b['yellow'],
                       b['orange'], b['red'], r['source'], 'capacity', r.get('interval')))
        # Alerts: a symptom is one test, written once; an alert definition combines symptoms (all or any, on itself or its children).
        tests_by_id = {}
        for s in al.get('symptoms') or []:
            tests_by_id[s['id']] = _test(s)
            c.execute('INSERT INTO symptoms VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                      (s['id'], _objs(s['object']), s.get('layer'), s['metric'], s.get('interval'), s['operator'], s['value'],
                       s.get('unit'), s.get('role', 'issue'), s['source'], s['kb'], tests_by_id[s['id']]))
        for a in al.get('alerts') or []:
            parts = []
            for st in a['sets']:
                where = '' if st['relation'] == 'self' else f"on its {st['object']} children, {st['population']} of them: "
                parts.append(where + f"{st['match']} of: " + '; '.join(tests_by_id[x] for x in st['symptoms']))
                for x in st['symptoms']:
                    c.execute('INSERT INTO alert_symptoms VALUES (?,?)', (a['id'], x))
            rule = f" {a['match'].upper()} ".join(parts)
            c.execute('INSERT INTO alerts VALUES (?,?,?,?,?,?,?,?,?)', (a['id'], a['name'], a['criticality'], a['pillar'], _objs(a['object']),
                      a['wait_cycles'], rule, a['source'], a['kb']))
        # Five limits per scored line, the one place: no knowledge file repeats them. One format in three files.
        for data, section in ((perf, 'kpi'), (cap, 'model'), (cap, 'score'), (risk, 'model'), (risk, 'score')):
            for lv in data.get(section) or []:
                c.execute('INSERT INTO limits VALUES (?,?,?,?,?,?,?,?,?,?,?)', (lv['object'], lv['metric'], lv.get('group'), lv['direction'],
                          *(None if lv.get(k) is None else '/'.join(str(x) for x in lv[k]) for k in ('5m', '20s', '2s')),
                          int(bool(lv.get('excluded_when_green'))), lv['kb'], section, lv.get('key')))
        for d in self.docs.values():
            if d.meta.get('retriever_guide') != 'metric-meaning' or '/tools/' in d.id:  # metric files, KPIs and models
                continue
            m = d.meta
            c.execute('INSERT INTO metrics VALUES (?,?,?,?,?,?,?,?,?,?)',
                      (d.id, d.title, ', '.join(m.get('object') or []), ', '.join(m.get('layer') or []), ', '.join(m.get('technology') or []),
                       m.get('metric_class') or '', ', '.join(m.get('instance') or []), ', '.join(m.get('same_name') or []),
                       ', '.join(m.get('same_meaning') or []), d.status))
        ob = load_yaml('objects.yaml')
        self.layers = ob['layers']
        for o in ob['objects']:
            c.execute('INSERT INTO objects VALUES (?,?,?,?,?,?,?)',
                      (o['type'], o['role'], o.get('layer'), ', '.join(o.get('supplies') or []), int(bool(o.get('charts'))),
                       o.get('note', ''), ', '.join(o.get('kb') or [])))
        for r in ob['relations']:
            c.execute('INSERT INTO relations VALUES (?,?,?,?)', (r['from'], r['to'], r['kind'], r['cardinality']))
        c.commit()

    def _q(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    # ---------- lookups ----------
    def lookup(self, name, object=None, limit=8):
        """Find a metric by vCenter counter (cpu.ready.summation), chart label (Ready), esxtop field (%RDY, DAVG)
        or knowledge-file title. Returns counters, esxtop fields, metric files and thresholds, best first."""
        q = (name or '').strip()
        obj = norm_object(object)
        key = q.lower()
        parts = key.split('.')
        if len(parts) > 1 and parts[-1] in ROLLUPS:
            key = '.'.join(parts[:-1])
        words = [w for w in re.findall(r'[a-z0-9%]+', key) if len(w) > 1 or w == '%']
        counters = []
        for r in self._q('SELECT * FROM counters' + (' WHERE object = ?' if obj else ''), (obj,) if obj else ()):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            s = _score(key, words, exact=[r['counter'].lower(), r['name'].lower(), r['label'].lower()],
                       text=f"{r['counter']} {r['label']} {r['chart']}".lower(), desc=r['description'].lower())
            if s:
                counters.append((s, r))
        api = []
        for r in self._q('SELECT * FROM api_counters' + (' WHERE object = ?' if obj else ''), (obj,) if obj else ()):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            s = _score(key, words, exact=[r['counter'].lower(), r['name'].lower()], text=r['counter'].lower(), desc=r['summary'].lower())
            if s:
                api.append((s, r))
        esx = []
        ek = _esx_key(q)
        for r in self._q('SELECT * FROM esxtop'):
            s = 100 if ek and r['key'] == ek else _score(key, words, exact=[r['field'].lower()], text=r['field'].lower(), desc=r['description'].lower()) // 2
            if s:
                esx.append((s, r))
        metrics = []
        for r in self._q('SELECT * FROM metrics'):
            if obj and obj not in r['object'].split(', '):
                continue
            s = _score(key, words, exact=[r['title'].lower()], text=r['title'].lower(), desc='')
            if s:
                metrics.append((s, r))
        counters, esx, metrics, api = _best(counters, limit * 3), _best(esx, limit), _best(metrics, limit), _best(api, limit)
        seen, uniq = set(), []
        for r in counters:   # the same counter appears on several charts of one object
            k = (r['counter'], r['object'], r['unit'], r['rollup'], r['level'])
            if k not in seen:
                seen.add(k)
                uniq.append(r)
        counters = uniq[:limit]
        kb_ids = list(dict.fromkeys([r['kb'] for r in counters + api if r['kb']] + [r['id'] for r in metrics]))
        thresholds = self.thresholds(name=q, kb_ids=kb_ids, object=obj, limit=limit)
        return {'query': q, 'object': obj,
                'counters': [_compact(r, ('counter', 'object', 'shows', 'chart', 'label', 'unit', 'stat_type', 'rollup', 'level', 'minmax_level', 'kb')) for r in counters],
                'api': [_compact(r, ('counter', 'object', 'unit', 'stat_type', 'rollup', 'level', 'summary', 'kb')) for r in api],
                'esxtop': [_compact(r, ('panel', 'field', 'description')) for r in esx],
                'metric_files': [_compact(r, ('id', 'title', 'object', 'layer', 'metric_class', 'same_name')) for r in metrics],
                **thresholds}

    def change_level(self, name):
        """The score change row of a 0-100% score (thresholds-performance.yaml, change), matched on its name without the unit
        in brackets: 'Cluster Performance' finds 'Cluster Performance (%)'. None when the KPI has no row."""
        key = _bare(name)
        for r in self._q("SELECT * FROM thresholds WHERE use = 'change'"):
            if _bare(r['metric']) == key:
                return r
        return None

    def kpi_limits(self, name):
        """The five limits of a sub-metric of a KPI or model (a kpi or model line), matched on its name without unit and gloss:
        'Worst peak memory wait among all VMs' finds 'Worst peak memory wait among all VMs (%)'.
        A part a person reads at 5 minutes holds the highest 20-second value inside it, so the 20-second limits come first,
        then 5-minute, then 2-second. Returns {'metric', 'object', 'limits', 'interval', 'excluded_when_green', 'kb'} or None."""
        key = _part_key(name)
        for r in self._q("SELECT * FROM limits WHERE section != 'score'"):
            if _part_key(r['metric']) != key:
                continue
            for col, iv in (('s20', '20s'), ('m5', '5m'), ('s2', '2s')):
                if r[col]:
                    return {'metric': r['metric'], 'object': r['object'], 'limits': [float(x) for x in r[col].split('/')],
                            'interval': iv, 'excluded_when_green': bool(r['excluded']), 'kb': r['src']}
        return None

    def step_test(self, test):
        """The catalog row that the `test` of a flow step names: the id of a flow row, or <object>/<key> of a KPI line. Returns
        {'metric', 'key', 'object', 'unit', 'limit' (its words), 'holds'}; holds(value) gives (True when the value is past the limit, the words for it).
        None when the step has no row, and for a row of another use: a score change compares a whole series, not one value."""
        if not isinstance(test, str):
            return None
        for r in self._q("SELECT * FROM thresholds WHERE use = 'flow' AND id = ?", (test,)):
            passed = OPERATORS.get(r['operator'])
            if not passed or not r['unit']:
                return None
            compare, word = passed
            return {'metric': r['metric'], 'key': None, 'object': r['object'], 'unit': r['unit'], 'limit': f"{r['operator']} {r['value']:g} {r['unit']}",
                    'holds': lambda v: (compare(v, r['value']), word if compare(v, r['value']) else f'not {word}')}
        obj, _, key = test.partition('/')
        for r in self._q("SELECT * FROM limits WHERE object = ? AND key = ? AND section != 'score'", (obj, key)):
            unit = re.search(r'\(([^()]*)\)\s*$', r['metric'])
            cells = r['s20'] or r['m5'] or r['s2']   # the same order as kpi_limits
            if not unit or not cells:
                return None
            limits = [float(x) for x in cells.split('/')]

            def holds(v):
                band = arithmetic_calculator.part_score(v, limits)[1]
                return band != 'green', band
            return {'metric': r['metric'], 'key': r['key'], 'object': r['object'], 'unit': unit.group(1), 'holds': holds,
                    'limit': f"green {'above' if r['direction'] == 'below' else 'below' if limits[1] else 'only at'} {limits[1]:g} {unit.group(1)}"}
        return None

    def score_line(self, name):
        """The score line of a 0-100% score (section score): direction above means higher is worse, published as 100 minus
        the weighted average of its sub-metric scores (Cluster Risk, Cluster Consumption). None for a KPI without one."""
        key = _part_key(name)
        for r in self._q("SELECT * FROM limits WHERE section = 'score'"):
            if _part_key(r['metric']) == key:
                return {'metric': r['metric'], 'direction': r['direction'], 'limits': [float(x) for x in (r['m5'] or r['s20']).split('/')],
                        'kb': r['src']}
        return None

    def thresholds(self, name=None, kb_ids=(), object=None, limit=8):
        """Thresholds, sizing ranges and five-limit lines for a metric name and/or knowledge files."""
        obj = norm_object(object)
        key = (name or '').lower()
        words = [w for w in re.findall(r'[a-z0-9%]+', key) if len(w) > 2]
        th, bd = [], []
        for r in self._q('SELECT * FROM thresholds'):
            s = 50 if r['kb'] in kb_ids else 0
            s += _score(key, words, exact=[r['metric'].lower()], text=r['metric'].lower(), desc='') if key else 0
            if obj and r['object'] and r['object'] != obj:
                s //= 2
            if s:
                th.append((s, r))
        for r in self._q('SELECT * FROM sizing'):
            s = 40 if r['kb'] in kb_ids else 0
            s += _score(key, words, exact=[r['metric'].lower()], text=r['metric'].lower(), desc='') if key else 0
            if s:
                bd.append((s, r))
        lv = []
        for r in self._q('SELECT * FROM limits'):
            s = 40 if r['src'] in kb_ids else 0
            s += _score(key, words, exact=[r['metric'].lower()], text=r['metric'].lower(), desc='') if key else 0
            if obj and r['object'] != obj:
                s //= 2
            if s:
                lv.append((s, r))
        # Alerts: through their symptoms (metric name) or their file. All symptoms of an alert come with it.
        al = {}
        for r in self._q('SELECT s.metric, s.object AS sobj, s.kb AS skb, a.* FROM symptoms s JOIN alert_symptoms x ON x.symptom = s.id '
                         'JOIN alerts a ON a.id = x.alert'):
            s = 50 if r['kb'] in kb_ids or r['skb'] in kb_ids else 0
            s += _score(key, words, exact=[r['metric'].lower()], text=r['metric'].lower(), desc='') if key else 0
            if obj and obj not in r['object'].split(', ') and obj not in r['sobj'].split(', '):
                s //= 2
            if s and s > al.get(r['id'], (0, None))[0]:
                al[r['id']] = (s, r)
        th, bd, lv, al = _best(th, limit), _best(bd, limit), _best(lv, limit), _best(list(al.values()), limit)
        return {'thresholds': [_compact(r, ('use', 'criticality', 'class', 'metric', 'object', 'instance', 'interval', 'operator', 'value',
                                            'value_high', 'unit', 'condition', 'meaning', 'source', 'kb', 'step')) for r in th],
                'sizing': [_compact(r, ('metric', 'grp', 'grey', 'green', 'yellow', 'orange', 'red', 'interval', 'pillar', 'kb')) for r in bd],
                'limits': [_limits(r) for r in lv],
                'alerts': [_alert(r) for r in al]}

    def object_info(self, type_):
        t = norm_object(type_)
        rows = self._q('SELECT * FROM objects WHERE type = ?', (t,))
        if not rows:
            return {'error': f'unknown object {type_}', 'objects': [r['type'] for r in self._q('SELECT type FROM objects')]}
        rels = self._q('SELECT * FROM relations WHERE src = ? OR dst = ?', (t, t))
        return {**_compact(rows[0], ('type', 'role', 'layer', 'supplies', 'charts', 'note', 'kb')),
                'relations': [f"{r['src']} {r['kind']} {r['dst']} ({r['cardinality']})" for r in rels]}

    def path(self, src, dst):
        """Shortest relation path between two object types, edges usable in both directions."""
        a, b = norm_object(src), norm_object(dst)
        edges = self._q('SELECT * FROM relations')
        nbr = {}
        for e in edges:
            nbr.setdefault(e['src'], []).append((e['dst'], f"{e['src']} {e['kind']} {e['dst']} ({e['cardinality']})"))
            nbr.setdefault(e['dst'], []).append((e['src'], f"{e['src']} {e['kind']} {e['dst']} ({e['cardinality']})"))
        seen, dq = {a: []}, deque([a])
        while dq:
            n = dq.popleft()
            if n == b:
                return {'from': a, 'to': b, 'path': seen[n]}
            for m, label in nbr.get(n, []):
                if m not in seen:
                    seen[m] = seen[n] + [label]
                    dq.append(m)
        return {'from': a, 'to': b, 'path': None, 'error': 'no path'}

    def formulas(self):
        return self._q('SELECT * FROM formulas')

    def facts_for(self, ids, max_rows=20, question=None):
        """Compact catalog facts for knowledge files in Agent E2's reading set (harness/reading_plan.py).

        Order, before the max_rows cap (H1, project/plan.md): first the rows whose metric the question names; then by
        file, in reading-set order (ids come in tier order, so the main files lead); within a file, sizing ranges and limits
        before thresholds, counters and alerts. Before 2026-11-19 the rows went by kind (counters first), so on a long
        reading set the cap dropped the bands of the file the question was about."""
        if not ids:
            return ''
        marks = ','.join('?' * len(ids))
        rank = {i: n for n, i in enumerate(ids)}
        q = _norm_name(question or '')
        rows = []   # (named, file rank, kind, line)

        def add(kind, kb, names, line):
            named = bool(q) and any(len(n.split()) >= 2 and n in q for n in map(_norm_name, names) if n)
            rows.append((0 if named else 1, rank.get(kb, len(ids)), kind, line))

        for r in self._q(f'SELECT * FROM sizing WHERE kb IN ({marks})', tuple(ids)):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            grey = f"grey {r['grey']}, " if r['grey'] else ''
            add(0, r['kb'], (r['metric'],),
                f"- Sizing range: {r['metric']} ({r['grp']}): {grey}green {r['green']}, yellow {r['yellow']}, orange {r['orange']}, red {r['red']}. [{r['kb']}]")
        for r in self._q(f'SELECT * FROM limits WHERE src IN ({marks})', tuple(ids)):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            worse = 'higher is worse' if r['direction'] == 'above' else 'lower is worse'
            vals = '; '.join(f"{iv} {_ranges(r[col])}" for iv, col in (('20s', 's20'), ('5m', 'm5'), ('2s', 's2')) if r[col])
            ex = '; left out of the score while green' if r['excluded'] else ''
            add(1, r['src'], (r['metric'],), f"- Limits: {r['object']} {r['metric']} ({r['grp']}), {worse}: {vals}{ex}. [{r['src']}]")
        for r in self._q(f'SELECT * FROM thresholds WHERE kb IN ({marks})', tuple(ids)):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            hi = f"-{r['value_high']:g}" if r['value_high'] is not None else ''
            cond = f" with {r['condition']}" if r['condition'] else ''
            iv = f" ({r['interval']})" if r['interval'] else ''
            add(2, r['kb'], (r['metric'],),
                f"- {_use_label(r)}: {r['metric']}{iv} {r['operator']} {r['value']:g}{hi} {r['unit'] or ''}{cond}: {r['meaning']} "
                f"(source: {r['source']}) [{r['kb']}]")
        seen = set()
        for r in self._q(f'SELECT * FROM counters WHERE kb IN ({marks})', tuple(ids)):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            k = (r['counter'], r['object'], r['unit'], r['rollup'], r['level'])
            if k in seen:
                continue
            seen.add(k)
            mm = f", min/max at level {r['minmax_level']}" if r['minmax_level'] else ''
            add(3, r['kb'], (r['label'], r['counter']), f"- {r['object']} {r['counter']} ({r['label']}): {r['unit']}, {r['stat_type']}, {r['rollup']}, "
                f"statistics level {r['level']}{mm}. [{r['kb']}]")
        # An alert comes with its object type's alert file only. A symptom's kb is the metric file: reading a metric
        # does not pull every alert that tests it (the catalog lookup finds those by metric name).
        for r in self._q(f'SELECT * FROM alerts WHERE kb IN ({marks})', tuple(ids)):  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
            a = _alert(r)
            add(4, a['kb'], (a['name'],), f"- Alert, {a['criticality']}: {a['name']} ({a['object']}), {a['rule']}; {a['wait']}. [{a['kb']}]")
        if not rows:
            return ''
        rows.sort(key=lambda x: x[:3])   # stable: the database order holds within a kind
        return 'Catalog facts (exact):\n' + '\n'.join(r[3] for r in rows[:max_rows])

    def stats(self):
        return {t: self._q(f'SELECT COUNT(*) AS n FROM {t}')[0]['n']  # nosec B608 (SQL text is built from constant table names, column names and ? placeholders only; every value is bound)
                for t in ('counters', 'api_counters', 'esxtop', 'thresholds', 'symptoms', 'alerts', 'sizing', 'limits', 'metrics', 'objects', 'relations')}


def _norm_name(s):
    """Lower case, a trailing unit in brackets dropped, spaces collapsed: a metric name as a question writes it."""
    s = re.sub(r'\s*\([^()]*\)\s*$', '', str(s or '').strip())
    return re.sub(r'\s+', ' ', s).lower()


def _esx_key(s):
    """esxtop field key: upper case, no % sign, no unit suffix. %RDY -> RDY, DAVG/cmd -> DAVG/CMD."""
    s = (s or '').strip().upper()
    s = re.sub(r'\s*\((MB|MB/S|%)\)$', '', s)
    return s.lstrip('%')


def _score(key, words, exact, text, desc):
    if not key:
        return 0
    if key in exact:
        return 100
    if words and all(w in text for w in words):
        return 60 + (10 if text.startswith(words[0]) else 0)
    if len(words) >= 3 and sum(w in text for w in words) >= len(words) - 1:
        return 40
    if desc and words and all(w in desc for w in words):
        return 20
    return 0


def _best(scored, limit, keep=0.6):
    """Best rows first; drop rows far below the best score so weak matches do not crowd the answer."""
    scored = sorted(scored, key=lambda x: -x[0])
    if not scored:
        return []
    top = scored[0][0]
    return [r for s, r in scored if s >= top * keep][:limit]


USE_LABELS = {'decision': 'Capacity decision', 'rule': 'Capacity rule', 'change': 'Score change', 'flow': 'Flow test'}


def _use_label(r):
    """What the number is for, first in every line: a KPI level, an alert and a capacity rule for one metric differ."""
    extra = r['class'] or r['criticality'] or (f"step {r['step']}" if r.get('step') else None)
    return USE_LABELS.get(r['use'], r['use']) + (f', {extra}' if extra else '')


# The test of a flow row: the comparison, and the words for a value that passes it.
OPERATORS = {'>': (operator.gt, 'above its limit'), '>=': (operator.ge, 'at or above its limit'),
             '<': (operator.lt, 'below its limit'), '<=': (operator.le, 'at or below its limit')}


def _bare(name):
    """A metric name without its unit in brackets, lower case: 'Cluster Performance (%)' -> 'cluster performance'."""
    return re.sub(r'\s*\([^)]*\)\s*$', '', str(name or '')).strip().lower()


def _part_key(name):
    """A sub-metric's name without the gloss after a colon and without its trailing unit in brackets ("(%)", "(% of DRAM)"),
    lower case. Brackets inside the name stay: "Highest ESXi (error + dropped) network packets"."""
    s = str(name or '').split(':')[0]
    s = re.sub(r'\s*\([^()]*\)\s*$', '', s)
    return re.sub(r'\s+', ' ', s).strip().lower()


def _objs(o):
    return ', '.join(o) if isinstance(o, list) else o


def _test(s):
    """One symptom as text: 'VM Peak vCPU Ready (20s) > 32 %'; a gate is marked."""
    iv = f" ({s['interval']})" if s.get('interval') else ''
    unit = f" {s['unit']}" if s.get('unit') else ''
    gate = ' (gate)' if s.get('role') == 'gate' else ''
    return f"{s['metric']}{iv} {s['operator']} {s['value']:g}{unit}{gate}"


def _alert(r):
    w = r['wait']
    wait = f"for {w} cycles ({w * 5} minutes)" if w > 1 else 'fires after 1 cycle (5 minutes)'
    return {'id': r['id'], 'name': r['name'], 'criticality': r['criticality'], 'pillar': r['pillar'], 'object': r['object'],
            'rule': r['rule'], 'wait': wait, 'source': r['source'], 'kb': r['kb']}


def _ranges(cell):
    """'0/2/4/8/16' -> 'green 0-2, yellow 2-4, orange 4-8, red 8-16, score 0 beyond 16'. Score 100, 75, 50, 25, 0 at the five limits, linear between."""
    if not cell:
        return 'no value'
    v = cell.split('/')
    cols = [f'{c} {a}' if a == b else f'{c} {a}-{b}' for c, a, b in zip(('green', 'yellow', 'orange', 'red'), v, v[1:])]
    return ', '.join(cols) + f', score 0 beyond {v[4]}'


def _limits(r):
    return {'object': r['object'], 'metric': r['metric'], 'group': r['grp'], 'worse': r['direction'],
            **{iv: _ranges(r[col]) for iv, col in (('5m', 'm5'), ('20s', 's20'), ('2s', 's2'))},
            **({'excluded_when_green': True} if r['excluded'] else {}), 'kb': r['src'], 'section': r['section']}


def _compact(r, keys):
    return {k: r[k] for k in keys if r.get(k) not in (None, '')}


_CACHE = {}


def get(docs):
    """One catalog per knowledge-base load (shared by threads)."""
    k = id(docs)
    if k not in _CACHE:
        _CACHE[k] = Catalog(docs)
    return _CACHE[k]


if __name__ == '__main__':
    import sys
    import knowledge_loader as K
    docs, _ = K.load()
    cat = Catalog(docs)
    print(json.dumps(cat.stats()))
    if len(sys.argv) > 1:
        print(json.dumps(cat.lookup(' '.join(sys.argv[1:])), indent=1, ensure_ascii=False))
