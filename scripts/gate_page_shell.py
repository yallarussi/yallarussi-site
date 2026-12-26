#!/usr/bin/env python3
"""gate_page_shell — كل صفحة ليها هيكل، والوعد في الصفحة مطابق للوعد في الـhreflang، واللينك الداخلي مايعدّيش على تحويلة.

تلات عيوب اتلقوا في عيّنة ١٢٩ صفحة، وكلهم بيتكرروا مع أي صفحة جديدة:

  ١) صفحة من غير `site-header` ولا `<body>`: الزائر بيهبط على المحتوى من غير براند ولا
     نافيجيشن ولا طريق لنسخة تانية. الصفحة اللي زي دي بتبان مكسورة على الموبايل.
  ٢) مبدّل لغة بيعرض /en/ و/tr/ على صفحة الـhreflang بتاعها `ar` بس. اللينك مش مكسور،
     بس الصفحة بتقول للزائر «فيه نسخة» والماركب بيقول «مفيش».
  ٣) لينك داخلي بيعدّي على ٣٠١ من `_redirects` بدل ما يروح للهدف مباشرة.

    python3 scripts/gate_page_shell.py dist
Exit 0 = نضيف. 1 = فيه مخالفة.
"""
import os, re, sys
from urllib.parse import unquote

root = sys.argv[1] if len(sys.argv) > 1 else 'dist'

# قواعد _redirects: مصدر → هدف (٣٠١/٣٠٢ بس — اللي بيمسح أو بيعمل rewrite مش داخل هنا)
redirects = {}
for f in ('_redirects', os.path.join(root, '_redirects')):
    if not os.path.exists(f):
        continue
    for line in open(f, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        # سطر القاعدة تلات خانات: مصدر، هدف، كود — الكود في الآخر مش في النص
        if len(parts) >= 3 and parts[2] in ('301', '302'):
            # مصدر القاعدة في _redirects مكتوب مرمّز — المفتاح بيتخزن مفكوك عشان يتقارن بلينك الصفحة
            redirects[unquote(parts[0])] = parts[1]

missing_shell, switch_lies, via_redirect = [], [], []
for dp, _, fn in os.walk(root):
    for f in sorted(fn):
        if not f.endswith('.html'):
            continue
        p = os.path.join(dp, f)
        s = open(p, encoding='utf-8', errors='replace').read()
        rel = '/' + os.path.relpath(p, root).replace(os.sep, '/')
        if 'site-header' not in s or '<body' not in s:
            missing_shell.append(rel)
        hl = set(re.findall(r'<link rel="alternate" hreflang="([a-z]{2})"', s))
        # مبدّل اللغة بيوعد بلغة الصفحة نفسها. لينك للرئيسية العربية («/») وعد بالعربي برضه،
        # فبيتفحص زي /en/ و/tr/ بالظبط — مش بيعدّي عشان شكله مختلف.
        for m in re.finditer(r'<a class="lang-switch"[^>]*href="(/(?:en|tr)/[^"]*|/)"[^>]*>', s):
            lang = 'ar' if m.group(1) == '/' else m.group(1).split('/')[1]
            if lang not in hl:
                switch_lies.append((rel, lang, sorted(hl)))
                break
        for href in set(re.findall(r'href="(/[^"#?]*)"', s)):
            # اللينك في الصفحة ممكن يكون مرمّز (%%D8…) والقاعدة في _redirects خام — نقارن بعد فك الترميز
            href = unquote(href)
            if href in redirects:
                via_redirect.append((rel, href, redirects[href]))
                break

bad = False
if missing_shell:
    bad = True
    print('FAIL: صفحات من غير هيدر/body: %d' % len(missing_shell))
    for x in missing_shell[:20]:
        print('   ', x)
if switch_lies:
    bad = True
    print('FAIL: مبدّل لغة بيوعد بلغة مش معلنة في hreflang: %d' % len(switch_lies))
    for x in switch_lies[:20]:
        print('   ', x)
if via_redirect:
    bad = True
    print('FAIL: لينكات داخلية بتعدّي على تحويلة: %d' % len(via_redirect))
    for x in via_redirect[:20]:
        print('   ', x)
if bad:
    return_code = 1
else:
    print('{"gate":"ok","pages":%d}' % sum(1 for dp, _, fn in os.walk(root) for f in fn if f.endswith('.html')))
    return_code = 0
sys.exit(return_code)
