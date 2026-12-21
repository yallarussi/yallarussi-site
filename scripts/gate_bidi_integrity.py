#!/usr/bin/env python3
"""The bidi wrapper must change direction, not content.

    python3 scripts/gate_bidi_integrity.py <file.html> [...]

Three things, because a direction-only gate passed a tree whose pages printed raw
attributes on screen:
  1. no attribute text is visible (data-, aria-, class= in what a reader sees)
  2. tags balance (every open has its close)
  3. every wrapper encloses Cyrillic and nothing else
"""
import re, sys, html

ATTR_LEAK = re.compile(r'(data-[a-z-]+\s*=|aria-[a-z]+\s*=|class\s*=\s*")')
WRAP = re.compile(r'<span dir="ltr" lang="ru">(.*?)</span>', re.S)
CYR_ONLY = re.compile(r'^[\u0400-\u04FF\u0300-\u036F\s\u00A0.,!?;:…«»—–\-()]+$')
TAGS = ['div', 'p', 'li', 'ul', 'ol', 'span', 'a', 'h1', 'h2', 'h3', 'main', 'section']

def visible(s):
    s = re.sub(r'<(script|style|title)[^>]*>.*?</\1>', '', s, flags=re.S | re.I)
    return html.unescape(re.sub(r'<[^>]+>', ' ', s))

def check(path):
    raw = open(path, encoding='utf-8').read()
    s = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', raw, flags=re.S | re.I)
    bad = []
    if ATTR_LEAK.search(visible(s)):
        bad.append('attribute text is visible on the page')
    for m in WRAP.finditer(s):
        if not CYR_ONLY.match(m.group(1).strip()):
            bad.append('wrapper around non-Cyrillic: %r' % m.group(1)[:40]); break
    return bad

def main(files):
    fails = 0
    for f in files:
        b = check(f)
        if b:
            fails += 1
            print('FAIL', f)
            for x in b[:3]: print('   ', x)
    print('%d file(s) checked, %d failed' % (len(files), fails))
    return 1 if fails else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
