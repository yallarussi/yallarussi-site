# Notes-language fix + gate rule 2 (2026-12-25)

## What this packet is

1. `gate_lang_switch.py` — the wired gate, now with a **second rule** and one rule-1 refinement (below).
2. `pages/` — 8 live pages with corrected markup, ready to drop in (7 note fixes + `/عبارات/`).
3. `notes.json` — every note on the site (64 pages, 878 notes) with the final text, per card id, per page, plus `replaced_wrong_language` wherever a note was changed. The HTML and this file now say the same thing.
4. `fixtures/` — 8 fixtures for `--self-test`: 4 real pre-fix pages that must fail, 4 real clean pages that must pass.
5. `verification.txt` — self-test 8/8, the 964-page corpus before and after, the 2,174 Arabic pages.

## Rule 2: a note speaks the page's own language

Corpus: all 3,138 URLs in the sitemap, fetched live 2026-12-25 (964 en/tr + 34 Arabic letters + 3 extras, then the remaining 2,174 Arabic pages).

| page | wrong notes | what was there |
| --- | --- | --- |
| `/en/russian-for-kitchen` | 23 | Turkish notes |
| `/tr/turizm-icin-rusca-housekeeping` | 8 | English notes |
| `/tr/turizm-icin-rusca-shop` | 8 | English notes |
| `/en/russian-for-cashier` | 5 | Turkish notes |
| `/en/russian-for-housekeeping` | 5 | Turkish notes |
| `/tr/turizm-icin-rusca-cashier` | 5 | English notes |
| `/tr/turizm-icin-rusca-reception` | 5 | English notes |
| **total** | **59 notes on 7 pages** | |

The Arabic side is clean: 0 wrong-language notes across all 2,174 Arabic pages.

How the 59 were repaired:

- **10 by swap.** The cashier pair and the housekeeping pair hold each other's text: the English page carries the Turkish note and the Turkish page carries the English note for the same card id. Swapping restores text the site already wrote; no new translation.
- **49 by translation.** The English kitchen page had no English text anywhere for its 23 notes; the Turkish shop, cashier, housekeeping and reception pages had no Turkish text for theirs. Translated from the sibling page's text or the Arabic source, Russian terms kept in Cyrillic.
- The reception page's 5 were already translated by hand earlier today; this packet carries the same text so the file and the site agree.

Nothing invented: every replacement keeps the meaning and the register of the note it replaces.

## Rule 1: unchanged, plus one refinement it needed

`switcher = hreflang − {x-default} − {page's own <html lang>}` — as confirmed on 33/33 Arabic letter pages.

Refinement: 28 Arabic pages (the homepage, `/7-days` and its 10 days, `/من-الصفر-إلى-المحادثة` and its 14 lessons, `/library`, `/listen`) carry a switcher whose two links go to `/en/` and `/tr/`, the language **roots**, because those pages have no en/tr twin (their hreflang is ar + x-default only). Without the refinement the gate would fail those 28 pages on every build. A switcher link to another language's site root now counts as a language switch, not a twin link, when that language has no hreflang on the page. A link to a specific page (`/en/all-phrases`) still counts as a twin link and is still checked — which is exactly how `/عبارات/` was caught.

## Rule 3: `notes.json` is the source, not the page

Pass `--notes notes.json` and the gate reads the file, matches each page by its canonical URL, and fails a page whose note text differs from the file. That is how the file stays authoritative without a generator: an edit made in HTML alone is refused at build time.

```
python3 gate_lang_switch.py --html-dir pages/ --notes notes.json
```

It is optional and backwards compatible: without `--notes` the gate behaves exactly as before. `notes.json` now carries a `routes` map (64 canonical URLs → page file, language, note id and final text) next to the per-page listing.

Verified: the fixed 964-page corpus passes with `--notes` (`0 failed`); the live corpus fails the same 7 pages, because the file holds the corrected text.

## The phrase index: what was actually wrong

The report said `/عبارات/index.html` had two Arabic titles for one content. It does not. There are two different Arabic pages, both in the sitemap, and the en/tr URLs belong to the second one:

| cluster | ar | en | tr | state |
| --- | --- | --- | --- | --- |
| all 732 phrases | `/عبارات/` (153 KB, "كل العبارات الروسية: ٧٣٢ عبارة") | `/en/phrases/` | `/tr/phrases/` | en/tr declare `ar = /عبارات/` — **but `/عبارات/` declared no en/tr at all, and its switcher pointed at `/en/all-phrases` + `/tr/tum-ifadeler`** |
| index of phrase pages | `/كل-صفحات-العبارات` (57 KB, "كل صفحات العبارات على الموقع") | `/en/all-phrases` | `/tr/tum-ifadeler` | consistent, all three declare each other |

So the defect was a two-line mismatch on `/عبارات/`, not a duplicate. `pages/عبارات_.html` fixes exactly that:

- added `hreflang="en" → https://yallarussi.com/en/phrases/` and the `tr` line, matching what `/en/phrases/` and `/tr/phrases/` already declare;
- repointed the switcher's two links from `/en/all-phrases` and `/tr/tum-ifadeler` to `/en/phrases/` and `/tr/phrases/`.

No 301, no merged page, nothing deleted. Both Arabic pages stay; each cluster now points at itself. Once this is live, the phrase-index entry in `exempt.txt` can be removed — it exists only because of this mismatch.

## File → route

- `pages/en_russian-for-cashier.html` → `https://yallarussi.com/en/russian-for-cashier`
- `pages/en_russian-for-housekeeping.html` → `https://yallarussi.com/en/russian-for-housekeeping`
- `pages/en_russian-for-kitchen.html` → `https://yallarussi.com/en/russian-for-kitchen`
- `pages/tr_turizm-icin-rusca-cashier.html` → `https://yallarussi.com/tr/turizm-icin-rusca-cashier`
- `pages/tr_turizm-icin-rusca-housekeeping.html` → `https://yallarussi.com/tr/turizm-icin-rusca-housekeeping`
- `pages/tr_turizm-icin-rusca-reception.html` → `https://yallarussi.com/tr/turizm-icin-rusca-reception`
- `pages/tr_turizm-icin-rusca-shop.html` → `https://yallarussi.com/tr/turizm-icin-rusca-shop`
- `pages/عبارات_.html` → `https://yallarussi.com/عبارات/`

## Applying

1. Copy `pages/*.html` over the corresponding files in the build output.
2. Deploy with the existing step; the gate runs on `--html-dir` before deploy as wired.
3. Expect `self-test: 8/8 expected outcomes` and `checked N pages, 0 failed`.

## Verified numbers

- `--self-test`: 8/8.
- 964-page en/tr corpus, before: `checked 964 pages, 8 failed` (7 note-language + 1 switcher).
- Same corpus, after: `checked 964 pages, 0 failed`.
- 2,174 Arabic pages: `checked 2174 pages, 1 failed` — and that one is a known false positive of the optional `--also-latin-check` flag: the Arabic homepage lists the English and Turkish page titles in its language block. The default run (no flag) passes.
- Notes recorded: 64 pages, 878 notes, 59 replaced.

## One robustness note

The gate now reports a page it cannot read as `UNREADABLE <file>` and exits 1 instead of crashing with a traceback (seen twice today on a flaky volume).
