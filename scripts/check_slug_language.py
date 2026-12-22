#!/usr/bin/env python3
"""الـslug بيتكتب بلغة الصفحة. العدد المسجّل من قبل ما يتعدّاش.

١٣ صفحة تركية اتعملت قبل القاعدة دي، أسماؤها فيها اسم الحرف الإنجليزي
(rusca-hard-harfi · rusca-yo-harfi …). مش هتتغيّر دلوقتي: ١٣ redirect على
صفحات جديدة = إعادة فهرسة من الأول مقابل اتساق لغوي محدش بيدوّر بيه.
اللي بيتحرَس: **صفحة تركية جديدة تتعمل بنفس الغلطة**. العدد المسجّل ١٣، وأي
زيادة = فشل.

    python3 scripts/check_slug_language.py [site-dir]
"""
import os, re, sys

BASELINE = 13
ENGLISH_LETTER_NAMES = ('hard', 'soft', 'yo', 'yot', 'shch', 'zh', 'kh', 'ts', 'ch', 'sh', 'ya', 'yu', 'y')


def main(root='.'):
    d = os.path.join(root, 'tr')
    if not os.path.isdir(d):
        print('SKIP: مفيش مجلد tr')
        return 0
    bad = []
    for f in sorted(os.listdir(d)):
        if not re.match(r'^rusca-.*-harfi\.html$', f):
            continue
        slug = f[:-5]
        parts = slug.split('-')
        if any(p in ENGLISH_LETTER_NAMES for p in parts):
            bad.append(slug)
    if len(bad) > BASELINE:
        print('FAIL: %d slug تركي فيه اسم حرف إنجليزي (المسجّل %d)' % (len(bad), BASELINE))
        for s in bad[BASELINE:]:
            print('  جديد:', s)
        print('  القاعدة: الـslug بيتكتب بلغة الصفحة — rusca-yo-harfi الصح rusca-ё-harfi أو الاسم التركي.')
        return 1
    print('OK: %d slug مسجّل (الحد %d) — مفيش صفحة تركية جديدة بالاسم الإنجليزي' % (len(bad), BASELINE))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '.'))
