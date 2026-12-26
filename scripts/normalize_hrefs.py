#!/usr/bin/env python3
"""normalize_hrefs — كل لينك داخلي مكتوب بصيغة Unicode واحدة (NFC).

الصفحات العربية بتتكتب بحرفين شكلهم واحد: «أ» حرف واحد، و«ا+ٔ» حرفين. الاتنين بيتشافوا
كأنهم نفس الكلمة للعين، وبيكونوا مسارين مختلفين للخادم. النتيجة إن ٢٦٩ لينك في الموقع
بيوصلوا لمسار قديم، والـ`_redirects` بتحوّلهم ٣٠١ للصفحة الصح — يعني كل ضغطة بتاخد لفة.

السكربت بيحوّل قيمة كل `href` داخلي لـNFC. الملفات نفسها مش بتتغير، والـ`_redirects`
بتفضل مكانها عشان اللينكات القديمة من بره.

    python3 scripts/normalize_hrefs.py .        # تقرير فقط
    python3 scripts/normalize_hrefs.py . --fix
"""
import os, re, sys, unicodedata

root = sys.argv[1] if len(sys.argv) > 1 else '.'
fix = '--fix' in sys.argv
SKIP = ('dist', '.git', 'node_modules', '__pycache__', 'scripts', 'docs')

HREF = re.compile(r'href="(/[^"#?]*)"')
changed_files = changed_links = 0
for dp, dns, fn in os.walk(root):
    dns[:] = [d for d in dns if d not in SKIP]
    for f in fn:
        if not f.endswith('.html'):
            continue
        p = os.path.join(dp, f)
        s = open(p, encoding='utf-8', errors='replace').read()
        n = 0

        def sub(m):
            global n
            v = m.group(1)
            v2 = unicodedata.normalize('NFC', v)
            if v2 != v:
                n += 1
                return 'href="%s"' % v2
            return m.group(0)

        s2 = HREF.sub(sub, s)
        if n:
            changed_files += 1
            changed_links += n
            if fix:
                open(p, 'w', encoding='utf-8').write(s2)

print('files with NFD links: %d | links: %d | %s' % (
    changed_files, changed_links, 'fixed' if fix else 'report only'))
sys.exit(0)
