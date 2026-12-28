#!/usr/bin/env python3
"""بوابة SEO: الوصف مش طويل ومش مقطوع، والعنوان مش فوق ٦٠.

الفرق اللي البوابة بتعمله: «الوصف طويل» = أطول من ١٥٥ حرف. «الوصف مقطوع» = بينتهي
في نص كلمة أو بكلمة وصل أو بجزء كلمة، أو مش بينتهي بنهاية جملة. الاتنين بيفشلوا،
بس كل واحد بيتقال باسمه عشان اللي بيقرأ اللوج يعرف يصلّح إيه.

العناوين اللي فوق ٦٠ والزيادة فيها هي العبارة نفسها مكتوبة في
data/title-over-60.txt بالاسم؛ أي عنوان تاني فوق ٦٠ بيفشّل النشر.
"""
import os, re, sys, glob, html, json

root = sys.argv[1] if len(sys.argv) > 1 else '.'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}
LIMIT_DESC, LIMIT_TITLE = 155, 60
SENT_END = ('.', '!', '?', '؟', '”', '"')
STOP = {'and','or','with','of','to','the','a','an','for','in','on','from','but','that',
        'من','في','و','على','مع','أن','إلى','عن','اللي','ده','دي','ال'}

# شكل السطر:  <url>  [<TAB> تاريخ الانتهاء]  [<TAB> المسؤول]  [<TAB> النوع]
# سطر فيه URL بس = استثناء دائم (السلوك القديم).
# سطر بتاريخ = استثناء مؤقت؛ بعد التاريخ بيرجع فشل لوحده، والرسالة بتقول مين المسؤول.
import datetime
exc_file = os.path.join(root, 'data/title-over-60.txt')
allowed = {}          # url -> (expiry or None, owner, kinds)
if os.path.exists(exc_file):
    for line in open(exc_file, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        c = line.split('\t')
        url = c[0].strip()
        exp = c[1].strip() if len(c) > 1 and c[1].strip() else None
        owner = c[2].strip() if len(c) > 2 and c[2].strip() else ''
        kind = c[3].strip() if len(c) > 3 and c[3].strip() else 'title'
        if url in allowed:   # نفس الصفحة في سطرين (عنوان ووصف) → النوعين مع بعض
            e_exp, e_owner, e_kind = allowed[url]
            kind = 'both' if {e_kind, kind} != {'title'} and {e_kind, kind} != {'desc'} else kind
            exp = exp or e_exp
            owner = owner or e_owner
        allowed[url] = (exp, owner, kind)
NOW = datetime.datetime.now()


def exc_ok(url, kind):
    """هل الاستثناء ساري للعنوان/الوصف؟ بيرجّع (ok, سبب الرفض)."""
    e = allowed.get(url.rstrip('/')) or allowed.get(url)
    if not e:
        return False, ''
    exp, owner, k = e
    if kind not in k and k != 'both':
        return False, ''
    if exp and exp < NOW.strftime('%Y-%m-%dT%H:%M'):
        return False, 'انتهى استثناء %s (%s) — يتصلّح أو يتجدد' % (url, owner)
    return True, ''

too_long = []
truncated = []
title_long = []
pages = 0
for f in sorted(glob.glob(os.path.join(root, '**', '*.html'), recursive=True)):
    rel = os.path.relpath(f, root).replace(os.sep, '/')
    if rel.split('/')[0] in SKIP:
        continue
    pages += 1
    t = open(f, encoding='utf-8', errors='replace').read()
    m = re.search(r'name="description" content="([^"]*)"', t)
    d = html.unescape(m.group(1)).strip() if m else ''
    url = '/' + (rel[:-len('index.html')] if rel.endswith('index.html') else rel)
    if rel in ('404.html', 'en/404.html', 'tr/404.html', 'offline.html'):
        pass   # صفحات خطأ/أوفلاين: مفيش وصف عن قصد
    elif not d:
        truncated.append('%s: no description' % rel)
    else:
        if len(d) > LIMIT_DESC:
            ok, why = exc_ok(url, 'desc')
            if not ok:
                too_long.append('%s: %d chars%s' % (rel, len(d), (' — ' + why) if why else ''))
        last = d.split()[-1].strip('.,:;،؛"”«»').lower() if d.split() else ''
        if not d.endswith(SENT_END):
            truncated.append('%s: does not end a sentence: %r' % (rel, d[-40:]))
        elif last in STOP or re.fullmatch(r'[A-Za-z]', last):
            truncated.append('%s: ends on a dangling word %r' % (rel, d[-40:]))
    ti = re.search(r'<title>(.*?)</title>', t, re.S)
    tv = html.unescape(ti.group(1)).strip() if ti else ''
    if len(tv) > LIMIT_TITLE:
        ok, why = exc_ok(url, 'title')
        if not ok:
            title_long.append('%s: %d chars: %s%s' % (rel, len(tv), tv[:70], (' — ' + why) if why else ''))

print('pages: %d | description over %d: %d | description cut: %d | title over %d: %d (documented exceptions: %d)'
      % (pages, LIMIT_DESC, len(too_long), len(truncated), LIMIT_TITLE, len(title_long), len(allowed)))
bad = too_long + truncated + title_long
if bad:
    print('FAIL: %d problems' % len(bad))
    for b in bad[:25]:
        print('  -', b)
    sys.exit(1)
print('OK: every description fits and ends a sentence, every title fits or is a documented exception')
