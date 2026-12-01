#!/usr/bin/env python3
"""Fetch the author's five Word books from the media store and say whether they changed (R-CONTENT-016 in isvara's content.md).

  python3 project/tools/book_refresh.py [--base URL] [--prefix PREFIX]

Writes each Word file to Books/, compares its fingerprint with human-knowledge/books/books-version.json, rewrites that file
and prints `changed=true|false` (also to $GITHUB_OUTPUT). The conversion that follows is project/tools/book_conversion.py.
Read-only against the store: no token, no upload (figures and Word files reach the store from the author's laptop, R-DEPLOY-005).
"""
import hashlib, json, os, sys, urllib.parse, urllib.request

from table_alignment import DOCX

VERSION_FILE = 'human-knowledge/books/books-version.json'
DEFAULT_BASE = os.environ.get('NEXT_PUBLIC_BOOK_MEDIA_BASE', '')


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r:  # nosec B310 (URL is built from the store's fixed base and a fixed list of file names)
        return r.read()


def main(argv):
    base = (argv[argv.index('--base') + 1] if '--base' in argv else DEFAULT_BASE).rstrip('/')
    prefix = argv[argv.index('--prefix') + 1].strip('/') + '/' if '--prefix' in argv else ''
    if not base:
        sys.exit('book_refresh: give the store address with --base or NEXT_PUBLIC_BOOK_MEDIA_BASE')
    old = json.load(open(VERSION_FILE, encoding='utf-8')) if os.path.exists(VERSION_FILE) else {}
    os.makedirs('Books', exist_ok=True)
    new = {}
    for bid, name in DOCX.items():
        data = fetch(f'{base}/{prefix}downloads/{urllib.parse.quote(name)}')
        open(os.path.join('Books', name), 'wb').write(data)
        new[bid] = hashlib.sha256(data).hexdigest()
        print(f'fetched {bid} ({len(data) / 1048576:.1f} MB) sha256={new[bid][:12]}')
    changed = any(old.get(b) != new[b] for b in DOCX)
    open(VERSION_FILE, 'w', encoding='utf-8', newline='\n').write(json.dumps(new, indent=2) + '\n')
    print(f'changed={str(changed).lower()}')
    if os.environ.get('GITHUB_OUTPUT'):
        open(os.environ['GITHUB_OUTPUT'], 'a').write(f'changed={str(changed).lower()}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
