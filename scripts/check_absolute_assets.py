#!/usr/bin/env python3
"""كل مسار أصل في HTML لازم يبدأ بـ/ أو http — المسار النسبي بيتحل من مكان الصفحة ويرجع ٤٠٤."""
import re, sys, os, glob
root = sys.argv[1] if len(sys.argv) > 1 else '.'
bad = []
root_relative = []
pats = [(re.compile(r'data-audio="([^"]+)"'), 'data-audio'),
        (re.compile(r'\ssrc="([^"]+)"'), 'src'),
        (re.compile(r'<link[^>]+href="([^"]+)"'), 'link href')]
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    t = open(f, encoding='utf-8', errors='replace').read()
    for rx, kind in pats:
        for m in rx.finditer(t):
            u = m.group(1).strip()
            if not u or u.startswith('/') or u.startswith('#') or u.startswith('data:'):
                continue
            if re.match(r'^(https?:)?//', u):
                continue
            rel = os.path.relpath(f, root)
            depth = rel.count(os.sep)
            if depth == 0:
                root_relative.append('%s: %s="%s"' % (rel, kind, u))
            else:
                bad.append('%s: %s="%s"' % (rel, kind, u))
print('html files checked: %d' % len(glob.glob(os.path.join(root, '**', '*.html'), recursive=True)))
if bad:
    print('FAIL: %d relative asset paths' % len(bad))
    for b in bad[:25]:
        print('  -', b)
    sys.exit(1)
if root_relative:
    print('note: %d relative paths on root-level pages (they resolve correctly there)' % len(root_relative))
print('OK: every asset path on a page inside a folder is absolute')
