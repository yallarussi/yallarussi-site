#!/usr/bin/env python3
"""Every live page must name itself as canonical and appear in a sitemap.

Two silent failures this catches, both seen on 2026-12-21:

  * Eight pages of /7-days all declared the same canonical, so search engines
    kept one and dropped the rest. Two more pages (/library, /listen) did the same.
  * Six live pages were in no sitemap at all, so nothing pointed search engines
    at them.

A page that _redirects sends elsewhere is exempt: its canonical belongs to the
page it lands on, and the target is the one that must be listed. A page marked
noindex is exempt from both rules.

    python3 scripts/check_canonical_sitemap.py [root]
"""
import glob
import json
import os
import re
import sys
import urllib.parse

BASE = "https://yallarussi.com"
SKIP_DIRS = ("dist/", "docs/", "scripts/")


def page_url(rel):
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("/index.html")] + "/"
    if rel.endswith(".html"):
        return "/" + rel[:-5]
    return "/" + rel


def norm(url):
    return url.rstrip("/") or "/"


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    pages = {}
    for f in glob.glob(os.path.join(root, "**/*.html"), recursive=True):
        rel = os.path.relpath(f, root)
        if rel.startswith(SKIP_DIRS):
            continue
        pages[rel] = open(f, encoding="utf-8").read()

    sitemap_urls = set()
    for sm in glob.glob(os.path.join(root, "sitemap*.xml")):
        for m in re.finditer(r"<loc>\s*([^<]+?)\s*</loc>", open(sm, encoding="utf-8").read()):
            sitemap_urls.add(urllib.parse.unquote(m.group(1).replace(BASE, "")))

    redirected = set()
    rp = os.path.join(root, "_redirects")
    if os.path.isfile(rp):
        for line in open(rp, encoding="utf-8"):
            s = line.strip()
            if s and not s.startswith("#"):
                parts = s.split()
                if len(parts) >= 2 and parts[1] != "/404.html":
                    redirected.add(urllib.parse.unquote(parts[0]))

    # التحويلات اللي في الميدلوير مش في _redirects: الملف ده بيتوقف عن الشغل بعد ~١٠٣ سطر
    # على Pages (مقيس على الدومين ٢٢ ديسمبر)، فـ٤٣٨ تحويل نطق مكانهم functions/natq-map.json
    # والكود بيلاقيهم. البوابة لازم تقرا نفس المصدر، وإلا هتفشل على ٤٣٨ صفحة شغالة صح.
    natq = os.path.join(root, "functions", "natq-map.json")
    if os.path.isfile(natq):
        for path in json.load(open(natq, encoding="utf-8")):
            redirected.add(urllib.parse.unquote(path))

    bad_canon, missing = [], []
    for rel, html in pages.items():
        url = page_url(rel)
        if url in redirected:
            continue
        if re.search(r'<meta name="robots"[^>]*noindex', html):
            continue
        m = re.search(r'<link rel="canonical" href="([^"]+)"', html)
        got = urllib.parse.unquote(m.group(1).replace(BASE, "")) if m else None
        if got != url:
            bad_canon.append((rel, got))
        if norm(url) not in {norm(u) for u in sitemap_urls}:
            missing.append((rel, url))

    page_urls = {norm(page_url(r)) for r in pages}
    orphans = sorted(u for u in sitemap_urls if norm(u) not in page_urls)

    print("pages: %d | sitemap urls: %d | redirected: %d" % (len(pages), len(sitemap_urls), len(redirected)))
    for rel, got in bad_canon[:10]:
        print("  canonical: %s says %s, should be %s" % (rel, got, page_url(rel)))
    for rel, url in missing[:10]:
        print("  not in any sitemap: %s (%s)" % (rel, url))
    for u in orphans[:10]:
        print("  sitemap url with no page: %s" % u)
    print("canonical wrong: %d | missing from sitemaps: %d | orphan sitemap urls: %d"
          % (len(bad_canon), len(missing), len(orphans)))
    if bad_canon or missing or orphans:
        print("FAIL nothing was deployed.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
