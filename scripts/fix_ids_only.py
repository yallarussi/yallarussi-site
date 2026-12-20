#!/usr/bin/env python3
"""
إصلاح v4: كل li.phrase ياخد id فريد. صفر مسح — مفيش عبارة بتتشال.
الاستخدام: python3 fix_ids_only.py SRC_DIR OUT_DIR PAGE...
"""
import re, sys, os, html, json

LI = re.compile(r'<li[^>]*class="phrase[^"]*"[^>]*>')

def attr(tag, name):
    m = re.search(r'\b' + name + r'="([^"]*)"', tag)
    return html.unescape(m.group(1)) if m else None

def stem_for(page, existing):
    if 'شكوى-' in page or page.startswith('شكوى'):
        return 'cmp-1'
    if 'للشكاوى-في-الفندق' in page:
        return 'hub-'
    return 'x-'

def patch(path, src_dir, out_dir):
    h = open(os.path.join(src_dir, path + '.html'), encoding='utf-8').read()
    items = [m.group(0) for m in LI.finditer(h)]
    existing = [attr(t, 'id') for t in items if attr(t, 'id')]
    used = set(existing)
    stem = stem_for(path, used)
    out = h
    added = 0
    for tag in items:
        if attr(tag, 'id'):
            continue
        n = 1
        while True:
            cand = '%s%03d' % (stem, n) if stem.endswith('-') else '%s%02d' % (stem, n)
            if cand not in used:
                break
            n += 1
        used.add(cand)
        new = re.sub(r'(<li[^>]*?class="phrase[^"]*")', r'\1 id="%s"' % cand, tag, count=1)
        assert new != tag and 'id="' in new
        out = out.replace(tag, new, 1)
        added += 1
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, path + '.html'), 'w', encoding='utf-8').write(out)
    # تحقق
    h2 = open(os.path.join(out_dir, path + '.html'), encoding='utf-8').read()
    it2 = [m.group(0) for m in LI.finditer(h2)]
    ids2 = [attr(t, 'id') for t in it2]
    ru1 = [attr(t, 'data-ru') for t in items]
    ru2 = [attr(t, 'data-ru') for t in it2]
    ok = (all(ids2) and len(ids2) == len(set(ids2)) and ru1 == ru2)
    print('%-44s li=%3d كان بلا id=%2d ضفت=%2d بلا id=%d id مكرر=%d محتوى متطابق=%s %s'
          % (path[:44], len(it2), len(items) - len(existing), added,
             sum(1 for i in ids2 if not i), len(ids2) - len(set(ids2)), ru1 == ru2, 'OK' if ok else 'FAIL'))
    return ok, added

if __name__ == '__main__':
    src, outd, pages = sys.argv[1], sys.argv[2], sys.argv[3:]
    ok = True; total = 0
    for p in pages:
        o, a = patch(p, src, outd); ok &= o; total += a
    print('\nإجمالي ids مضافة:', total, '| النتيجة:', 'كل الصفحات سليمة' if ok else 'فيه مخالفة')
    sys.exit(0 if ok else 1)
