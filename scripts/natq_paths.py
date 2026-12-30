#!/usr/bin/env python3
"""يبني data/natq-paths.json: من slug الكلمة لعنوانها الجديد.

المصدر الوحيد: functions/natq-map.json (الـ٤٣٨ تحويل الحيّة). القديم /نطق/<slug>
بقى ٣٠١ لـ/كل-الكلمات-الروسية/<حرف>#<slug>، فالروابط الداخلية لازم تروح على
العنوان النهائي مباشرة بدل ما تاخد قفزة تحويل على الموبايل.

الاستخدام: python3 scripts/natq_paths.py [--check]
"""
import json, sys, os, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, 'functions', 'natq-map.json')
OUT = os.path.join(ROOT, 'data', 'natq-paths.json')


def build():
    m = json.load(open(MAP, encoding='utf-8'))
    out = {}
    for old, new in m.items():
        slug = urllib.parse.unquote(old.rsplit('/', 1)[-1])
        path = new.replace('https://yallarussi.com', '', 1)
        if '#' not in path:
            continue
        out[slug] = path
    return out


def main():
    paths = build()
    check = '--check' in sys.argv
    if check:
        cur = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
        if cur != paths:
            print('FAIL: data/natq-paths.json مش مطابق للخريطة (%d في الملف، %d في الخريطة)' % (len(cur), len(paths)))
            return 1
        print('OK: %d مسار' % len(paths))
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(paths, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    print('%s: %d مسار' % (os.path.relpath(OUT, ROOT), len(paths)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
