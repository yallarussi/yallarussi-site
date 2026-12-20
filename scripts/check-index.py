#!/usr/bin/env python3
"""
يفحص فهرس البحث قسم بقسم: عدد العبارات المرندرة على الصفحة == عدد العبارات في الفهرس لنفس القسم.
الاستخدام: python3 check-index.py [مسار الفهرس] [--base https://yallarussi.com]
بيرجّع كود خروج 1 لو فيه قسم مش مطابق.
"""
import json, re, sys, urllib.parse, urllib.request

BASE = 'https://yallarussi.com'
DIR = None
args = [a for a in sys.argv[1:] if not a.startswith('--')]
for i, a in enumerate(sys.argv[1:]):
    if a == '--dir': DIR = sys.argv[i+2]
for a in sys.argv[1:]:
    if a.startswith('--base='): BASE = a.split('=', 1)[1]
IDX = args[0] if args else 'data/search-index.json'

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (check-index)'})
    return urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'replace')

def page_count(path):
    """يعدّ العبارات اللي على الصفحة فعلًا: <li class="phrase…" id="…" data-ru="…">"""
    import os
    try:
        if DIR:
            f = os.path.join(DIR, path.strip('/') + '.html')
            if not os.path.exists(f):
                return None
            h = open(f, encoding='utf-8').read()
        else:
            h = get(BASE + urllib.parse.quote(path))
    except Exception:
        return None
    n = 0
    for m in re.finditer(r'<li[^>]*class="phrase[^"]*"[^>]*>', h):
        tag = m.group(0)
        if re.search(r'\bid="', tag) and re.search(r'\bdata-ru="', tag):
            n += 1
    return n

idx = json.load(open(IDX, encoding='utf-8'))
pages = idx['p']; secs = idx['s']
inidx = {}
for e in idx['e']:
    p = urllib.parse.unquote(pages[e[3]])
    inidx[p] = inidx.get(p, 0) + 1

bad = 0; total_idx = 0; total_page = 0
print(f"{'القسم':44s} {'صفحة':>6s} {'فهرس':>6s} {'فرق':>5s}")
for title, short, path in secs:
    pc = page_count(path)
    ic = inidx.get(path, 0)
    total_idx += ic
    if pc is None:
        print(f"{short[:44]:44s} {'ERR':>6s} {ic:6d} {'?':>5s}"); bad += 1; continue
    total_page += pc
    d = ic - pc
    if d: bad += 1
    print(f"{short[:44]:44s} {pc:6d} {ic:6d} {d:+5d}")
print(f"\nالإجمالي: صفحة {total_page} | فهرس {total_idx} | أقسام مختلفة {bad} من {len(secs)}")
sys.exit(1 if bad else 0)
