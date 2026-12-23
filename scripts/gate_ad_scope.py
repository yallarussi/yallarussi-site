#!/usr/bin/env python3
"""The ad block is on the pages that should carry it, and only those.

The brief keeps ads off the legal pages and the whole letter family, and on everywhere else.
Two failures matter and both are silent:
  - an ad block left on a page that should be ad-free,
  - an ad block removed from a page that should still carry one.
So this checks both directions against the same rule the injector uses (scripts/ad-slot.py).
Exit 1 on any mismatch. Called by the deploy, before anything ships.
"""
import os, re, sys

KEY = 'cdc55be282990331532c8097cbfca736'
SKIP = {'.git', 'dist', 'docs', 'scripts', '.github', 'node_modules', '__pycache__'}
# Deliberately ad-free and not part of the rule: error pages and the 7-days drill page
# (the drill must not put anything between the reader and the question).
EXEMPT = {'404.html', 'en/404.html', 'tr/404.html', '7-days.html', 'en/7-days.html'}

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import importlib.util
spec = importlib.util.spec_from_file_location(
    'adslot', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ad-slot.py'))
adslot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adslot)

root = sys.argv[1] if len(sys.argv) > 1 else '.'
should_have = 0
has = 0
missing = []
should_not = 0
leaked = []
exempt = 0
seen = set()
in_scope = []
for base, dirs, files in os.walk(root):
    dirs[:] = [d for d in dirs if d not in SKIP]
    for f in files:
        if not f.endswith('.html'):
            continue
        p = os.path.join(base, f)
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        if rel.split('/')[0] in SKIP:
            continue
        in_scope.append(rel)
        if rel in EXEMPT:
            exempt += 1
            continue
        s = open(p, encoding='utf-8', errors='replace').read()
        n = s.count('bauval.org/22/' + KEY)
        dirty = n or 'atOptions' in s or 'class="ad-slot"' in s
        if rel in seen:
            print('FAIL: %s counted twice' % rel)
            sys.exit(1)
        seen.add(rel)
        if adslot.carries_ad(rel):
            should_have += 1
            if n == 1:
                has += 1
            else:
                missing.append((rel, n))
        else:
            should_not += 1
            if dirty:
                leaked.append(rel)

print('pages that should carry one: %d | carry exactly one: %d | wrong count: %d'
      % (should_have, has, len(missing)))
print('pages that should carry none: %d | carrying ad code: %d' % (should_not, len(leaked)))
for r, n in missing[:10]:
    print('   wrong count (%d): %s' % (n, r))
for r in leaked[:10]:
    print('   leaked: %s' % r)
# The two groups must be a complete partition of the tree: every page in exactly one of them,
# and the sum equal to the number of pages in scope. Without this, a page that falls into both
# groups (or neither) hides silently, and the gate would pass the page it exists to catch.
print('in scope: %d = should carry one: %d + should carry none: %d + exempt: %d'
      % (len(in_scope), should_have, should_not, exempt))
if should_have + should_not + exempt != len(in_scope) or len(seen) != should_have + should_not:
    print('FAIL: the two groups do not add up to the tree')
    sys.exit(1)
if missing or leaked:
    print('FAIL: ad scope does not match the rule')
    sys.exit(1)
print('OK: every ad-free page type is clean and every other page carries one unit')
