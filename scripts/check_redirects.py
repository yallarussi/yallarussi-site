#!/usr/bin/env python3
"""Keep _redirects inside the number of rules Cloudflare Pages actually applies.

Pages stops reading the file after roughly a hundred rules and says nothing about
it. The rule that is not applied still looks like protection to the next person who
opens the file, so the size is a correctness problem, not a tidiness one.

Measured on yallarussi.com on 2026-12-21: with the file as it stood, the rule on
line 108 answered 301 and the rule on line 109 answered 404, and every rule before
that answered. The budget below leaves room under that measured edge.

    python3 scripts/check_redirects.py
"""
import sys

FILE = "_redirects"
MAX_RULES = 100          # measured edge was 103 rules; stop short of it
MAX_BYTES = 10_000       # the measured edge fell at ~10 KB of file


def main():
    rules = []
    for n, line in enumerate(open(FILE, encoding="utf-8").read().split("\n"), 1):
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        rules.append((n, s))
    used = sum(len(r.encode("utf-8")) + 1 for _, r in rules)
    print("%s: %d active rules, %d bytes of rules (budget %d / %d)"
          % (FILE, len(rules), used, MAX_RULES, MAX_BYTES))
    problems = []
    if len(rules) > MAX_RULES:
        problems.append("%d rules is past the %d Pages will apply; rules %d+ are ignored"
                        % (len(rules), MAX_RULES, MAX_RULES + 1))
    if used > MAX_BYTES:
        problems.append("%d bytes of rules is past the ~10 KB Pages reads" % used)
    if problems:
        for p in problems:
            print("FAIL", p)
        print("Nothing was deployed. Merge aliases into a pattern, or drop the ones that no longer matter.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
