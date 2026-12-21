#!/usr/bin/env python3
"""حوّل كل href نسبي في <a> لمسار من الجذر — والمسارات اللي بتتكسر في الفولدرات تتحل من الجذر.

الصفحة في فولدر بتترجم الـhref من مكانها هي، مش من الجذر: في /عبارات/index.html
اللينك `about` بيروح لـ/عبارات/about = ٤٠٤، والصح /about. السكربت بيجرّب الأول
مكان الصفحة (عشان لينكات الأخوّة جوه نفس الفولدر متتغيّرش)، وبعدين الجذر، وما
بيغيّرش حاجة إلا لو الهدف موجود. --check بيقول فيه كام واحد نسبي من غير ما يكتب.
"""
import re, os, sys, glob, posixpath, urllib.parse

root = '.'
CHECK = '--check' in sys.argv
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github'}
rx = re.compile(r'(<a\b[^>]*?\shref=")([^"]*)(")', re.I)


def url_of(rel):
    rel = rel.replace(os.sep, '/')
    if rel.endswith('/index.html'):
        return '/' + rel[:-len('index.html')]
    if rel == 'index.html':
        return '/'
    return '/' + rel[:-5] if rel.endswith('.html') else '/' + rel


def exists(p):
    q = urllib.parse.unquote(p.lstrip('/'))
    if not q:
        return True
    if p.endswith('/'):
        return os.path.exists(os.path.join(root, q, 'index.html'))
    return (os.path.exists(os.path.join(root, q))
            or os.path.exists(os.path.join(root, q + '.html'))
            or os.path.exists(os.path.join(root, q, 'index.html')))


def base_of(pu):
    d = posixpath.dirname(pu)
    return d if d.endswith('/') else d + '/'


def pages():
    for f in glob.glob(os.path.join(root, '**', '*.html'), recursive=True):
        rel = os.path.relpath(f, root)
        if rel.split(os.sep)[0] in SKIP:
            continue
        yield f, rel


relative = 0
rewritten = 0
files_changed = []
unresolved = []

for f, rel in pages():
    pu = url_of(rel)
    base = pu if pu.endswith('/') else base_of(pu)
    t = open(f, encoding='utf-8', errors='replace').read()

    def sub(m):
        global relative, rewritten
        u = m.group(2).strip()
        if not u or u.startswith(('/', '#', 'data:', 'mailto:', 'tel:', 'javascript:')):
            return m.group(0)
        if re.match(r'^(https?:)?//', u):
            return m.group(0)
        if any(x in u for x in ("'+", '${', '{{', '"+')):
            return m.group(0)
        body, sep, frag = u.partition('#')
        path, q, query = body.partition('?')
        if not path:
            return m.group(0)
        relative += 1
        page_rel = posixpath.normpath(posixpath.join(base, path))
        if not page_rel.startswith('/'):
            page_rel = '/' + page_rel
        if path.endswith('/') and not page_rel.endswith('/'):
            page_rel += '/'
        root_rel = '/' + posixpath.normpath(path).lstrip('/')
        if path.endswith('/') and not root_rel.endswith('/'):
            root_rel += '/'
        new = None
        if exists(page_rel):
            new = page_rel
        elif exists(root_rel):
            new = root_rel
            print('  fixed a link that was 404: %s  "%s" -> "%s"' % (rel, u, new))
        else:
            unresolved.append('%s: href="%s" resolves to nothing' % (rel, u))
            return m.group(0)
        if new.startswith('//'):
            raise SystemExit('refusing to write a protocol-relative href: %s "%s"' % (rel, u))
        if new == u:
            return m.group(0)
        rewritten += 1
        return m.group(1) + new + q + query + sep + frag + m.group(3)

    new_t = rx.sub(sub, t)
    if new_t != t:
        files_changed.append(rel)
        if not CHECK:
            open(f, 'w', encoding='utf-8').write(new_t)

print('pages scanned: %d' % sum(1 for _ in pages()))
print('relative <a href> found: %d' % relative)
print('rewritten to root-relative: %d in %d files' % (rewritten, len(files_changed)))
if unresolved:
    print('unresolved: %d' % len(unresolved))
    for u in unresolved[:20]:
        print('  -', u)
    sys.exit(1)
print('OK: every <a href> is root-relative or absolute')
