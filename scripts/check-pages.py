#!/usr/bin/env python3
"""
بوابة على مستوى الصفحة: أي li.phrase لازم يكون ليه id، ومفيش id مكرر على نفس الصفحة. تكرار النص بين موقفين مسموح.
الاستخدام: python3 check-pages.py FILE... | --urls URL...
كود الخروج 1 لو فيه مخالفة.
"""
import re, sys, html, urllib.parse, urllib.request

def attr(tag, name):
    m = re.search(r'\b' + name + r'="([^"]*)"', tag)
    return html.unescape(m.group(1)) if m else None

def norm(s):
    return ' '.join((s or '').replace('ё','е').replace('Ё','Е').split()).strip().lower().rstrip('.!?')

def check(name, h):
    items = []
    for m in re.finditer(r'<li[^>]*class="phrase[^"]*"[^>]*>', h):
        items.append((attr(m.group(0), 'id'), attr(m.group(0), 'data-ru')))
    noid = [ru for i, ru in items if not i and ru]
    texts = [norm(ru) for i, ru in items if ru]
    dup = len(texts) - len(set(texts))
    ids = [i for i, _ in items if i]
    dupid = len(ids) - len(set(ids))
    # القاعدة: كل li ليه id، ومفيش id مكرر في نفس الصفحة. تكرار النص مسموح (تصميم الصفحة).
    ok = not noid and dupid == 0
    print(f"{name[:44]:46s} li={len(items):3d} بلا id={len(noid):2d} id مكرر={dupid:2d} نص مكرر={dup:2d} {'OK' if ok else 'FAIL'}")
    return ok

args = sys.argv[1:]
if not args:
    print("محتاج ملفات أو --urls"); sys.exit(2)
ok_all = True
if args[0] == '--urls':
    for u in args[1:]:
        h = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'}), timeout=30).read().decode('utf-8','replace')
        ok_all &= check(urllib.parse.unquote(u), h)
else:
    for f in args:
        ok_all &= check(f, open(f, encoding='utf-8').read())
print("\nالنتيجة:", "كل الصفحات سليمة" if ok_all else "فيه صفحات مخالفة")
sys.exit(0 if ok_all else 1)
