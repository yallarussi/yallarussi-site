#!/usr/bin/env python3
"""يشغّل بوابة المكتب check-pages.py على صفحات الفهرس بس (مش صفحات الأيام، اللي مش من الفهرس)."""
import json, os, sys, subprocess
root = sys.argv[1] if len(sys.argv) > 1 else 'dist'
idx = json.load(open(os.path.join(root, 'data', 'search-index.json'), encoding='utf-8'))
files = []
for p in idx['p']:
    f = os.path.join(root, p.strip('/') + '.html')
    if os.path.exists(f):
        files.append(f)
    else:
        print('missing page from the index: %s' % p); sys.exit(1)
here = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, os.path.join(here, 'check-pages.py')] + files)
sys.exit(r.returncode)
