#!/usr/bin/env python3
"""بلوك «كلمة كلمة» بيتقسّم من السطر الكامل، مش بيتولّد لوحده.

الكلمة في السياق بتتنطق غير لما تتنطق لوحدها، واللي المتعلّم بيسمعه في التسجيل هو
نطق السياق. البلوك كان بيتولّد بمولّد تاني فبيطلع نطق مختلف عن السطر اللي فوقه
(«أَتَاژِ» مقابل «إِيتَاژِي»)، والصفحة بتتناقض مع نفسها.

    python3 fix_word_by_word.py DIR [--write]
"""
import re, sys, os, glob, html

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
WRITE = '--write' in sys.argv


def split_line(full, n):
    toks = full.split()
    if len(toks) == n:
        return toks
    return None


changed = 0
aligned = 0
unaligned = []
for f in sorted(glob.glob(os.path.join(ROOT, 'عبارات', '*.html'))):
    t = open(f, encoding='utf-8').read()
    iw = t.find('id="words"')
    if iw < 0:
        continue
    m = re.search(r'<p class="phrase__tr"[^>]*>(.*?)</p>', t[:iw], re.S)
    if not m:
        continue
    full = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
    sec = t[iw:]
    items = list(re.finditer(r'(<li><span class="phrase__ru"[^>]*>(?:<a[^>]*>)?.*?(?:</a>)?</span>\s*)<span class="phrase__tr"([^>]*)>(.*?)</span>', sec, re.S))
    if not items:
        continue
    toks = split_line(full, len(items))
    if toks is None:
        unaligned.append((os.path.basename(f), len(items), len(full.split())))
        continue
    aligned += 1
    newsec = sec
    for it, tok in zip(items, toks):
        newsec = newsec.replace(it.group(0), it.group(1) + '<span class="phrase__tr"%s>%s</span>' % (it.group(2), html.escape(tok, quote=False)), 1)
    if newsec != sec:
        changed += 1
        if WRITE:
            open(f, 'w', encoding='utf-8').write(t[:iw] + newsec)
print('pages aligned to the full line: %d | pages changed: %d | pages that do not align: %d'
      % (aligned, changed, len(unaligned)))
for u in unaligned[:10]:
    print('  unaligned:', u)
