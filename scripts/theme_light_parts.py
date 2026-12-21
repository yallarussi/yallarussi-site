# -*- coding: utf-8 -*-
"""One-off: bring the component stylesheets (course, pwa, quiz, search, progress)
onto the same light identity as assets/style.css. Same rule as theme_light.py:
each literal maps to a token, and anything left unmapped is printed so it gets
looked at by hand."""
import re, glob

HEX = {
 '#f2efe9':'var(--ink)', '#dfe6f0':'var(--ink-2)', '#cfe0f0':'var(--ink-2)',
 '#cfc9bf':'var(--ink-2)', '#e8dcc8':'var(--ink)', '#b9b3a8':'var(--muted)',
 '#9fb0c6':'var(--muted)',
 '#e8a33d':'var(--accent-dk)', '#a63d2a':'var(--accent)', '#bb4832':'var(--accent-btn)',
 '#d4713a':'var(--accent-dk)', '#e0785f':'var(--accent-dk)',
 '#12151b':'var(--surface)', '#0d0f13':'var(--paper-2)', '#141a26':'var(--surface)',
 '#1b2230':'var(--paper-2)', '#1b2231':'var(--surface)',
 '#26303f':'var(--line)', '#33405a':'var(--line)',
 '#3a1d1d':'var(--bad-soft)', '#5a2f2f':'var(--line-2)', '#f0bdbd':'var(--bad)',
 '#1d3a2a':'var(--ok-soft)', '#2f5a41':'var(--ok)', '#bdf0d0':'var(--ok)',
 '#eafff2':'var(--ok)', '#7ec98f':'var(--ok)', '#0f2a14':'#fff',
 '#3f9d5a':'var(--ok)', '#b4453a':'var(--bad)',
 '#2a1d14':'var(--paper-2)', '#4a3320':'var(--line-2)', '#f0d9c0':'var(--ink-2)',
}
FIXED = {
 'rgba(255,255,255,.10)':'var(--paper-2)', 'rgba(255,255,255,.1)':'var(--paper-2)',
 'rgba(255,255,255,.08)':'var(--line)', 'rgba(255,255,255,.09)':'var(--line)',
 'rgba(255,255,255,.14)':'var(--line-2)', 'rgba(255,255,255,.18)':'var(--line-2)',
 'rgba(6,7,10,.78)':'rgba(28,28,28,.30)', 'rgba(6,7,10,.72)':'rgba(28,28,28,.30)',
 '0 24px 60px rgba(0,0,0,.55)':'var(--shadow-lift)',
 '0 10px 28px rgba(0,0,0,.5)':'var(--shadow)',
 'rgba(69,184,166,.4)':'var(--line-2)', 'rgba(69,184,166,.35)':'var(--line-2)',
 'rgba(63,157,90,.16)':'var(--ok-soft)', 'rgba(180,69,58,.16)':'var(--bad-soft)',
 'rgba(255,255,255,.25)':'rgba(255,255,255,.3)',
}
FILES = ['assets/course.css','assets/library.css','assets/path.css','assets/progress.css',
         'assets/pwa.css','assets/quiz.css','assets/search.css']
LEFT = []
for p in FILES:
    s = open(p, encoding='utf-8').read()
    orig = s
    for k, v in sorted(FIXED.items(), key=lambda kv: -len(kv[0])):
        s = s.replace(k, v)
    # warm accent tints keep their alpha, take the new hue
    s = re.sub(r'rgba\(166,61,42,', 'rgba(180,68,31,', s)
    s = re.sub(r'rgba\(228,87,46,', 'rgba(180,68,31,', s)
    s = re.sub(r'rgba\(232,163,61,', 'rgba(142,52,21,', s)
    for k, v in sorted(HEX.items(), key=lambda kv: -len(kv[0])):
        s = re.sub(re.escape(k) + r'\b', v, s, flags=re.I)
    if s != orig:
        open(p, 'w', encoding='utf-8').write(s)
    for m in re.finditer(r'#[0-9A-Fa-f]{3,8}\b|rgba?\(\s*\d+[^)]*\)', s):
        LEFT.append((p, m.group(0)))
print('remaining literals:')
for p, m in LEFT:
    print(' ', p, m)
