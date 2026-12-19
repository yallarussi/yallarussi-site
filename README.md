# IndexNow for yallarussi.com

Tells Bing, Yandex and the shared IndexNow endpoint about every page the site
publishes, so a new page is queued for crawling in minutes instead of waiting
for the next natural crawl.

## Files and where they go

| file | goes to |
| --- | --- |
| `.github/workflows/indexnow.yml` | repo root, same path |
| `scripts/indexnow.py` | repo root, same path |
| `763d04a5fbb99798a08eb917bef3fe37.txt` | site root, next to `sitemap.xml` (already live) |

The key file must contain exactly `763d04a5fbb99798a08eb917bef3fe37`, 32 bytes,
no trailing newline, and must be served at
`https://yallarussi.com/763d04a5fbb99798a08eb917bef3fe37.txt`. It is already
deployed and returning 200. Keep it in the repo so it survives every deploy.

## What the workflow does

On each push to `main` it reads the sitemap in that commit, compares it with the
previous commit, and submits only the URLs that are new. Before submitting it
checks each URL answers 200, retrying for up to about four minutes, so a page is
never announced before the deploy that serves it is live. Then it posts the list
to Bing, Yandex and `api.indexnow.org` (which fans the same batch out to Seznam
and Naver) and writes the response codes to the workflow summary.

It commits nothing back to the repo, so it never triggers another deploy.

## First run

Nothing to do: the whole site (1502 URLs) was already submitted by hand on
19 Dec 2026 and accepted by all three engines. The workflow takes over from the
next push.

If the sitemap is ever rebuilt from scratch, run the workflow by hand with
`mode: all` to resubmit everything.

## Limits worth knowing

- A page is only submitted if it is in `sitemap.xml` in the same push. A page
  that ships without a sitemap entry is invisible to this.
- Google does not accept IndexNow. Nothing here affects Google; that is the
  sitemap plus Search Console.
- Acceptance is a crawl request, not indexing. Per-URL status lives in Bing
  Webmaster and Yandex Webmaster.
