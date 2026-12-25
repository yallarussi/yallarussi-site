#!/usr/bin/env python3
"""apply_counts.py — كل رقم في الصفحات بيتكتب من counts.json. مفيش رقم بالإيد.
python3 apply_counts.py <مجلد الصفحات> <counts.json> [<مجلد الخرج>]
exit 2 لو أي ادعاء متوقع مش موجود (مش يتسجل ويعدّي).
"""
import re,sys,json,os,urllib.parse,shutil
AR='٠١٢٣٤٥٦٧٨٩'
def ar(n): return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))
def main(src,cfg,out=None):
    out=out or src
    C=json.load(open(cfg,encoding='utf-8'))
    V={k:(v['value'] if isinstance(v,dict) else v) for k,v in C.items()}
    zero=[k for k,v in V.items() if isinstance(v,int) and v==0]
    if zero: print('BUILD FAIL: أرقام = صفر: '+', '.join(zero),file=sys.stderr); sys.exit(2)
    if os.path.abspath(src)!=os.path.abspath(out):
        shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out)
    files={}
    for root,_,fs in os.walk(out):                      # الشجرة كلها، مش مستوى واحد
        for f in fs:
            if not f.endswith('.html'): continue
            p=os.path.join(root,f)
            try: s=open(p,encoding='utf-8',errors='replace').read()
            except OSError: continue
            m=re.search(r'<link rel="canonical" href="([^"]+)"',s)
            if m: files[urllib.parse.unquote(m.group(1))]=p
    rep=[];missing=[];B='https://yallarussi.com'
    def rd(u): 
        p=files.get(u); return open(p,encoding='utf-8').read() if p else None
    def wr(u,s): open(files[u],'w',encoding='utf-8').write(s)
    def swap(u,old,new,label):
        s=rd(u)
        if s is None: missing.append((u,label,'no page')); return
        if new!=old and new in s: rep.append((u,label,0)); return
        if old==new or old not in s:
            if old==new or new in s: rep.append((u,label,0))   # مفيش تغيير مطلوب
            else: missing.append((u,label,'not found'))
            return
        wr(u,s.replace(old,new)); rep.append((u,label,s.count(old)))
    R=[
     (B+'/','١٠٥٨ عبارة مسموعة، مرتبة على المواقف',f'{ar(V["phrase_audio"])} عبارة مسموعة في {ar(V["sections"])} قسم، مرتبة على المواقف','home: عبارات مسموعة'),
     (B+'/','١١٠٥ عبارة في ٢٨ تدريب، منها ١٩ قسم و٩ صفحات شكاوى',f'{ar(V["training_phrases"])} عبارة في {ar(V["trainings"])} تدريب: ١٩ تدريب و٩ صفحات شكاوى','home: التدريبات'),
     (B+'/','٢١٨٥ صفحة مفهرسة',f'{ar(V["site_pages"])} صفحة على الموقع','home: الصفحات'),
     (B+'/','١٠ دروس من الحروف للكلام في الشغل',f'{ar(V["path_lessons"])} دروس في المسار، من الحروف للكلام في الشغل','home: دروس المسار'),
     (B+'/','١٠ دروس<i></i>٣ تمارين',f'{ar(V["path_lessons"])} دروس<i></i>٣ تمارين','home: كارت المسار'),
     (B+'/','مسار الدروس: ١٠ دروس بالترتيب',f'مسار الدروس: {ar(V["path_lessons"])} دروس بالترتيب','home: كارت المسار ٢'),
     (B+'/','١٠ دروس · ٢٠ صفحة',f'{ar(V["path_lessons"])} دروس · ٢٠ صفحة','home: ميتا المسار'),
     (B+'/','٧٣٢ منهم ليهم صفحة، مقسّمة على ١٦ قسم',f'{ar(V["phrase_pages"])} منهم ليهم صفحة، مقسّمة على {ar(V["sections"])} قسم','home: صفحات العبارات'),
     (B+'/','٨١٨ كلمة بنطقها وحروفها',f'{ar(V["word_pages"])} كلمة بنطقها وحروفها','home: صفحات الكلمات'),
     (B+'/عبارات/','٧٣٢ عبارة بالنطق والصوت',f'{ar(V["phrase_pages"])} عبارة بالنطق والصوت','فهرس: عدد الصفحات'),
     (B+'/كل-العبارات-الروسية','801 عبارة، مقسومة على 16 موقف',f'{ar(V["phrase_cards"])} عبارة، مقسومة على {ar(V["sections"])} قسم','فهرس العبارات: الإجمالي'),
     (B+'/library','١١٠٥ عبارة في ٢٨ قسم للتدريب',f'{ar(V["training_phrases"])} عبارة في {ar(V["trainings"])} تدريب','المكتبة: الميتا'),
     (B+'/library','مكتبة العبارات: ١١٠٥ عبارة في ٢٨ قسم',f'مكتبة العبارات: {ar(V["training_phrases"])} عبارة في {ar(V["trainings"])} تدريب','المكتبة: H1'),
     (B+'/library','١١٠٥ عبارة في ٢٨ بطاقة: ١٩ قسم و٩ صفحات شكاوى',f'{ar(V["training_phrases"])} عبارة في {ar(V["trainings"])} بطاقة: ١٩ تدريب و٩ صفحات شكاوى','المكتبة: الوصف'),
     (B+'/listen','١٠٩٢ عبارة بصوتها',f'{ar(V["training_phrases_listen"])} عبارة بصوتها في {ar(V["trainings"])} تدريب','تدريب السمع: الإجمالي'),
     (B+'/من-الصفر-إلى-المحادثة','أكتر من ٣٠٠٠ صفحة عبارات',f'{ar(V["phrase_pages"])} صفحة عبارة','من الصفر: عدد الصفحات'),
     (B+'/الحروف-والأصوات-بالروسي','نطق 326 كلمة',f'نطق {ar(V["word_pages"])} كلمة','الحروف: عدد الكلمات'),
     (B+'/pronounce','326 كلمة',f'{ar(V["word_pages"])} كلمة','النطق: عدد الكلمات'),
    ]
    for u,o,n,l in R: swap(u,o,n,l)
    # كروت الرئيسية (card و gcard): كل رقم عبارة/عنصر/مثال/جملة = المقاس بتاع صفحته
    home=rd(B+'/')
    if home:
        meas={s['url']:s['cards'] for s in C['sections_detail']}
        for e in C.get('extra_cards',[]): meas.setdefault(e['url'],e['value'])
        s=home; tot=0; seen=set()
        for mm in re.finditer(r'(?s)<a class="(?:g)?card[^"]*"[^>]*>.*?</a>',home):
            block=mm.group(0); h=re.search(r'href="([^"]+)"',block)
            if not h: continue
            u=B+'/'+urllib.parse.unquote(h.group(1)).lstrip('/')
            val=meas.get(u)
            if val is None: continue
            nb=re.sub(r'[٠-٩0-9]+(?= (?:عبارة|عنصر|مثال|جملة))',ar(val),block)
            if nb!=block:
                s=s.replace(block,nb,1); tot+=1; seen.add(u)
        wr(B+'/',s); rep.append(('/','كروت الرئيسية',tot))
    # فهرس العبارات: القائمة + البلوكات = عدد العبارات اللي ليها صفحة (لأن دي اللي بتتعرض)
    idx=rd(B+'/عبارات/')
    if idx:
        s=idx
        for sec in C['sections_detail']:
            nm,wp=sec['name'],sec['with_page']
            s2,n1=re.subn('>'+re.escape(nm)+r' \((\d+)\)<',f'>{nm} ({wp})<',s)
            if n1:
                if s2!=s: rep.append(('/عبارات/','قائمة: '+nm,1))
                s=s2
            else: missing.append(('/عبارات/','قائمة: '+nm,'not found'))
        it=iter([x['with_page'] for x in C['sections_detail']])
        def sub(m):
            try: return f'{next(it)} عبارة ·'
            except StopIteration: return m.group(0)
        s,n2=re.subn(r'(\d+) عبارة ·(?= <a href="[^"]*">صفحة القسم الكاملة)',sub,s)
        if n2 and s!=idx: rep.append(('/عبارات/','بلوكات الأقسام',1))
        if not n2: missing.append(('/عبارات/','بلوكات الأقسام','no match'))
        wr(B+'/عبارات/',s)
        links=[urllib.parse.unquote(x) for x in re.findall(r'href="(/[^"]+)"[^>]*>صفحة القسم الكاملة',s)]
        for sec,u in zip(C['sections_detail'],links):
            url=B+u; t=rd(url)
            if t is None: missing.append((url,sec['name'],'no page')); continue
            cards,wp=ar(sec['cards']),ar(sec['with_page'])
            ins='' if 'منهم ليهم صفحة' in t else f'</li><li>{wp} منهم ليهم صفحة'
            t2,n3=re.subn(r'(<li>)[٠-٩0-9]+( (?:عبارة|عنصر|مثال))',lambda m:m.group(1)+cards+m.group(2)+ins,t,count=1)
            t2b,n4=(t2,1) if n3 else (t2,0)
            # العنوان والـmeta: نفس رقم البطاقات
            t2c,n5=re.subn(r'(: )[٠-٩0-9]+( عبارة)',lambda m:m.group(1)+cards+m.group(2),t2b)
            t2c,n6=re.subn(r'(<p class="lede">)[٠-٩0-9]+( عبارة)',lambda m:m.group(1)+cards+m.group(2),t2c,count=1)
            n5=n5+n6
            if n3 or n5:
                changed = (t2c!=t)
                wr(url,t2c)
                if changed: rep.append((url,'هيرو + عنوان القسم',1))
                if not n4: missing.append((url,sec['name'],'intro line not found'))
            else: missing.append((url,sec['name'],'hero not found'))
    if missing:
        print('BUILD FAIL: ادعاءات متوقعة مش موجودة:',file=sys.stderr)
        for m in missing: print('  ',m,file=sys.stderr)
        sys.exit(2)
    print(json.dumps({'claims':len(rep),'edits':sum(r[2] for r in rep),'missing':0},ensure_ascii=False,indent=1))
if __name__=='__main__': main(*sys.argv[1:4])
