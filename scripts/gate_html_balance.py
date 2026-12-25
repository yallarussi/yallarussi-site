#!/usr/bin/env python3
"""gate_html_balance — صفحة HTML مقطوعة في نص تاج مش بتتشحن.

مولّد شحن صفحة `/كورس-روسي` بهيدر مفتوح (`<a … dir<main id="main">`) وسكربت إعلان مقطوع.
الصفحة رجعت ٢٠٠، والبايت معقول، والتصميم بيتكسر على الموبايل — يعني العيب بيعدي كل فحص
حالة ويوصل للزائر. الفحص هنا بيقارن عدد الفتح والقفل لكل تاج هيكلي، وبيمسك التاج المقطوع
لأن اللي بعده بيتاكل جوّاه.

    python3 scripts/gate_html_balance.py dist            # الشجرة كلها
    python3 scripts/gate_html_balance.py dist --changed  # الملفات المتغيّرة بس
Exit 0 = كل الصفحات متوازنة. 1 = فيه صفحة مقطوعة، بالاسم والتاج.
"""
import argparse, os, re, subprocess, sys

TAGS = ['div', 'main', 'header', 'footer', 'section', 'nav', 'ul', 'table', 'body', 'html']


def counts(body, tag):
    o = len(re.findall(r'<%s\b' % tag, body, re.I))
    c = len(re.findall(r'</%s\s*>' % tag, body, re.I))
    return o, c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default='dist')
    ap.add_argument('--changed', action='store_true', help='افحص الملفات اللي اتغيّرت في آخر كوميت بس')
    a = ap.parse_args()
    files = []
    if a.changed:
        try:
            out = subprocess.run(['git', '-c', 'core.quotepath=false', 'diff', '--name-only', 'HEAD~1', 'HEAD'], capture_output=True, text=True).stdout
            for line in out.splitlines():
                if line.endswith('.html'):
                    for cand in (os.path.join(a.root, line), line):
                        if os.path.exists(cand):
                            files.append(cand); break
        except Exception:
            pass
    else:
        for dp, _, fn in os.walk(a.root):
            for f in fn:
                if f.endswith('.html'):
                    files.append(os.path.join(dp, f))
    bad = []
    for p in files:
        try:
            body = open(p, encoding='utf-8').read()
        except OSError:
            continue
        if '<html' not in body.lower():
            continue
        for tag in TAGS:
            o, c = counts(body, tag)
            if o != c:
                bad.append((p, tag, o, c))
    print('gate_html_balance: %d ملف · متوازنة %d · مقطوعة %d' % (len(files), len(files) - len({b[0] for b in bad}), len({b[0] for b in bad})))
    for p, tag, o, c in bad[:20]:
        print('  %s — <%s> %d فتح / %d قفل' % (p, tag, o, c))
    if bad:
        print('FAIL: فيه صفحة مقطوعة في نص تاج')
        return 1
    print('OK: كل صفحة متوازنة')
    return 0


if __name__ == '__main__':
    sys.exit(main())
