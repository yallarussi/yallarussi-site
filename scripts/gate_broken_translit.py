#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gate_broken_translit — اللفظ العربي المكسور: حروف عربية شكلها لفظ، وفيه واحد من تلات عيوب.

العيوب (كلها فشل، مش تحذير):
  ١. حرف متكرر ٣ مرات ورا بعض — «ييي» في آخر ‑ия/‑ие بعد ما اللفظ رجع لصيغته القديمة.
  ٢. اللفظ بيبدأ بحركة — أول حرف ساقط.
  ٣. حركتين مختلفين على ساكن — «أَڤَِكَ».

الشدّة (U+0651) مع أي حركة مسموحة: «شُّوتْ» · «لُوبِّي» عربي صح، مش كسر.

الفحص على «نص شكله لفظ» بس: حروف عربية + حركتين على الأقل، ومن غير لاتيني/روسي/أرقام.
كده الزخرفة والكلام العادي مش بيتقاسوا.

    python3 scripts/gate_broken_translit.py [dir]     # الافتراضي . — الشجرة أو dist
    python3 scripts/gate_broken_translit.py --live    # نفس الشروط على اللايف، الصفحات اللي في
                                                     # data/translit-live-check.json
Exit 0 = صفر لفظ مكسور · Exit 1 = فيه، وباسم الملف واللفظ.
"""
import glob, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 'https://yallarussi.com'
LIST = os.path.join(ROOT, 'data', 'translit-live-check.json')

# حروف عربية + الفارسية اللي الموقع بيستخدمها في النطق (پ چ ژ گ ڤ) + تطويل.
# من غير الأرقام (٠٦٦٠-٠٦٦٩) والفاصلة العربية: دول مش حروف، وكانوا بيقسموا اللفظ.
AR = '\u0621-\u064A\u066E-\u06D3\u06FA-\u06FF\u0640'
HARAKA = '\u064B-\u0652'                        # حركات (فتحة… سكون) + تنوين
SHADDA = '\u0651'
TOKEN = re.compile('[%s%s]+' % (AR, HARAKA))
VOWELS = '\u064E\u0650\u064F'                   # فتحة · كسرة · ضمة
REPEAT3 = re.compile('([%s])\\1\\1' % AR)
TWO_VOWELS = re.compile('[%s][%s]' % (VOWELS, VOWELS))


def looks_like_word(tok):
    """لفظ: حرفين عربيين على الأقل + حركتين على الأقل."""
    letters = sum(1 for c in tok if re.match('[%s]' % AR, c))
    marks = sum(1 for c in tok if HARAKA[0] <= c <= HARAKA[-1])
    return letters >= 2 and marks >= 2


def faults(tok):
    """(رقم الشرط، النص) لكل عيب في اللفظ."""
    out = []
    m = REPEAT3.search(tok)
    if m:
        out.append((1, m.group(0)))
    if tok and HARAKA[0] <= tok[0] <= HARAKA[-1]:
        out.append((2, tok[0]))
    for m in TWO_VOWELS.finditer(tok):
        # استثناء الشدّة: حركة قبلها أو بعدها شدّة = عربي صح
        before = tok[m.start() - 1] if m.start() else ''
        after = tok[m.end()] if m.end() < len(tok) else ''
        if before == SHADDA or after == SHADDA:
            continue
        out.append((3, m.group(0)))
    return out


BLOCK = ('p|div|li|ul|ol|td|th|tr|table|h[1-6]|br|section|article|header|footer|nav|'
         'figure|figcaption|main|aside|blockquote|dt|dd|dl|tbody|thead|caption|option|select')


def text_of(html):
    """نص الصفحة اللي بيتقرا: السكريبت والستايل بيتشالوا، الوسوم السطرية بتتشال من غير
    مسافة (عشان وسم جوه الكلمة ميفصلهاش)، ووسوم السطر بتتحوّل مسافة."""
    h = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', html, flags=re.S | re.I)
    h = re.sub(r'</?(?:%s)\b[^>]*>' % BLOCK, ' ', h, flags=re.I)
    h = re.sub(r'<[^>]+>', '', h)
    return h.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&quot;', '"')


def check_text(html):
    """{الشرط: [الألفاظ]} — الألفاظ المكسورة في نص الصفحة."""
    found = {}
    for tok in TOKEN.findall(text_of(html)):
        if not looks_like_word(tok):
            continue
        for cond, bit in faults(tok):
            found.setdefault(cond, []).append(tok)
    return found


def files_of(target):
    if os.path.isfile(target):
        return [target]
    out = []
    for f in sorted(glob.glob(os.path.join(target, '**', '*.html'), recursive=True)):
        rel = os.path.relpath(f, target)
        if rel.split(os.sep)[0] in ('dist', 'scripts', '.git', 'docs'):
            continue
        out.append(f)
    return out


def report(hits, pages, label):
    total = sum(len(v) for v in hits.values())
    print('%s: %d صفحة · ألفاظ مكسورة: %d' % (label, pages, total))
    for cond, name in ((1, 'حرف مكرر ٣ مرات'), (2, 'بداية بحركة'), (3, 'حركتين على ساكن')):
        if hits.get(cond):
            uniq = sorted(set(hits[cond]))
            print('  شرط %d (%s): %d لفظ — %s' % (cond, name, len(uniq), ' · '.join(uniq[:6])))
    return total


def live(paths):
    def one(p):
        u = BASE + urllib.parse.quote(p, safe='/') + '?bt=1'
        req = urllib.request.Request(u, headers={'User-Agent': 'broken-translit-check/1.0'})
        for _ in range(2):
            try:
                with urllib.request.urlopen(req, timeout=25) as r:
                    return p, r.read().decode('utf-8', 'replace')
            except Exception:
                pass
        return p, None
    # الصفحات بتلحق الديبلويم الجديد بعد ثواني على الـPoPs. أول عدّاد بعد النشر على طول
    # قرا ٣٢٣ لفظ مكسور وهو منشور سليم، وبعد دقيقتين صفر. فالصفحات اللي فيها عيب بس
    # بتتعاد ٣ مرات بـ٢٠ ثانية، والشرط النهائي زي ما هو: صفر أو فشل.
    def read(subset):
        with ThreadPoolExecutor(max_workers=8) as ex:
            return list(ex.map(one, subset))
    res = read(paths)
    for attempt in range(1, 4):
        if not any(check_text(h).values() for _, h in res if h):
            break
        again = [p for p, h in res if h and check_text(h)]
        print('  إعادة فحص %d/3 بعد 20s (اللي فيه لفظ مكسور: %d)' % (attempt, len(again)))
        time.sleep(20)
        fresh = {p: h for p, h in read(again)}
        res = [(p, fresh.get(p, h)) for p, h in res]
    hits, bad, seen = {}, [], 0
    for p, html in res:
        if html is None:
            bad.append(p)
            continue
        seen += 1
        for cond, words in check_text(html).items():
            hits.setdefault(cond, []).extend(words)
    total = report(hits, seen, 'اللايف')
    if bad:
        print('FAIL: %d صفحة مش مقروءة من اللايف — الفحص مش هيعدّي من غير قراءة: %s'
              % (len(bad), ', '.join(bad[:5])))
        return 1
    if total:
        print('FAIL: اللفظ المكسور لسه على اللايف')
        return 1
    print('OK: صفر لفظ مكسور على اللايف')
    return 0


def main():
    if '--live' in sys.argv:
        paths = json.load(open(LIST, encoding='utf-8'))
        return live(paths)
    target = next((a for a in sys.argv[1:] if not a.startswith('-')), '.')
    hits, files = {}, files_of(target)
    for f in files:
        html = open(f, encoding='utf-8', errors='replace').read()
        for cond, words in check_text(html).items():
            hits.setdefault(cond, []).extend(words)
            for w in words[:2]:
                print('  FAIL %s — شرط %d: %s' % (os.path.relpath(f, target), cond, w), file=sys.stderr)
    total = report(hits, len(files), target)
    if total:
        print('FAIL: %d لفظ مكسور في %d صفحة' % (total, len(files)), file=sys.stderr)
        return 1
    print('OK: صفر لفظ مكسور في %d صفحة' % len(files))
    return 0


if __name__ == '__main__':
    sys.exit(main())
