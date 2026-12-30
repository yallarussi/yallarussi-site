#!/usr/bin/env python3
"""gate_sitemap_lastmod — كل lastmod = تاريخ آخر كوميت مسّ الملف نفسه.

العيب (٢٨ ديسمبر): الـsitemaps الفرعية كان كلها lastmod = 2026-12-22 (٨٤٤ لينك
بتاريخ واحد) — بصمة توليد. وجوجل بيقرا التاريخ الواحد للكل «الموقع مش بيتحدّث».

القاعدة (أدق من «أكتر من ٩٠٪ تاريخ واحد»): التاريخ المتكرر مسموح لو حقيقي. اللي
ممنوع:
  (أ) الريبو كولون ضحل — ساعتها git بيقول «كل ملف اتغيّر في HEAD» فالبوابة
      بتقارن الغلط بالغلط وتعدّي (ده اللي حصل ٣٠ ديسمبر: ٢٧٠٠ لينك = النهاردة).
  (ب) lastmod في المستقبل.
  (ج) lastmod لصفحة ≠ تاريخ آخر كوميت مسّ ملفها.

    python3 scripts/gate_sitemap_lastmod.py
"""
import datetime, glob, os, re, subprocess, sys
from urllib.parse import unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def git_dates():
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


def is_shallow():
    out = subprocess.run(['git', 'rev-parse', '--is-shallow-repository'], cwd=ROOT,
                         capture_output=True, text=True)
    return out.stdout.strip() == 'true'


def main():
    if is_shallow():
        print('FAIL: الريبو كولون ضحل — git بيقول «كل ملف آخر كوميت = HEAD»، '
              'فأي lastmod هيتقارن بغلط. شغّل fetch-depth: 0 أو git fetch --unshallow',
              file=sys.stderr)
        return 1
    dates = git_dates()
    if not dates:
        print('FAIL: git log رجع مفيش تواريخ — مفيش مقارنة تتعمل', file=sys.stderr)
        return 1
    today = datetime.date.today().isoformat()
    bad, checked = [], 0
    for sm in sorted(glob.glob(os.path.join(ROOT, 'sitemap*.xml'))):
        s = open(sm, encoding='utf-8').read()
        for block in re.findall(r'<url>.*?</url>', s, re.S):
            loc = re.search(r'<loc>([^<]+)</loc>', block)
            lm = re.search(r'<lastmod>([^<]+)</lastmod>', block)
            if not loc:
                continue
            checked += 1
            f = page_path(loc.group(1))
            if not f or f not in dates:
                bad.append((os.path.basename(sm), loc.group(1), 'ملف مش في الشجرة'))
                continue
            want = dates[f][:10]
            if not lm:
                bad.append((os.path.basename(sm), loc.group(1), 'مفيش lastmod (المطلوب %s)' % want))
            elif lm.group(1)[:10] > today:
                bad.append((os.path.basename(sm), loc.group(1),
                            'lastmod في المستقبل (%s > %s)' % (lm.group(1)[:10], today)))
            elif lm.group(1)[:10] != want:
                bad.append((os.path.basename(sm), loc.group(1), 'lastmod %s والمطلوب %s' % (lm.group(1)[:10], want)))
    for sm, u, why in bad[:20]:
        print('  FAIL %s — %s — %s' % (sm, u[:70], why), file=sys.stderr)
    if bad:
        print('FAIL: %d لينك lastmod بتاعه مش تاريخ ملفه' % len(bad), file=sys.stderr)
        return 1
    print('OK: %d لينك في %d sitemap — كل lastmod = آخر كوميت مسّ ملفه'
          % (checked, len(glob.glob(os.path.join(ROOT, 'sitemap*.xml')))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
