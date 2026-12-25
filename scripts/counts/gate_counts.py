#!/usr/bin/env python3
"""gate_counts — الرقم اللي على الصفحة هو الرقم اللي اتقاس، مش رقم مكتوب بإيد.

اتنين بيتفحصوا:
  1) الهيكل: `counts.py` بيعدّ من `dist` بعد الـsync، والمخرج لازم يساوي `counts.json`
     رقم برقم (وأي رقم = صفر = فشل). ده بيمسك بطاقة اتشالت أو صفحة اتضافت.
  2) النص: الأرقام اللي مكتوبة على الصفحات لازم تساوي المقاس — الرئيسية، فهرس العبارات،
     الـ16 صفحة قسم (الهيرو = عدد البطاقات)، /كل-العبارات، /library، /listen،
     /من-الصفر، /الحروف. ده بيمسك رقم اتكتب بإيد أو صفحة اتعدّلت ورقمها ما اتعدّلش.

    python3 scripts/counts/gate_counts.py dist scripts/counts/counts.json
Exit 0 = مطابق. 1 = فيه فرق، بالصفحة والرقمين.
"""
import json, os, re, subprocess, sys, urllib.parse

AR = '٠١٢٣٤٥٦٧٨٩'
HERE = os.path.dirname(os.path.abspath(__file__))


def to_int(s):
    return int(''.join(str(AR.index(c)) if c in AR else c for c in s))


def norm(s):
    """كل الأرقام لاتيني — عشان الفحص يشتغل سواء الصفحة بتكتب عربي-هندي أو لاتيني."""
    return ''.join(str(AR.index(c)) if c in AR else c for c in s)


def rd(dist, url_path):
    """url_path = /foo أو /عبارات/ -> ملف في dist"""
    rel = urllib.parse.unquote(url_path).strip('/')
    for cand in (os.path.join(dist, rel + '.html'), os.path.join(dist, rel, 'index.html'), os.path.join(dist, rel)):
        if os.path.isfile(cand):
            return open(cand, encoding='utf-8').read()
    return None


def main(dist, cfg):
    out = subprocess.run([sys.executable, os.path.join(HERE, 'counts.py'), dist], capture_output=True, text=True)
    if out.returncode != 0:
        print('FAIL: counts.py crashed:', out.stderr.strip()[:300]); return 1
    built = json.loads(out.stdout)
    want = json.load(open(cfg, encoding='utf-8'))
    zero = [k for k, v in built.items() if isinstance(v, dict) and v.get('value') == 0]
    if zero:
        print('FAIL: رقم محسوب = صفر: ' + ', '.join(zero)); return 1
    V = {k: (v['value'] if isinstance(v, dict) else v) for k, v in want.items()}
    diffs = []
    for k, v in V.items():
        if k == 'sections_detail':
            continue
        if built.get(k, {}).get('value') != v:
            diffs.append((k, v, built.get(k, {}).get('value')))
    if diffs:
        print('FAIL: العدّ من dist مش زي counts.json:')
        for d in diffs[:12]:
            print('   %s — الملف %s · المبني %s' % d)
        return 1
    cards = {s['name']: s['cards'] for s in V['sections_detail']}
    claims = []
    home = rd(dist, '/')
    if home is None:
        print('FAIL: مفيش index.html في dist'); return 1
    H = norm(home)
    home_need = [(V['phrase_audio'], 'عبارة مسموعة في %d قسم' % V['sections']),
                 (V['site_pages'], 'صفحة على الموقع'),
                 (V['phrase_pages'], 'صفحة عبارة'),
                 (V['word_pages'], 'كلمة بنطقها'),
                 (V['training_phrases'], 'عبارة في %d تدريب' % V['trainings'])]
    for n, label in home_need:
        num = str(n)
        got = H.count(num)
        if not got:
            print('FAIL: الرئيسية — «%s» (%s) مش موجود عليها' % (label, num)); return 1
        claims.append((label, num, got))
    idx = rd(dist, '/عبارات/')
    if idx is None:
        print('FAIL: مفيش /عبارات/ في dist'); return 1
    IDX = norm(idx)
    pnum = str(V['phrase_pages'])
    if not IDX.count(pnum):
        print('FAIL: /عبارات/ — عدد الصفحات %s مش موجود عليها' % pnum); return 1
    claims.append(('عدد الصفحات', pnum, IDX.count(pnum)))
    list_n = {name: int(n) for name, n in re.findall(r'>([^<]+) \((\d+)\)<', idx)}
    blk = [to_int(m) for m in re.findall(r'([٠-٩0-9]+) عبارة ·(?= <a href="[^"]*">صفحة القسم الكاملة)', idx)]
    links = [urllib.parse.unquote(x) for x in re.findall(r'href="(/[^"]+)"[^>]*>صفحة القسم الكاملة', idx)]
    if not (len(list_n) == len(blk) == len(links) == len(cards) == 16):
        print('FAIL: فهرس العبارات: قائمة %d · بلوكات %d · لينكات %d · أقسام %d' % (len(list_n), len(blk), len(links), len(cards)))
        return 1
    for (name, n), b, u in zip(list_n.items(), blk, links):
        sec = rd(dist, u)
        if sec is None:
            print('FAIL: صفحة قسم مش موجودة: %s' % u); return 1
        actual = sec.count('class="phrase"')
        if not (n == b == actual):
            print('FAIL: %s — القائمة %d · البلوك %d · البطاقات %d' % (name, n, b, actual))
            return 1
        lede = re.search(r'<p class="lede">([٠-٩0-9]+) عبارة', sec)
        li = re.search(r'<li>([٠-٩0-9]+) عبارة</li>', sec)
        for tag, m in (('lede', lede), ('meta-row', li)):
            if m and to_int(m.group(1)) != actual:
                print('FAIL: %s — %s %s · البطاقات %d' % (name, tag, to_int(m.group(1)), actual)); return 1
    for path, key in (('/كل-العبارات-الروسية', 'phrase_cards'), ('/library', 'training_phrases'),
                      ('/listen', 'training_phrases_listen'), ('/من-الصفر-إلى-المحادثة', 'phrase_pages'),
                      ('/الحروف-والأصوات-بالروسي', 'word_pages')):
        page = rd(dist, path)
        if page is None:
            print('FAIL: صفحة مش موجودة: %s' % path); return 1
        num = str(V[key])
        if num not in norm(page):
            print('FAIL: %s — المتوقع %s (%s) مش موجود على الصفحة' % (path, num, key)); return 1
    print('gate_counts: %d رقم هيكلي زي counts.json · %d قسم هيروهم = بطاقاتهم · %d ادعاء نصي مطابق'
          % (len(V) - 1, len(cards), len(claims) + 1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist',
                  sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'counts.json')))
