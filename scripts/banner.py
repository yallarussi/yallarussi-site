#!/usr/bin/env python3
"""Render the personal banner on the Arabic home page from data/banner.json.

One place to switch it on or off: the `enabled` flag in data/banner.json.
The text is printed exactly as written there; this script adds markup, never words.

    python3 scripts/banner.py          # apply the config to index.html
    python3 scripts/banner.py --off    # set enabled=false, then apply
    python3 scripts/banner.py --check  # exit 1 if index.html disagrees with the config
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "data", "banner.json")
PAGE = os.path.join(ROOT, "index.html")
START = "<!-- banner:start -->"
END = "<!-- banner:end -->"

STYLE = """<style>
.name-banner{background:linear-gradient(180deg,#241B10,#191510);border-bottom:1px solid #3A2E1A}
.name-banner__in{max-width:960px;margin:0 auto;padding:9px 16px;text-align:center}
.name-banner p{margin:0;font-family:"Cairo",system-ui,-apple-system,"Segoe UI",Tahoma,sans-serif;
  font-size:13.5px;font-weight:600;line-height:1.75;color:#F1E4C8;text-wrap:pretty}
@media (max-width:520px){.name-banner__in{padding:8px 14px}.name-banner p{font-size:12.5px;line-height:1.7}}
</style>"""


def load():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def render(cfg):
    """The inner block: empty when disabled, markup plus the exact text when enabled."""
    if not cfg.get("enabled"):
        return ""
    text = cfg.get("text", "")
    if not text.strip():
        raise SystemExit("banner.json has enabled=true but no text")
    # The words are the config's, unchanged. Only the wrapper is ours.
    return (
        STYLE
        + '\n<div class="name-banner" role="note">\n'
        + '  <div class="name-banner__in"><p>'
        + text
        + "</p></div>\n</div>"
    )


def splice(html, inner):
    if START not in html or END not in html:
        raise SystemExit("index.html is missing the banner markers; nothing was written")
    head, rest = html.split(START, 1)
    _, tail = rest.split(END, 1)
    return head + START + ("\n" + inner + "\n" if inner else "") + END + tail


def main():
    args = sys.argv[1:]
    cfg = load()
    if "--off" in args:
        cfg["enabled"] = False
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
    with open(PAGE, encoding="utf-8") as f:
        html = f.read()
    want = splice(html, render(cfg))
    if "--check" in args:
        if want != html:
            print("index.html disagrees with data/banner.json — run: python3 scripts/banner.py")
            return 1
        print("banner: index.html matches data/banner.json (enabled=%s)" % bool(cfg.get("enabled")))
        return 0
    if want != html:
        with open(PAGE, "w", encoding="utf-8") as f:
            f.write(want)
        print("banner: index.html updated (enabled=%s)" % bool(cfg.get("enabled")))
    else:
        print("banner: index.html already current (enabled=%s)" % bool(cfg.get("enabled")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
