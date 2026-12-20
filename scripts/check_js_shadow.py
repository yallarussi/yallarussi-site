#!/usr/bin/env python3
"""بوابة: أي دالة مساعدة معرّفة في الملف (function name(...)) ممنوع يتعمل لها var بنفس الاسم —
الـvar بيتعمل له hoist على نطاق الـIIFE كله فيحوّل الدالة لعنصر، والنداء بعد كده يقع بـ"X is not a function"."""
import re, sys, glob, os
root = sys.argv[1] if len(sys.argv) > 1 else '.'
bad = []
files = glob.glob(os.path.join(root, 'assets', '*.js')) + glob.glob(os.path.join(root, '*.js'))
for f in files:
    t = open(f, encoding='utf-8', errors='replace').read()
    fns = set(re.findall(r'function\s+([A-Za-z_$][\w$]*)\s*\(', t))
    for name in fns:
        if re.search(r'\bvar\s+%s\s*=' % re.escape(name), t) or re.search(r'\blet\s+%s\s*=' % re.escape(name), t):
            bad.append('%s: "%s" is declared as a function and also assigned with var/let' % (os.path.relpath(f, root), name))
print('js files checked: %d' % len(files))
if bad:
    print('FAIL:')
    for b in bad: print('  -', b)
    sys.exit(1)
print('OK: no helper function is shadowed by a var/let in the same file')
