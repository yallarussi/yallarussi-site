#!/usr/bin/env python3
"""بوابة الفهرس والكارت: لكل قسم، الصفحة = الفهرس = الكارت. البناء يفشل لو واحد اختلف.
نفس سيلكتور المكتب بالظبط: <li class="phrase…" … id="…" … data-ru="…">"""
import re, sys, os, json, glob
root = sys.argv[1] if len(sys.argv) > 1 else '.'
lib = os.path.join(root, 'library.html')
idxp = os.path.join(root, 'data', 'search-index.json')
if not (os.path.exists(lib) and os.path.exists(idxp)):
    print('FAIL: library.html or data/search-index.json is missing'); sys.exit(1)
idx = json.load(open(idxp, encoding='utf-8'))
pages = idx['p']; entries = idx['e']
from collections import Counter
by_sec = Counter(pages[e[3]] for e in entries if 0 <= e[3] < len(pages))
t = open(lib, encoding='utf-8').read()
cards = re.findall(r'<button class="lib-card"[^>]*data-section="([^"]+)"[^>]*>.*?<span class="lib-card__n"[^>]*>([^<]+)</span>', t, re.S)
def ar2n(s):
    return int(re.sub(r'[^0-9]', '', s.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789'))) or 0)
li = re.compile(r'<li[^>]*class="phrase[^"]*"[^>]*>')
bad = []
tot_p = tot_i = tot_c = 0
for sec, num in cards:
    f = os.path.join(root, sec.lstrip('/') + '.html')
    if not os.path.exists(f):
        bad.append('%s: section page missing' % sec); continue
    n_page = 0
    for m in li.finditer(open(f, encoding='utf-8').read()):
        tag = m.group(0)
        if re.search(r'\bid="', tag) and re.search(r'\bdata-ru="', tag):
            n_page += 1
    n_idx = by_sec.get(sec, 0)
    n_card = ar2n(num)
    tot_p += n_page; tot_i += n_idx; tot_c += n_card
    if not (n_page == n_idx == n_card):
        bad.append('%s: page=%d index=%d card=%d' % (sec, n_page, n_idx, n_card))
print('sections: %d | page %d | index %d | card %d' % (len(cards), tot_p, tot_i, tot_c))
if bad:
    print('FAIL: %d sections disagree' % len(bad))
    for b in bad[:30]: print('  -', b)
    sys.exit(1)
print('OK: page = index = card on every section')
