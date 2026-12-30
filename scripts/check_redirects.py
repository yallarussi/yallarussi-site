#!/usr/bin/env python3
"""Keep _redirects inside the limits Cloudflare Pages actually applies.

A rule that is not applied still looks like protection to the next person who opens
the file, so the size is a correctness problem, not a tidiness one.

THE LIMIT HERE IS THE MEASURED ONE, NOT THE DOCUMENTED ONE.
Cloudflare documents 2,000 static redirects and 100 dynamic. The live file does not
behave that way.

Measured on yallarussi.com, 2026-12-30: the file was grown to 588 rules (150 + 438
word-pronunciation rules). Rules up to ~150 answered 301 with the right Location; the
pronunciation block from #151 answered 200, silently, with the rule still in the file.
The exact cut sits between #153 and #200 - #153 answered 301 on its own, #200 answered
200 once the file was 588 long. So the safe ceiling is 150.

The 2026-12-22 note ("149 rules, all applied") was true because 149 is under the
ceiling; it read as agreement with the documented 2,000 and was not.

Anything past the ceiling belongs in the Pages Function: functions/natq-map.json and
the middleware, which carry the 438 pronunciation redirects today.

Warns at 80% of either limit. A warning says "close"; only the limit stops a deploy.

    python3 scripts/check_redirects.py
"""
import glob, json, os, re, sys, urllib.parse

FILE = "_redirects"
NATQ = os.path.join("functions", "natq-map.json")
MAX_STATIC = 150         # measured 2026-12-30, not the documented 2000
MAX_DYNAMIC = 100        # documented: sources containing * or :
WARN_AT = 0.8


def redirected_link_problems():
    """روابط داخلية بتشاور على مسار الميدلوير بيحوّله.

    التحويل شغّال، فالزائر بيوصل — بس بعد قفزة زيادة على أبطأ حاجة في الموقع، وأول
    ما خريطة التحويلات تتقلّم الرابط بيقع. الرابط لازم يروح على العنوان النهائي
    والأنكور مباشرة. (المصدر: data/natq-paths.json، متولّد من نفس الخريطة.)
    """
    if not os.path.exists(NATQ):
        return []
    slugs = {urllib.parse.unquote(k.rsplit("/", 1)[-1])
             for k in json.load(open(NATQ, encoding="utf-8"))}
    patterns = [re.compile(r'href="/نطق/([^"/]+)"'),
                re.compile(r'"path":"/نطق/([^"]+)"'),
                re.compile(r'href="/%D9%86%D8%B7%D9%82/([^"/]+)"', re.I),
                re.compile(r'"path":"/%D9%86%D8%B7%D9%82/([^"]+)"', re.I)]
    skip = {".git", "dist", "docs", "scripts", "نطق", "node_modules"}
    bad = []
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in files:
            if not f.endswith(".html"):
                continue
            path = os.path.join(root, f)
            text = open(path, encoding="utf-8", errors="ignore").read()
            for rx in patterns:
                for m in rx.finditer(text):
                    if urllib.parse.unquote(m.group(1)) in slugs:
                        bad.append("%s: %s" % (path, m.group(0)))
    return bad


def main():
    static, dynamic = [], []
    for n, line in enumerate(open(FILE, encoding="utf-8").read().split("\n"), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        source = s.split()[0]
        (dynamic if ("*" in source or ":" in source) else static).append((n, s))
    print("%s: %d static rules (limit %d), %d dynamic rules (limit %d)"
          % (FILE, len(static), MAX_STATIC, len(dynamic), MAX_DYNAMIC))
    problems = []
    links = redirected_link_problems()
    if links:
        problems.append("%d رابط داخلي على /نطق/<كلمة> والميدلوير بيحوّلها — "
                        "خلّي المولّد يطلّع data/natq-paths.json (العنوان + الأنكور): %s"
                        % (len(links), "; ".join(links[:5])))
    if len(static) > MAX_STATIC:
        problems.append(
            "%d static rules, والـ_redirects بيسلّم لحد ~%d قاعدة (مقاس ٣٠ ديسمبر ٢٠٢٦) — "
            "حط التحويلات الزيادة في الميدلوير (functions/natq-map.json + _middleware.js)."
            % (len(static), MAX_STATIC))
    if len(dynamic) > MAX_DYNAMIC:
        problems.append("%d dynamic rules is past the %d Pages applies; the extras are ignored"
                        % (len(dynamic), MAX_DYNAMIC))
    if problems:
        for p in problems:
            print("FAIL", p)
        print("Nothing was deployed. الحد المقاس مش الموثّق: ٢٠٠٠ في التوثيق، ~١٥٠ اللي بيسلّم. "
              "الزيادة مكانها الميدلوير.")
        return 1
    for label, value, ceiling in (("static", len(static), MAX_STATIC),
                                  ("dynamic", len(dynamic), MAX_DYNAMIC)):
        if value >= WARN_AT * ceiling:
            print("WARN  %d %s rules is %d%% of the limit (%d) - getting close, not blocked yet"
                  % (value, label, round(100 * value / ceiling), ceiling))
    return 0


if __name__ == "__main__":
    sys.exit(main())
