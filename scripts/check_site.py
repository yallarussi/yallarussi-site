#!/usr/bin/env python3
"""Daily check of the live site: every sitemap URL must answer 200."""
import concurrent.futures as cf
import hashlib, datetime, os, sys
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://yallarussi.com"
UA = {"User-Agent": "yallarussi-site-check/1.0"}


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except Exception as e:  # noqa: BLE001 - any failure is a failure to report
        return getattr(e, "code", 0), b""


def status(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", 0)


SAMPLE = 200


def sample(urls):
    """عيّنة ٢٠٠ ثابتة بالتاريخ بدل زحف كامل."""
    seed = datetime.date.today().isoformat()
    ranked = sorted(urls, key=lambda u: hashlib.sha1((seed + u).encode()).hexdigest())
    return ranked[:SAMPLE]


def main():
    code, body = fetch(BASE + "/sitemap.xml")
    if code != 200:
        print("sitemap unreachable:", code)
        return 1
    locs = [e.text for e in ET.fromstring(body).iter() if e.tag.endswith("loc")]
    print("sitemap urls:", len(locs))
    full = "--full" in sys.argv
    targets = locs if full else sample(locs)
    print("checking:", len(targets), "(full)" if full else "(sample)")

    bad = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for url, st in zip(targets, ex.map(status, targets)):
            if st != 200:
                bad.append((url, st))

    print("non-200:", len(bad))
    for url, st in bad[:20]:
        print(" ", st, url)

    # The deploy publishes the repo root, so these internal paths must not answer.
    # If one of them comes back, the site is leaking repo files and this fails.
    private = [
        "/docs/deploy-runbook.md",
        "/docs/transliteration-convention.md",
        "/README.md",
        "/.assetsignore",
        "/.gitignore",
        "/.github/workflows/deploy.yml",
        "/scripts/check_site.py",
    ]
    leaked = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        for path, st in zip(private, ex.map(status, [BASE + p for p in private])):
            if st != 404:
                leaked.append((path, st))

    print("internal paths answering:", len(leaked))
    for path, st in leaked:
        print(" ", st, path)

    if len(locs) < 1000:
        print("sitemap looks short")
        return 1
    return 1 if (bad or leaked) else 0


if __name__ == "__main__":
    sys.exit(main())
