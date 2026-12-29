"""Reading plan: which knowledge files the model reads for one question, chosen by code from the knowledge base's map.

Stage 2 of Agent E2's agent, the neuro-symbolic expert system (harness/AGENT.md, section 4.2). The model does not choose
what to read: it does not know what the knowledge base holds, and its worst errors are beliefs it never looks up.
The plan is built from what the knowledge base already records about itself:
  - exact names: metric file titles, vCenter counter keys and chart labels in the question resolve to their files
    (catalog), filtered by the objects the question names;
  - the term map (user words to files, harness/user_terms.py);
  - the kind of question (a troubleshooting question gets its flow first);
  - one search per claim: each option of a multiple-choice question, or each question sentence, is searched on its own,
    because the claims of a Level 400 question test different mechanisms;
  - the mechanism links of what was found: same_name (the other object's meaning of the label) and internal_derive
    (the mechanism files a metric is derived from), which a question's words do not name.
Files are packed by tier into the context budget; the same question always gets the same reading set.
The code-only reading of the question is always used; the case the model reads (stage 1, harness/case_reading.py) adds its
metric names, kind and claims when given. The retrieval check runs the code-only reading (no model call).
"""
import re

import catalog_database
import user_terms
import answer_check
import flow_executor
from knowledge_search import tokens

OBJECT_WORDS = (
    ('VirtualMachine', r'\b(vms?|virtual machines?|vcpus?|vmdks?|vnics?)\b'),
    ('HostSystem', r'\b(esxi?|hosts?|hypervisor|vmkernel|pcpus?|physical (core|cpu|thread)s?)\b'),
    ('ClusterComputeResource', r'\b(clusters?|drs|ha admission)\b'),
    ('Datastore', r'\bdatastores?\b'),
    ('ResourcePool', r'\bresource pools?\b'),
    ('guest', r'\b(guest( os)?|windows|linux|perfmon|task manager|iostat|vmstat|/proc)\b'),
)
# Objects with a health check that OBJECT_WORDS does not tell apart: only the choice of a health check uses them (R-E2-088).
HEALTH_OBJECT_WORDS = (
    ('StoragePod', r'\bdatastore clusters?\b'),
    ('DistributedVirtualPortgroup', r'\b(distributed )?port ?groups?\b'),
    ('VmwareDistributedVirtualSwitch', r'\b((distributed|virtual) (virtual )?switch(es)?|dvswitch(es)?|dvs|vds)\b'),
    ('Windows', r'\bwindows\b(?! of time)'),
    ('Linux', r'\blinux\b'),
)
OBJECT_PREFIX = re.compile(r'^(VM|ESXi|Guest OS|Cluster|Datastore|Resource pool|Host)\s+', re.I)
COUNTER_KEY = re.compile(r'\b([a-z]+\.[a-zA-Z]+(?:\.[a-zA-Z]+)?)\b')
TROUBLESHOOT = re.compile(r'\b(slow|troubleshoot\w*|what (do|should|would) (you|i|we) check|root cause|cause[sd]?|why (is|are|does|do)|'
                          r'complain\w*|drops?|dropped|fail\w*|spike\w*|high|degrad\w*)\b', re.I)  # the troubleshooting words: flow tier without a case
HEALTH_CHECK = re.compile(r'\bhealth[- ]?checks?\b', re.I)  # a question that runs a health check reads the health-check flow first
HEALTH_CHECK_OF = re.compile(r'\bhealth[- ]?checks? (?:of|on|for) ([^.?!,]*)', re.I)
HEALTHY = re.compile(r'(?<!\ba )\b(un)?healthy\b|\bhealth of\b|\bperformance health\b', re.I)  # it asks if an object is healthy (R-E2-087); "on a healthy host" does not
PREVENT = re.compile(r"\b(prevent\w*|avoid|before (it|they|the \w+|users?|anyone) (\w+ )?(slows?|gets?|becomes?|complains?|notices?)|(can|could|will|may|might) ([\w-]+ ){0,8}slow)\b", re.I)
SLOWNESS = re.compile(r'\b(slow\w*|performance|contention|bottleneck\w*)\b', re.I)
# A complaint, or an object that is slow now or was slow. It wins over the words above, and over a named health check.
COMPLAINT = re.compile(r"\b(complain\w*|sluggish|lag|lags|laggy|lagging|unresponsive|not respond\w*|hangs?|hanging|freez\w+|frozen|stutter\w*|(time|times|timed|timing) out|takes? (too|very|so) long|"
                       r"(is|are|was|were|been|feels?|runs?|running|still) (\w+ )?(slow|slower))\b", re.I)
PROBLEM = re.compile(r'\b(why|root cause|troubleshoot\w*|what caused)\b', re.I)  # it wins over the words above, and not over a named health check
NO_COMPLAINT = re.compile(r'\b(nobody|no ?one|no users?|without|not) (\w+ )?complain\w*', re.I)
# "Is this Ready of 8% healthy?" asks what a reading means, and "which counter shows ..." asks for a counter: neither asks for a health check.
READING = (r'(?:balloon\w*|swap\w*|compress\w*|ready|co-?stop|contention|latency|usage|utili[sz]ation|iops|throughput|drops?|dropped|consum\w+|queue|overlap|overcommit\w*|'
           r'ratio|counters?|metrics?|values?|readings?|levels?|percentage)')
READING_ASK = re.compile(rf'\b(which|what) ([\w-]+ ){{0,3}}{READING}\b|\b(is|are) [^.?!]*\b{READING}\b[^.?!]*\bhealthy\b', re.I)
NUMBER = re.compile(r'\b\d[\d.,]*\s?(%|ms\b|us\b|[KMG]Bps\b|IOPS\b)', re.I)
THIS_HEALTHY = re.compile(r'\b(is|are) (this|that|it|these|those)( value| number)? (un)?healthy\b', re.I)
PERFORMANCE_CHECK = re.compile(r'\bperformance health\b|\bhealth[- ]?checks? [^.?!]*\bfor performance\b|\bhealth[- ]?checks? (of|for|on|about) (the |its )?performance\b', re.I)  # a named health check, of performance only
PERFORMANCE_HEALTH = '-performance-health-check'


def _tok(text):
    return len(text) // 4


def objects_in(question):
    """Object types the question names (guest = the Guest OS layer)."""
    return {o for o, p in OBJECT_WORDS if re.search(p, question, re.I)}


def _labels(docs):
    """Phrases that name a metric file: the title without its object word and parenthesis, the parenthesis itself,
    and the label without its technology word when that word names at most two files (Ready, Co-stop; not Usage)."""
    rows = []
    for d in docs.values():
        if d.meta.get('retriever_guide') != 'metric-meaning':
            continue
        title = d.title
        paren = re.findall(r'\(([^)]*)\)', title)
        core = OBJECT_PREFIX.sub('', re.sub(r'\s*\([^)]*\)', '', title)).strip()
        phrases = [core] + [p for p in paren if len(p.split()) >= 2 and not re.search(r'legacy|avoid|vcf operations|%', p, re.I)]
        rows.append((d.id, phrases, core))
    short = {}
    for i, _, core in rows:
        w = re.sub(r'^(CPU|Memory|Disk|Network|Storage)\s+', '', core, flags=re.I)
        if w != core:
            short.setdefault(w.lower(), []).append(i)
    out = []
    for i, phrases, core in rows:
        w = re.sub(r'^(CPU|Memory|Disk|Network|Storage)\s+', '', core, flags=re.I)
        extra = [w] if w != core and len(short.get(w.lower(), [])) <= 2 and len(w) > 3 else []
        out.append((i, [p for p in phrases + extra if len(p) > 3]))
    return out


_LABELS = {}


def anchors(docs, question, objs=None, strict=False):
    """Metric files the question names exactly: by title phrase or vCenter counter key, kept when the file's object
    is one the question names (or the question names none). strict: only phrases of two or more words or a hyphenated
    word (CPU Ready, Co-stop), for free text such as a draft answer, where one plain word (Throughput, System,
    Performance) is ordinary English."""
    key = (id(docs), strict)
    if key not in _LABELS:
        _LABELS[key] = [(i, [re.compile(r'(?<![\w-])' + re.escape(p) + r'(?![\w-])', re.I) for p in ps
                             if not strict or len(p.split()) >= 2 or '-' in p]) for i, ps in _labels(docs)]
    objs = objects_in(question) if objs is None else objs
    found = []
    for i, pats in _LABELS[key]:
        if any(p.search(question) for p in pats):
            fo = set(docs[i].meta.get('object') or []) or ({'guest'} if i.startswith('guest-os/') else set())
            if not objs or not fo or fo & objs:
                found.append(i)
    cat = catalog_database.get(docs)
    for k in dict.fromkeys(COUNTER_KEY.findall(question)):
        if k.split('.')[0].lower() in ('cpu', 'mem', 'disk', 'net', 'datastore', 'virtualdisk', 'sys', 'power', 'rescpu', 'storageadapter', 'storagepath', 'gpu'):
            for r in cat.lookup(k).get('counters', [])[:2]:
                if r.get('kb') and r['kb'] in docs and r['kb'] not in found:
                    found.append(r['kb'])
    return found


PART = re.compile(r'^\s*([^:\n]{2,40}):\s*$')                       # 'ESXi 01:' heads a list of options
OPTION_LINE = re.compile(r'^\s*(?:[-*]\s+)?([A-Z])\.\s+(.*\S)\s*$')    # 'A. text' or '- A. text'
NOT_A_CLAIM = re.compile(r'^(unsure|not covered|it depends)\b', re.I)
# An ask that names no topic ('Which statements are correct?'): searched, it returns whatever file says 'correct'.
GENERIC_ASK = re.compile(r'^\s*(which|what)\s+(of\s+(the|these)\s+)?(statements?|options?|answers?|following)\b.*\b(correct|true|right|apply)\b'
                         r'|^\s*(choose|select|pick)\s+(all|the)\b', re.I)


def claims(question):
    """The parts a question asks to decide: each option of a multiple-choice question (Unsure left out), prefixed by
    its part when the question has several option lists ('ESXi 01: E. 40 threads'); otherwise the sentences that
    end in a question mark."""
    out, part = [], ''
    for line in question.split('\n'):
        m = OPTION_LINE.match(line)
        if m:
            if not NOT_A_CLAIM.match(m.group(2)):
                out.append(f'{part}: {m.group(2)}' if part else m.group(2))
            continue
        pm = PART.match(line)
        if pm:
            part = pm.group(1).strip()
    if out:
        return list(dict.fromkeys(out))
    return [s.strip() for s in re.findall(r'[^.?!\n]*\?', question) if len(s.split()) >= 4 and not GENERIC_ASK.match(s)]


def _stem(question):
    """The question without its options: the last sentence that asks, for context of short claims."""
    body = '\n'.join(l for l in question.split('\n') if not OPTION_LINE.match(l))
    asks = [s.strip() for s in re.findall(r'[^.?!\n]*\?', body) if not GENERIC_ASK.match(s)]
    return asks[-1] if asks else ''


FLOW_KINDS = ('troubleshooting', 'health-check', 'decision-tree')


def case_files(docs, case):
    """Files the model's case names: each metric through the catalog (the best metric file for its name and object)
    and through the title phrases; a name that does not resolve plans nothing."""
    if not case:
        return []
    cat, out = catalog_database.get(docs), []
    for m in case.get('metrics') or []:
        name = str(m.get('name') or '').strip()
        if not name:
            continue
        obj = catalog_database.norm_object(m.get('object')) if m.get('object') else None
        hit = cat.lookup(name, obj if obj in catalog_database.OBJECT_ALIASES.values() else None)
        out += [r['id'] for r in hit.get('metric_files', [])[:1]] + [r['kb'] for r in hit.get('counters', [])[:1] if r.get('kb')]
    text = ' '.join(str(m.get('name') or '') for m in case.get('metrics') or [])
    out += anchors(docs, text, objects_in(' '.join(map(str, case.get('objects') or []))) or None) if text else []
    return [i for i in dict.fromkeys(out) if i in docs]


TABLE_BLOCK = re.compile(r'```csv\n([^\n]*)\n.*?```', re.S)


def search_text(question):
    """The question for search: a pasted or attached table keeps its header (the metric names) and drops its data rows,
    whose times and numbers would otherwise outweigh the question's words."""
    return TABLE_BLOCK.sub(lambda m: m.group(1), question)


def _asks(question):
    """(sentences that name a health check, the text that asks). The text that asks is every sentence with a question mark, and the whole of
    a request of one or two sentences: a long prompt uses the same words in its facts and its options."""
    sentences = [x for x in re.split(r'(?<=[.?!])\s+|\n+', question) if x.strip()]
    asks = sentences if len(sentences) <= 2 else [x for x in sentences if x.rstrip().endswith('?')]
    return [x for x in sentences if HEALTH_CHECK.search(x)], ' '.join(asks)


def _first_object(text):
    """The object that a text names first, or None. A VM folder is an object of its own, and so are Windows and Linux: "the Windows guest OS"."""
    folder = re.search(r'\bfolders?\b', text, re.I)
    if folder and not re.search(r'\bvm\b.{0,20}\bin (the |a )?folder', text, re.I):
        return 'Folder'
    found = [(m.start(), o) for o, p in HEALTH_OBJECT_WORDS + OBJECT_WORDS for m in [re.search(p, text, re.I)] if m]
    first = min(found, key=lambda x: x[0])[1] if found else None   # of two at one place, the first of the lists: Windows before guest
    if first == 'guest':   # "the guest OS runs Linux"
        return next((o for o in ('Windows', 'Linux') if re.search(rf'\b{o}\b', text, re.I)), first)
    return first


def _object_of(doc):
    """The object of a health check file, in the words of _first_object. A file of the Guest OS has no vCenter object: its name says which."""
    for name, word in (('Windows', '/ms-windows-'), ('Linux', '/linux-')):
        if word in doc.id:
            return name
    return (doc.meta.get('object') or [None])[0]


def flow_kind_of(question):
    """The kind of flow a question asks for when no case names it, or None (R-E2-087). A named health check is one, unless its own sentence
    tells of a complaint. The words healthy and prevent count in the text that asks. A question if a reading is healthy asks what the
    number means, so it is no health check. A question that tells of a problem is troubleshooting,
    also when it holds them."""
    named, asks = _asks(question)
    if named and not all(COMPLAINT.search(x) for x in named):
        return 'health-check'
    told = NO_COMPLAINT.sub(' ', PREVENT.sub(' ', question))   # "before users complain" and "nobody complains" tell of no problem
    about_a_reading = READING_ASK.search(asks) or (THIS_HEALTHY.search(asks) and NUMBER.search(question))
    if (HEALTHY.search(asks) and not about_a_reading) or (PREVENT.search(asks) and SLOWNESS.search(asks)):
        return 'troubleshooting' if COMPLAINT.search(told) or PROBLEM.search(told) else 'health-check'
    return 'troubleshooting' if TROUBLESHOOT.search(question) else None


def best_flow(retriever, question, kind):
    """[the best flow file of one kind]. An object has a health check with five checks and a performance health check, which share most
    words. So search picks the object, by either file, and the question picks the file: performance, or the five checks."""
    docs = retriever.docs
    health = kind == 'health-check'
    found = [h['id'] for h in retriever.search(search_text(question), filters={'retriever_guide': kind}, k=len(docs) if health else 2, min_hits=1)
             if docs.get(h['id']) and docs[h['id']].meta.get('retriever_guide') == kind]
    if not health or not found:
        return found[:1]
    checks, asks = _asks(question)
    of = ' '.join(HEALTH_CHECK_OF.findall(' '.join(checks)))   # "the 12 VMs and the health check of this cluster": the cluster
    main = _first_object(of) or _first_object(' '.join(checks) or asks) or _first_object(question)   # "the datastore of VM db01": the check is about the datastore
    best = next((i for i in found if _object_of(docs[i]) == main), None)
    if best is None and main:
        return []   # no health check of that object exists, and the one of another object misleads
    best = best or found[0]
    five = best if not best.endswith(PERFORMANCE_HEALTH) else best.replace(PERFORMANCE_HEALTH, '-health-check')
    performance = five.replace('-health-check', PERFORMANCE_HEALTH)
    asked = PERFORMANCE_CHECK.search(' '.join(checks)) if checks else SLOWNESS.search(asks) or PREVENT.search(asks)
    wanted = (performance, five) if asked else (five, performance)
    return [i for i in wanted if i in docs][:1]


def _search(retriever, query, k):
    """The k best files for a query, without the performance health checks. They share their words with the slow flows and the metric files,
    and would take the place of a file that explains. A question about health gets the one it needs from best_flow."""
    wide = retriever.search(query, k=k + sum(i.endswith(PERFORMANCE_HEALTH) for i in retriever.docs))
    return [h for h in wide if not h['id'].endswith(PERFORMANCE_HEALTH)][:k]


class Tiers(dict):
    """The tiers of a plan. by_words: the files that a search of the question's own words found (flow, named, search, claims, search_rest
    and the second hits of the claim searches). A file only reached through a link is not in it (R-E2-097)."""
    by_words = frozenset()


def plan(retriever, question, cfg, case=None):
    """Ordered tiers of file ids for one question. case: the model's reading (case_reading.py, stage 1) or None.
    Returns (tiers, matched term rows, search hits)."""
    docs = retriever.docs
    matched = user_terms.match(question) if cfg.get('term_map', True) else []
    if cfg.get('term_map', True):
        matched += user_terms.case_labels(case, matched)   # a product label the case read from a screenshot (Q-E2-208)
    hits = _search(retriever, user_terms.query(search_text(question), matched), cfg.get('search_k', 6))
    top = [h['id'] for h in hits]
    tiers = Tiers({'flow': [], 'named': [], 'search': top[:3], 'mechanism': [], 'claims': [], 'search_rest': top[3:], 'more': []})
    kind = (case or {}).get('kind')
    flow_kind = kind if kind in FLOW_KINDS else None
    if not flow_kind and kind in (None, ''):
        flow_kind = flow_kind_of(question)
    if flow_kind:
        tiers['flow'] = best_flow(retriever, question, flow_kind)
    # Named files in order of strength: term-map rows, then names of two or more words, hyphenated names and counter
    # keys, then the case's metrics, then files named by one plain word of their title (Latency, Wait, Disk), of which
    # 9% were needed (retrieval check 2026-11-15). Only the first plan_named_whole files are read whole.
    named = anchors(docs, question)
    strong = anchors(docs, question, strict=True)
    tiers['named'] = (user_terms.files(matched, docs, cfg.get('term_map_files', 2)) + strong + case_files(docs, case)
                      + [i for i in named if i not in strong])
    stem = _stem(question)
    second = []
    found = claims(question)
    for c in (case or {}).get('claims') or []:
        if isinstance(c, str) and c.strip() and not answer_check.options(question)[0] and c not in found:
            found.append(c.strip())   # an open question: the parts the model read; options are taken from the text
    for c in found[:cfg.get('plan_claims_max', 10)]:
        q = c if len(c.split()) >= 8 or not stem else f'{stem} {c}'
        ids = [h['id'] for h in _search(retriever, q, 2)]
        tiers['claims'] += ids[:1]
        second += ids[1:2]
    base = tiers['named'] + top[:2] + tiers['flow']   # a flow's internal_derive lists the files its steps read; after the named files'
    for i in base:
        tiers['mechanism'] += [x['id'] for x in retriever.links(i, 'same_name')]
        tiers['mechanism'] += [x['id'] for x in retriever.links(i, 'internal_derive')][:cfg.get('plan_derive_n', 3)]
    for h in top[:2] + tiers['named'] + (tiers['claims'] if cfg.get('plan_related_claims') else []):
        tiers['more'] += [x['id'] for x in retriever.links(h, 'related')][:cfg.get('plan_related_n', 2)]
        if cfg.get('plan_related_back'):
            tiers['more'] += [x['id'] for x in retriever.backlinks(h, 'related')][:cfg.get('plan_related_back')]
    tiers['more'] = second + tiers['more']
    tiers.by_words = frozenset(tiers['flow'] + tiers['named'] + tiers['search'] + tiers['claims'] + tiers['search_rest'] + second)
    return tiers, matched, hits


SHARED_READING = 'sp5-framework/performance/am-i-alone'   # the reading of "Am I alone?", written once (R-E2-103): a companion, never found by search
ORDER = ('flow', 'named', 'search', 'mechanism', 'claims', 'search_rest', 'more')
WHOLE = ('flow', 'named', 'search')  # read in full (named: the first plan_named_whole); the rest give their best sections


def sections_of(retriever, doc_id, query, cap):
    """The best sections of one file for a query, within cap tokens (the gap follow-up of answer_followup.py, stage 6)."""
    return _sections(retriever, doc_id, retriever.bm25.scores(query), cap)


def _checks_steps(retriever, doc, text, query, cap):
    """The first line of a Checks section and the steps that match the query best, in file order, within cap tokens (R-E2-097).
    A kept step keeps its phase heading and its whole text; a follow-up (2.2.1) keeps the line of its parent step (2.2).
    At least one step is kept. None when the flow cannot be split into steps: the section is then given as it is."""
    steps = flow_executor.steps_of(doc)
    if not steps:
        return None
    lines = text.split('\n')
    intro = next((l for l in lines[1:] if l.strip() and not l.startswith('#') and not flow_executor.DOTTED_LINE.match(l) and not flow_executor.STEP_LINE.match(l.strip())), '')
    if intro and text.index(intro) > min((text.find(f'\n{k}') for k, _ in steps if text.find(f'\n{k}') >= 0), default=len(text)):
        intro = ''   # a line after the first step belongs to that step
    phase = {num: f'### {num}. {name}' + (f'\n{rest}' if rest else '') for num, name, rest in flow_executor.phases_of(doc)}
    asked, idf = set(tokens(query)), retriever.bm25.idf
    own = {k: t for k, t in steps}

    def line(key, body):
        return f'{key} {body}' if '.' in key else f'{key}. {body}'

    def score(text):
        return sum(idf.get(w, 0.0) for w in set(tokens(text)) & asked)

    ranked = sorted(range(len(steps)), key=lambda n: (-score(steps[n][1]), n))   # the same question gives the same steps
    keep, used = [], _tok(f'{lines[0]}\n{intro}')
    seen_phase, seen_parent = set(), set()
    for n in ranked:
        key, body = steps[n]
        head = phase.get(key.split('.')[0]) if '.' in key else None
        parent = flow_executor.parent_of(key)
        extra = [x for x in (head if head not in seen_phase else None,
                             f'{parent} {own[parent].split(chr(10))[0]}' if parent in own and parent not in seen_parent else None) if x]
        t = _tok('\n'.join(extra + [line(key, body)]))
        if keep and (used + t > cap or not score(body)):   # only a step that matches, and the first one in any case
            continue
        keep.append(n)
        used += t
        seen_phase.add(head)
        seen_parent.add(parent)
    out, shown_phase, shown_parent = [lines[0]] + ([intro] if intro else []), set(), set()
    for n in sorted(keep):
        key, body = steps[n]
        head = phase.get(key.split('.')[0]) if '.' in key else None
        if head and head not in shown_phase:
            out += ['', head]
            shown_phase.add(head)
        parent = flow_executor.parent_of(key)
        if parent in own and parent not in shown_parent and not any(steps[m][0] == parent for m in keep):
            shown_parent.add(parent)
            out.append(f'{parent} {own[parent].split(chr(10))[0]}')
        out += ['', line(key, body)]
    return '\n'.join(out)


def _glossary_entries(doc, question, cap):
    """The entries of the glossary whose term, or a name in Also called, stands in the question, each under its area heading,
    in file order, within cap tokens (at least the first one). None when no entry matches."""
    out, used, area, shown = [], 0, '', None
    for _, text in doc.sections:
        for part in re.split(r'(?m)^(?=- \*\*|### )', text):
            if part.startswith('### '):
                area = part.split('\n', 1)[0]
                continue
            term = re.match(r'- \*\*(.+?)\*\*', part)
            if not term:
                continue
            also = re.search(r'^\s+- Also called: (.+)$', part, re.M)
            names = [term.group(1)] + ([also.group(1)] if also else [])
            names = [n.strip() for text in names for n in re.sub(r'\([^)]*\)', '', text).split(',')]   # brackets first: they hold commas
            if not any(n and re.search(rf'(?<!\w){re.escape(n)}(?!\w)', question, re.I) for n in names):
                continue
            entry = part.rstrip()
            if out and used + _tok(entry) > cap:
                continue
            if area != shown:
                out.append(area)
                shown = area
            out.append(entry)
            used += _tok(entry)
    return '\n'.join([f'### {doc.title} (entries)\nid: {doc.id} | status: {doc.status}'] + out) if out else None


def _sections(retriever, doc_id, scores, cap, query=None):
    """The best sections of one file for the question, in file order, within cap tokens (at least the best one).
    A Checks section of a flow that is longer than cap gives its matching steps (R-E2-097); query is the question they are matched to."""
    idx = [n for n, c in enumerate(retriever.chunks) if c.doc.id == doc_id]
    best = sorted(idx, key=lambda n: -scores[n])
    keep, used = [], 0
    for n in best:
        t = _tok(retriever.chunks[n].text)
        if keep and used + t > cap:
            continue
        keep.append(n)
        used += t
    d = retriever.docs[doc_id]
    body = []
    for n in sorted(keep):
        head, text = d.sections[idx.index(n)]
        if query is not None and flow_executor.is_flow(d) and head.lower().startswith('checks') and _tok(text) > cap:
            text = _checks_steps(retriever, d, text, query, cap) or text
        body.append(text)
    return f'### {d.title} (sections)\nid: {d.id} | status: {d.status}\n' + '\n\n'.join(body)


def reading_set(retriever, question, cfg, budget=None, case=None, first_file=None):
    """The reading set: (text, ids used in order, search hits, tier of each id). first_file: a knowledge file the caller
    names (isvara.io's open article, R-E2-022); it is read whole and comes first."""
    tiers, matched, hits = plan(retriever, question, cfg, case)
    by_words = set(getattr(tiers, 'by_words', ()))
    if first_file in retriever.docs:
        by_words.add(first_file)
        tiers = {**tiers, 'flow': [first_file] + [i for i in tiers.get('flow', []) if i != first_file]}
        for t in ORDER[1:]:
            tiers[t] = [i for i in tiers.get(t, []) if i != first_file]
    if first_file != SHARED_READING:
        tiers = {**tiers, **{t: [i for i in tiers.get(t, []) if i != SHARED_READING] for t in ORDER}}   # only a step of a flow brings it
    ids, whole = [], set()
    named_whole = cfg.get('plan_named_whole')   # named files read whole; the others give their best sections. None: all
    for t in ORDER:
        n = 0
        for i in tiers[t]:
            if i in retriever.docs and i not in ids:
                ids.append(i)
                n += 1
                if t in WHOLE and not (t == 'named' and named_whole is not None and n > named_whole):
                    whole.add(i)
    budget, parts, used = budget or cfg['context_tokens'], [], []
    budget_total = budget
    notes = user_terms.block(matched)
    if notes:
        parts.append(notes)
        budget -= _tok(notes)
    facts = catalog_database.get(retriever.docs).facts_for(ids, question=question) if cfg.get('catalog_facts', True) else ''
    if facts:
        parts.append(facts)
        budget -= _tok(facts)
    cap = cfg.get('plan_section_tokens', 0)
    scores = retriever.bm25.scores(question) if cap else None
    for i in ids:
        d = retriever.docs[i]
        block = f'### {d.title}\nid: {d.id} | status: {d.status}\n{d.body}'
        if cap and i == 'glossary' and (i not in whole or _tok(block) > budget):   # one section holds every entry (R-E2-097)
            block = _glossary_entries(d, question, min(cap, budget))
            if block is None:
                continue
        elif cap and (i not in whole or _tok(block) > budget):
            block = _sections(retriever, i, scores, min(cap, budget) if i not in whole else budget,
                              question if i not in by_words else None)   # a file that only a link reached gives matching steps (R-E2-097)
        if _tok(block) > budget:
            block = block[:budget * 4]
        parts.append(block)
        used.append(i)
        budget -= _tok(block) + 1   # one token for the blank line that joins the blocks
        if SHARED_READING in block and SHARED_READING in retriever.docs and SHARED_READING not in used and i != SHARED_READING:
            # a step "Am I alone?" is in this block: the shared reading follows it, whole, once, and counts against the budget (R-E2-103)
            shared = retriever.docs[SHARED_READING]
            block = f'### {shared.title}\nid: {shared.id} | status: {shared.status}\n{shared.body}'
            if _tok(block) > budget:
                block = block[:budget * 4]
            parts.append(block)
            used.append(SHARED_READING)
            whole.add(SHARED_READING)
            budget -= _tok(block) + 1
        if budget <= 200:
            break
    tier_of = {}
    for t in ORDER:
        for i in tiers[t]:
            tier_of.setdefault(i, t)
    text = '\n\n'.join(parts)
    limit = (budget_total) * 4   # the budget in characters: rounding of each block must not add up past it
    if len(text) // 4 > budget_total:
        text = text[:limit]
    return text, used, hits, {i: tier_of.get(i) for i in used}


def coverage(tiers):
    """Weak when the question names nothing the knowledge base holds and gets no flow: only search hits."""
    return 'weak' if not any(t in ('flow', 'named') for t in tiers.values()) else 'named'
