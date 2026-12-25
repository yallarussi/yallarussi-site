#!/usr/bin/env python3
"""gate_html_balance — تاج مكسور في صفحة HTML بيوصل للزائر.

اتنين بس بيكسروا الرسم فعلاً:
  1) تاج **ناقص القفل** (فتح ٣ وقفل ٢) — اللي بعده بيتاكل جوه المحتوى.
  2) تاج **مفتوح ومش مقفول** (`<a … dir<main id="main">`) — اللي بعده بيبقى أتريبيوت،
     فالصفحة بترجع ٢٠٠ والبايت معقول والتصميم بيتكسر على الموبايل. ده اللي حصل في
     `/كورس-روسي`.

**قفل زيادة** (فتح ٢ وقفل ٣) مش عيب مرئي: المتصفح بيرميه. بيتعدّ ويتطبع في كل ديبلوي
كرقم، ومش بيوقف ديبلوي — لو قفز في يوم، يبقى حد بيضيف أقفال غلط، والرقم بيبان قبل
الصفحة المكسورة.

    python3 scripts/gate_html_balance.py dist            # الشجرة كلها
    python3 scripts/gate_html_balance.py dist --changed  # الملفات المتغيّرة بس
Exit 0 = مفيش ناقص ولا مفتوح. 1 = فيه واحدة منهم، بالاسم والتاج.
"""
import argparse, os, re, subprocess, sys

TAGS = ['div', 'main', 'header', 'footer', 'section', 'nav', 'ul', 'table', 'body', 'html']
SCRIPT_OR_STYLE = re.compile(r'(?is)<(script|style)\b.*?</\1\s*>')
COMMENTS = re.compile(r'(?s)<!--.*?-->')
TAG_START = re.compile(r'<([a-zA-Z][a-zA-Z0-9-]*)')


def counts(body, tag):
    o = len(re.findall(r'<%s\b' % tag, body, re.I))
    c = len(re.findall(r'</%s\s*>' % tag, body, re.I))
    return o, c


def unterminated(body):
    """تاج بدأ و`<` تانية جت قبل ما يقفل بـ`>` — يعني التاج اللي بعده اتاكل."""
    stripped = COMMENTS.sub('', SCRIPT_OR_STYLE.sub('', body))
    hits = []
    for m in TAG_START.finditer(stripped):
        gt = stripped.find('>', m.end())
        lt = stripped.find('<', m.end())
        if lt != -1 and (gt == -1 or lt < gt):
            snippet = stripped[m.start():m.start() + 80].replace('\n', ' ')
            hits.append((m.group(1).lower(), snippet))
    return hits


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
    missing, broken, extra_pages, extra_tags = [], [], set(), 0
    for p in files:
        try:
            body = open(p, encoding='utf-8').read()
        except OSError:
            continue
        if '<html' not in body.lower():
            continue
        for tag in TAGS:
            o, c = counts(body, tag)
            if o > c:
                missing.append((p, tag, o, c))
            elif c > o:
                extra_pages.add(p); extra_tags += c - o
        for tag, snippet in unterminated(body):
            broken.append((p, tag, snippet))
    checked = len(files)
    if a.changed and checked == 0:
        print('WARN: مفيش ملف HTML في آخر كوميت — البوابة معدّتش على حاجة')
    print('gate_html_balance: %d ملف · ناقص قفل %d · تاج مش مقفول %d · أقفال زيادة %d صفحة (%d قفل)'
          % (checked, len({m[0] for m in missing}), len({b[0] for b in broken}), len(extra_pages), extra_tags))
    for p, tag, o, c in missing[:20]:
        print('  ناقص: %s — <%s> %d فتح / %d قفل' % (p, tag, o, c))
    for p, tag, snippet in broken[:20]:
        print('  مفتوح: %s — <%s> … %s' % (p, tag, snippet))
    if missing or broken:
        print('FAIL: فيه صفحة بتترسم غلط')
        return 1
    print('OK: مفيش تاج ناقص ولا مفتوح')
    return 0


if __name__ == '__main__':
    sys.exit(main())
