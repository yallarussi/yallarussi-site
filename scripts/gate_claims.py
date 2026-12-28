#!/usr/bin/env python3
"""gate_claims — مفيش ادّعاء إن الصوت «تسجيل حقيقي». الصوت على الموقع مُصنّع (TTS).

العيب اللي عمل البوابة (٢٨ ديسمبر): ٨٢١ صفحة كانت بتقول «تسجيل حقيقي» و«مسجّل بصوت
حقيقي»، و`/pronounce` كانت بتقول «مش صوت آلي» — ادّعاء صريح وغير صحيح.

    python3 scripts/gate_claims.py
Exit 0 = مفيش لفظ من دول في أي صفحة.
"""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BAN = ['تسجيل حقيقي', 'تسجيلات حقيقية', 'بصوت مسجّل', 'بصوت مسجل', 'صوت حقيقي',
       'مسجّلة بصوت حقيقي', 'مسجلة بصوت حقيقي', 'تسجيل صوتي', 'تسجيلات صوتية',
       'التسجيل نفسه', 'التسجيلات', 'مسجّلة بصوت', 'مسجلة بصوت', 'مسجّل بصوت', 'مسجل بصوت', 'ومعاها تسجيل صوتي']


def main():
    pages = [p for p in glob.glob(os.path.join(ROOT, '**', '*.html'), recursive=True)
             if not os.path.relpath(p, ROOT).startswith('dist' + os.sep)]
    bad = []
    for p in pages:
        try:
            s = open(p, encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        for w in BAN:
            if w in s:
                bad.append((os.path.relpath(p, ROOT), w))
                break
    for rel, w in bad[:20]:
        print('  FAIL %s — فيه: %s' % (rel, w), file=sys.stderr)
    if bad:
        print('FAIL: %d صفحة فيها ادّعاء صوت غير صحيح' % len(bad), file=sys.stderr)
        return 1
    print('OK: %d صفحة، مفيش ادّعاء «تسجيل حقيقي» في أي صفحة' % len(pages))
    return 0


if __name__ == '__main__':
    sys.exit(main())
