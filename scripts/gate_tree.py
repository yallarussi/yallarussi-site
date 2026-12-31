#!/usr/bin/env python3
"""gate_tree — فحص الشجرة قبل النشر: صفحات مقطوعة · لينكات .html · لينكات نسبية ·
> زايدة بعد وسم · أعداد phrases.json · الخرائط في الاتجاهين وكل رابط له ملف.

⚠️ ده نفس الفحص اللي جوّه .github/workflows/deploy.yml (خطوة «Validate the tree
before publishing»). لو اتغيّر هناك لازم يتغيّر هنا — وده مقصود: مسار النشر
المباشر ميكونش باب خلفي يتخطى بوابة.

    python3 scripts/gate_tree.py [DIR]
"""
import sys
import os, re, sys, json, glob, urllib.parse
import xml.etree.ElementTree as ET
bad=[]
html=[os.path.join(r,f) for r,d,fs in os.walk('.') if '.git' not in r and 'docs' not in r and 'scripts' not in r for f in fs if f.endswith('.html')]
pat=re.compile(r'href="[^"]*\.html')
# A link is resolved from the page's own folder, so a relative one breaks
# the moment the page sits one level down: /عبارات/index.html sent "about"
# to /عبارات/about (404) while /about answered 200. Root-relative only.
arel=re.compile(r'<a\b[^>]*?\shref="([^"]*)"', re.I)
for p in html:
    t=open(p,encoding='utf-8').read()
    if '</html>' not in t: bad.append('unterminated page: '+p)
    if pat.search(t): bad.append('link to a .html that will 308: '+p)
    # '>>' في آخر سطر: النص الزيادة بيقفل الـhead فالمتصفح بينقل اللي بعده
    # للـbody، فتظهر علامات فوق الهيدر ووسوم og والـCSS تتدفن في الـbody.
    if re.search(r'(?m)^<(?:link|meta)\b[^>]*>>\s*$', t):
        bad.append('stray > after a tag: '+p)
    for m in arel.finditer(t):
        u=m.group(1).strip()
        if not u or u.startswith(('/','#','data:','mailto:','tel:','javascript:')): continue
        if re.match(r'^(https?:)?//',u): continue
        bad.append('relative <a href> in %s: %s'%(p,u))
try:
    d=json.load(open('data/phrases.json',encoding='utf-8'))
    if d.get('count')!=len(d.get('phrases',[])): bad.append('phrases.json count %s != %d rows'%(d.get('count'),len(d.get('phrases',[]))))
    if d.get('word_count')!=len(d.get('words',[])): bad.append('phrases.json word_count mismatch')
except Exception as e:
    bad.append('phrases.json unreadable: %s'%e)
def exists(path):
    for cand in (path, path.rstrip('/')+'.html', path.rstrip('/')+'/index.html'):
        if os.path.isfile(cand.lstrip('/')): return True
    return False
# Sitemaps, checked in both directions. What robots.txt names must exist
# and carry at least one URL; what exists must be named or deliberately
# unlisted; and every URL in every sitemap must map to a file in the tree.
# The old check only read sitemap.xml, so a page that was never listed
# passed it silently.
UNLISTED={}
listed=re.findall(r'(?im)^\s*Sitemap:\s*(\S+)', open('robots.txt',encoding='utf-8').read())
named={u.rsplit('/',1)[-1] for u in listed}
present={os.path.basename(x) for x in glob.glob('sitemap*.xml')}
if not named: bad.append('robots.txt names no sitemap at all')
for n in sorted(named-present): bad.append('robots.txt names a sitemap that is not in the tree: '+n)
for n in sorted(present-named-set(UNLISTED)): bad.append('sitemap in the tree that is neither in robots.txt nor deliberately unlisted: '+n)
total=0
for sp in sorted(present):
    try:
        ls=[e.text for e in ET.parse(sp).getroot().iter() if e.tag.endswith('loc')]
    except Exception as e:
        bad.append('%s unreadable: %s'%(sp,e)); continue
    if not ls: bad.append('%s is empty'%sp)
    total+=len(ls)
    for u in ls:
        path=urllib.parse.unquote(urllib.parse.urlparse(u).path)
        if not exists(path): bad.append('%s: url with no file: %s'%(sp,u))
print('pages checked:',len(html),'sitemap urls checked:',total)
if bad:
    print('FAILED with %d problems:'%len(bad))
    for b in bad[:20]: print(' ',b)
    sys.exit(1)
print('tree ok')
