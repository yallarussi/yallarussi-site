#!/usr/bin/env python3
"""Wrap the Cyrillic runs that sit in Arabic text, by splicing — never by regex.

    python3 scripts/fix_bidi.py <site-dir>

HTMLParser gives the source offset of every text segment, so the wrapper goes in
around the text and every other byte of the page stays exactly where it was. A
regex over tags split any tag that carried a ">" and printed raw attributes on the
page; this cannot, because it never rewrites the markup.
"""
import os, re, sys
from html.parser import HTMLParser

CYR = re.compile(r'[\u0400-\u04FF]')
RUN = re.compile(r'[\u0400-\u04FF][\u0400-\u04FF\u0300-\u036F]*(?:[ \u00A0][\u0400-\u04FF][\u0400-\u04FF\u0300-\u036F]*)*')
SKIP = {'script', 'style', 'title', 'head', 'meta', 'link', 'svg', 'textarea'}
OPEN = '<span dir="ltr" lang="ru">'
CLOSE = '</span>'

class Marks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.stack, self.marks, self._line, self._col = [], [], 1, 0
    def _abs(self):
        line, col = self.getpos()
        return self._starts[line - 1] + col
    def feed(self, data):
        self._starts = [0]
        for line in data.splitlines(True):
            self._starts.append(self._starts[-1] + len(line))
        self.data = data
        super().feed(data)
        return self
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        inherited = any(s[1] == 'ltr' or s[2].startswith('ru') for s in self.stack)
        d = (a.get('dir') or '').lower()
        l = (a.get('lang') or '').lower()
        self.stack.append((tag, d or ('ltr' if inherited else ''), l or ('ru' if inherited else '')))
    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]; break
    def handle_data(self, data):
        if any(s[0] in SKIP for s in self.stack): return
        if not CYR.search(data): return
        if any(s[1] == 'ltr' or s[2].startswith('ru') for s in self.stack): return
        base = self._abs()
        for m in RUN.finditer(data):
            self.marks.append((base + m.start(), base + m.end()))

def fix(path):
    s = open(path, encoding='utf-8').read()
    if 'dir="rtl"' not in s and 'lang="ar"' not in s:
        return 0
    p = Marks().feed(s)
    if not p.marks:
        return 0
    out, last, n = [], 0, 0
    for a, b in p.marks:
        out.append(s[last:a]); out.append(OPEN); out.append(s[a:b]); out.append(CLOSE)
        last = b; n += 1
    out.append(s[last:])
    open(path, 'w', encoding='utf-8').write(''.join(out))
    return n

def main(root):
    files = total = 0
    for base, dirs, fs in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules', 'dist')]
        for f in fs:
            if not f.endswith('.html'): continue
            c = fix(os.path.join(base, f))
            if c: files += 1; total += c
    print('wrapped %d runs in %d pages' % (total, files))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '.')
