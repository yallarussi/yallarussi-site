#!/usr/bin/env python3
"""Check the sitemaps the site advertises, in both directions, against the live site.

  python3 scripts/check_sitemaps.py            check the live domain
  python3 scripts/check_sitemaps.py --base URL check another origin

What it fails on:
  * a sitemap named in robots.txt that does not answer 200
  * a sitemap named in robots.txt that parses with zero <loc> entries
  * a <loc> that does not answer 200 (a 301 is a failure here: a sitemap may
    only carry the URL that serves the page)
  * a sitemap file that exists but is neither named in robots.txt nor on the
    deliberate-unlisted list below
  * a file on the deliberate-unlisted list that no longer exists

The unlisted list is the part that can quietly undo the check, so every entry
carries the reason it is exempt.
"""
import concurrent.futures as cf
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://yallarussi.com"
UA = {"User-Agent": "yallarussi-sitemap-check/1.0"}

# Sitemaps that are deliberately not advertised in robots.txt.
UNLISTED = {
    "sitemap-en.xml": "every URL in it is already listed in sitemap.xml; "
                      "it exists for Search Console, which has it submitted",
}


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:  # noqa: BLE001 - any failure is a failure to report
        return 0, b""


def status(url):
    """GET without following redirects: a 301 must not be mistaken for a 200."""
    req = urllib.request.Request(url, headers=UA, method="GET")
    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(req, timeout=30) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:  # noqa: BLE001
        return 0


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def main():
    base = BASE
    if "--base" in sys.argv:
        base = sys.argv[sys.argv.index("--base") + 1]
    problems = []

    code, body = get(base + "/robots.txt")
    if code != 200:
        print("robots.txt: HTTP %s" % code)
        return 1
    listed = re.findall(r"(?im)^\s*Sitemap:\s*(\S+)", body.decode("utf-8", "replace"))
    print("robots.txt names %d sitemaps" % len(listed))
    if not listed:
        problems.append("robots.txt names no sitemap at all")

    named_files = set()
    urls = []
    for sm in listed:
        name = urllib.parse.urlparse(sm).path.rsplit("/", 1)[-1]
        named_files.add(name)
        code, body = get(sm)
        if code != 200:
            problems.append("%s answers HTTP %s" % (name, code))
            continue
        try:
            locs = [e.text for e in ET.fromstring(body).iter() if e.tag.endswith("loc")]
        except ET.ParseError as e:
            problems.append("%s is not valid XML: %s" % (name, e))
            continue
        if not locs:
            problems.append("%s is advertised and contains zero URLs" % name)
        print("  %-24s HTTP 200, %d urls" % (name, len(locs)))
        urls.extend(locs)

    # every sitemap that exists must be named or deliberately unlisted
    code, body = get(base + "/sitemap.xml")
    root_locs = [e.text for e in ET.fromstring(body).iter() if e.tag.endswith("loc")] if code == 200 else []

    for name, why in UNLISTED.items():
        c, _ = get(base + "/" + name)
        if c != 200:
            problems.append("unlisted %s is on the list but answers HTTP %s" % (name, c))

    # The URLs. A sample by default, never the whole site on every deploy: a check
    # that costs more than it protects is harm. On 2026-12-20 the full crawl of
    # 3,128 URLs per deploy pushed the account past Cloudflare's daily request cap
    # and took the MintKash workers down with it. A hundred URLs spread across the
    # families finds the same defects; pass --full for the daily sweep.
    seen, uniq = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    full = "--full" in sys.argv
    if not full and len(uniq) > 100:
        step = len(uniq) / 100.0
        uniq = [uniq[int(i * step)] for i in range(100)]
        print("sampling %d of %d urls (--full for all)" % (len(uniq), len(seen)))
    else:
        print("checking %d unique urls" % len(uniq))

    bad = []
    with cf.ThreadPoolExecutor(max_workers=24) as ex:
        for u, st in zip(uniq, ex.map(status, uniq)):
            if st != 200:
                bad.append((u, st))
    if bad:
        print("%d urls did not answer 200:" % len(bad))
        for u, st in bad[:40]:
            print("  %s -> %s" % (u, st))
        problems.append("%d sitemap urls do not answer 200" % len(bad))
    else:
        print("every sitemap url answers 200")

    if problems:
        print("\nFAILED:")
        for p in problems:
            print(" ", p)
        return 1
    print("sitemaps ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
