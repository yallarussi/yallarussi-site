#!/usr/bin/env python3
"""يضمن إن كل صفحة مصدر في internal-links.json عندها بلوك «Related» بلينكاتها.

    python3 scripts/ensure_related_blocks.py [--write]

الفرق عن add-internal-links.py: ده بيضيف البلوك حتى لو اللينك موجود سطريًا في الصفحة.
الصفحة اللي عندها لينكات متفرقة مش عندها بلوك، والبلوك هو اللي بيتقرا كخريطة.
"""
import json, os, re, sys, html as H

SRC = 'scripts/internal-links.json'
MARK = '<!-- related-block -->'
TITLE = 'Related'


def block(links):
    items = '\n'.join('<li><a href="%s">%s</a></li>' % (l['target'], H.escape(l['anchor'])) for l in links)
    return (f'{MARK}\n<aside class="box related" aria-label="Related pages">'
            f'<h2 class="related__t">{TITLE}</h2><ul class="cards cards--links">\n{items}\n</ul></aside>\n')


def page_path(url):
    p = url.lstrip('/')
    if os.path.exists(p + '.html'):
        return p + '.html'
    if os.path.exists(p + '/index.html'):
        return p + '/index.html'
    return None


def main(write):
    data = json.load(open(SRC, encoding='utf-8'))
    done, skipped = [], []
    for src, links in data.items():
        p = page_path(src)
        if not p:
            skipped.append((src, 'page missing'))
            continue
        s = open(p, encoding='utf-8').read()
        if MARK in s or 'class="box related"' in s:
            skipped.append((src, 'already has block'))
            continue
        if '</main>' not in s:
            skipped.append((src, 'no </main>'))
            continue
        s = s.replace('</main>', block(links) + '</main>', 1)
        if write:
            open(p, 'w', encoding='utf-8').write(s)
        done.append(src)
    print('blocked=%d skipped=%d' % (len(done), len(skipped)))
    for s in skipped:
        print('  skip', s)


if __name__ == '__main__':
    main('--write' in sys.argv)
