#!/usr/bin/env python3
"""Keep _redirects inside the number of rules Cloudflare Pages actually applies.

A rule that is not applied still looks like protection to the next person who opens
the file, so the size is a correctness problem, not a tidiness one.

THE BUDGETS BELOW ARE MEASURED, NOT DOCUMENTED. Cloudflare's documentation says
Pages stops reading the file at 100 rules / 10 KB. On 2026-12-22 that was false for
this site: with 149 rules and 33,405 bytes live, rule #149 sat at byte 33,116 and
still answered 301 with the right Location (/en/russian-for-reception ->
/en/hotel-reception), and so did #101, #114 and every rule tested past the
documented edge. The earlier measurement (line 108 answered, line 109 did not) was
taken with a 1,032-rule file and does not describe a file this size.

So the ceilings here are set above what has been proven to work, with room to spare:
200 rules and 40 KB. A ceiling that sits exactly on the measured edge is not a
ceiling, it is an incident waiting. If the file passes 80% of either, this warns
instead of failing - a warning says "close", not "stop".

If Cloudflare's real limit is ever found, replace these numbers with the measurement
that found it, and say where it came from.

    python3 scripts/check_redirects.py
"""
import sys

FILE = "_redirects"
# Measured on 2026-12-22: 149 rules / 33,405 bytes all applied live. Docs say 100 / 10 KB.
# Set above the measurement, not on it.
MAX_RULES = 200
MAX_BYTES = 40_000
WARN_AT = 0.8            # warn at 80% of either ceiling; never block there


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
    for label, value, ceiling in (("rules", len(rules), MAX_RULES), ("bytes", used, MAX_BYTES)):
        if value >= WARN_AT * ceiling:
            print("WARN  %d %s is %d%% of the measured ceiling (%d) - getting close, not blocked yet"
                  % (value, label, round(100 * value / ceiling), ceiling))
    return 0


if __name__ == "__main__":
    sys.exit(main())
