#!/usr/bin/env python3
"""كل مسار أصل في HTML بيتحل من مكان الصفحة نفسها — والفحص إن الملف الناتج موجود فعلًا.
`audio/x.mp3` في /7-days/day-2 بيتحل لـ/7-days/audio/x.mp3 = ٤٠٤، و`/audio/x.mp3` بيوصل."""
import re, sys, os, glob, posixpath
root = sys.argv[1] if len(sys.argv) > 1 else '.'
bad = []
checked = 0
pats = [(re.compile(r'data-audio="([^"]+)"'), 'data-audio'),
        (re.compile(r'\ssrc="([^"]+)"'), 'src'),
        (re.compile(r'<link[^>]+href="([^"]+)"'), 'link')]

def url_of(rel):
    rel = rel.replace(os.sep, '/')
    if rel.endswith('/index.html'):
        return '/' + rel[:-len('index.html')]
    if rel == 'index.html':
        return '/'
    return '/' + rel[:-5] if rel.endswith('.html') else '/' + rel

def exists(path):
    p = path.lstrip('/')
    if path.endswith('/'):
        return os.path.exists(os.path.join(root, p, 'index.html'))
    return os.path.exists(os.path.join(root, p)) or os.path.exists(os.path.join(root, p + '.html'))

for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    rel = os.path.relpath(f, root)
    page_url = url_of(rel)
    base = page_url if page_url.endswith('/') else (posixpath.dirname(page_url) or '') + '/'
    t = open(f, encoding='utf-8', errors='replace').read()
    for rx, kind in pats:
        for m in rx.finditer(t):
            u = m.group(1).strip()
            if not u or u.startswith('#') or u.startswith('data:') or u.startswith('mailto:') or u.startswith('tel:'):
                continue
            if re.match(r'^(https?:)?//', u):
                continue
            if "'+" in u or '${' in u or '{{' in u or '"+' in u:
                continue  # قالب جافاسكربت، مش مسار
            u = u.split('?')[0].split('#')[0]
            checked += 1
            resolved = u if u.startswith('/') else posixpath.normpath(posixpath.join(base, u))
            if not resolved.startswith('/'): resolved = '/' + resolved
            if not exists(resolved):
                bad.append('%s: %s="%s" → %s' % (rel, kind, u, resolved))
print('asset references checked: %d' % checked)
if bad:
    print('FAIL: %d resolve to a file that is not in the build' % len(bad))
    for b in bad[:25]:
        print('  -', b)
    sys.exit(1)
print('OK: every asset reference resolves to a file in the build')
