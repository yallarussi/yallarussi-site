#!/usr/bin/env python3
"""كل نطق في بلوك «كلمة كلمة» لازم يكون موجود بالحرف في السطر الكامل فوقه.

البلوك كان بيتولّد بمولّد تاني فبيقول «أَتَاژِ» والسطر بيقول «إِيتَاژِي»، والصفحة
بتتناقض مع نفسها. البلوك بقى تقسيم للسطر نفسه، والبوابة دي بتمنع أي كلمة ترجع
تختلف عنه — مفيش استثناءات.
"""
import os, re, sys, glob, html

root = sys.argv[1] if len(sys.argv) > 1 else '.'
bad = []
pages = 0
for f in sorted(glob.glob(os.path.join(root, 'عبارات', '*.html'))):
    t = open(f, encoding='utf-8', errors='replace').read()
    iw = t.find('id="words"')
    if iw < 0:
        continue
    m = re.search(r'<p class="phrase__tr"[^>]*>(.*?)</p>', t[:iw], re.S)
    if not m:
        continue
    full = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
    items = re.findall(r'<li><span class="phrase__ru"[^>]*>(?:<a[^>]*>)?(.*?)(?:</a>)?</span>\s*<span class="phrase__tr"[^>]*>(.*?)</span>', t[iw:], re.S)
    pages += 1
    for ru, ar in items:
        ar = html.unescape(re.sub(r'<[^>]+>', '', ar)).strip()
        if not ar:
            continue
        if ar not in full:
            bad.append('%s: %r (%s) is not in the line %r' % (
                os.path.basename(f), ar, html.unescape(re.sub(r'<[^>]+>', '', ru)).strip(), full))
print('phrase pages checked: %d | words that disagree with the line: %d' % (pages, len(bad)))
for b in bad[:20]:
    print('  -', b)
if bad:
    print('FAIL: a word in the block is not in the line above it')
    sys.exit(1)
print('OK: every word in every block is in its own line')
