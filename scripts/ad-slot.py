#!/usr/bin/env python3
"""Put a banner ad unit into the emtehanaty / yallarussi pages, check it is there, or take it out.

Banner and native here. The popunder is a separate unit with its own policy, and the policy is
per site (decision of 26 December 2026):

  - yallarussi.com  : popunder REMOVED 26 Dec 2026, about an hour after it went live. It was not
                      removed by a policy decision: a real browser session clicked the live page
                      and the popunder opened bramble-finch.com/sienna.html, a page that pretends
                      to be a Chrome extension install ("Stop Ads with Ad Block Ghost", "Add to
                      Chrome") on a domain that is not chromewebstore.google.com. Deceptive
                      creative proven by screenshot. That is the Safe Browsing path, so the unit
                      stays off every site until Adsterra confirms in writing that it is blocked.
  - emtehanaty.com  : popunder BANNED. Same deceptive creative, and a student looking for an
                      exam date is the worst place for a fake Chrome notice.
                      A student looking for an exam date is the worst place for a fake Chrome
                      notice, and a Safe Browsing flag would take the whole January window down.
  - mintkash.com    : popunder BANNED (no popunder unit exists for it on the account).

Why the old rule changed: the AdSense appeal is closed for good, and the owner decided that ads are
an income source on every site, with no category blocking "whatever they are". The earlier
"No popunder, ever" line here recorded the AdSense objection; that objection no longer applies.


    python3 scripts/ad-slot.py apply  <site-dir> --key <adsterra-key> [--insert-if-missing]
    python3 scripts/ad-slot.py check  <site-dir> [--key <adsterra-key>]   # exit 1 if a page lacks it
    python3 scripts/ad-slot.py revert <site-dir> --key <adsterra-key>

`apply` fills the existing `.ad-inner` slot when the page has one, and with `--insert-if-missing`
adds the slot markup before </main> on pages that lost it (this is what the emtehanaty rebuild did).
`check` is the regression test: a page that should carry a slot and does not makes it exit 1.
"""
import argparse, os, re, sys

SLOT_OPEN = '<div class="ad-slot"><div class="ad-inner">'
SLOT_COMMENT = ('<!-- ADSTERRA-SLOT: paste the atOptions script and the bauval src script here, '
                'nothing else -->')
CSS_LINE = ('.ad-inner:not(:has(iframe)) { background: #f7f7f7; border: 1px solid #ececec; '
            'border-radius: 8px; }')
CSS_ANCHOR = re.compile(r'^\.ad-inner\{[^}]*\}\s*$', re.M)


def block(key):
    return ('<script>\n'
            f"  atOptions = {{ 'key' : '{key}', 'format' : 'iframe', 'height' : 250, 'width' : 300, "
            "'params' : {} };\n"
            '</script>\n'
            f'<script data-cfasync="false" src="https://bauval.org/22/{key}"></script>')


EXCLUDE = ['7-days.html', 'en/7-days.html']

# Pages that must never carry an ad unit (the brief: no ads on these page types).
# Keep this as code, not as a one-off edit to 77 files: `apply` skips them, so a rebuild
# cannot put the block back, and `check` fails if one of them ever has it.
# The Arabic alphabet family lives under one Arabic segment: the index page and one
# directory of 33 letters. Its children have Latin slugs (/a, /be, /ve ...), so match the
# prefix, not the leaf, or a root-level content page called /a would be caught by accident.
AR_LETTERS = 'الحروف-والأصوات-بالروسي'

NO_AD = [
    re.compile(r'^(privacy|terms|about)\.html$'),
    re.compile(r'^(en|tr)/(privacy|terms|about)\.html$'),
    re.compile(r'^(en|tr)/alphabet\.html$'),
    re.compile(r'^en/russian-letter-[a-z]+\.html$'),
    re.compile(r'^tr/rusca-[a-z]+-harfi\.html$'),
    # Old letter families, kept only as redirect stubs (_redirects 301s every one of them):
    # the Arabic root pages /حرف-<letter>-بالروسي and the English /en/letters/<letter>.
    # They are letter pages by type, so they carry no unit even though nothing serves them.
    re.compile(r'^حرف-[a-z]+-بالروسي\.html$'),
    re.compile(r'^en/letters/[a-z-]+\.html$'),
]


def carries_ad(rel):
    """False for the page types the brief keeps ad-free."""
    if rel == AR_LETTERS + '.html' or rel.startswith(AR_LETTERS + '/'):
        return False
    return not any(p.match(rel) for p in NO_AD)


def pages(root):
    for base, dirs, files in os.walk(root):
        for f in files:
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(base, f), root).replace(os.sep, '/')
            if any(rel == x or rel.startswith(x.split('.html')[0] + '/') for x in EXCLUDE):
                continue
            # صفحات مالهاش </main> (404 · أوفلاين): مفيش مكان للوحدة، ومش المفروض
            # تاخدها. الاستثناء هنا في الكود عشان إعادة البناء ما ترجّعهاش.
            if rel in ('404.html', 'en/404.html', 'tr/404.html', 'offline.html'):
                continue
            if not carries_ad(rel):
                continue
            yield os.path.join(base, f)


def stylesheets(root):
    for base, dirs, files in os.walk(root):
        for f in files:
            if f.endswith('.css'):
                yield os.path.join(base, f)


def has_loader(s, key):
    return f'bauval.org/22/{key}' in s


def apply(root, key, insert_if_missing):
    filled = already = inserted = missing = 0
    for p in pages(root):
        s = open(p, encoding='utf-8', errors='replace').read()
        if has_loader(s, key):
            already += 1
            continue
        m = re.search(r'<div class="ad-inner">\s*(<!--.*?-->)?\s*</div>', s, re.S)
        if m:
            s = s[:m.start()] + '<div class="ad-inner">' + block(key) + '</div>' + s[m.end():]
            filled += 1
        elif insert_if_missing and '</main>' in s:
            slot = (SLOT_OPEN + block(key) + '</div></div>')
            s = s.replace('</main>', slot + '\n</main>', 1)
            inserted += 1
        else:
            missing += 1
            continue
        open(p, 'w', encoding='utf-8').write(s)
    css_done = 0
    for c in stylesheets(root):
        s = open(c, encoding='utf-8', errors='replace').read()
        if CSS_LINE in s:
            continue
        m = CSS_ANCHOR.search(s)
        if m:
            open(c, 'w', encoding='utf-8').write(s[:m.end()] + '\n' + CSS_LINE + s[m.end():])
            css_done += 1
    print(f'filled existing slot: {filled}  inserted missing slot: {inserted}  '
          f'already had it: {already}  no </main> to use: {missing}  css updated: {css_done}')


def revert(root, key):
    removed = untouched = 0
    pat = re.compile(r'<div class="ad-slot"><div class="ad-inner"><script>\s*atOptions[\s\S]*?'
                     + re.escape(f'bauval.org/22/{key}') + r'"></script></div></div>\s*', re.S)
    pat2 = re.compile(r'<div class="ad-inner"><script>\s*atOptions[\s\S]*?'
                      + re.escape(f'bauval.org/22/{key}') + r'"></script></div>', re.S)
    for p in pages(root):
        s = open(p, encoding='utf-8', errors='replace').read()
        if not has_loader(s, key):
            untouched += 1
            continue
        s2 = pat.sub('', s)
        s2 = pat2.sub('<div class="ad-inner">' + SLOT_COMMENT + '</div>', s2)
        open(p, 'w', encoding='utf-8').write(s2)
        removed += 1
    css_done = 0
    for c in stylesheets(root):
        s = open(c, encoding='utf-8', errors='replace').read()
        if CSS_LINE in s:
            open(c, 'w', encoding='utf-8').write(s.replace('\n' + CSS_LINE, ''))
            css_done += 1
    print(f'reverted: {removed}  untouched: {untouched}  css cleaned: {css_done}')


def check(root, key):
    total = with_loader = multi = 0
    missing = []
    for p in pages(root):
        rel = os.path.relpath(p, root)
        # نفس استثناءات `apply`: صفحات مالهاش </main> (404 · أوفلاين) وصفحات
        # EXCLUDE (7-days) مش بتاخد وحدة إعلانية، فمش معقول البوابة تطلبها فيهم.
        if rel in EXCLUDE or rel in ('404.html', 'en/404.html', 'tr/404.html', 'offline.html'):
            continue
        total += 1
        s = open(p, encoding='utf-8', errors='replace').read()
        n = s.count(f'bauval.org/22/{key}')
        if n:
            with_loader += 1
            if n > 1:
                multi += 1
        else:
            missing.append(os.path.relpath(p, root))
    print(f'pages: {total}  with the ad unit: {with_loader}  missing: {len(missing)}  '
          f'pages with more than one unit: {multi}')
    for m in missing[:10]:
        print('   missing:', m)
    if multi:
        print('FAIL: atOptions is a global, more than one unit on a page breaks both')
        return 1
    if missing:
        print('FAIL: pages that should carry the unit do not')
        return 1
    print('OK: every page carries exactly one unit')
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('action', choices=['apply', 'revert', 'check'])
    ap.add_argument('root')
    ap.add_argument('--key', required=True)
    ap.add_argument('--insert-if-missing', action='store_true')
    ap.add_argument('--exclude', default='',
                    help='comma separated path prefixes that must never carry an ad, '
                         'e.g. app/ for the drill path')
    a = ap.parse_args()
    # --exclude بيضيف على الاستثناءات المكتوبة، مش بيمسحها. كان بيمسحها، فتشغيل
    # البوابة من غير --exclude كان بيطلب وحدة إعلانية على 7-days.html (اللي
    # apply نفسه بيستثنيها) — بوابة بتفشل على حاجة الإعداد بيقول إنها مش مطلوبة.
    EXCLUDE[:] = EXCLUDE + [x.strip().rstrip('/') for x in a.exclude.split(',') if x.strip()]
    if a.action == 'apply':
        apply(a.root, a.key, a.insert_if_missing)
    elif a.action == 'revert':
        revert(a.root, a.key)
    else:
        sys.exit(check(a.root, a.key))
