# Where the ad code lives on yallarussi.com

Every page on the site is a static HTML file, and the ad code is written **into each page's
own HTML**, not injected by a script at runtime. `assets/app.js` does not add any ad markup.
So a change to ads means editing the page files (or the generator that writes them), not a
single template file.

Counted on the tree at commit `9708d53d` (20 Dec 2026):

| What | Where in each page | Files |
|---|---|---|
| Adsterra popunder `<script src="https://abscloud.org/1/c9d05a59…">` | `<head>` | 3,077 |
| `<link rel="preconnect" href="https://abscloud.org">` | `<head>` | 2,761 |
| `<link rel="preconnect" href="https://bauval.org">` | `<head>` | 2,794 |
| Adsterra banner 300×250 (`atOptions` key `cdc55be2…` + `bauval.org/22/…`) | `<div class="ad-slot">` after `<main>` | 3,074 |
| Adsterra native banner (`bauval.org/21/c2ed9ee6…` + `container-c2ed9ee6…`) | `<li class="ad-native">` inside the phrase list | 1,024 |
| Cloudflare Web Analytics beacon | `<head>` | most pages |

The ad code was already present in the first published tree (`adb0ecc3`, 19 Dec 2026 15:44),
so it came in with the page build, before the repo was connected to Cloudflare Pages.

## 20 Dec 2026: popunder removed

Removed from every page: the `abscloud.org` popunder script and both ad-domain `preconnect`
hints. Also dropped `abscloud.org` from the CSP in `_headers`. The two Adsterra banners above
stay, as the owner wants the site monetised.

The pronunciation coach page (`/مدرب-النطق`) ships with no ad markup at all, by design: it
uses the microphone and an overlay would break it.

## 20 Dec 2026 (evening): the 300x250 banner is back

Restored on 3,068 pages: the Adsterra 300x250 banner (`div.ad-slot`, key
`cdc55be282990331532c8097cbfca736`, served from `bauval.org/22/`). `bauval.org` is back in the
`Content-Security-Policy-Report-Only` header in `_headers`.

Still off: the popunder (`abscloud.org`, unit 32965324) and the native in-feed banner
(`li.ad-native`, unit 32965606). The 300x250 banner is unit 32965325, website 6295200.
Pages built after 20 Dec 01:16 (the three content pages, the letters hub, the coach page and
the five Arabic sections) never had ad markup and still have none.
