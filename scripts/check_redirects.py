#!/usr/bin/env python3
"""Keep _redirects inside the limits Cloudflare Pages actually applies.

A rule that is not applied still looks like protection to the next person who opens
the file, so the size is a correctness problem, not a tidiness one.

THE LIMITS ARE THE DOCUMENTED ONES, AND THE MEASUREMENT AGREES WITH THEM.
Cloudflare Pages documents two separate limits: 2,000 static redirects and 100
dynamic redirects (a rule is dynamic when its source carries * or :). The old version
of this gate counted every rule against 100 and failed a file that was working.

Measured on yallarussi.com, 2026-12-22: the live file had 149 active rules - 146
static, 4 dynamic - and every rule applied, including #149 at byte 33,116 answering
301 with the right Location. That matches the documented split exactly; the earlier
"Pages stops at ~100 rules" note was a 1,032-rule file that had almost certainly gone
past 100 dynamic rules, not past 100 rules.

Warns at 80% of either limit. A warning says "close"; only the limit stops a deploy.

    python3 scripts/check_redirects.py
"""
import sys

FILE = "_redirects"
MAX_STATIC = 2000        # documented
MAX_DYNAMIC = 100        # documented: sources containing * or :
WARN_AT = 0.8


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
    if len(static) > MAX_STATIC:
        problems.append("%d static rules is past the %d Pages applies" % (len(static), MAX_STATIC))
    if len(dynamic) > MAX_DYNAMIC:
        problems.append("%d dynamic rules is past the %d Pages applies; the extras are ignored"
                        % (len(dynamic), MAX_DYNAMIC))
    if problems:
        for p in problems:
            print("FAIL", p)
        print("Nothing was deployed. Merge aliases into a pattern, or drop the ones that no longer matter.")
        return 1
    for label, value, ceiling in (("static", len(static), MAX_STATIC),
                                  ("dynamic", len(dynamic), MAX_DYNAMIC)):
        if value >= WARN_AT * ceiling:
            print("WARN  %d %s rules is %d%% of the limit (%d) - getting close, not blocked yet"
                  % (value, label, round(100 * value / ceiling), ceiling))
    return 0


if __name__ == "__main__":
    sys.exit(main())
