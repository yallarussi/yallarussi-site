#!/usr/bin/env python3
"""gate_counts.py — بوابة: كل رقم على صفحة لازم يطابق counts.json بعد التطبيع.
python3 gate_counts.py <مجلد الصفحات> <counts.json>
exit 2 على أي اختلاف أو أي رقم قديم متسايب.
"""
import re,sys,json,os,urllib.parse
AR='٠١٢٣٤٥٦٧٨٩'
def num(s): return int(''.join(str(AR.index(c)) if c in AR else c for c in s))
def main(d,cfg):
    C=json.load(open(cfg,encoding='utf-8')); V={k:(v['value'] if isinstance(v,dict) else v) for k,v in C.items()}
    pages={}
    for root,_,fs in os.walk(d):
        for f in fs:
            if not f.endswith('.html'): continue
            p=os.path.join(root,f); s=open(p,encoding='utf-8',errors='replace').read()
            m=re.search(r'<link rel="canonical" href="([^"]+)"',s)
            if m: pages[urllib.parse.unquote(m.group(1))]=s
    B='https://yallarussi.com'; bad=[]
    def chk(u,pat,exp,label):
        s=pages.get(u)
        if s is None: return
        m=re.search(pat,s)
        if not m: bad.append((u,label,'مش موجود')); return
        got=num(m.group(1))
        if got!=exp: bad.append((u,label,f'{got} != {exp}'))
    chk(B+'/',r'<p class="lede">([٠-٩0-9]+) عبارة مسموعة',V['phrase_audio'],'الرئيسية: عبارات مسموعة')
    chk(B+'/',r'([٠-٩0-9]+) منهم ليهم صفحة',V['phrase_pages'],'الرئيسية: صفحات العبارات')
    chk(B+'/من-الصفر-إلى-المحادثة',r'([٠-٩0-9]+) صفحة عبارة',V['phrase_pages'],'من الصفر')
    chk(B+'/الحروف-والأصوات-بالروسي',r'نطق ([٠-٩0-9]+) كلمة',V['word_pages'],'الحروف')
    # ممنوع أي رقم قديم
    stale=['٢١٨٥','٣٠٠٠','٨٠١ ','١٠٥٨','326','١٧٨ عبارة']
    for u,s in pages.items():
        for x in stale:
            if x in s: bad.append((u,'رقم قديم متسايب',x))
    # كروت الرئيسية: كل رقم عبارة/عنصر/مثال/جملة لازم يساوي مقاس صفحته
    hp=pages.get(B+'/','')
    meas={s['url']:s['cards'] for s in C['sections_detail']}
    for e in C.get('extra_cards',[]): meas.setdefault(e['url'],e['value'])
    for mm in re.finditer(r'(?s)<a class="(?:g)?card[^"]*"[^>]*>.*?</a>',hp):
        block=mm.group(0); h=re.search(r'href="([^"]+)"',block)
        if not h: continue
        u=B+'/'+urllib.parse.unquote(h.group(1)).lstrip('/')
        val=meas.get(u)
        if val is None: continue
        for m in re.finditer(r'([٠-٩0-9]+)(?= (?:عبارة|عنصر|مثال|جملة))',block):
            if num(m.group(1))!=val: bad.append((u,'كارت الرئيسية',f'{num(m.group(1))} != {val}'))
    chk(B+'/pronounce',r'([٠-٩0-9]+) كلمة',V['word_pages'],'النطق')
    # الأقسام: القائمة والبلوك والهيرو
    idx=pages.get(B+'/عبارات/','')
    links=[urllib.parse.unquote(x) for x in re.findall(r'href="(/[^"]+)"[^>]*>صفحة القسم الكاملة',idx)]
    for sec,u in zip(C['sections_detail'],links):
        m=re.search('>'+re.escape(sec['name'])+r' \((\d+)\)<',idx)
        if m and num(m.group(1))!=sec['with_page']: bad.append(('/عبارات/',sec['name'],f"قائمة {num(m.group(1))} != {sec['with_page']}"))
        s=pages.get(B+u)
        if not s: continue
        m=re.search(r'<li>([٠-٩0-9]+) (?:عبارة|عنصر|مثال)',s)
        if m and num(m.group(1))!=sec['cards']: bad.append((u,sec['name'],f"هيرو {num(m.group(1))} != {sec['cards']}"))
        m=re.search(r'(<p class="lede">)([٠-٩0-9]+) عبارة',s)
        if m and num(m.group(2))!=sec['cards']: bad.append((u,sec['name'],f"lede {num(m.group(2))} != {sec['cards']}"))
        m=re.search(r'([٠-٩0-9]+) منهم ليهم صفحة',s)
        if m and num(m.group(1))!=sec['with_page']: bad.append((u,sec['name'],f"سطر {num(m.group(1))} != {sec['with_page']}"))
    if bad:
        print('GATE FAIL:',len(bad),file=sys.stderr)
        for b in bad[:40]: print('  ',b,file=sys.stderr)
        sys.exit(2)
    print(json.dumps({'gate':'ok','pages_checked':len(pages)},ensure_ascii=False))
if __name__=='__main__': main(*sys.argv[1:3])
