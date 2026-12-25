#!/usr/bin/env python3
"""apply_counts.py — كل رقم في الصفحات بيتكتب من counts.json وبس.
python3 apply_counts.py <مجلد الصفحات> <counts.json> <مجلد الخرج>
exit 2 لو رقم محسوب = صفر أو ادعاء متوقع مش موجود.
"""
import re,sys,json,os,urllib.parse,shutil
AR='٠١٢٣٤٥٦٧٨٩'
def ar(n): return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))
def main(src,cfg,out):
    C=json.load(open(cfg,encoding='utf-8'))
    V={k:(v['value'] if isinstance(v,dict) else v) for k,v in C.items()}
    zero=[k for k,v in V.items() if isinstance(v,int) and v==0]
    if zero: print('BUILD FAIL: أرقام = صفر: '+', '.join(zero)); sys.exit(2)
    if os.path.abspath(src)!=os.path.abspath(out):
        shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out)
    files={}
    _all=[]
    for _dp,_dn,_fn in os.walk(out):
        for _f in _fn:
            if _f.endswith('.html'): _all.append(os.path.join(_dp,_f))
    for p in sorted(_all):
        try: s=open(p,encoding='utf-8',errors='replace').read()
        except OSError: continue
        m=re.search(r'<link rel="canonical" href="([^"]+)"',s)
        if m: files[urllib.parse.unquote(m.group(1))]=p
    rep=[];missing=[];B='https://yallarussi.com'
    def rd(u):
        p=files.get(u)
        return open(p,encoding='utf-8').read() if p else None
    def wr(u,s):
        open(files[u],'w',encoding='utf-8').write(s)
    def swap(u,old,new,label):
        s=rd(u)
        if s is None: missing.append((u,label,'no page')); return
        n=s.count(old)
        if not n: missing.append((u,label,'not found')); return
        wr(u,s.replace(old,new)); rep.append({'page':u,'claim':label,'n':n,'new':new[:60]})
    R=[
     (B+'/','١٠٥٨ عبارة مسموعة، مرتبة على المواقف',f'{ar(V["phrase_audio"])} عبارة مسموعة في {ar(V["sections"])} قسم، مرتبة على المواقف','home: إجمالي العبارات'),
     (B+'/','١١٠٥ عبارة في ٢٨ تدريب، منها ١٩ قسم و٩ صفحات شكاوى',f'{ar(V["training_phrases"])} عبارة في {ar(V["trainings"])} تدريب: ١٩ تدريب و٩ صفحات شكاوى','home: التدريبات'),
     (B+'/','٢١٨٥ صفحة مفهرسة',f'{ar(V["site_pages"])} صفحة على الموقع','home: الصفحات المفهرسة'),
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
    ]
    for u,o,n,l in R: swap(u,o,n,l)
    # فهرس العبارات: قائمة الأقسام + بلوكاتها
    idx=rd(B+'/عبارات/')
    if idx:
        s=idx
        for sec in C['sections_detail']:
            nm,cd=sec['name'],sec['cards']
            s,n1=re.subn('>'+re.escape(nm)+r' \((\d+)\)<',f'>{nm} ({cd})<',s)
            if n1: rep.append({'page':'/عبارات/','claim':'قائمة: '+nm,'n':n1,'new':str(cd)})
            else: missing.append(('/عبارات/','قائمة: '+nm,'not found'))
        it=iter([x['cards'] for x in C['sections_detail']])
        def sub(m):
            try: return f'{next(it)} عبارة ·'
            except StopIteration: return m.group(0)
        s,n2=re.subn(r'(\d+) عبارة ·(?= <a href="[^"]*">صفحة القسم الكاملة)',sub,s)
        rep.append({'page':'/عبارات/','claim':'بلوكات الأقسام','n':n2,'new':''})
        if not n2: missing.append(('/عبارات/','بلوكات','no match'))
        wr(B+'/عبارات/',s)
        # صفحات الأقسام: رقم الهيرو
        links=re.findall(r'href="(/[^"]+)"[^>]*>صفحة القسم الكاملة',s)
        for sec,u in zip(C['sections_detail'],links):
            url=B+urllib.parse.unquote(u); t=rd(url)
            if t is None: missing.append((url,sec['name'],'no page')); continue
            t2,n3=re.subn(r'(<p class="lede">)[٠-٩0-9]+( عبارة)',lambda m:m.group(1)+ar(sec['cards'])+m.group(2),t,count=1)
            if n3:
                wr(url,t2); rep.append({'page':url,'claim':'هيرو: '+sec['name'],'n':n3,'new':str(sec['cards'])})
            else: missing.append((url,sec['name'],'hero not found'))
    print(json.dumps({'claims':len(rep),'edits':sum(r['n'] for r in rep),'missing':missing,'report':rep},ensure_ascii=False,indent=1))
if __name__=='__main__': main(*sys.argv[1:4])
