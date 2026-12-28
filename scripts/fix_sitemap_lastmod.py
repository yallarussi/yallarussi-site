#!/usr/bin/env python3
"""fix_sitemap_lastmod — lastmod حقيقي من git لكل sitemap، مش تاريخ البناء.

العيب (٢٨ ديسمبر): sitemap-words.xml فيه ٨٤٤ لينك كلهم lastmod = 2026-12-22،
والباقي نفس الحكاية (٩٩–١٠٠٪ تاريخ واحد). ده بصمة توليد، وجوجل بيقراها «الموقع
مش بيتحدّث».

القاعدة: lastmod = تاريخ آخر كوميت مسّ الملف اللي اللينك بيشاور عليه. لينك مالوش
ملف في الشجرة = سيب lastmod بتاعه زي ما هو واطبعه (البوابة بتفشل عليه).

    python3 scripts/fix_sitemap_lastmod.py [--apply]
"""
import glob, os, re, subprocess, sys
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def git_dates():
    """path → تاريخ آخر كوميت (ISO) — من لوج واحد، مش كوميت لكل ملف."""
    out = subprocess.run(['git', '-c', 'core.quotePath=false', 'log', '--format=@%cI', '--name-only'],
                         cwd=ROOT, capture_output=True, text=True).stdout
    dates, cur = {}, None
    for line in out.splitlines():
        if line.startswith('@'):
            cur = line[1:].strip()
        elif line.strip() and cur and line.strip() not in dates:
            dates[line.strip()] = cur
    return dates


def page_path(url):
    p = unquote(urlparse(url).path).strip('/')
    if not p:
        return 'index.html'
    for cand in (p + '.html', p + '/index.html', p):
        if os.path.exists(os.path.join(ROOT, cand)):
            return cand
    return None


def main(argv):
    apply_ = '--apply' in argv
    dates = git_dates()
    total = miss = 0
    for sm in sorted(glob.glob(os.path.join(ROOT, 'sitemap*.xml'))):
        s = open(sm, encoding='utf-8').read()
        changed = 0
        def sub(m):
            nonlocal changed, total, miss
            block = m.group(0)
            loc = re.search(r'<loc>([^<]+)</loc>', block)
            if not loc:
                return block
            f = page_path(loc.group(1))
            if not f or f not in dates:
                miss += 1
                return block
            new = dates[f][:10]
            total += 1
            def rep(mm):
                nonlocal changed
                if mm.group(1)[:10] != new:
                    changed += 1
                return '<lastmod>%s</lastmod>' % new
            if '<lastmod>' in block:
                return re.sub(r'<lastmod>([^<]+)</lastmod>', rep, block, count=1)
            return block.replace('</loc>', '</loc><lastmod>%s</lastmod>' % new, 1)
        s2 = re.sub(r'<url>.*?</url>', sub, s, flags=re.S)
        if apply_ and s2 != s:
            open(sm, 'w', encoding='utf-8').write(s2)
        print('%-22s اتغيّر %4d' % (os.path.basename(sm), changed))
    print('%s: %d لينك اتحدّد · %d لينك مالوش ملف' % ('اتكتب' if apply_ else 'تقرير', total, miss))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
