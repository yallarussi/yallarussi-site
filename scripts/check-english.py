#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check-english.py — بوابة: مفيش نقطة مزدوجة ولا أداة تعريف مكررة في نص <main>.
الاستخدام: python3 check-english.py FILE... | --urls URL...
"""
import sys, re, html, urllib.parse, urllib.request

BAD = [('نقطة مزدوجة', re.compile(r'(?<![.])\.\.(?![.])')),
       ('the The', re.compile(r'\bthe The\b')),
       ('position', re.compile(r'\bposition, this one comes up early'))]

def check(name, h):
    m = re.search(r'<main[^>]*>(.*?)</main>', h, re.S)
    b = m.group(1) if m else h
    b = re.sub(r'<(script|style|nav|footer|header|svg)[^>]*>.*?</\1>', '', b, flags=re.S | re.I)
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', b)))
    probs = [(n, len(rx.findall(t))) for n, rx in BAD if rx.search(t)]
    print('%-46s %s' % (name[:46], 'OK' if not probs else 'FAIL ' + '، '.join('%s×%d' % p for p in probs)))
    return not probs

if __name__ == '__main__':
    args = sys.argv[1:]
    ok = True
    if args and args[0] == '--urls':
        for u in args[1:]:
            h = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30).read().decode('utf-8', 'replace')
            ok &= check(urllib.parse.unquote(u), h)
    else:
        for f in args:
            ok &= check(f, open(f, encoding='utf-8').read())
    print('\nالنتيجة:', 'كله سليم' if ok else 'فيه عيوب')
    sys.exit(0 if ok else 1)
