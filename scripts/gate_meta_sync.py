#!/usr/bin/env python3
"""gate_meta_sync — a page's share text must not drift from the text the page itself shows.

The same sentence lives in two places on every page: <title> and og:title, <meta description> and
og:description. When only one of them is edited, the site ends up telling two stories about one
page: Google reads one, WhatsApp and Telegram show the other. That is not a style question — the
share card is how most Egyptian readers first meet a page.

The brand suffix («· يلا روسي», «| Yalla Russi») is allowed to differ: it is decoration, not the
claim. What must match is the text with the suffix stripped.

A page already carrying a mismatch before this gate existed is listed in
scripts/meta-sync-baseline.txt with the reason, so the gate stops NEW drift without demanding a
3145-page cleanup first. Every entry there is a known debt, not an exemption: when a page is fixed
the gate says so, and the line comes out.

Usage: python3 scripts/gate_meta_sync.py . [--verbose]
Exit 0 = no new drift; 1 = a page disagrees with itself and is not in the baseline.
"""
import re, sys, os, glob, html

BRAND = [r'\s*[—|·]\s*يلا روسي\s*$', r'\s*\|\s*Yalla Russi\s*$',
         r'\s*·\s*Yalla Russi\s*$', r'\s*—\s*Yalla Russi\s*$']


def core(text):
    x = html.unescape(text).strip()
    for b in BRAND:
        x = re.sub(b, '', x)
    return re.sub(r'\s+', ' ', x).strip()


def grab(pattern, s):
    m = re.search(pattern, s, re.S)
    return m.group(1) if m else None


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    verbose = '--verbose' in sys.argv
    base_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'meta-sync-baseline.txt')
    baseline = set()
    if os.path.exists(base_path):
        for line in open(base_path, encoding='utf-8'):
            line = line.split('#')[0].strip()
            if line:
                baseline.add(line)

    # fixtures are test data for other gates, not pages the site serves: a fixture copies a page
    # on purpose, including its defects, so it is not held to the page rules
    files = [f for f in glob.glob(os.path.join(root, '**/*.html'), recursive=True)
             if '/dist/' not in f and '/node_modules/' not in f and '/fixtures/' not in f]
    title_bad, desc_bad, fixed = [], [], []
    checked = 0
    for f in sorted(files):
        rel = os.path.relpath(f, root)
        s = open(f, encoding='utf-8', errors='ignore').read()
        t = grab(r'<title>(.*?)</title>', s)
        ot = grab(r'<meta property="og:title" content="(.*?)"', s)
        d = grab(r'<meta name="description" content="(.*?)"', s)
        od = grab(r'<meta property="og:description" content="(.*?)"', s)
        bad = []
        if t and ot and core(t) != core(ot):
            bad.append('title: «%s» ≠ og «%s»' % (core(t)[:60], core(ot)[:60]))
        if d and od:
            cd, co = core(d), core(od)
            if co != cd and not co.startswith(cd):
                bad.append('desc: «%s» ≠ og «%s»' % (cd[:60], co[:60]))
        if not bad:
            if rel in baseline:
                fixed.append(rel)
            continue
        checked += 1
        if rel in baseline:
            if verbose:
                print('known %s — %s' % (rel, bad[0][:110]))
            continue
        (title_bad if bad[0].startswith('title') else desc_bad).append((rel, bad[0]))

    print('gate_meta_sync: %d صفحة، %d اتفاق og مش متسق (منهم %d في الـbaseline)'
          % (len(files), checked, len(baseline)))
    if fixed:
        print('BASELINE CLEAN: %d صفحة اتصلحت — شيل سطورها من meta-sync-baseline.txt:' % len(fixed))
        for r in fixed[:20]:
            print('  ' + r)
    bad = title_bad + desc_bad
    if bad:
        print('FAIL: %d صفحة بتحكي حكايتين عن نفسها ومش في الـbaseline' % len(bad))
        for rel, why in bad[:30]:
            print('  %s — %s' % (rel, why))
        return 1
    print('OK: مفيش drift جديد بين نص الصفحة ونص المشاركة')
    return 0


if __name__ == '__main__':
    sys.exit(main())
