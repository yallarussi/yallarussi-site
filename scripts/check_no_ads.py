#!/usr/bin/env python3
"""مفيش إعلانات على الموقع: لا كارت، لا كود Adsterra، ولا atOptions.

القرار (٢١ ديسمبر): البراندات اللي بتظهر مش مناسبة للموقع، والإيراد سنت واحد على
٤٤٧ ظهور. ads.txt بيفضل زي ما هو؛ اللي بيتشال هو الكود اللي بيرسم الإعلان.
"""
import os, re, sys, glob
root = sys.argv[1] if len(sys.argv) > 1 else '.'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}
bad = []
for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
    rel = os.path.relpath(f, root).replace(os.sep, '/')
    if rel.split('/')[0] in SKIP:
        continue
    t = open(f, encoding='utf-8', errors='replace').read()
    if re.search(r'class="ad-slot"|atOptions|bauval\.org|adsterra', t, re.I):
        bad.append(rel)
print('pages checked: %d | pages still carrying an ad: %d' % (
    sum(1 for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True)
        if os.path.relpath(f, root).replace(os.sep, '/').split('/')[0] not in SKIP), len(bad)))
for b in bad[:20]:
    print('  -', b)
if bad:
    print('FAIL: the ad code is still in the tree')
    sys.exit(1)
print('OK: no ad card and no ad code anywhere in the tree')
