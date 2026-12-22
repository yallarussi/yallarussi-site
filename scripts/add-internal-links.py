#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
add-internal-links.py — بيحط اللينكات الداخلية من ملف JSON، جوه <main>، قبل </main>.
آمن يتكرر: لو اللينك موجود في الصفحة، مش بيضيفه تاني.

الاستخدام:
  python3 add-internal-links.py DIR links.json [--block /en/ block.html] [--write]
"""
import os, re, sys, json, html, urllib.parse

def inject(html_src, block_html, hrefs):
    if '</main>' not in html_src:
        return html_src, 0
    add = [h for h in hrefs if ('href="%s"' % h) not in html_src and ('href="%s"' % urllib.parse.unquote(h)) not in html_src]
    if not add:
        return html_src, 0
    return html_src.replace('</main>', block_html + '\n</main>', 1), len(add)

def related_block(pairs):
    out = ['<aside class="box related" aria-label="Related pages"><h2 class="related__t">Related</h2><ul class="cards cards--links">']
    for t, a in pairs:
        out.append('<li><a href="%s">%s</a></li>' % (urllib.parse.quote(t), html.escape(a)))
    out.append('</ul></aside>')
    return '\n'.join(out)

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    write = '--write' in sys.argv
    block_path = None; block_at = None
    if '--block' in sys.argv:
        i = sys.argv.index('--block')
        block_at = sys.argv[i + 1]; block_path = sys.argv[i + 2]
    root, links_json = args[0], args[1]
    links = json.load(open(links_json, encoding='utf-8'))
    block = open(block_path, encoding='utf-8').read() if block_path else None
    files = {}
    for dp, _, fns in os.walk(root):
        for f in fns:
            if not f.endswith('.html'): continue
            fp = os.path.join(dp, f)
            rel = '/' + os.path.relpath(fp, root)[:-5].replace(os.sep, '/')
            if rel.endswith('/index'): rel = rel[:-6] or '/'
            files[rel] = fp
    total = 0; pages = 0; missing = []
    for src, targets in links.items():
        fp = files.get(src)
        if not fp:
            missing.append(src); continue
        h = open(fp, encoding='utf-8').read()
        new, n = inject(h, related_block([(t['target'], t['anchor']) for t in targets]),
                        [t['target'] for t in targets])
        if n:
            pages += 1; total += n
            if write: open(fp, 'w', encoding='utf-8').write(new)
    if block and block_at:
        fp = files.get(block_at) or files.get(block_at.rstrip('/'))
        if fp:
            h = open(fp, encoding='utf-8').read()
            new, n = inject(h, block, re.findall(r'href="([^"]+)"', block))
            if n:
                pages += 1; total += n
                if write: open(fp, 'w', encoding='utf-8').write(new)
    print('صفحات اتعدلت: %d | لينكات اتضافت: %d' % (pages, total))
    if missing: print('صفحات مصدر مش موجودة في المجلد: %d — %s' % (len(missing), ', '.join(missing[:3])))
    sys.exit(0)
