#!/usr/bin/env python3
"""يحط خرائط الروابط الجديدة في فهرس البحث (data/search-index.json) تحت المفتاح np.

البحث بيبني رابط كل كلمة من الفهرس وقت الضغط. من غير np، نتيجة البحث لكلمة اتحوّلت
بتفضل تروح /نطق/<slug> وتاخد ٣٠١. المفتاح np بيتحط هنا وبيتولّد في build_index.py
كمان، فإعادة بناء الفهرس مش بتمسحه.

الاستخدام: python3 scripts/fix_index_paths.py [--check]
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATHS = os.path.join(ROOT, 'data', 'natq-paths.json')
IDX = os.path.join(ROOT, 'data', 'search-index.json')


def main():
    paths = json.load(open(PATHS, encoding='utf-8'))
    idx = json.load(open(IDX, encoding='utf-8'))
    words = {w[2] for w in idx.get('w', []) if len(w) > 2}
    np = {s: p for s, p in paths.items() if s in words}
    check = '--check' in sys.argv
    if check:
        if idx.get('np') != np:
            print('FAIL: np مش مطابق (%d في الفهرس، %d متوقع)' % (len(idx.get('np') or {}), len(np)))
            return 1
        print('OK: np فيه %d كلمة من %d في الفهرس' % (len(np), len(words)))
        return 0
    idx['np'] = np
    json.dump(idx, open(IDX, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('%s: np فيه %d كلمة (من %d كلمة في الفهرس، %d في الخريطة)' % (os.path.relpath(IDX, ROOT), len(np), len(words), len(paths)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
