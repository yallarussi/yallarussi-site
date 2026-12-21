#!/usr/bin/env python3
"""A phrase card that points at audio which is not there is a broken promise.

    python3 scripts/check_audio_refs.py <site-dir>

Every data-audio="..." in every page must resolve to a file in that site tree.
Exit 1 with the list when one does not.
"""
import os, re, sys

def main(root):
    ref = re.compile(r'data-audio="([^"]+)"')
    missing, seen = [], 0
    for base, dirs, files in os.walk(root):
        for f in files:
            if not f.endswith('.html'):
                continue
            p = os.path.join(base, f)
            html = open(p, encoding='utf-8').read()
            for m in ref.finditer(html):
                seen += 1
                u = m.group(1)
                if any(c in u for c in "+'<>{} "):
                    continue  # a JS template, not a path
                rel = u.lstrip('/') if u.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(os.path.relpath(p, root)), u))
                if not os.path.exists(os.path.join(root, rel)):
                    missing.append((os.path.relpath(p, root), u))
    if missing:
        print('FAIL: %d audio references point at nothing (%d checked)' % (len(missing), seen))
        for p, u in missing[:20]:
            print('  %s -> %s' % (p, u))
        return 1
    print('OK: every one of %d audio references resolves' % seen)
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'dist'))
