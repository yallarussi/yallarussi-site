#!/usr/bin/env python3
"""sitemap-en.xml و sitemap-letters-en.xml بيتولّدوا من sitemap.xml نفسه.

العيب اللي بيمنعه: الملفين كانوا مسجّلين في Search Console وبيرجعوا ٤٠٤ (اتشالوا
من الشجرة والروابط اتلمّت في sitemap.xml الرئيسي). سايت ماب مسجّل بيرجع ٤٠٤ إشارة
سلبية على الموقع كله — والملفين مش محتاجين يكونوا مكتوبين بالإيد.

المصدر واحد: sitemap.xml. الملفين بيتولّدوا منه كل نشر، فمستحيل يختلفوا عنه أو يموتوا.

    python3 scripts/build_sitemaps.py [--check]
"""
import os, re, sys

SRC = 'sitemap.xml'
OUT = {
    'sitemap-en.xml': lambda u: u.startswith('https://yallarussi.com/en/'),
    'sitemap-letters-en.xml': lambda u: re.match(r'https://yallarussi\.com/en/russian-letter-[a-z-]+$', u) is not None,
}
HEAD = ('<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
TAIL = '</urlset>\n'


def entries():
    s = open(SRC, encoding='utf-8').read()
    for m in re.finditer(r'<url>\s*<loc>(.*?)</loc>(.*?)</url>', s, re.S):
        yield m.group(1).strip(), m.group(2)


def main(check=False):
    rows = list(entries())
    bad = 0
    for name, keep in OUT.items():
        picked = [(u, rest) for u, rest in rows if keep(u)]
        body = ''.join('<url><loc>%s</loc>%s</url>\n' % (u, rest) for u, rest in picked)
        xml = HEAD + body + TAIL
        old = open(name, encoding='utf-8').read() if os.path.exists(name) else ''
        if check:
            if old != xml:
                print('FAIL %s: مش مطابق لـ%s (%d رابط)' % (name, SRC, len(picked)), file=sys.stderr)
                bad += 1
            continue
        if old != xml:
            open(name, 'w', encoding='utf-8').write(xml)
        print('%-24s %d رابط' % (name, len(picked)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
