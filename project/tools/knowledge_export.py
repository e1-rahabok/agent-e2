#!/usr/bin/env python3
"""Write the knowledge export for isvara.io (contract C4; R-E2-027 in project/requirements/knowledge-export.md).

  python3 project/tools/knowledge_export.py [--out export] [--commit SHA]

Reads this repository and writes, under --out (default export/, git-ignored):

  manifest.json                      schema version, the commit the export was written from, the record counts
  ai-knowledge/records.json          one record per knowledge file (see record_of)
  ai-knowledge/catalog.json          the catalog files: every section of every catalog yaml
  ai-knowledge/glossary.json         the glossary entries
  ai-knowledge/user-terms.json       the user-terms rows
  ai-knowledge/images/<file>         every image a record names
  human-knowledge/<file>             every file of human-knowledge/ but its README, byte for byte,
                                     with each evidence/ file a copied note names (from project/sources/evidence/)
  human-knowledge/records.json       one record per copied file: name, fingerprint, date it last changed
  questions/records.json             one record per Level 4 benchmark question (R-E2-036, see question_records)

No file of project/sources/ other than that evidence is copied. The shape is checked against the workspace's
contract-checks/knowledge_export_schema.json by contract-checks/knowledge_export.py (R-EXPORT-001).
"""
import datetime, hashlib, json, os, posixpath, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import knowledge_loader  # noqa: E402  (the parser the harness and the rules check use)

import yaml  # noqa: E402

SCHEMA_VERSION = 1
TAGS = ['retriever_guide', 'technology', 'pillar', 'product', 'object', 'layer', 'metric_class']
EVIDENCE_REF = re.compile(r'(?<![\w/])evidence/([^\s)`\]>,;"\']+)')
IMAGE_TAGS = ['product', 'object', 'metric', 'image_type']


def fingerprint(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).hexdigest()


def knowledge_folder(root):
    """The folder of the knowledge files (DESIGN-37)."""
    folder = knowledge_loader.knowledge_dir(root)
    if not os.path.isdir(os.path.join(root, folder)):
        sys.exit('knowledge_export: no ' + folder + '/ folder under ' + root)
    return folder


def changed_date(root, relpath):
    """The date a file last changed: its last commit when the repository has one, else its modification time."""
    try:
        out = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', relpath], cwd=root, capture_output=True,
                             text=True, check=True).stdout.strip()
        if out:
            return out
    except (OSError, subprocess.CalledProcessError):
        pass
    return datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(root, relpath)), datetime.timezone.utc).date().isoformat()


def head_commit(root):
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        sys.exit('knowledge_export: no git commit here; give --commit')


def _section_text(heading, text):
    return text.split('\n', 1)[1].strip() if text.startswith('## ') and '\n' in text else ('' if text.startswith('## ') else text)


def catalog_rows_by_file(catalog):
    """kb file id -> the catalog rows that cite it: [{catalog, section, row}]."""
    cited = {}
    for cid, doc in catalog.items():
        for section, rows in doc['sections'].items():
            for row in rows:
                if isinstance(row, dict) and isinstance(row.get('kb'), str):
                    cited.setdefault(row['kb'], []).append({'catalog': cid, 'section': section, 'row': row})
    return cited


def load_catalog(root, folder):
    out = {}
    for path in sorted(os.listdir(os.path.join(root, folder, 'catalog'))):
        if not path.endswith('.yaml'):
            continue
        doc = yaml.safe_load(open(os.path.join(root, folder, 'catalog', path), encoding='utf-8')) or {}
        meta = doc.get('meta') or {}
        sections = {k: v for k, v in doc.items() if k != 'meta' and isinstance(v, list)}
        out[path[:-5]] = {'id': meta.get('id', 'catalog/' + path[:-5]), 'title': meta.get('title', ''), 'sections': sections}
    return out


def record_of(root, folder, doc, cited, images_used):
    rel = os.path.relpath(doc.path, os.path.join(root, folder)).replace(os.sep, '/')
    with open(doc.path, encoding='utf-8') as f:
        text = f.read()
    misconceptions = ''
    sections = []
    for heading, body in doc.sections:
        sections.append({'heading': heading, 'text': _section_text(heading, body)})
        if heading.lower() == 'misconceptions':
            misconceptions = _section_text(heading, body)
    folder_of_file = posixpath.dirname(rel)
    images = []
    for im in doc.images:
        src = im['path'] if isinstance(im, dict) else im
        target = posixpath.normpath(posixpath.join(folder, folder_of_file, src))
        images_used.add(target)
        entry = {'path': target}
        if isinstance(im, dict):
            for tag in IMAGE_TAGS:
                if tag in im:
                    entry[tag] = im[tag] if isinstance(im[tag], list) else [im[tag]]
        images.append(entry)
    source = doc.meta.get('source') or {}
    record = {
        'id': doc.id,
        'title': doc.title,
        'sections': sections,
        'misconceptions': misconceptions,
        'related': list(doc.meta.get('related') or []),
        'internal_derive': list(doc.meta.get('internal_derive') or []),
        'images': images,
        'source_path': str(source.get('path') or ''),
        'catalog_rows': cited.get(doc.id, []),
        'fingerprint': fingerprint(text),
        'changed': changed_date(root, posixpath.join(folder, rel)),
    }
    for tag in TAGS:
        record[tag] = doc.tags(tag)
    return record


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write('\n')


def export_ai_knowledge(root, out):
    folder = knowledge_folder(root)
    docs, _chunks = _load_folder(root, folder)
    catalog = load_catalog(root, folder)
    cited = catalog_rows_by_file(catalog)
    images_used = set()
    records = [record_of(root, folder, d, cited, images_used) for d in sorted(docs.values(), key=lambda d: d.id)]
    for target in sorted(images_used):
        src = os.path.join(root, target)
        if not os.path.isfile(src):
            sys.exit(f'knowledge_export: image {target} does not exist')
        # The folder of images keeps its name under ai-knowledge/, so a record's image path is the export path minus the folder.
    for r in records:
        for im in r['images']:
            im['path'] = _export_image_path(folder, im['path'])
    for target in sorted(images_used):
        dest = os.path.join(out, 'ai-knowledge', _export_image_path(folder, target))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(os.path.join(root, target), dest)
    write_json(os.path.join(out, 'ai-knowledge', 'records.json'), {'records': records})
    write_json(os.path.join(out, 'ai-knowledge', 'catalog.json'), catalog)
    glossary = knowledge_loader.glossary(docs)
    write_json(os.path.join(out, 'ai-knowledge', 'glossary.json'), {'entries': [_glossary_json(g) for g in glossary]})
    terms = catalog.get('user-terms', {'sections': {}})['sections'].get('rows', [])
    write_json(os.path.join(out, 'ai-knowledge', 'user-terms.json'), {'rows': terms})
    return records


def _load_folder(root, folder):
    """The files of one knowledge folder, parsed as knowledge_loader.load does for the folder it knows."""
    import glob
    docs = {}
    for f in sorted(glob.glob(os.path.join(root, folder, '**', '*.md'), recursive=True)):
        meta, body = knowledge_loader.split(f)
        if meta is None:
            continue
        d = knowledge_loader.Doc(f, meta, body)
        d.id = meta.get('id') or os.path.relpath(f, os.path.join(root, folder))[:-3]
        docs[d.id] = d
    return docs, []


def _export_image_path(folder, target):
    """images/<file> in the repository stays images/<file> in the export; a path inside the knowledge folder drops it."""
    return target[len(folder) + 1:] if target.startswith(folder + '/') else target


def _glossary_json(g):
    return {'term': g['term'], 'meaning': g['meaning'], 'area': g['area'], 'also': g['also'],
            'confusable': ({'term': g['confusable'][0], 'difference': g['confusable'][1]} if g['confusable'] else None),
            'file': g['file'], 'label': g['label'], 'invites': g['invites'],
            'better': ({'name': g['better'][0], 'model': g['better'][1]} if g['better'] else None)}


def export_human_knowledge(root, out):
    base = os.path.join(root, 'human-knowledge')
    copies = []   # (path relative to human-knowledge/ in the export, source path in the repository)
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames.sort()
        for fn in sorted(filenames):
            rel = os.path.relpath(os.path.join(dirpath, fn), base).replace(os.sep, '/')
            if rel == 'README.md':
                continue
            copies.append((rel, 'human-knowledge/' + rel))
    named = set()
    for rel, _src in copies:
        if rel.startswith('notes/') and rel.endswith('.md'):
            with open(os.path.join(base, rel), encoding='utf-8') as f:
                text = f.read()
            named.update(m.group(1) for m in EVIDENCE_REF.finditer(text))
    for ev in sorted(named):
        src = os.path.join(root, 'project', 'sources', 'evidence', ev)
        if not os.path.isfile(src):
            sys.exit(f'knowledge_export: a note names evidence/{ev}, which project/sources/evidence/ does not hold')
        copies.append(('evidence/' + ev, 'project/sources/evidence/' + ev))
    records = []
    for rel, src in copies:
        with open(os.path.join(root, src), 'rb') as f:
            data = f.read()
        dest = os.path.join(out, 'human-knowledge', rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(data)
        records.append({'name': rel, 'fingerprint': fingerprint(data), 'changed': changed_date(root, src)})
    write_json(os.path.join(out, 'human-knowledge', 'records.json'), {'records': records})
    return records


LIST_MARKER = re.compile(r'^\s*[-*]\s+')
OPTION_LINE = re.compile(r'^\s*[-*]\s*([A-Z])\.\s+(.*\S)\s*$')
SECTION = re.compile(r'^## (.+?)\s*$', re.M)


def question_parts(text):
    """The words of a question's scenario and question, and the words of each option (R-E2-036)."""
    m = list(SECTION.finditer(text))
    prompt = ''
    for i, h in enumerate(m):
        if h.group(1).strip().lower() == 'prompt':
            prompt = text[h.end():m[i + 1].start() if i + 1 < len(m) else len(text)]
    scenario, options = [], {}
    for line in prompt.splitlines():
        o = OPTION_LINE.match(line)
        if o:
            options[o.group(1)] = len(o.group(2).split())
        else:
            scenario.extend(LIST_MARKER.sub('', line).split())
    return len(scenario), options


def question_meta(text):
    m = re.search(r'## Metadata\s*```yaml\n(.*?)```', text, re.S)
    return (yaml.safe_load(m.group(1)) if m else None) or {}


def question_records(root, ai_records):
    """One record for each benchmark/questions/L4-*.md file (R-E2-036): the file's text unchanged, the knowledge files it lists
    with their fingerprints, the one file it is about (main_knowledge), the counts the quiz and the exam select by."""
    folder = os.path.join(root, 'benchmark', 'questions')
    prints = {r['id']: r['fingerprint'] for r in ai_records}
    records = []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not (name.startswith('L4-') and name.endswith('.md')):
            continue
        qid = name[:-3]
        with open(os.path.join(folder, name), encoding='utf-8', newline='') as f:
            text = f.read()
        meta = question_meta(text)
        listed = list(meta.get('knowledge') or [])
        for k in listed:
            if k not in prints:
                sys.exit(f'knowledge_export: question {qid} lists knowledge file {k}, which does not exist')
        main = str(meta.get('knowledge_main') or '') or (listed[0] if listed else '')
        if main and main not in listed:
            sys.exit(f'knowledge_export: question {qid} has knowledge_main {main}, which its knowledge list does not hold')
        words, options = question_parts(text)
        am = re.search(r'^## Answers\s*\n(.+)$', text, re.M)
        correct = [a.strip() for a in am.group(1).split(',') if a.strip()] if am else []
        if not options or not correct or any(c not in options for c in correct):
            sys.exit(f'knowledge_export: question {qid} has options {sorted(options)} and answers {correct}')
        records.append({
            'id': qid, 'text': text,
            'knowledge': [{'id': k, 'fingerprint': prints[k]} for k in listed],
            'cites_no_file': not listed,
            **({'main_knowledge': main} if main else {}),
            'attachments': len(meta.get('attachments') or []),
            'options': len(options), 'correct': len(correct),
            'scenario_words': words, 'longest_option_words': max(options.values()),
        })
    return records


def export_questions(root, out, ai_records):
    records = question_records(root, ai_records)
    write_json(os.path.join(out, 'questions', 'records.json'), {'records': records})
    return records


def export(root=ROOT, out=None, commit=None):
    out = out or os.path.join(root, 'export')
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    ai = export_ai_knowledge(root, out)
    human = export_human_knowledge(root, out)
    questions = export_questions(root, out, ai)
    manifest = {'schema_version': SCHEMA_VERSION, 'commit': commit or head_commit(root),
                'ai_knowledge_records': len(ai), 'human_knowledge_records': len(human),
                'question_records': len(questions)}
    write_json(os.path.join(out, 'manifest.json'), manifest)
    return manifest


def main(argv):
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(ROOT, 'export')
    commit = argv[argv.index('--commit') + 1] if '--commit' in argv else None
    m = export(ROOT, out, commit)
    print(f"export written to {out}: {m['ai_knowledge_records']} knowledge records, {m['human_knowledge_records']} files of human-knowledge, {m['question_records']} questions, commit {m['commit'][:12]}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
