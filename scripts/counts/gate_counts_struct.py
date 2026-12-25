#!/usr/bin/env python3
"""gate_counts_struct — العدّ من الشجرة المبنية هو نفسه counts.json.

`gate_counts.py` بيتأكد إن الرقم المكتوب على الصفحة = الرقم اللي في counts.json.
السكربت ده بيتأكد من الحاجة التانية: إن `counts.json` نفسه لسه بيوصف الشجرة —
بطاقة اتشالت أو اتضافت أو صفحة قسم اتغيّرت من غير ما الملف يتحدّث = فشل هنا،
قبل ما الرقم الغلط يوصل للناس.

    python3 scripts/counts/gate_counts_struct.py dist sitemap.xml scripts/counts/counts.json
Exit 0 = مطابق. 2 = فيه فرق أو رقم = صفر.
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(dist, sitemap, cfg):
    out = subprocess.run([sys.executable, os.path.join(HERE, 'counts.py'), dist, sitemap],
                         capture_output=True, text=True)
    if out.returncode != 0:
        print('FAIL: counts.py crashed:', out.stderr.strip()[:300], file=sys.stderr); return 2
    try:
        built = json.loads(out.stdout)
    except Exception:
        print('FAIL: counts.py did not print JSON', file=sys.stderr); return 2
    want = json.load(open(cfg, encoding='utf-8'))
    zero = [k for k, v in built.items() if isinstance(v, dict) and v.get('value') == 0]
    if zero:
        print('FAIL: رقم محسوب = صفر: ' + ', '.join(zero), file=sys.stderr); return 2
    diffs = []
    for k, v in want.items():
        b = built.get(k)
        if k == 'sections_detail':
            a = {x['name']: (x['cards'], x.get('with_page'), x.get('unit')) for x in v}
            c = {x['name']: (x['cards'], x.get('with_page'), x.get('unit')) for x in (b or [])}
            if a != c:
                diffs.append((k, [(n, a.get(n), c.get(n)) for n in set(a) | set(c) if a.get(n) != c.get(n)]))
            continue
        if k == 'extra_cards':
            a = [(x['url'], x['value']) for x in v]
            c = [(x['url'], x['value']) for x in (b or [])]
            if a != c:
                diffs.append((k, a, c))
            continue
        pv = v['value'] if isinstance(v, dict) else v
        bv = b['value'] if isinstance(b, dict) else b
        if pv != bv:
            diffs.append((k, pv, bv))
    if diffs:
        print('FAIL: العدّ من الشجرة مش زي counts.json:', file=sys.stderr)
        for d in diffs[:10]:
            print('   ', d, file=sys.stderr)
        return 2
    print(json.dumps({'struct': 'ok', 'keys': len(want)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist',
                  sys.argv[2] if len(sys.argv) > 2 else 'sitemap.xml',
                  sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'counts.json')))
