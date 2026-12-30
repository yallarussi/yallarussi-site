#!/usr/bin/env python3
"""الروابط الداخلية لصفحات الكلمات: على العنوان النهائي مباشرة، مش على /نطق/<slug>.

كل رابط داخلي بيشاور على /نطق/<slug> بياخد ٣٠١ زيادة، والـ٣٠١ دي على أبطأ حاجة في
الموقع (الموبايل). أول ما خريطة التحويلات تتقلّم، الروابط دي تقع.

المصدر الوحيد للعنوان الجديد: data/natq-paths.json (مبني من functions/natq-map.json).
بيصلّح شكلين في كل صفحات HTML خارج /نطق/:
    href="/نطق/<slug>"        →  href="/كل-الكلمات-الروسية/<حرف>#<slug>"
    "path":"/نطق/<slug>"      →  "path":"/كل-الكلمات-الروسية/<حرف>#<slug>"

الاستخدام:
    python3 scripts/fix_natq_links.py --check   # يعدّ ويطبع، exit 1 لو فيه باقي
    python3 scripts/fix_natq_links.py --apply   # يصلّح ويكتب
"""
import json, os, re, sys, glob, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATHS = os.path.join(ROOT, 'data', 'natq-paths.json')

HREF = re.compile(r'href="/نطق/([^"/]+)"')
PATHF = re.compile(r'"path":"/نطق/([^"]+)"')
# النسبة المئوية كمان: /%D9%86%D8%B7%D9%82/<slug>
HREF_ENC = re.compile(r'href="/%D9%86%D8%B7%D9%82/([^"/]+)"', re.I)
PATHF_ENC = re.compile(r'"path":"/%D9%86%D8%B7%D9%82/([^"]+)"', re.I)


def pages():
    for f in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        yield f
    for d in sorted(os.listdir(ROOT)):
        if d in ('نطق', 'dist', 'node_modules') or not os.path.isdir(os.path.join(ROOT, d)):
            continue
        for f in sorted(glob.glob(os.path.join(ROOT, d, '*.html'))):
            yield f


def main():
    apply = '--apply' in sys.argv
    paths = json.load(open(PATHS, encoding='utf-8'))
    mapped_before = mapped_after = outside = 0
    unknown_slugs, touched = set(), []
    for f in pages():
        s = open(f, encoding='utf-8').read()
        counts = {'mapped': 0, 'after': 0, 'outside': 0}

        def repl(m, kind):
            slug = urllib.parse.unquote(m.group(1))
            new = paths.get(slug)
            if not new:
                counts['outside'] += 1
                unknown_slugs.add(slug)
                return m.group(0)
            counts['mapped'] += 1
            return ('href="%s"' if kind == 'href' else '"path":"%s"') % new

        s2 = HREF.sub(lambda m: repl(m, 'href'), s)
        s2 = HREF_ENC.sub(lambda m: repl(m, 'href'), s2)
        s2 = PATHF.sub(lambda m: repl(m, '"path"'), s2)
        s2 = PATHF_ENC.sub(lambda m: repl(m, '"path"'), s2)
        # بعد التصلّح: كام رابط لسه على /نطق/ وكلمته في الخريطة؟
        for rx, kind in ((HREF, 'href'), (HREF_ENC, 'href'), (PATHF, 'path'), (PATHF_ENC, 'path')):
            for m in rx.finditer(s2):
                if urllib.parse.unquote(m.group(1)) in paths:
                    counts['after'] += 1
        mapped_before += counts['mapped']
        mapped_after += counts['after']
        outside += counts['outside']
        if s2 != s:
            touched.append((os.path.relpath(f, ROOT), counts['mapped']))
            if apply:
                open(f, 'w', encoding='utf-8').write(s2)
    print('%s: %d رابط في %d ملف' % ('اتصلّح' if apply else 'هيتصلّح', mapped_before, len(touched)))
    for name, n in touched[:10]:
        print('   %-50s %d' % (name, n))
    if outside:
        print('بره الخريطة (صفحته القديمة لسه ٢٠٠): %d رابط، %d كلمة' % (outside, len(unknown_slugs)))
    if apply and mapped_after:
        print('FAIL: %d رابط لسه على /نطق/ وكلمته في الخريطة' % mapped_after)
        return 1
    if not apply and mapped_before:
        print('FAIL: %d رابط على /نطق/ وكلمته في الخريطة (شغّل --apply)' % mapped_before)
        return 1
    print('OK: صفر رابط على /نطق/ لكلمة اتحوّلت')
    return 0


if __name__ == '__main__':
    sys.exit(main())
