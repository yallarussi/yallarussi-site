#!/usr/bin/env python3
"""Gate: a page's language switcher must equal its hreflang cluster minus x-default minus the page's own language.

Rule (confirmed by the deploy lane on 33/33 Arabic letter pages):
    switcher = { hreflang values } - {"x-default"} - { the page's own <html lang> }

Why a gate and not a generator: these pages have no generator in the repo. A gate fails the build
the moment a regenerated page drops a language, so the hand fix cannot quietly revert.

Second rule, same gate: a phrase note must be written in the page's own language. An English page may not
carry Turkish notes, a Turkish page may not carry English notes, and an Arabic page may not carry a Latin
sentence. Found live on 2026-12-25: 18 such notes across 3 pages of the hotel-reception family.

Usage:
  python3 gate_lang_switch.py --urls urls.txt            # check live URLs (adds ?cb= cache-buster)
  python3 gate_lang_switch.py --html-dir pages/          # check built HTML before deploy
  python3 gate_lang_switch.py --html-dir pages/ --also-latin-check   # Arabic pages: no Latin-only text nodes
Exit code 0 = every page passes, 1 = at least one page failed.
"""
import argparse,json,os,re,sys,urllib.parse,html,subprocess

LANG_NAME_OK={'English','Türkçe','العربية','Русский'}   # the switcher labels themselves
SCRIPT_RE=re.compile(r'<script\b.*?</script>',re.S|re.I)
STYLE_RE=re.compile(r'<style\b.*?</style>',re.S|re.I)
TAG_RE=re.compile(r'<[^>]+>')
LATIN_RE=re.compile(r'[A-Za-z]{4,}')

def parse(page):
    own=re.search(r'<html[^>]*\blang="([^"]+)"',page)
    hl=set(re.findall(r'hreflang="([^"]+)"',page))
    sw={}   # language -> href, so a link to another language's site root can be told from a twin link
    for m in re.finditer(r'<a[^>]*class="lang-switch"[^>]*>',page):
        a=m.group(0)
        l=re.search(r'\blang="([^"]+)"',a); h=re.search(r'\bhref="([^"]+)"',a)
        if l and h: sw[l.group(1)]=h.group(1)
    return (own.group(1) if own else None), hl, sw

def latin_notes(page):
    """Text nodes in <body> that are Latin-only and not a switcher label or script content."""
    body=re.search(r'<body.*?</body>',page,re.S|re.I)
    if not body: return []
    b=body.group(0)
    b=SCRIPT_RE.sub(' ',b); b=STYLE_RE.sub(' ',b)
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

AR_RE=re.compile(r'[\u0600-\u06FF]')
TR_ONLY=re.compile(r'[\u0131\u015F\u011F\u0130\u015E\u011E]')          # ı ş ğ İ Ş Ğ: a sentence carrying one of these is Turkish
EN_WORDS=re.compile(r'\b(the|is|it|you|and|not|with|before|after|this|that|for|from|your|a|to|of|do|does)\b',re.I)
LAT_RUN=re.compile(r'(?:[A-Za-z][A-Za-z\'\-]*\s+){2,}[A-Za-z][A-Za-z\'\-]*')
PHRASE_RE=re.compile(r'<li class="phrase"[^>]*id="([^"]+)"[^>]*>(.*?)</li>',re.S)
NOTE_RE=re.compile(r'<p class="phrase__note">(.*?)</p>',re.S)

def note_lang_problems(page):
    """Each phrase note must be in the page's own language."""
    own=re.search(r'<html[^>]*\blang="([^"]+)"',page)
    lang=(own.group(1).split('-')[0].lower() if own else '')
    if lang not in ('ar','en','tr'): return []
    out=[]
    for m in PHRASE_RE.finditer(page):
        cid=m.group(1)
        nt=NOTE_RE.search(m.group(2))
        if not nt: continue
        t=html.unescape(re.sub(r'<[^>]+>','',nt.group(1))).strip()
        if not t: continue
        why=None
        if lang=='ar':
            if not AR_RE.search(t): why='note has no Arabic'
            elif LAT_RUN.search(t): why='note carries a Latin sentence: %r'%LAT_RUN.search(t).group(0)[:60]
        elif lang=='en':
            if AR_RE.search(t): why='note is Arabic'
            elif TR_ONLY.search(t): why='note is Turkish'
        elif lang=='tr':
            if AR_RE.search(t): why='note is Arabic'
            elif len(EN_WORDS.findall(t))>=3 and not TR_ONLY.search(t): why='note is English'
        if why: out.append('%s %s: %r'%(cid,why,t[:60]))
    return out

# A link to another language's site root (/en/, /tr/) is a language switch, not a twin link: 28 Arabic pages
# (homepage, /7-days, /من-الصفر-إلى-المحادثة, /library, /listen) offer it because they have no en/tr twin.
HOMEPAGE={'/en','/tr','/ar','/en/','/tr/','/ar/'}

NOTES=None   # notes.json, when --notes is passed: the file is the source, a page that disagrees fails

def canonical(page):
    m=re.search(r'rel="canonical"[^>]+href="([^"]+)"',page)
    return urllib.parse.unquote(m.group(1)).rstrip('/') if m else None

def notes_source_problems(page):
    """Compare each note against notes.json: the file is the source of truth, not the HTML."""
    if not NOTES: return []
    route=canonical(page)
    if not route or route not in NOTES['routes']: return []
    src={n['id']:n['note_text'] for n in NOTES['routes'][route]['notes']}
    out=[]
    for m in re.finditer(r'<li class="phrase"[^>]*id="([^"]+)"[^>]*>(.*?)</li>',page,re.S):
        cid=m.group(1)
        nt=re.search(r'<p class="phrase__note">(.*?)</p>',m.group(2),re.S)
        if not nt or cid not in src: continue
        live=' '.join(html.unescape(re.sub(r'<[^>]+>','',nt.group(1))).split())
        want=' '.join(src[cid].split())
        if live!=want: out.append('%s differs from notes.json: page %r vs file %r'%(cid,live[:50],want[:50]))
    return out

def check(page,also_latin):
    own,hl,sw=parse(page)
    sw={k for k,v in sw.items() if not (v.split('?')[0].rstrip('/') in {h.rstrip('/') for h in HOMEPAGE} and k not in hl)}
    want=hl-{'x-default'}
    if own: want=want-{own}
    problems=[]
    if own is None: problems.append('no <html lang>')
    if sw!=want:
        missing=sorted(want-sw); extra=sorted(sw-want)
        problems.append('switcher %s != expected %s (missing %s, extra %s)'%(sorted(sw),sorted(want),missing,extra))
    if also_latin and own and own.split('-')[0].lower()=='ar':
        bad=latin_notes(page)
        if bad: problems.append('latin-only text in body: %s'%bad[:3])
    bad=note_lang_problems(page)
    if bad: problems.append('note in wrong language: %d note(s): %s'%(len(bad),bad[:3]))
    bad=notes_source_problems(page)
    if bad: problems.append('note disagrees with notes.json: %d note(s): %s'%(len(bad),bad[:2]))
    return problems

SELF_TEST={
 'ar-a-prefix-switcher.html': True,     # pre-fix: Türkçe link removed -> must FAIL
 'hk-prefix-english-notes.html': True,  # pre-fix: English notes -> must FAIL
 'clean-ar-a.html': False,              # post-fix page -> must PASS
 'clean-hk.html': False,                # post-fix page -> must PASS
 'tr-prefix-english-notes.html': True,  # /tr/turizm-icin-rusca-housekeeping before the fix: 8 English notes -> must FAIL
 'clean-tr.html': False,                # /tr/hotel-reception, all-Turkish notes -> must PASS
 'en-prefix-turkish-notes.html': True,  # /en/russian-for-housekeeping before the fix: 5 Turkish notes -> must FAIL
 'clean-en.html': False,                # /en/hotel-reception, all-English notes -> must PASS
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

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--urls'); ap.add_argument('--html-dir'); ap.add_argument('--also-latin-check',action='store_true')
    ap.add_argument('--self-test',action='store_true'); ap.add_argument('--fixtures',default='fixtures')
    ap.add_argument('--notes')
    a=ap.parse_args()
    if a.self_test:
        return self_test(a.fixtures)
    global NOTES
    if a.notes:
        NOTES=json.load(open(a.notes,encoding='utf-8'))
        print('notes source: %s (%d routes)'%(a.notes,len(NOTES.get('routes',{}))))
    pages=[]; unreadable=0
    if a.html_dir:
        for root,_,files in os.walk(a.html_dir):
            for f in files:
                if f.endswith('.html'):
                    p=os.path.join(root,f)
                    try:
                        pages.append((os.path.relpath(p,a.html_dir),open(p,encoding='utf-8').read()))
                    except OSError as e:
                        print('UNREADABLE',os.path.relpath(p,a.html_dir),e); unreadable+=1
    elif a.urls:
        for u in [l.strip() for l in open(a.urls,encoding='utf-8') if l.strip()]:
            sep='&' if '?' in u else '?'
            body=subprocess.run(['curl','-s','--max-time','30',u+sep+'cb=gate'],capture_output=True).stdout
            pages.append((urllib.parse.unquote(u),body.decode('utf-8','replace')))
    else:
        ap.error('pass --urls or --html-dir')
    # og:title must never be another page's <title> (share cards showed a different page's headline)
    def _t(page):
        m=re.search(r'<title>(.*?)</title>',page,re.S)
        return html.unescape(m.group(1)).strip() if m else None
    def _og(page):
        m=re.search(r'<meta property="og:title" content="([^"]*)"',page)
        return html.unescape(m.group(1)).strip() if m else None
    own_titles={}
    for name,page in pages:
        t=_t(page)
        if t: own_titles.setdefault(t,set()).add(name)
    # hreflang reciprocity: a page that declares a twin must be declared back by that twin
    def _canon(page):
        m=re.search(r'rel="canonical"[^>]+href="([^"]+)"',page)
        return urllib.parse.unquote(m.group(1)).rstrip('/') if m else None
    def _hl(page):
        return {k:urllib.parse.unquote(v).rstrip('/') for k,v in re.findall(r'hreflang="([^"]+)"[^>]*href="([^"]+)"',page)}
    by_canon={}
    for name,page in pages:
        c=_canon(page)
        if c: by_canon.setdefault(c,[]).append((name,_hl(page),page))
    fails=[]
    for name,page in pages:
        probs=check(page,a.also_latin_check)
        own_c=_canon(page); hl=_hl(page)
        if own_c and hl:
            for lang,target in hl.items():
                if lang=='x-default' or target==own_c: continue
                for tname,thl,tpage in by_canon.get(target,[]):
                    own_lang=(re.search(r'<html[^>]*\blang="([^"]+)"',page) or [None,''])[1].split('-')[0].lower()
                    if not any(v.rstrip('/')==own_c for k,v in thl.items() if k!='x-default'):
                        probs.append('hreflang not reciprocal: we declare %s=%s but %s does not declare us back'%(lang,target,tname))
        og=_og(page)
        if og and og in own_titles and name not in own_titles[og]:
            probs.append('og:title is another page\'s title: %r (that title belongs to %s)'%(og[:60],sorted(own_titles[og])[0]))
        if probs: fails.append((name,probs))
    print('checked %d pages, %d failed%s'%(len(pages),len(fails),'' if not unreadable else ', %d unreadable'%unreadable))
    for name,probs in fails:
        print('FAIL',name)
        for p in probs: print('     ',p)
    return 1 if (fails or unreadable) else 0

if __name__=='__main__':
    sys.exit(main())
