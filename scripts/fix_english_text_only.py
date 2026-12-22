#!/usr/bin/env python3
"""إصلاح عيوب القالب في نص <main> بس — مش في الـattributes ولا في السكربتات.

    python3 scripts/fix_english_text_only.py DIR [--write]

النسخة اللي وصلت من المكتب بتشغّل الـregex على الملف كله، وده بيحوّل «../assets/style.css»
لـ«./assets/style.css» ويكسر كل لينك نسبي. ده السكربت الآمن: بيقسّم الصفحة لتاجات ونصوص،
وبيصلّح النصوص بس.
"""
import os, re, sys

RULES = [
    ('نقطة مزدوجة', re.compile(r'(?<![.])\.\.(?![.])'), '.'),
    ('نقطة قبل فاصلة', re.compile(r'\.,'), ','),
    ('the The', re.compile(r'\b(the|At the|The) The\b'), r'\1'),
    ('position', re.compile(r'\bposition, this one comes up early'), 'part of the job, this one comes up early'),
]
SPLIT = re.compile(r'(<[^>]+>)')


def fix_main(h):
    m = re.search(r'(<main[^>]*>)(.*?)(</main>)', h, re.S)
    if not m:
        return h, {}
    body = m.group(2)
    parts = SPLIT.split(body)
    hits = {}
    for i, seg in enumerate(parts):
        if seg.startswith('<'):
            continue
        for name, rx, rep in RULES:
            new, n = rx.subn(rep, seg)
            if n:
                hits[name] = hits.get(name, 0) + n
                seg = new
        parts[i] = seg
    return h[:m.start(2)] + ''.join(parts) + h[m.end(2):], hits


def main(root, write):
    files = [os.path.join(dp, f) for dp, _, fns in os.walk(root) for f in fns if f.endswith('.html')]
    files.sort()
    total = touched = 0
    per = {}
    for fp in files:
        h = open(fp, encoding='utf-8').read()
        new, hits = fix_main(h)
        if hits:
            touched += 1
            for k, v in hits.items():
                per[k] = per.get(k, 0) + v
                total += v
            if write:
                open(fp, 'w', encoding='utf-8').write(new)
    print('files=%d touched=%d fixes=%d' % (len(files), touched, total))
    for k, v in sorted(per.items(), key=lambda x: -x[1]):
        print('   %-16s %d' % (k, v))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    main(args[0] if args else '.', '--write' in sys.argv)
