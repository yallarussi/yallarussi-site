#!/usr/bin/env python3
"""Derive the phrase numbers the site claims, and keep the pages honest.

Two numbers are counted, never typed:

  phrases   rows in data/phrases.json that are rendered on the page the row
            points at, with an audio file that actually exists. That is what
            "عبارة مسموعة" means: a phrase a reader can hear.
  catalogue entries listed on the all-phrases page (عبارات/index.html),
            which is what the "كل العبارات الروسية: N عبارة" links and that
            page's own title describe.

  python3 scripts/phrase_count.py --write   rewrite the numbers in the pages
  python3 scripts/phrase_count.py --check   fail if a page disagrees with the data

--check is what runs in the deploy workflow, so a page can never ship with a
number the data does not support.
"""
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

AR = "٠١٢٣٤٥٦٧٨٩"


def ar(n):
    return "".join(AR[int(d)] for d in str(n))


def page_items(page):
    """{russian text: audio src} for every phrase item on a page."""
    html = open(page, encoding="utf-8").read()
    out = {}
    for chunk in html.split('<li class="phrase"')[1:]:
        chunk = chunk.split("</li>")[0]
        ru = re.search(r'data-ru="([^"]*)"', chunk)
        audio = re.search(r'data-audio="([^"]+)"', chunk)
        if ru and audio:
            out.setdefault(ru.group(1), audio.group(1))
    return out


def resolves(audio, page):
    path = audio.lstrip("/") if audio.startswith("/") else os.path.normpath(
        os.path.join(os.path.dirname(page), audio))
    return os.path.isfile(path)


def count_audible_phrases():
    rows = json.load(open("data/phrases.json", encoding="utf-8"))["phrases"]
    cache = {}
    n = 0
    for row in rows:
        url = urllib.parse.unquote(row[5]).lstrip("/")
        page = next((c for c in (url + ".html", url + "/index.html", url)
                     if os.path.isfile(c)), None)
        if not page:
            continue
        if page not in cache:
            cache[page] = page_items(page)
        audio = cache[page].get(row[1])
        if audio and resolves(audio, page):
            n += 1
    return n


def count_catalogue():
    html = open("عبارات/index.html", encoding="utf-8").read()
    blocks = re.split(r'<section class="section"', html)[1:]
    return sum(len(re.findall(r'<li><a href="/[^"]+"', b)) for b in blocks)


# (file, pattern, which number) - the pattern captures the digits to replace
RULES = [
    ("index.html", re.compile(r"([٠-٩]+)(?= عبارة مسموعة)"), "phrases"),
    ("index.html", re.compile(r"([٠-٩]+)(?= (?:منهم ليهم صفحة، )?مقسّمة على ١٦ قسم)"), "catalogue"),
    ("index.html", re.compile(r"(?<=كل العبارات الروسية: )([٠-٩]+)(?= عبارة)"), "catalogue"),
    ("أهم-١٠٠-عبارة-روسية.html", re.compile(r"(?<=كل العبارات الروسية: )([٠-٩]+)(?= عبارة)"), "catalogue"),
    ("تدريب-الروسي.html", re.compile(r"(?<=كل العبارات الروسية: )([٠-٩]+)(?= عبارة)"), "catalogue"),
    ("عبارات/index.html", re.compile(r"(?<=كل العبارات الروسية: )([٠-٩]+)(?= عبارة)"), "catalogue"),
]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
    values = {"phrases": count_audible_phrases(), "catalogue": count_catalogue()}
    print("counted: %d phrases with working audio, %d catalogue entries"
          % (values["phrases"], values["catalogue"]))

    stale = []
    touched = {}
    for path, pattern, which in RULES:
        text = open(path, encoding="utf-8").read()
        want = ar(values[which])
        hits = pattern.findall(text)
        if not hits:
            stale.append("%s: no number matched for %s" % (path, which))
            continue
        new = pattern.sub(want, text)
        if new != text:
            stale.append("%s: %s says %s, data says %s"
                         % (path, which, hits[0], want))
            touched[path] = new

    if mode == "--write":
        for path, text in touched.items():
            open(path, "w", encoding="utf-8").write(text)
            print("rewrote", path)
        return 0

    if stale:
        print("pages disagree with the data:")
        for line in stale:
            print(" ", line)
        print("run: python3 scripts/phrase_count.py --write")
        return 1
    print("pages agree with the data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
