#!/usr/bin/env python3
"""counts.py — يحسب كل رقم بيتقال على الموقع من الصفحات نفسها.
مفيش رقم مكتوب بالإيد: كل رقم هنا ناتج عدّ.
الاستخدام: python3 counts.py <مجلد الصفحات المبنية> > counts.json
"""
import re,sys,json,os,urllib.parse
AR='٠١٢٣٤٥٦٧٨٩'
def ar(n):  # 1234 -> ١٢٣٤
    return ''.join(AR[int(c)] if c.isdigit() else c for c in str(n))
def to_int(s): return int(''.join(str(AR.index(c)) if c in AR else c for c in s))
def text(p):
    b=re.sub(r'(?is)<(script|style|svg)[^>]*>.*?</\1>',' ',p)
    return re.sub(r'\s+',' ',re.sub(r'(?s)<[^>]+>',' ',b))
def ru(p): return [re.sub(r'<[^>]+>','',x).strip() for x in re.findall(r'(?s)<p class="phrase__ru"[^>]*>(.*?)</p>',p)]

def main(d):
    pages={}
    for root,_,files in os.walk(d):
        for f in files:
            if not f.endswith('.html'): continue
            p=os.path.join(root,f)
            s=open(p,encoding='utf-8',errors='replace').read()
            m=re.search(r'<link rel="canonical" href="([^"]+)"',s)
            if m: pages[urllib.parse.unquote(m.group(1))]=s
    urls=sorted(pages)
    def has(u): return u in pages
    # 1) صفحات الموقع: من الـsitemap لو موجود، وإلا عدد الصفحات المبنية
    sm=os.path.join(d,'..','sitemap.xml')
    if not os.path.exists(sm): sm=os.path.join(d,'sitemap.xml')
    site_pages=len(urls); ssrc='الصفحات المبنية اللي ليها canonical'
    if os.path.exists(sm):
        smx=open(sm,encoding='utf-8',errors='replace').read()
        n=len(re.findall(r'<loc>',smx))
        if n: site_pages=n; ssrc='عدد <loc> في sitemap.xml'
    # 2) مكتبة العبارات: الأقسام الـ16 وصفحاتها
    idx=pages.get('https://yallarussi.com/عبارات/','')
    sec_links=[]
    for i in range(1,17):
        part=idx.split(f'<section class="section" id="s{i}">')
        if len(part)<2: continue
        b=part[1].split('<section class="section"')[0]
        fl=re.search(r'href="(/[^"]+)"[^>]*>صفحة القسم الكاملة',b)
        nm=re.search(r'<h2>([^<]+)</h2>',b)
        if fl: sec_links.append((nm.group(1).strip() if nm else '', 'https://yallarussi.com'+urllib.parse.unquote(fl.group(1))))
    secs=[]
    for name,u in sec_links:
        p=pages.get(u)
        if not p: continue
        secs.append({'name':name,'url':u,'cards':p.count('class="phrase"')})
    lib=[t for _,u in sec_links for t in ru(pages.get(u,''))]
    lib_unique=set(lib)
    # 3) صفحات العبارات والكلمات والحروف
    phrase_pages=[u for u in urls if '/عبارات/' in u and u!='https://yallarussi.com/عبارات/']
    word_pages=[u for u in urls if '/نطق/' in u]
    letter_pages=[u for u in urls if u.startswith('https://yallarussi.com/الحروف-والأصوات-بالروسي/')]
    # 4) كلمات مختلفة في المكتبة
    def toks(s): return re.findall(r'[а-я]+', s.lower().replace('ё','е'))
    words=set(w for t in lib_unique for w in toks(t))
    # 5) التدريبات: مجموع صفوف صفحة المكتبة نفسها
    def rows(u,pat):
        t=text(pages.get(u,''))
        return [to_int(m.group(1)) for m in re.finditer(pat,t)]
    tr_rows=rows('https://yallarussi.com/library',r'([٠-٩0-9]{1,4})\s*عبارة\s*·\s*دقيقتين\s*تدريب')
    tr_rows_listen=rows('https://yallarussi.com/listen',r'([٠-٩0-9]{1,4})\s*عبارة\s*·\s*دقيقتين\s*تدريب')
    # 6) الكورس: صفوف الجدول + مجموع العبارات + الدقايق (من data-audio مجموع الثواني)
    course=pages.get('https://yallarussi.com/كورس-روسي','')
    crows=re.findall(r'(?s)<tr>(.*?)</tr>',course)
    body=[r for r in crows if 'phrase__' in r or re.search(r'[٠-٩0-9]+\s*عبارة',r) or re.search(r'\d+\s*عبارة',r)]
    csum=sum(to_int(m.group(1)) for r in body for m in re.finditer(r'([٠-٩0-9]{1,3})\s*عبارة',r))
    lessons=len(body)
    # 7) العبارات اللي ليها صوت: بطاقة -> data-audio -> الملف موجود؟
    audio_dir=os.path.join(d,'audio')
    have_files=os.path.isdir(audio_dir)
    audio_refs=[]; cards_with_audio=0
    for s_ in secs:
        p=pages.get(s_['url'],'')
        for c in re.findall(r'(?s)<li class="phrase".*?</li>',p):
            a=re.search(r'data-audio="([^"]+)"',c)
            if a:
                cards_with_audio+=1; audio_refs.append(a.group(1).lstrip('/'))
    if have_files:
        phrase_audio=sum(1 for r in audio_refs if os.path.exists(os.path.join(d,r)))
        asrc='ملفات /audio على الديسك'
    else:
        phrase_audio=cards_with_audio
        asrc='data-audio في البطاقات (مجلد الصوت مش موجود في مجلد البناء)'
    secs_total=sum(s['cards'] for s in secs)
    out={
      'site_pages':{'value':site_pages,'label':'صفحة على الموقع','source':ssrc},
      'phrase_pages':{'value':len(phrase_pages),'label':'صفحة عبارة ليها صفحتها','source':'روابط /عبارات/* في الـsitemap'},
      'phrase_cards':{'value':secs_total,'label':'عبارة في مكتبة الأقسام (بطاقات)','source':'بطاقات الصفحات الـ16'},
      'phrase_audio':{'value':phrase_audio,'label':'عبارة ليها ملف صوت موجود','source':asrc},
      'phrase_unique':{'value':len(lib_unique),'label':'عبارة مختلفة في مكتبة الأقسام','source':'نصوص العبارات بعد إزالة التكرار'},
      'sections':{'value':len(secs),'label':'قسم في مكتبة العبارات','source':'صفحات الأقسام'},
      'word_pages':{'value':len(word_pages),'label':'كلمة ليها صفحة نطق','source':'روابط /نطق/*'},
      'words_unique':{'value':len(words),'label':'كلمة روسية مختلفة في المكتبة','source':'كلمات العبارات بعد إزالة التكرار'},
      'letter_pages':{'value':len(letter_pages),'label':'صفحة حرف','source':'روابط /الحروف-والأصوات-بالروسي/*'},
      'trainings':{'value':len(tr_rows),'label':'تدريب في المكتبة','source':'صفوف صفحة /library'},
      'training_phrases':{'value':sum(tr_rows),'label':'عبارة في التدريبات','source':'مجموع صفوف /library'},
      'training_phrases_listen':{'value':sum(tr_rows_listen),'label':'عبارة في تدريب السمع','source':'مجموع صفوف /listen'},
      'course_lessons':{'value':lessons,'label':'درس في الكورس','source':'صفوف جدول /كورس-روسي'},
      'course_phrases':{'value':csum,'label':'عبارة في الكورس','source':'مجموع صفوف جدول /كورس-روسي'},
      'path_lessons':{'value':pages.get('https://yallarussi.com/دروس-الروسي','').count('class="lesson__n"'),'label':'درس في مسار الدروس','source':'بلوكات الدروس في /دروس-الروسي'},
      'sections_detail':[{'name':s['name'],'cards':s['cards']} for s in secs],
    }
    for k,v in out.items():
        if isinstance(v,dict): v['ar']=ar(v['value'])
    print(json.dumps(out,ensure_ascii=False,indent=1))
if __name__=='__main__':
    main(sys.argv[1])
