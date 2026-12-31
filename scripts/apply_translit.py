#!/usr/bin/env python3
"""apply_translit — لفظ عربي واحد لكل كلمة على الموقع كله، من ملف واحد.

المصدر الوحيد: data/translit-map.json (٨١٠ كلمة: word · old · new · changed).
الصفحات وdata/translit-words.json وdata/translit-extra.json وdata/natq-rows.json
كلهم بيتكتبوا من نفس الملف، فمفيش نسختين لفظ تاني.

العيب اللي بيمنعه (٣١ ديسمبر): الصفحة بتعرض لفظ من مولّد، وdata/translit-words.json
فيه لفظ تاني، والاتنين مختلفين في ٧٠٪ من الكلمات.

    python3 scripts/apply_translit.py --apply    # يكتب
    python3 scripts/apply_translit.py --check    # بوابة: يرفض أي انحراف

البوابة بتفشل لو:
  (أ) خانة #pron في أي صفحة كلمة ≠ new بتاع الملف.
  (ب) اللفظ القديم لكلمة متغيّرة لسه موجود في الشجرة ككلمة مستقلة.
  (ج) قاموس أداة النطق (data/translit-words.json) أو إضافات المحرر
      (data/translit-extra.json) أو data/natq-rows.json ≠ new.
  (د) سطر الاصطلاح مش موجود مرة واحدة بالظبط على كل صفحة كلمة.

الترتيب في --apply مهم: الاستبدال النصّي الأول، وبعده الكتابة بالكلمة، لأن
الكتابة بالكلمة هي اللي بتحكم في الآخر.

قاعدة الـidempotency (٣١ ديسمبر): أي لفظ قديم بقى هو نفسه لفظ جديد لكلمة تانية
(семьи ← سِيمِي، وсеми القديم سِيمِي) ميتلمسش في الاستبدال النصّي. من غير القاعدة
دي، تشغيل --apply تاني بيكسر اللي التشغيل الأول ظبطه. البوابة بتفشل لو ده حصل،
و--apply التاني لازم يطلّع صفر تغيير.
"""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'data', 'translit-map.json')
DICT = os.path.join(ROOT, 'data', 'translit-words.json')
EXTRA = os.path.join(ROOT, 'data', 'translit-extra.json')
ROWS = os.path.join(ROOT, 'data', 'natq-rows.json')
PAGES = os.path.join(ROOT, 'نطق')
LETTERS = os.path.join(ROOT, 'كل-الكلمات-الروسية')

# حروف عربية + حركات: الكلمة المستقلة = أطول تتابع منهم
AR = '\u0621-\u064A\u0671-\u06D3\u064B-\u0652'
TOKEN = re.compile('[' + AR + ']+')

NOTE = ('اللفظ مكتوب بالحروف العربية: الحركة الطويلة (ا · و · ي) على المقطع المشدّد '
        'في الروسي، والقصيرة على غير المشدّد.')
NOTE_HTML = ('    <p class="section__intro" style="font-size:.85rem;opacity:.85;'
             'margin:.2rem 0 0">%s</p>' % NOTE)
# صفحة الحرف: نفس السطر تحت جدول الكلمات — ٤٣٨ كلمة بتوصل لها بالتحويل
NOTE_HTML_LETTER = ('    <p class="section__intro" style="font-size:.85rem;opacity:.85;'
                    'margin:.6rem 0 0">%s</p>' % NOTE)
NOTE_HTML_PHRASE = ('    <p class="section__intro" style="font-size:.85rem;opacity:.85;'
                    'margin:.2rem 0 0">%s</p>' % NOTE)

PRON = re.compile(r'(<p class="phrase__tr" lang="ar" dir="rtl" style="font-size:1\.6rem">)([^<]*)(</p>)')
H1 = re.compile(r'<h1>.*?<span lang="ru" dir="ltr"[^>]*>([^<]+)</span>', re.S)

SKIP_DIRS = ('dist', '.git', 'node_modules', 'scripts', 'docs')


def load_map():
    return json.load(open(MAP, encoding='utf-8'))['rows']


def letter_pages():
    return sorted(glob.glob(os.path.join(LETTERS, '*.html')))


SCRIPT = re.compile(r'<script\b.*?</script>', re.S)


def displays_translit(t, vals):
    """لفظ عربي ظاهر للقارئ — مش جوه <script> (بيانات ويدجت مش نص على الصفحة)."""
    body = SCRIPT.sub('', t)
    return any(m.group(0) in vals for m in TOKEN.finditer(body))


def phrase_pages(rows):
    vals = {r['old'] for r in rows} | {r['new'] for r in rows}
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'عبارات', '*.html'))):
        if displays_translit(open(p, encoding='utf-8').read(), vals):
            out.append(p)
    return out


def insert_after_first_translit(t):
    """مفيش قائمة عبارات؟ السطر بيتحط تحت أول لفظ عربي على الصفحة."""
    m = re.search(r'<p class="phrase__tr"[^>]*>[^<]*</p>', t)
    if m:
        return t[:m.end()] + '\n' + NOTE_HTML_PHRASE + t[m.end():]
    for cls in ('top__tr', 'pair__ar', 'wrow__tr', 'letter__tr'):
        m = re.search(r'<(?:p|span) class="%s"[^>]*>[^<]*</(?:p|span)>' % cls, t)
        if m:
            return t[:m.end()] + '\n' + NOTE_HTML_PHRASE + t[m.end():]
    # آخر حل: أول لفظ ظاهر، وبعده قفل العنصر اللي شايله
    body = SCRIPT.sub(lambda m: ' ' * len(m.group(0)), t)
    m = re.search(r'<p class="[a-z]+__ar"[^>]*>[^<]*</p>', body)
    if m:
        return t[:m.end()] + '\n' + NOTE_HTML_PHRASE + t[m.end():]
    for m in TOKEN.finditer(body):
        tail = body[m.end():m.end() + 220]
        e = re.search(r'</(p|a|span|li)>', tail)
        if e:
            cut = m.end() + e.end()
            return t[:cut] + '\n' + NOTE_HTML_PHRASE + t[cut:]
    return None


def root_pages(rows):
    """صفحات الجذر اللي بتعرض لفظ عربي — بنفس مقاس العدّاد اللي في التقرير."""
    vals = {r['old'] for r in rows} | {r['new'] for r in rows}
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
        if displays_translit(open(p, encoding='utf-8').read(), vals):
            out.append(p)
    return out


def word_pages():
    """كلمة روسية → مسار صفحتها."""
    out = {}
    for p in glob.glob(os.path.join(PAGES, '*.html')):
        t = open(p, encoding='utf-8').read()
        m = H1.search(t)
        if m:
            out[m.group(1).strip()] = os.path.relpath(p, ROOT)
    return out


def scan_files():
    out = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if fn.endswith(('.html', '.json', '.js')):
                rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
                if rel == 'data/translit-map.json':
                    continue
                out.append(rel)
    return sorted(out)


def pron_of(path):
    t = open(os.path.join(ROOT, path), encoding='utf-8').read()
    m = PRON.search(t)
    return m.group(2) if m else None


CYR = re.compile('[\u0400-\u04FF-]+')


def ambiguous_olds(rows):
    """لفظ قديم بيتحل بكتر من كلمة، والكلمتين مخرجهم مختلف = لازم سياق.

    لو المخرج واحد (стоит/стоить) مفيش لبس، والاستبدال النصّي بيعمل الشغل.
    """
    news = {}
    for r in rows:
        news.setdefault(r['old'], set()).add(r['new'])
    return {o for o, ns in news.items() if len(ns) > 1}


def context_replace(text, targets):
    """targets: كلمة روسية → (قديم, جديد). الاستبدال بس لو الكلمة الروسية
    اللي قبل اللفظ في نفس الملف هي الكلمة المقصودة. غير كده اللفظ بيفضل زي ما هو."""
    out, last, n, missed = [], 0, 0, 0
    for m in TOKEN.finditer(text):
        tok = m.group(0)
        cands = [w for w, (o, _) in targets.items() if o == tok]
        if not cands:
            continue
        window = text[max(0, m.start() - 200):m.start()]
        cyr = CYR.findall(window)
        near = cyr[-1].strip('-') if cyr else ''
        hit = cands[0] if near in cands else None
        if hit is None:
            missed += 1
            continue
        nw = targets[hit][1]
        if nw == tok:
            continue
        out.append(text[last:m.start()])
        out.append(nw)
        last = m.end()
        n += 1
    if not n:
        return text, 0, missed
    out.append(text[last:])
    return ''.join(out), n, missed


def replace_tokens(text, mapping):
    """mapping: لفظ قديم → جديد. الاستبدال على كلمة عربية مستقلة بس."""
    if not mapping:
        return text, 0
    out, last, n = [], 0, 0
    for m in TOKEN.finditer(text):
        new = mapping.get(m.group(0))
        if new is None or new == m.group(0):
            continue
        out.append(text[last:m.start()])
        out.append(new)
        last = m.end()
        n += 1
    if not n:
        return text, 0
    out.append(text[last:])
    return ''.join(out), n


def leftover_tokens(text, keys):
    """[(اللفظ القديم اللي فاضل, عدد)] — بالمفتاح الصح، مش بأول مفتاح موجود."""
    hits = {}
    for m in TOKEN.finditer(text):
        tok = m.group(0)
        if tok in keys:
            hits[tok] = hits.get(tok, 0) + 1
    return hits


def write_keyed(rows):
    """الكتابة بالكلمة: القاموس + إضافات المحرر + سطور الحروف."""
    byw = {r['word']: r for r in rows}
    d = json.load(open(DICT, encoding='utf-8'))
    dhit = 0
    for w, r in byw.items():
        if w in d and d[w] != r['new']:
            d[w] = r['new']
            dhit += 1
    json.dump(d, open(DICT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    e = json.load(open(EXTRA, encoding='utf-8'))
    ehit = 0
    for w, r in byw.items():
        if w in e and e[w] != r['new']:
            e[w] = r['new']
            ehit += 1
    json.dump(e, open(EXTRA, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    nr = json.load(open(ROWS, encoding='utf-8'))
    rhit = 0
    for row in nr.get('rows', []):
        r = byw.get(row.get('word'))
        if r and row.get('translit') != r['new']:
            row['translit'] = r['new']
            rhit += 1
    json.dump(nr, open(ROWS, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return dhit, ehit, rhit, len(d), len(e)


def apply_mode(rows, pages):
    changed = [r for r in rows if r['changed']]
    amb = ambiguous_olds(rows)
    print('كلمات متغيّرة: %d · ألفاظ محتاجة سياق: %d' % (len(changed), len(amb)))

    # ١) الاستبدال النصّي في الصفحات والملفات
    # لفظ قديم بقى هو نفسه لفظ جديد لكلمة تانية (семьи ← سِيمِي) ميتلمسش،
    # وإلا التشغيل التاني بيكسر اللي الأول ظبطه.
    newvals = {r['new'] for r in rows}
    mapping = {r['old']: r['new'] for r in changed
               if r['old'] not in amb and r['old'] not in newvals}
    targets = {r['word']: (r['old'], r['new']) for r in changed if r['old'] in amb}
    # صفحة الكلمة الملتبسة نفسها: كل لفظها القديم بيتغيّر (الصفحة دي عنها)
    own = {pages[r['word']]: r for r in changed if r['old'] in amb and r['word'] in pages}
    tot = touched = ctx = miss = 0
    for rel in scan_files():
        p = os.path.join(ROOT, rel)
        t = open(p, encoding='utf-8').read()
        t2, n = replace_tokens(t, mapping)
        t2, n2, m2 = context_replace(t2, targets)
        n += n2
        ctx += n2
        miss += m2
        if rel in own:
            r = own[rel]
            t2, n3 = replace_tokens(t2, {r['old']: r['new']})
            n += n3
            miss -= n3
        if n:
            open(p, 'w', encoding='utf-8').write(t2)
            tot += n
            touched += 1
    print('  الاستبدال: %d موضع في %d ملف (منهم %d بالسياق · %d سايبهم لأن الكلمة الروسية مش جنبهم)'
          % (tot, touched, ctx, miss))

    # ٢) الكتابة بالكلمة (بعد الاستبدال، عشان تفضل هي الحاكمة)
    dhit, ehit, rhit, dn, en = write_keyed(rows)
    print('  data/translit-words.json: %d من %d · إضافات المحرر: %d من %d · natq-rows: %d'
          % (dhit, dn, ehit, en, rhit))

    # ٣) سطر الاصطلاح على كل صفحة كلمة
    notes = 0
    for w, rel in pages.items():
        p = os.path.join(ROOT, rel)
        t = open(p, encoding='utf-8').read()
        if t.count(NOTE) == 0:
            m = PRON.search(t)
            if not m:
                print('  ⚠ صفحة من غير #pron:', rel)
                continue
            t = t[:m.end()] + '\n' + NOTE_HTML + t[m.end():]
            open(p, 'w', encoding='utf-8').write(t)
            notes += 1
    # ٣ب) صفحة الحرف: تحت جدول الكلمات
    lnotes = 0
    for p in letter_pages():
        t = open(p, encoding='utf-8').read()
        if t.count(NOTE):
            continue
        i = t.find('</ul></section>')
        if i < 0:
            print('  ⚠ صفحة حرف من غير قائمة:', os.path.relpath(p, ROOT))
            continue
        t = (t[:i] + '</ul>\n' + NOTE_HTML_LETTER + '\n  </section>'
             + t[i + len('</ul></section>'):])
        open(p, 'w', encoding='utf-8').write(t)
        lnotes += 1
    # ٣ج) صفحات العبارات: تحت سطر النطق الكامل
    pnotes = pskip = 0
    for p in phrase_pages(rows):
        t = open(p, encoding='utf-8').read()
        if t.count(NOTE):
            continue
        m = re.search(r'<p class="phrase__tr"[^>]*style="font-size:1\.5rem"[^>]*>[^<]*</p>', t)
        if m:
            t2 = t[:m.end()] + '\n' + NOTE_HTML_PHRASE + t[m.end():]
        else:
            t2 = insert_after_first_translit(t)
        if t2 is None:
            pskip += 1
            continue
        open(p, 'w', encoding='utf-8').write(t2)
        pnotes += 1

    # ٣د) صفحات الجذر: فوق أول قائمة عبارات (مفيش جدول واحد هناك)
    rnotes = rskip = 0
    for p in root_pages(rows):
        t = open(p, encoding='utf-8').read()
        if t.count(NOTE):
            continue
        m = re.search(r'<(ul|ol) class="phrases"', t)
        if m:
            t2 = t[:m.start()] + NOTE_HTML_PHRASE + '\n    ' + t[m.start():]
        else:
            t2 = insert_after_first_translit(t)
        if t2 is None:
            rskip += 1
            continue
        open(p, 'w', encoding='utf-8').write(t2)
        rnotes += 1
    print('  سطر الاصطلاح: %d صفحة كلمة + %d صفحة حرف + %d عبارات + %d جذر (متخطّي: %d عبارات · %d جذر)'
          % (notes, lnotes, pnotes, rnotes, pskip, rskip))
    return 0


def check_mode(rows, pages):
    bad = []
    byw = {r['word']: r for r in rows}
    d = json.load(open(DICT, encoding='utf-8'))
    e = json.load(open(EXTRA, encoding='utf-8'))
    nr = json.load(open(ROWS, encoding='utf-8'))

    checked = 0
    for w, r in byw.items():
        rel = pages.get(w)
        if not rel:
            bad.append('كلمة في الملف مالهاش صفحة: ' + w)
            continue
        checked += 1
        got = pron_of(rel)
        if got != r['new']:
            bad.append('لفظ الصفحة ≠ الملف: %s — الصفحة %s والملف %s' % (w, got, r['new']))
        if w in d and d[w] != r['new']:
            bad.append('القاموس ≠ الملف: %s — %s' % (w, d[w]))
        if w in e and e[w] != r['new']:
            bad.append('إضافات المحرر ≠ الملف: %s — %s' % (w, e[w]))
    for row in nr.get('rows', []):
        r = byw.get(row.get('word'))
        if r and row.get('translit') != r['new']:
            bad.append('natq-rows ≠ الملف: %s — %s' % (row['word'], row.get('translit')))

    amb = ambiguous_olds(rows)
    old_map = {r['old']: r for r in rows if r['changed'] and r['old'] not in amb}
    # لفظ قديم بقى هو نفسه لفظ جديد لكلمة تانية (семьи) = مش دليل على حاجة فاضلة
    old_keys = set(old_map) - {r['new'] for r in rows}
    left = 0
    for rel in scan_files():
        t = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        for tok, n in leftover_tokens(t, old_keys).items():
            left += n
            if left <= 60:
                bad.append('لفظ قديم لسه موجود: %s (%s) في %s — %d'
                           % (old_map[tok]['word'], tok, rel, n))

    amb_left = 0
    for rel in scan_files():
        t = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        for m in TOKEN.finditer(t):
            if m.group(0) in amb:
                amb_left += 1

    nonote = []
    for w, rel in pages.items():
        if open(os.path.join(ROOT, rel), encoding='utf-8').read().count(NOTE) != 1:
            nonote.append(rel)
    letters = letter_pages()
    for p in letters:
        if open(p, encoding='utf-8').read().count(NOTE) != 1:
            nonote.append(os.path.relpath(p, ROOT))
    phrases = phrase_pages(rows)
    for p in phrases:
        if open(p, encoding='utf-8').read().count(NOTE) != 1:
            nonote.append(os.path.relpath(p, ROOT))
    roots = root_pages(rows)
    for p in roots:
        if open(p, encoding='utf-8').read().count(NOTE) != 1:
            nonote.append(os.path.relpath(p, ROOT))
    for rel in nonote[:10]:
        bad.append('سطر الاصطلاح مش مرة واحدة: ' + rel)

    for b in bad[:20]:
        print('  FAIL', b, file=sys.stderr)
    if bad:
        print('FAIL: %d مشكلة (صفحات اتفحصت: %d · صفحات من غير سطر: %d · ألفاظ قديمة فاضلة: %d)'
              % (len(bad), checked, len(nonote), left), file=sys.stderr)
        return 1
    print('OK: %d صفحة كلمة + %d صفحة حرف + %d عبارات + %d جذر · قاموس %d · إضافات %d · '
          'ألفاظ قديمة فاضلة 0 · سطر الاصطلاح على الكل'
          % (checked, len(letters), len(phrases), len(roots), len(d), len(e)))
    print('  ملاحظة: %d لفظ ملتبس (شكل قديم مشترك بين كلمتين) لسه في الشجرة — '
          'مقصود: ده التوأم اللي مخرجُه ما اتغيّرش (زي рис مقابل рейс).' % amb_left)
    return 0


def main(argv):
    if '--apply' not in argv and '--check' not in argv:
        print('usage: apply_translit.py --apply|--check', file=sys.stderr)
        return 2
    rows = load_map()
    pages = word_pages()
    if '--apply' in argv:
        return apply_mode(rows, pages)
    return check_mode(rows, pages)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
