#!/usr/bin/env python3
"""بوابة hreflang: تاج واحد لكل لغة، ومفيش إشارة لصفحة مش في الـsitemap، وx-default = العربي.

بتفشل لو:
- نفس اللغة معلنة مرتين في صفحة (سواء <link rel="alternate"> أو أي hreflang تاني في الصفحة)
- hreflang بيشاور على رابط مش موجود في الـsitemap
- الصفحة فيها ar و x-default والاتنين مختلفين

    python3 scripts/gate_hreflang.py .
"""
import glob, os, re, sys, urllib.parse
from collections import Counter

root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else '.'
os.chdir(root)

sm = set()
for f in glob.glob('sitemap*.xml'):
    for m in re.findall(r'<loc>([^<]+)</loc>', open(f, encoding='utf-8').read()):
        sm.add(urllib.parse.unquote(m.strip()).rstrip('/'))

files = [p for p in glob.glob('**/*.html', recursive=True) if not p.startswith('.git') and not p.startswith('dist/')]
dup_lang, outside, xdef = [], [], []
for p in files:
    s = open(p, encoding='utf-8', errors='replace').read()
    alts = [(m.group(1), m.group(2)) for m in re.finditer(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', s)]
    every = [m.group(1) for m in re.finditer(r'hreflang="([^"]+)"', s)]
    c = Counter(every)
    if any(v > 1 for v in c.values()):
        dup_lang.append((p, {k: v for k, v in c.items() if v > 1}))
    d = dict(alts)
    for lang, href in alts:
        if urllib.parse.unquote(href).rstrip('/') not in sm:
            outside.append((p, lang, href))
    if 'ar' in d and 'x-default' in d and d['ar'] != d['x-default']:
        xdef.append(p)

print(f'pages={len(files)} sitemap_urls={len(sm)} duplicate_language={len(dup_lang)} outside_sitemap={len(outside)} x_default_not_ar={len(xdef)}')
for p, d in dup_lang[:5]:
    print('  DUPLICATE', p, d)
for p, l, h in outside[:5]:
    print('  OUTSIDE', p, l, h)
for p in xdef[:5]:
    print('  X-DEFAULT', p)
sys.exit(1 if (dup_lang or outside or xdef) else 0)
