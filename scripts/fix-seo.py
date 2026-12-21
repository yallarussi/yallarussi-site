#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix-seo.py — إصلاح الفهرسة والشكل في نتيجة البحث لـyallarussi.com

بيعمل تلات حاجات على صفحات HTML مبنية:
 ١. الوصف (meta description): مبيقفش في نص كلمة. لو أطول من ١٥٥ حرف أو بينتهي
    في نص كلمة، بيقطع عند آخر نهاية جملة/جملة فرعية قبل الحد. النص نفسه ما بيتغيّرش.
 ٢. العنوان (title): لو أطول من ٦٠ حرف واسم البراند في الآخر، بيتشال البراند
    (اسم البراند هو اللي جوجل بيقطعه، فالعبارة أولى). مفيش صياغة جديدة.
 ٣. JSON-LD: بيضيف النوع الناقص بس، ومبيكررش اللي موجود:
    - صفحات الأقسام الخمسة → CollectionPage + ItemList (من روابط الصفحة نفسها)
    - /عبارات/* و /نطق/* و /en/russian-letter-* → LearningResource
    - /عبارات/* و /en/russian-letter-* → BreadcrumbList (نطق عنده واحد بالفعل)
    مفيش Course: جوجل بيلزمها provider و offers.

الاستخدام:
  python3 fix-seo.py DIR            # تقرير بس، مفيش كتابة
  python3 fix-seo.py DIR --write    # يكتب، وبيعمل seo-changes.csv

بيشتغل على أي مجلد فيه صفحات مبنية (مش على الريبو نفسه). آمن يتشغّل كذا مرة.
"""
import os, re, sys, json, html, io, csv, urllib.parse

LIMIT_DESC = 155
LIMIT_TITLE = 60
BRAND = ['| Yalla Russi', '· Yalla Russi', '— Yalla Russi', '| يلا روسي', '· يلا روسي', '— يلا روسي']
SENT_END = '.!?؟।'
STOP = {'and','or','with','of','to','the','a','an','for','in','on','from','but','that','من','في','و','على','مع','أن','إلى','عن','اللي','ده','دي'}
CLAUSE_END = '،؛:—·,;'
COLLECTIONS = {
    '/دروس-الروسي': ('دروس الروسي', 'ar'),
    '/كل-العبارات-الروسية': ('كل العبارات الروسية', 'ar'),
    '/قواعد-الروسي': ('قواعد الروسي', 'ar'),
    '/الأرقام-بالروسي': ('الأرقام والوقت بالروسي', 'ar'),
}
# نصوص مكتوبة بالقلم، مش مقصوصة — بتتغلب على أي قصّ
OVERRIDES = {
    ('/en/', 'description'): "Practical Russian for tourism work: serving Russian guests in hotels, restaurants and shops, with Cyrillic, pronunciation, meaning and audio.",
    ('/tr/', 'title'): "Turizm için pratik Rusça: otel, restoran ve dükkânda konuşma",
    ('/tr/', 'description'): "Turizmde çalışanlar için Rusça: Rus misafirlerle konuşurken gereken hazır ifadeler, Kiril harfleri, Türkçe okunuşu ve ses",
    ('/الحروف-والأصوات-بالروسي', 'description'): "كل حروف الروسي الـ٣٣ بالترتيب: شكل الحرف الكبير والصغير، الصوت اللي بيعمله بالعربي، وكلمة مثال بالروسي مع معناها بالمصري، وصوت للحرف وللكلمة.",
}

def unesc(s):
    return html.unescape(s).strip()

def esc(s):
    return s.replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;').replace('>', '&gt;')

def clean_desc(d, limit=LIMIT_DESC):
    """يقص عند نهاية جملة أو جملة فرعية، مش في نص كلمة ولا بعد فاصلة معلّقة."""
    d = unesc(d).strip()
    if not d:
        return d, False
    TRAIL = ' \t،؛:—·,;'
    # الوصف اللي أطول من الحد بس هو اللي بيتقصّ. الوصف اللي جوّه الحد وبينتهي
    # بحرف كلمة كاملة سليم — القاعدة القديمة كانت بتقصّه تاني كل مرة، فالسكربت
    # مكانش آمن يتشغّل مرتين وكان بيقصّر وصف سليم في كل جولة.
    if len(d) <= limit:
        t = d.rstrip(TRAIL)
        return t, t != d
    cut = d[:limit + 1]
    best = max((cut.rfind(c) for c in SENT_END), default=-1)
    if best >= 60:
        out = cut[:best + 1]
    else:
        best = max((cut.rfind(c) for c in CLAUSE_END), default=-1)
        if best >= 40:
            out = cut[:best]
        else:
            out = cut[:cut.rfind(' ')] if cut.rfind(' ') > 0 else cut
            words = out.split()
            while words and words[-1].lower().strip('.,:;') in STOP:
                words.pop()
            out = ' '.join(words)
    out = out.rstrip(TRAIL)
    if not out:
        out = d[:limit].rstrip(TRAIL)
    return out[:limit], True


def finish_desc(d):
    """الوصف لازم ينتهي بنهاية جملة. اللي بينتهي بكلمة وصل أو بجزء كلمة (زي «ال»
    أو «p») بيتقصّ لآخر نهاية جملة فرعية قبلها؛ اللي بينتهي بكلمة كاملة بياخد نقطة."""
    d = d.strip()
    if not d:
        return d, False
    if d.endswith(('.', '!', '?', '؟', '”', '"')):
        return d, False
    words = d.split()
    last = words[-1].strip('.,:;،؛"”«»').lower() if words else ''
    if last in STOP or len(last) <= 2:
        cut = max(max((d.rfind(c) for c in SENT_END), default=-1),
                  max((d.rfind(c) for c in CLAUSE_END), default=-1))
        if cut >= 60:
            d = d[:cut].rstrip(' \t،؛:—·,;')
            if not d.endswith(('.', '!', '?', '؟')):
                d += '.'
            return d, True
    return d + '.', True

def clean_title(t):
    t = unesc(t)
    if len(t) <= LIMIT_TITLE:
        return t, False
    for b in BRAND:
        if t.endswith(b):
            cand = t[:-len(b)].rstrip(' -—·|').strip()
            if len(cand) >= 20:
                return cand, True
    return t, False

def kind_of(path):
    if path == '/app': return 'app'
    if path in COLLECTIONS: return 'collection'
    if path.startswith('/عبارات/'): return 'phrase'
    if path.startswith('/نطق/'): return 'natq'
    if path.startswith('/en/russian-letter-'): return 'letter'
    return None

def lang_of(path):
    return 'tr' if path.startswith('/tr/') else ('en' if path.startswith('/en/') else 'ar')

def card_links(h, path):
    """روابط قوائم المحتوى الحقيقية: <ul class="cards cards--links">. مش روابط التنقّل."""
    out, seen = [], set()
    for m in re.finditer(r'<ul[^>]*class="[^"]*cards--links[^"]*"[^>]*>(.*?)</ul>', h, re.S):
        for href in re.findall(r'<a\b[^>]*href="([^"]+)"', m.group(1)):
            u = html.unescape(href).split('#')[0].split('?')[0]
            if u.startswith('/') and u != path and u not in seen:
                seen.add(u); out.append(u)
    return out

def main_links(h, path):
    m = re.search(r'<main[^>]*>(.*?)</main>', h, re.S)
    body = m.group(1) if m else h
    out, seen = [], set()
    for href in re.findall(r'<a\b[^>]*href="([^"]+)"', body):
        u = html.unescape(href)
        if not u.startswith('/') or u.startswith('//') or u.startswith('/#'):
            continue
        u = u.split('#')[0].split('?')[0]
        if not u or u == path or u in seen: continue
        if re.search(r'\.(png|jpg|svg|css|js|mp3|json|xml|webmanifest)$', u): continue
        seen.add(u); out.append(u)
    return out

def ld_for(kind, path, h, title, desc):
    base = 'https://yallarussi.com'
    url = base + path
    blocks = []
    if kind == 'collection':
        name, lang = COLLECTIONS[path]
        # ItemList بس للأقسام اللي بتعرض قائمة أبنائها فعلًا.
        # /دروس-الروسي: الدروس العشرة مالهاش لينكات خاصة بيها، فـItemList هيكدب.
        items = card_links(h, path)[:200] if path != '/دروس-الروسي' else []
        blocks.append({'@context': 'https://schema.org', '@type': 'CollectionPage',
                       'name': name, 'url': url, 'inLanguage': lang, 'description': desc})
        if len(items) >= 2:
            blocks.append({'@context': 'https://schema.org', '@type': 'ItemList',
                           'name': name, 'url': url,
                           'numberOfItems': len(items),
                           'itemListElement': [{'@type': 'ListItem', 'position': i + 1,
                                                'url': base + u} for i, u in enumerate(items)]})
    elif kind == 'app':
        blocks.append({'@context': 'https://schema.org', '@type': 'WebApplication',
                       'name': 'تطبيق يلا روسي', 'url': url, 'inLanguage': 'ar',
                       'description': desc, 'applicationCategory': 'EducationalApplication',
                       'operatingSystem': 'Any', 'isAccessibleForFree': True,
                       'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'EGP'},
                       'isPartOf': {'@type': 'WebSite', 'name': 'Yalla Russi', 'url': base + '/'}})
    elif kind in ('phrase', 'natq', 'letter'):
        lrt = {'phrase': 'phrase', 'natq': 'pronunciation', 'letter': 'letter'}[kind]
        res = {'@context': 'https://schema.org', '@type': 'LearningResource',
               'name': title, 'description': desc, 'url': url,
               'inLanguage': lang_of(path), 'learningResourceType': lrt,
               'isPartOf': {'@type': 'WebSite', 'name': 'Yalla Russi', 'url': base + '/'}}
        ru = re.search(r'lang="ru"[^>]*>([^<]{2,80})<', h)
        if ru: res['teaches'] = unesc(ru.group(1))
        blocks.append(res)
        if kind in ('phrase', 'letter'):
            if kind == 'phrase':
                crumb = [('/', 'يلا روسي'), ('/كل-العبارات-الروسية', 'كل العبارات الروسية')]
            else:
                crumb = [('/en/', 'Yalla Russi'), ('/en/alphabet', 'Letters and sounds')]
            el = [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': base + u}
                  for i, (u, n) in enumerate(crumb)]
            el.append({'@type': 'ListItem', 'position': len(el) + 1, 'name': title, 'item': url})
            blocks.append({'@context': 'https://schema.org', '@type': 'BreadcrumbList',
                           'itemListElement': el})
    return blocks

def process(fp, write):
    h = open(fp, encoding='utf-8').read()
    can = re.search(r'<link rel="canonical" href="([^"]+)"', h)
    if not can:
        return None, ['مفيش canonical']
    path = urllib.parse.unquote(re.sub(r'^https?://[^/]+', '', unesc(can.group(1)))) or '/'
    kind = kind_of(path)
    notes, changes = [], []
    t = re.search(r'<title>(.*?)</title>', h, re.S)
    d = re.search(r'<meta name="description" content="([^"]*)"', h)
    title = unesc(t.group(1)) if t else ''
    desc = unesc(d.group(1)) if d else ''
    # ١+٢: عنوان ووصف
    if (path, 'title') in OVERRIDES:
        new_t, did = OVERRIDES[(path, 'title')], True
    else:
        new_t, did = clean_title(title)
    if did and new_t != title:
        changes.append((path, 'title', title, new_t))
        h = re.sub(r'<title>.*?</title>', '<title>%s</title>' % esc(new_t), h, count=1, flags=re.S)
        title = new_t
    if (path, 'description') in OVERRIDES:
        new_d, did = OVERRIDES[(path, 'description')], True
    else:
        new_d, did = clean_desc(desc)
    new_d2, did2 = finish_desc(new_d)
    new_d, did = new_d2, (did or did2)
    while len(new_d) > LIMIT_DESC:
        cut = max((new_d.rfind(c, 0, LIMIT_DESC) for c in CLAUSE_END + SENT_END), default=-1)
        if cut >= 60:
            new_d = new_d[:cut].rstrip(' \t،؛:—·,;')
            if not new_d.endswith(('.', '!', '?', '؟')):
                new_d += '.'
        else:
            new_d = new_d[:LIMIT_DESC].rstrip(' \t،؛:—·,;')
            if not new_d.endswith(('.', '!', '?', '؟')):
                new_d = new_d[:-1] + '.'
        break
    if did and new_d != desc:
        changes.append((path, 'description', desc, new_d))
        if d:
            h = h.replace(d.group(0), '<meta name="description" content="%s">' % esc(new_d), 1)
        else:
            h = h.replace('</head>', '<meta name="description" content="%s">\n</head>' % esc(new_d), 1)
        desc = new_d
    # ٣: JSON-LD
    if kind:
        have = set()
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
            try:
                o = json.loads(b)
            except Exception:
                notes.append('JSON-LD موجود مش صالح: %s' % path); continue
            for x in (o if isinstance(o, list) else [o]):
                if isinstance(x, dict):
                    ty = x.get('@type')
                    have.update(ty if isinstance(ty, list) else [ty])
        want = [b for b in ld_for(kind, path, h, title, desc) if b['@type'] not in have]
        if want:
            ins = ''.join('\n<script type="application/ld+json">%s</script>'
                          % json.dumps(b, ensure_ascii=False, separators=(',', ':')) for b in want)
            h = h.replace('</head>', ins + '\n</head>', 1)
            changes.append((path, 'JSON-LD', '', ','.join(b['@type'] for b in want)))
    if write and changes:
        open(fp, 'w', encoding='utf-8').write(h)
    return changes, notes

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    write = '--write' in sys.argv
    if not args:
        print(__doc__); sys.exit(2)
    root = args[0]
    files = []
    for dp, _, fns in os.walk(root):
        for f in fns:
            if f.endswith('.html'): files.append(os.path.join(dp, f))
    files.sort()
    allc, alln, per = [], [], {}
    for fp in files:
        c, n = process(fp, write)
        alln += n
        if c:
            allc += c
            per[c[0][0]] = len(c)
    print('صفحات مفحوصة: %d | صفحات اتغيّرت: %d | تغييرات: %d' % (len(files), len(per), len(allc)))
    for f, k in sorted(per.items()):
        print('   %s  (%d)' % (f[:70], k))
    if alln:
        print('ملاحظات: %d' % len(alln))
        for x in alln[:5]: print('   ', x)
    if allc:
        print('\nأول ٥ تغييرات:')
        for p, fld, a, b in allc[:5]:
            print('  %s [%s]\n     كان: %s\n     بقى: %s' % (p[:60], fld, a[:90], b[:90]))
    if write:
        with open('seo-changes.csv', 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.writer(fh); w.writerow(['الرابط', 'الحقل', 'قبل', 'بعد'])
            for p, fld, a, b in allc: w.writerow([p, fld, a, b])
        print('\nseo-changes.csv اتكتب (%d صف)' % len(allc))
    sys.exit(0)
