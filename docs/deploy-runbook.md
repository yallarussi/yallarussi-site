# Deploy runbook — yallarussi.com

## The one way it deploys

Push to `main` on github.com/yallarussi/yallarussi-site. `.github/workflows/deploy.yml`
runs `wrangler pages deploy . --project-name=rossi-lel-shoghl --branch=main` on
account `8c551e84b4d76e31e0f0634dee2ad4a7`. Nothing is uploaded by hand, and an
ad-hoc upload must never be used: on 2026-12-20 four ad-hoc uploads replaced the
repo's deployment, shipped a directory-style tree that turned every URL into a
308 with a trailing slash, and dropped `/data/*` and all seven sitemaps.

A push that fails the validation step never reaches wrangler, so no new
deployment is created and production keeps serving the previous one. Uploads are
atomic: a deployment only goes live once every asset has uploaded.

The workflow publishes `dist/`, not the repo root. A step copies the tree into
`dist/` without `.git`, `docs`, `scripts`, `.github`, `README.md`, `.assetsignore`
or `.gitignore`, refuses to continue if any of them is present or if a required
site file is missing, and prints `files to upload: N` (5902 at the time of
writing, with the worker gone; Pages then takes `_headers` and `_redirects`).
That count is the thing to read in the log: if it goes back up, the copy stopped
doing its job.

`.assetsignore` is **inert**. Measured on 2026-12-20 with wrangler 4.176.0: the
upload carried 5866 files including `.github/workflows/deploy.yml`, `README.md`
and every file under `docs/`, so the ignore file is not applied by this upload
path. Blocking those paths in `_redirects` with a `404` status does not work
either — the deploy succeeds and the paths keep answering `200`, while `301`
rules in the same file work fine. The paths are left out of the upload entirely
and also carry `404` rules in `_redirects`; `_worker.js` was a third layer and was
removed on 2026-12-21 because it spent the account's Workers quota on every
request. `scripts/check_site.py` fails if any of them ever answers.

## Sitemaps: what prevents and what only reports

Two checks, and they are not the same kind of thing.

- **The tree check prevents.** It runs before wrangler, over the committed tree: every
  sitemap named in `robots.txt` exists and carries at least one URL, every
  `sitemap*.xml` in the tree is either named in `robots.txt` or on an explicit
  unlisted list that records why it is exempt, and every URL in every sitemap maps
  to a file. A bad sitemap never reaches the upload. (2026-12-20: 8 sitemaps,
  5,748 URLs. Before this it read only `sitemap.xml`, so a page that was never
  listed — or a sitemap that was advertised and empty — passed silently.)
- **The live check only reports.** `scripts/check_sitemaps.py` runs after the
  publish, because it verifies what is actually served: it fetches `robots.txt`,
  follows each sitemap it names, fails on any that is empty or not 200, then
  requests every URL without following redirects, so a 301 counts as a failure.
  A failure here turns the run red *after* the deploy is live. It is a monitor,
  not a guard, and calling it a guard would be the same mistake the checks above
  were built to stop.

The unlisted list is the part of either check that can quietly undo it, so every
entry carries its reason in the code. It is empty today: `sitemap-en.xml` was
deleted on 26 Dec 2026 — every URL in it was already in `sitemap.xml`, so it was a
second list of the same thing, and two lists drift apart.

## Cache

- HTML: `max-age=0, must-revalidate`. A deploy that changes only HTML needs no purge.
- `/audio/*`, `/assets/*`, `/og.png`: `max-age=604800` (seven days). A deploy that
  changes any of them must purge those exact paths on zone
  `6b74eef29a2a5b037eb82ba0ceed5944`, using the vault entry
  "Cloudflare API token - cache purge" (Cache Purge only, all zones).
- `/data/*`: `max-age=14400`.
- `cf-cache-status: DYNAMIC` on an HTML page is the shape, not a failed purge.

## Known gaps

- **`/sw.js` does not obey `_headers`.** The file asks for `no-cache` and the edge
  answers `max-age=14400` (the zone's browser TTL) for every other path tested
  `_headers` wins, so this is specific to the service-worker script. The
  registration now passes `updateViaCache: 'none'`, so browsers bypass the HTTP
  cache when they check the script; the header itself can only be fixed with a
  zone Cache Rule that bypasses cache for `/sw.js`, which needs zone edit.
- **Contact addresses are obfuscated at the edge, on purpose.** Cloudflare Scrape Shield
  rewrites every `mailto:` link into `<span class="__cf_email__">[email protected]</span>`
  plus a same-origin decode script
  (`/cdn-cgi/scripts/5c5dd728/cloudflare-static/email-decode.min.js`), so the address
  renders and the link works in any browser running JavaScript. Only a reader with
  scripts disabled sees the placeholder text. Turning the setting off would put the
  literal address in the HTML, at the cost of exposing a public address to scrapers.
  Left on deliberately on 2026-12-20 after checking four pages in a browser. Do not
  "fix" this by disabling Scrape Shield; it is a zone-wide setting.
- **No `ads.txt`.** None exists and nothing references one. Add it at launch of
  any ad network that requires it, served as `text/plain` from the root, with the
  publisher line that network gives us.

## Slug language (recorded 2026-12-22)

**Rule:** a page's slug is written in that page's own language. A Turkish page gets a Turkish slug.

**Recorded debt — 13 Turkish letter pages built before this rule** (they carry the English letter name: `hard`, `soft`, `yo`, `yot`, `shch`, `zh`, `kh`, `ts`, `ch`, `sh`, `ya`, `yu`, `y`):

```
rusca-ch-harfi · rusca-kh-harfi · rusca-sh-harfi · rusca-shch-harfi
rusca-ts-harfi · rusca-zh-harfi · rusca-y-harfi · rusca-ya-harfi
rusca-yo-harfi · rusca-yot-harfi · rusca-yu-harfi
rusca-hard-harfi · rusca-soft-harfi
```

**Do not change them now.** 13 redirects on pages that are hours old means re-indexing from zero, for a language-consistency issue nobody searches by. **Revisit after Search Console shows which letters actually earn impressions** — then rename only those, not all 13. Date to look: **2027-01-15** (after the January exam window closes).

**Guard:** `scripts/check_slug_language.py` fails if the count goes above 13, so no new Turkish page is born with the same mistake. Add it to the deploy loop when the next batch is generated.
