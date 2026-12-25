#!/usr/bin/env python3
"""counts.py — كل رقم في الموقع بيتحسب من البيانات. مفيش رقم مكتوب بالإيد.
الاستخدام: python3 counts.py <مجلد الصفحات المبنية> [sitemap.xml] > counts.json
"""
import re,sys,json,os,urllib.parse
AR='٠١٢٣٤٥٦٧٨٩'
def ar(n): return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))
def load_site(d):
    pages={}
    for root,_,fs in os.walk(d):
        for f in fs:
            if not f.endswith('.html'): continue
            p=os.path.join(root,f)
            s=open(p,encoding='utf-8',errors='replace').read()
            m=re.search(r'<link rel="canonical" href="([^"]+)"',s)
            if m: pages[urllib.parse.unquote(m.group(1))]=s
    return pages
def main(d,sitemap=None):
    pages=load_site(d); B='https://yallarussi.com'
    # صفحات الموقع: <loc> من الـsitemap، ولو مش موجود نقول إننا عدّينا صفحات فيها canonical
    if sitemap and os.path.exists(sitemap):
        site_pages=len(re.findall(r'<loc>',open(sitemap,encoding='utf-8').read()))
        site_src='عدد <loc> في sitemap.xml'
    else:
        site_pages=len(pages)
        site_src='عدد الصفحات المبنية اللي فيها <link rel="canonical"> (الـsitemap مش موجود في مجلد البناء)'
    # الأقسام الـ16 من صفحة الفهرس
    idx=pages.get(B+'/عبارات/','')
    secs=[]
    for i in range(1,17):
        part=idx.split(f'<section class="section" id="s{i}">')
        if len(part)<2: continue
        b=part[1].split('<section class="section"')[0]
        fl=re.search(r'href="(/[^"]+)"[^>]*>صفحة القسم الكاملة',b)
        nm=re.search(r'<h2>([^<]+)</h2>',b)
        if not fl: continue
        url=B+urllib.parse.unquote(fl.group(1))
        p=pages.get(url,'')
        secs.append({'name':nm.group(1).strip() if nm else '','url':url,'cards':p.count('class="phrase"')})
    # عبارات ليها صفحة: من breadcrumb صفحات العبارات
    phrase_pages=[u for u in pages if '/عبارات/' in u and u!=B+'/عبارات/']
    from collections import Counter
    withpage=Counter()
    for u in phrase_pages:
        m=re.search(r'عبارة واحدة\s*·\s*([^<]{2,40})<',pages[u])
        if m: withpage[m.group(1).strip()]+=1
    for s in secs: s['with_page']=withpage.get(s['name'],0)
    # كروت الرئيسية اللي مش أقسام: بتتقاس من الصفحة اللي بتروح لها
    home=pages.get(B+'/','')
    extra=[]
    for block in re.findall(r'(?s)<a class="(?:g)?card[^"]*"[^>]*>.*?</a>',home):
        h=re.search(r'href="([^"]+)"',block)
        if not h: continue
        u=B+'/'+urllib.parse.unquote(h.group(1)).lstrip('/')
        if u in [x['url'] for x in secs]: continue
        if u==B+'/': continue
        t=pages.get(u)
        if t is None: continue
        cnt=max(t.count('class="phrase"'),t.count('class="ph"'))
        if cnt: extra.append({'url':u,'value':cnt,'source':'عناصر العبارات في الصفحة نفسها (phrase/ph)'})
    for s_ in secs:
        p=pages.get(s_['url'],'')
        mu=re.search(r'<ul class="meta-row">\s*<li>[٠-٩0-9]+ (عبارة|عنصر|مثال|جملة)',p)
        s_['unit']=mu.group(1) if mu else 'عبارة'
    # العبارات المسموعة
    refs=[];cards_audio=0
    for s in secs:
        for c in re.findall(r'(?s)<li class="phrase".*?</li>',pages.get(s['url'],'')):
            a=re.search(r'data-audio="([^"]+)"',c)
            if a: cards_audio+=1; refs.append(a.group(1).lstrip('/'))
    adir=os.path.join(d,'audio')
    if os.path.isdir(adir):
        phrase_audio=sum(1 for r in refs if os.path.exists(os.path.join(d,r)))
        asrc='وجود ملف الصوت على الديسك لكل بطاقة فيها data-audio'
    else:
        phrase_audio=cards_audio
        asrc='data-audio في البطاقات (مجلد audio/ مش موجود في مجلد البناء، فالملفات مش متفحوصة هنا)'
    # كلمات مختلفة
    lib=[t for s in secs for t in re.findall(r'(?s)<p class="phrase__ru"[^>]*>(.*?)</p>',pages.get(s['url'],''))]
    lib=[re.sub(r'<[^>]+>','',t).strip() for t in lib]
    words={w for t in set(lib) for w in re.findall(r'[а-я]+',t.lower().replace('ё','е'))}
    # صفوف التدريب
    def rows(u):
        t=re.sub(r'\s+',' ',re.sub(r'(?s)<[^>]+>',' ',pages.get(u,'')))
        return [int(''.join(str(AR.index(c)) if c in AR else c for c in m.group(1)))
                for m in re.finditer(r'([٠-٩0-9]{1,4})\s*عبارة\s*·\s*دقيقتين\s*تدريب',t)]
    tr=rows(B+'/library'); trl=rows(B+'/listen')
    course=pages.get(B+'/كورس-روسي','')
    body=[r for r in re.findall(r'(?s)<tr>(.*?)</tr>',course) if re.search(r'[٠-٩0-9]{1,3}\s*عبارة',r)]
    cphr=sum(int(''.join(str(AR.index(c)) if c in AR else c for c in m.group(1))) for r in body for m in re.finditer(r'([٠-٩0-9]{1,3})\s*عبارة',r))
    out={
     'site_pages':{'value':site_pages,'label':'صفحة على الموقع','source':site_src},
     'phrase_pages':{'value':len(phrase_pages),'label':'صفحة عبارة ليها صفحتها','source':'روابط /عبارات/*'},
     'phrase_cards':{'value':sum(s['cards'] for s in secs),'label':'عبارة في مكتبة الأقسام (بطاقات)','source':'بطاقات الصفحات الـ16'},
     'phrase_with_page':{'value':sum(s['with_page'] for s in secs),'label':'عبارة ليها صفحة','source':'breadcrumb في صفحات العبارات'},
     'phrase_audio':{'value':phrase_audio,'label':'عبارة ليها ملف صوت موجود','source':asrc},
     'phrase_unique':{'value':len(set(lib)),'label':'عبارة مختلفة في المكتبة','source':'نصوص العبارات بعد إزالة التكرار'},
     'sections':{'value':len(secs),'label':'قسم في مكتبة العبارات','source':'صفحات الأقسام'},
     'word_pages':{'value':len([u for u in pages if '/نطق/' in u]),'label':'كلمة ليها صفحة نطق','source':'روابط /نطق/*'},
     'words_unique':{'value':len(words),'label':'كلمة روسية مختلفة في المكتبة','source':'كلمات العبارات بعد إزالة التكرار'},
     'letter_pages':{'value':len([u for u in pages if u.startswith(B+'/الحروف-والأصوات-بالروسي/')]),'label':'صفحة حرف','source':'روابط الحروف'},
     'trainings':{'value':len(tr),'label':'تدريب في المكتبة','source':'صفوف /library'},
     'training_phrases':{'value':sum(tr),'label':'عبارة في التدريبات','source':'مجموع صفوف /library'},
     'training_phrases_listen':{'value':sum(trl),'label':'عبارة في تدريب السمع','source':'مجموع صفوف /listen'},
     'course_lessons':{'value':len(body),'label':'درس في الكورس','source':'صفوف جدول /كورس-روسي'},
     'course_phrases':{'value':cphr,'label':'عبارة في الكورس','source':'مجموع صفوف جدول /كورس-روسي'},
     'path_lessons':{'value':pages.get(B+'/دروس-الروسي','').count('class="lesson__n"'),'label':'درس في مسار الدروس','source':'بلوكات /دروس-الروسي'},
     'sections_detail':secs,
     'extra_cards':extra,
    }
    zero=[k for k,v in out.items() if isinstance(v,dict) and v.get('value')==0]
    if zero:
        print('BUILD FAIL: أرقام محسوبة = صفر (المولّد مش لاقي البيانات): '+', '.join(zero),file=sys.stderr); sys.exit(2)
    for k,v in out.items():
        if isinstance(v,dict): v['ar']=ar(v['value'])
    print(json.dumps(out,ensure_ascii=False,indent=1))
if __name__=='__main__': main(*sys.argv[1:3])
