# -*- coding: utf-8 -*-
"""بوابة البيدي: أي نص كيريلي جوّه صفحة عربية لازم يكون جوّه عنصر dir="ltr".
الاستخدام:
  python3 gate_bidi.py <file.html> [...]        # ملفات مبنية
  python3 gate_bidi.py --url https://... [...]  # صفحات لايف
يخرج بكود 1 لو فيه أي مخالفة.
"""
import sys, re, urllib.request
from html.parser import HTMLParser
CYR = re.compile(r'[\u0400-\u04FF]')
SKIP = {'script', 'style', 'head', 'title', 'meta', 'link', 'svg'}
class Scan(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, dir, lang)
        self.bad = []            # (text, tag chain)
        self.depth_skip = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        d = (a.get('dir') or '').lower()
        l = (a.get('lang') or '').lower()
        inherited_ltr = any(s[1] == 'ltr' or s[2].startswith('ru') for s in self.stack)
        self.stack.append((tag, d if d else ('ltr' if inherited_ltr else ''), l if l else ('ru' if inherited_ltr else '')))
    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]; break
    def handle_data(self, data):
        if any(s[0] in SKIP for s in self.stack): return
        if not CYR.search(data): return
        if any(s[1] == 'ltr' or s[2].startswith('ru') for s in self.stack): return
        t = data.strip()
        if t: self.bad.append((t, self.stack[-1][0] if self.stack else '?'))
def check(name, html):
    p = Scan(); p.feed(html)
    return p.bad
def get(u):
    r = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(r, timeout=25).read().decode('utf-8', 'replace')
def main():
    args = sys.argv[1:]
    urls = [a for a in args if a.startswith('http')]
    files = [a for a in args if not a.startswith('http')]
    total_bad = 0; pages_bad = 0
    for u in urls:
        try: bad = check(u, get(u))
        except Exception as e:
            print(f"ERROR {u}: {type(e).__name__}"); continue
        if bad:
            pages_bad += 1; total_bad += len(bad)
            print(f"FAIL {u}  ({len(bad)} موضع)")
            for t, tag in bad[:3]: print(f"   <{tag}> {t[:90]}")
        else:
            print(f"ok   {u}")
    for f in files:
        bad = check(f, open(f, encoding='utf-8', errors='replace').read())
        if bad:
            pages_bad += 1; total_bad += len(bad)
            print(f"FAIL {f}  ({len(bad)} موضع)")
            for t, tag in bad[:3]: print(f"   <{tag}> {t[:90]}")
        else: print(f"ok   {f}")
    print(f"\nالنتيجة: {pages_bad} صفحة فيها مخالفة، {total_bad} موضع.")
    sys.exit(1 if pages_bad else 0)
if __name__ == '__main__':
    main()
