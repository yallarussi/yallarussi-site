#!/usr/bin/env python3
"""صف الكلمة في صفحة الحرف: كلمة + لفظ + سماع + عبارة مترجمة.

الخلفية (٣٠ ديسمبر ٢٠٢٦): الـ٤٣٨ كلمة اتحوّلوا من /نطق/<كلمة> لصفحة الحرف، وصفحة
الحرف كان سطرها «كلمة · لفظ + سماع» بس — أخف من صفحة الكلمة اللي كان فيها عبارة
مترجمة. يعني التحويل شال محتوى. الصف هنا بيرجّع المحتوى ده.

المصادر (مفيش تأليف هنا):
    data/natq-rows.json   — ٤٣٨ صف من المكتب: word/translit/audio/phrase_*
    data/natq-paths.json  — الكلمات اللي اتحوّلت (دول مالهمش لينك /نطق/)
والباقي (٣٥٥ صف في صفحات الحروف) مالوش بيانات، فبيتساب زي ما هو.

الاستخدام:
    python3 scripts/build_letter_rows.py [--check]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LETTERS = os.path.join(ROOT, 'كل-الكلمات-الروسية')
CSS_V = '8'  # زوّد الرقم مع أي تعديل في assets/words.css
ROWS = os.path.join(ROOT, 'data', 'natq-rows.json')
PATHS = os.path.join(ROOT, 'data', 'natq-paths.json')

LI = re.compile(r'<li([^>]*)>(.*?)</li>', re.S)
UL = re.compile(r'(<ul class="cards cards--links">)(.*?)(</ul>)', re.S)
ID = re.compile(r'id="([^"]*)"')
HREF = re.compile(r'<a[^>]*href="#([^"]+)"')
WORD = re.compile(r'<span lang="ru" dir="ltr">([^<]+)</span>')
TR_NEW = re.compile(r'<span class="wrow__tr">([^<]*)</span>')
PLAY = re.compile(r'<button class="play".*?</button>', re.S)
# ٣٠ ديسمبر: سكربت الأنكورات بتاعي (٢٩ ديسمبر) حطّ id الكلمة الأولى على وسم <link>
# في الـhead بدل <li>، لأن الـregex بتاعه كان بيقرا <link كأنه <li. الـid الصح بقى
# على <li>، فالوسم الزيادة بيتشال.
LINK_ID = re.compile(r'(<link\b[^>]*?)\s+id="[^"]*"')


def extract(attrs, inner):
    slug = None
    m = ID.search(attrs)
    if m:
        slug = m.group(1)
    if not slug:
        m = HREF.search(inner)
        slug = m.group(1) if m else None
    m = WORD.search(inner)
    word = m.group(1) if m else None
    m = TR_NEW.search(inner)
    if m:
        translit = m.group(1)
    else:
        m = re.search(r'</span>\s*·\s*([^<]*)</a>', inner)
        translit = m.group(1).strip() if m else ''
    m = re.search(r'data-audio="([^"]*)"', inner)
    audio = m.group(1) if m else ''
    m = PLAY.search(inner)
    play = m.group(0) if m else ''
    return slug, word, translit, audio, play


def build(inner_slug, word, translit, play, row, mapped):
    parts = ['<div class="wrow">',
             '<div class="wrow__top"><a class="wrow__word" href="#%s">' % inner_slug,
             '<span lang="ru" dir="ltr">%s</span>' % word,
             '<span class="wrow__tr">%s</span></a>' % translit,
             play, '</div>']
    if row['phrase_kind'] == 'gloss':
        parts.append('<p class="wrow__ph"><span class="wrow__ar">%s</span></p>' % row['phrase_ar'])
    else:
        parts.append('<p class="wrow__ph"><span class="wrow__ru" lang="ru" dir="ltr">%s</span>'
                     '<span class="wrow__phtr">%s</span>'
                     '<span class="wrow__ar">%s</span></p>'
                     % (row['phrase_ru'], row['phrase_tr'], row['phrase_ar']))
    if not mapped:
        parts.append('<a class="wrow__more" href="/نطق/%s">صفحة الكلمة</a>' % inner_slug)
    parts.append('</div>')
    return ''.join(parts)


def main():
    check = '--check' in sys.argv
    rows = {r['word']: r for r in json.load(open(ROWS, encoding='utf-8'))['rows']}
    mapped = set(json.load(open(PATHS, encoding='utf-8')))
    total = filled = linked = 0
    changed_files, missing_id, linkid_fixed = [], 0, 0
    for name in sorted(os.listdir(LETTERS)):
        if not name.endswith('.html'):
            continue
        path = os.path.join(LETTERS, name)
        orig = open(path, encoding='utf-8').read()
        src = orig
        # ستايل الصف: ملف منفصل، عشان style.css مشترك بين ٦٢٩٢ صفحة والـ?v= بتاعه
        # لازم يتغيّر في كلهم لو اتعدّل. الملف ده على صفحات الحروف بس.
        src, n_linkid = LINK_ID.subn(r'\1', src)
        if n_linkid:
            linkid_fixed += n_linkid
        if '/assets/words.css' in src:
            src = re.sub(r'href="/assets/words\.css\?v=\d+"', 'href="/assets/words.css?v=%s"' % CSS_V, src)
        else:
            src = src.replace('</head>', '<link rel="stylesheet" href="/assets/words.css?v=%s">\n</head>' % CSS_V, 1)

        def repl(m):
            nonlocal filled, linked, missing_id
            attrs, inner = m.group(1), m.group(2)
            slug, word, translit, audio, play = extract(attrs, inner)
            if not slug or not word:
                return m.group(0)
            if 'id=' not in attrs:
                missing_id += 1
                attrs = ' id="%s"' % slug + attrs
            row = rows.get(word)
            if not row:
                # مفيش بيانات للكلمة دي: الصف بيفضل زي ما هو، بس بيتاخد لينك صفحة الكلمة
                # لو الصفحة القديمة لسه حيّة (الكلمة مش في خريطة التحويلات).
                if slug not in mapped and 'wrow__more' not in inner:
                    linked += 1
                    return '<li%s>%s<a class="wrow__more" href="/نطق/%s">صفحة الكلمة</a></li>' % (attrs, inner, slug)
                return '<li%s>%s</li>' % (attrs, inner)
            filled += 1
            is_mapped = slug in mapped
            if not is_mapped:
                linked += 1
            return '<li%s>%s</li>' % (attrs, build(slug, word, translit, play, row, is_mapped))

        def in_ul(m):
            return m.group(1) + LI.sub(repl, m.group(2)) + m.group(3)

        out = UL.sub(in_ul, src)
        total += len(LI.findall(UL.search(src).group(2))) if UL.search(src) else 0
        if out != orig:
            changed_files.append(name)
            if not check:
                open(path, 'w', encoding='utf-8').write(out)
    print('%s: صفوف فيها عبارة %d، صفوف بلينك صفحة الكلمة %d، ملفات %d، id مضاف %d، '
          'id متشال من <link> %d، إجمالي الصفوف %d'
          % ('اتصلّح' if not check else 'هيتصلّح', filled, linked, len(changed_files), missing_id, linkid_fixed, total))
    if check and changed_files:
        print('FAIL: %d صفحة لسه محتاجة بناء (%s)' % (len(changed_files), ', '.join(changed_files[:6])))
        return 1
    print('OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
