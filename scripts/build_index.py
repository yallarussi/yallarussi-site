#!/usr/bin/env python3
"""
يبني data/search-index.json من الصفحات المرندرة نفسها (مش من phrases.json).
كل li.phrase = مدخل قابل للينك. المفاتيح: v,n,p,e,w,s
الاستخدام: python3 build_index.py PAGES_DIR TEMPLATE_JSON OUT_JSON
"""
import re, sys, os, html, json, urllib.parse

LI = re.compile(r'<li[^>]*class="phrase[^"]*"[^>]*>')

def attr(tag, name):
    m = re.search(r'\b' + name + r'="([^"]*)"', tag)
    return html.unescape(m.group(1)) if m else None

def main(pages_dir, template, out):
    tpl = json.load(open(template, encoding='utf-8'))
    pages = [f[:-5] for f in os.listdir(pages_dir) if f.endswith('.html')]
    pages.sort(key=lambda p: tpl['p'].index('/' + p) if '/' + p in tpl['p'] else 999)
    p, e, missing_audio = [], [], 0
    for i, name in enumerate(pages):
        h = open(os.path.join(pages_dir, name + '.html'), encoding='utf-8').read()
        p.append('/' + name)
        for m in LI.finditer(h):
            tag = m.group(0)
            e.append([attr(tag, 'data-ar') or '', attr(tag, 'data-ru') or '',
                      attr(tag, 'data-tr') or '', i, attr(tag, 'id') or ''])
    # الروابط الجديدة لصفحات الكلمات: من غيرها نتيجة البحث بتاخد ٣٠١ على الموبايل.
    np = {}
    try:
        npfile = os.path.join(os.path.dirname(os.path.abspath(out)), 'natq-paths.json')
        npall = json.load(open(npfile, encoding='utf-8'))
        np = {w[2]: npall[w[2]] for w in tpl['w'] if len(w) > 2 and w[2] in npall}
    except (OSError, ValueError):
        np = {}
    idx = {'v': tpl.get('v', 3), 'n': len(e) + len(tpl['w']), 'p': p, 'e': e,
           'w': tpl['w'], 's': tpl.get('s', []), 'np': np}
    json.dump(idx, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    noid = sum(1 for r in e if not r[4])
    print('%s: صفحات=%d مدخلات=%d بلا id=%d n=%d' % (out, len(p), len(e), noid, idx['n']))
    return idx

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
