# -*- coding: utf-8 -*-
"""apply_claims.py — يطبّق الـ١١ استبدال المعتمدة على صفحات الموقع.
الاستخدام: python3 apply_claims.py <مجلد الموقع> [--dry-run]
بيطبع عدد كل استبدال، وexit 1 لو مفيش أي تغيير.
"""
import os,sys,re,json
REPL=[
 ('اسمع التسجيل، والتشديد اللي تسمعه هو الصح','اسمع النطق، والتشديد اللي تسمعه هو الصح'),
 ('آخر مراجعة للنطق والتسجيل:','آخر تحديث للنطق:'),
 ('الصوت من نفس تسجيلات الدرس','الصوت من نفس نطق الدرس'),
 ('كل عبارة ليها تسجيل','كل عبارة ليها نطق صوتي'),
 ('فوق، بنفس التسجيل','فوق، بنفس النطق'),
 ('ومعاها تسجيل صوتي','ومعاها الصوت'),
 ('والتسجيل هو الحكم','والصوت هو الحكم'),
 ('بالنطق والتسجيل','بالنطق والصوت'),
 ('والتسجيل والمعنى','والصوت والمعنى'),
 ('مع التسجيل','مع الصوت'),
 ('بصوت روسي حقيقي؟','بالصوت الروسي؟'),
]
MAP=dict(REPL)
RX=re.compile('|'.join(re.escape(o) for o,_ in sorted(REPL,key=lambda x:-len(x[0]))))
def one_pass(root, dry):
    """pass واحد. بيرجع (عدد الاستبدالات، عدد الصفحات)."""
    tot={o:0 for o,_ in REPL}; pages=0; files=0
    for dp,_,fs in os.walk(root):
        for f in fs:
            if not f.endswith('.html'): continue
            files+=1
            p=os.path.join(dp,f)
            s=open(p,encoding='utf-8',errors='replace').read()
            if not RX.search(s): continue
            hits={}
            def sub(m):
                hits[m.group(0)]=hits.get(m.group(0),0)+1
                return MAP[m.group(0)]
            s2=RX.sub(sub,s)
            for k,v in hits.items(): tot[k]+=v
            pages+=1
            if not dry: open(p,'w',encoding='utf-8').write(s2)
    return sum(tot.values()), pages, tot, files


def main(root, dry):
    """بيلفّ لحد الاستقرار: استبدال ممكن ينتج نص فيه صيغة تانية، فتشغيل واحد مش كفاية.
    الحزمة الأصلية كانت pass واحد ووقفت عند ٨ استبدالات متبقية."""
    total = 0; pages = set(); rounds = 0; last = None
    while True:
        n, p, tot, files = one_pass(root, dry)
        rounds += 1
        last = (n, p, tot, files)
        total += n
        if n == 0 or dry:
            break
    n, p, tot, files = last
    print(json.dumps({'files_scanned': files, 'pages_changed': p, 'dry_run': dry,
                      'passes': rounds, 'total_replacements': total}, ensure_ascii=False))
    for o, _ in REPL:
        print(f'  {tot[o]:6d}  «{o}»')
    return 0 if total else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], '--dry-run' in sys.argv))
