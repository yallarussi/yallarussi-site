#!/usr/bin/env python3
"""Tell Bing, Yandex and the shared IndexNow endpoint about yallarussi.com pages.

Runs in GitHub Actions after a push to main. It submits only the URLs that
sitemap.xml gained in that push, and only once each one answers 200, so a page
is never announced before the deploy that serves it is live.

  MODE=new   (default) URLs added to sitemap.xml in this push
  MODE=all   every URL in the live sitemap (manual backfill, run once)

The key file https://yallarussi.com/<KEY>.txt must serve the key itself; it is
committed at the site root, so it ships with every deploy.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request

HOST = "yallarussi.com"
BASE = f"https://{HOST}"
KEY = os.environ.get("INDEXNOW_KEY", "").strip()
MODE = (os.environ.get("MODE") or "new").strip().lower()
DRY = os.environ.get("DRY_RUN") == "1"
ENDPOINTS = {
    "bing": "https://www.bing.com/indexnow",
    "yandex": "https://yandex.com/indexnow",
    "api.indexnow.org": "https://api.indexnow.org/indexnow",
}
HEADERS = {"User-Agent": "yallarussi-indexnow/1.0", "Content-Type": "application/json; charset=utf-8"}


def locs(xml):
    out = []
    for u in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml or ""):
        if u not in out:
            out.append(u)
    return out


def live_sitemap():
    req = urllib.request.Request(f"{BASE}/sitemap.xml", headers=HEADERS)
    return locs(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace"))


def committed_sitemap(rev):
    try:
        return locs(subprocess.check_output(["git", "show", f"{rev}:sitemap.xml"], text=True))
    except subprocess.CalledProcessError:
        return None


def is_live(url):
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": HEADERS["User-Agent"]})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except Exception:
        return False


def post(engine, urls):
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{BASE}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request(ENDPOINTS[engine], data=body, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, (r.read().decode("utf-8", "replace") or "")[:200]
    except urllib.error.HTTPError as e:
        return e.code, (e.read().decode("utf-8", "replace") or "")[:200]
    except Exception as e:  # noqa: BLE001
        return -1, repr(e)[:200]


def main():
    if not KEY:
        sys.exit("INDEXNOW_KEY is empty")
    if MODE == "all":
        todo = live_sitemap()
        print(f"mode=all: {len(todo)} urls from the live sitemap")
    else:
        now = committed_sitemap("HEAD")
        before = committed_sitemap("HEAD~1")
        if now is None:
            print("no sitemap.xml in this commit, nothing to do")
            return
        if before is None:
            print("no previous sitemap.xml to compare against. Run this workflow once "
                  "with mode=all to backfill; after that it picks up new pages by itself.")
            return
        seen = set(before)
        todo = [u for u in now if u not in seen]
        print(f"mode=new: {len(todo)} urls added in this push")
    if not todo:
        return

    # mode=all too: a url in the sitemap is a claim, and a claim that answers 404
    # tells the engines the site is broken. Wait for 200 before announcing.
    if True:
        pending = list(todo)
        for attempt in range(6):
            pending = [u for u in pending if not is_live(u)]
            if not pending:
                break
            print(f"waiting for the deploy: {len(pending)} urls not answering 200 yet (attempt {attempt + 1})")
            time.sleep(45)
        if pending:
            print("still not live, not submitted:", *pending, sep="\n  ")
        todo = [u for u in todo if u not in set(pending)]
        if not todo:
            return

    if DRY:
        print("DRY RUN, would submit:", *todo, sep="\n  ")
        return

    failed = 0
    summary = []
    for engine in ENDPOINTS:
        code, body = post(engine, todo)
        ok = code in (200, 202)
        failed += 0 if ok else 1
        line = f"{engine}: HTTP {code} for {len(todo)} urls {body}"
        print(line)
        summary.append(line)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
            fh.write("### IndexNow\n" + "\n".join(f"- {s}" for s in summary) + "\n")
    if failed == len(ENDPOINTS):
        sys.exit("every engine refused the batch")


if __name__ == "__main__":
    main()
