#!/usr/bin/env python3
"""Gate: a page's language switcher must equal its hreflang cluster minus x-default minus the page's own language.

Rule (confirmed by the deploy lane on 33/33 Arabic letter pages):
    switcher = { hreflang values } - {"x-default"} - { the page's own <html lang> }

Why a gate and not a generator: these pages have no generator in the repo. A gate fails the build
the moment a regenerated page drops a language, so the hand fix cannot quietly revert.

Usage:
  python3 gate_lang_switch.py --urls urls.txt            # check live URLs (adds ?cb= cache-buster)
  python3 gate_lang_switch.py --html-dir pages/          # check built HTML before deploy
  python3 gate_lang_switch.py --html-dir pages/ --also-latin-check   # Arabic pages: no Latin-only text nodes
Exit code 0 = every page passes, 1 = at least one page failed.
"""
import argparse,os,re,sys,urllib.parse,html,subprocess

LANG_NAME_OK={'English','Türkçe','العربية','Русский'}   # the switcher labels themselves
SCRIPT_RE=re.compile(r'<script\b.*?</script>',re.S|re.I)
STYLE_RE=re.compile(r'<style\b.*?</style>',re.S|re.I)
TAG_RE=re.compile(r'<[^>]+>')
LATIN_RE=re.compile(r'[A-Za-z]{4,}')

def parse(page):
    own=re.search(r'<html[^>]*\blang="([^"]+)"',page)
    hl=set(re.findall(r'hreflang="([^"]+)"',page))
    sw=set(re.findall(r'class="lang-switch"[^>]*\blang="([^"]+)"',page))
    return (own.group(1) if own else None), hl, sw

def latin_notes(page):
    """Text nodes in <body> that are Latin-only and not a switcher label or script content."""
    body=re.search(r'<body.*?</body>',page,re.S|re.I)
    if not body: return []
    b=body.group(0)
    b=SCRIPT_RE.sub(' ',b); b=STYLE_RE.sub(' ',b)
    # a link to another language's page may carry that language's own words as its label
    b=re.sub(r'<a\b[^>]*href="/(?:en|tr)[^"]*"[^>]*>.*?</a>',' ',b,flags=re.S|re.I)
    out=[]
    for m in re.finditer(r'>([^<>]+)<',b):
        t=html.unescape(m.group(1)).strip()
        if not t: continue
        if not LATIN_RE.search(t): continue
        if re.search(r'[\u0600-\u06FF]',t): continue      # mixed text is fine, the Arabic carries it
        if t in LANG_NAME_OK: continue
        if len(t.split())<3: continue                       # a sentence needs at least three words; slugs, names and single tokens are not sentences
        out.append(t[:90])
    return out

SITE_ROOT_SWITCH={'/','/en/','/tr/','/ar/','/en','/tr','/ar'}

def site_level_switcher(page):
    """True when every switcher link points at a language home, not at a twin of this page.

    Some Arabic pages (7-days, library, listen, the 30 pages listed on 2026-12-25) have no
    translated twin: their switcher sends the reader to /en/ or /tr/, the other language's home.
    Such a page declares no hreflang cluster, and demanding one would either fail every deploy or
    push a lie into the markup (an hreflang pointing at a different page). So the cluster check
    applies only where the switcher names a real alternate.
    """
    hrefs=re.findall(r'class="lang-switch"[^>]*href="([^"]+)"',page)
    return bool(hrefs) and all(h.split('?')[0] in SITE_ROOT_SWITCH for h in hrefs)

def check(page,also_latin):
    own,hl,sw=parse(page)
    want=hl-{'x-default'}
    if own: want=want-{own}
    problems=[]
    if own is None: problems.append('no <html lang>')
    if sw!=want and not site_level_switcher(page):
        missing=sorted(want-sw); extra=sorted(sw-want)
        problems.append('switcher %s != expected %s (missing %s, extra %s)'%(sorted(sw),sorted(want),missing,extra))
    if also_latin and own=='ar':   # the Latin check is for Arabic pages; a Turkish or English page is Latin by nature
        bad=latin_notes(page)
        if bad: problems.append('latin-only text in body: %s'%bad[:3])
    return problems

SELF_TEST={
 'ar-a-prefix-switcher.html': True,     # pre-fix: Türkçe link removed -> must FAIL
 'hk-prefix-english-notes.html': True,  # pre-fix: English notes -> must FAIL
 'clean-ar-a.html': False,              # post-fix page -> must PASS
 'clean-hk.html': False,                # post-fix page -> must PASS
}

def self_test(fixtures):
    import os
    bad=0; n=0
    for name,must_fail in SELF_TEST.items():
        path=os.path.join(fixtures,name)
        if not os.path.exists(path):
            print('SELF-TEST FAIL missing fixture:',path); bad+=1; continue
        n+=1
        probs=check(open(path,encoding='utf-8').read(),also_latin=True)
        failed=bool(probs)
        ok=(failed==must_fail)
        print('  %-32s expected %-5s got %-5s %s'%(name,'FAIL' if must_fail else 'PASS','FAIL' if failed else 'PASS','ok' if ok else 'MISMATCH'))
        if not ok: bad+=1
    print('self-test: %d/%d expected outcomes'%(n-bad,n))
    return 1 if bad else 0

# The exemption list is the gate's own weak spot: a list that grows is a gate going quiet.
# Rule (2026-12-25): one entry, each with a written reason and a date; at three entries the gate
# stops being a gate, so growing it is a decision for the person who owns the work, not a local fix.
EXEMPT_FILE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'exempt.txt')

def load_exempt():
    """path -> reason. An exemption is a page that fails the rule for a known content reason,
    written down; it is not a way to keep a page quiet."""
    out={}
    if not os.path.exists(EXEMPT_FILE): return out
    for raw in open(EXEMPT_FILE,encoding='utf-8'):
        line=raw.strip()
        if not line or line.startswith('#'): continue
        parts=line.split('\t')
        out[parts[0].strip()]=parts[1].strip() if len(parts)>1 else ''
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--urls'); ap.add_argument('--html-dir'); ap.add_argument('--also-latin-check',action='store_true')
    ap.add_argument('--self-test',action='store_true'); ap.add_argument('--fixtures',default='fixtures')
    a=ap.parse_args()
    if a.self_test:
        return self_test(a.fixtures)
    pages=[]
    if a.html_dir:
        for root,_,files in os.walk(a.html_dir):
            if os.path.join('scripts','gate-lang-switch') in root: continue   # the gate's own fixtures
            for f in files:
                if f.endswith('.html'):
                    p=os.path.join(root,f); body=open(p,encoding='utf-8',errors='ignore').read()
                    if '<html' not in body.lower(): continue   # a fragment or a template, not a page
                    pages.append((os.path.relpath(p,a.html_dir),body))
    elif a.urls:
        for u in [l.strip() for l in open(a.urls,encoding='utf-8') if l.strip()]:
            sep='&' if '?' in u else '?'
            body=subprocess.run(['curl','-s','--max-time','30',u+sep+'cb=gate'],capture_output=True).stdout
            pages.append((urllib.parse.unquote(u),body.decode('utf-8','replace')))
    else:
        ap.error('pass --urls or --html-dir')
    exempt=load_exempt()
    fails=[]; stale=[]
    for name,page in pages:
        probs=check(page,a.also_latin_check)
        if probs:
            if name in exempt: continue
            fails.append((name,probs))
        elif name in exempt:
            stale.append(name)
    for name,why in exempt.items():
        if not why: print('EXEMPT-WITHOUT-REASON',name); fails.append((name,['exempt entry has no reason']))
    if stale:
        print('EXEMPT-NOW-CLEAN (take these lines out of %s): %s'%(EXEMPT_FILE,sorted(stale)))
    print('checked %d pages, %d failed'%(len(pages),len(fails)))
    for name,probs in fails:
        print('FAIL',name)
        for p in probs: print('     ',p)
    return 1 if fails else 0

if __name__=='__main__':
    sys.exit(main())
