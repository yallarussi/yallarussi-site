# gate:lang-switch — wiring, and the evidence it works

## The step

Name: **`gate:lang-switch`**. Runs on **built HTML, before deploy**. Never on live.

    - name: gate:lang-switch
      run: |
        BUILD_DIR=dist GATE_DIR=scripts/gate-lang-switch sh scripts/gate-lang-switch/gate-lang-switch.sh
      continue-on-error: false

Files to drop in the repo:

    scripts/gate-lang-switch/gate-lang-switch.sh      (the step script)
    scripts/gate-lang-switch/gate_lang_switch.py      (the gate)
    scripts/gate-lang-switch/fixtures/*.html          (the self-test pages)

`continue-on-error: false` is the whole point: a gate that warns is a gate nobody reads.

## What it checks

1. **Switcher = hreflang − {x-default} − {the page's own `<html lang>`}.** Fails and names the missing and extra languages.
2. **No Latin-only sentence in the body of an Arabic page** (three words or more, no Arabic characters). Fails and prints the sentence.

## What a failure looks like

    checked 35 pages, 2 failed
    FAIL الروسي-للهاوس-كيبينج.html
          latin-only text in body: ['Say when, not just that you will.']
    FAIL الحروف-والأصوات-بالروسي/be.html
          switcher ['en'] != expected ['en', 'tr'] (missing ['tr'], extra [])
    [gate:lang-switch] FAILED - deploy stopped. Every line above names the page and what is wrong.

Page path, the missing language, the sentence itself. Someone reading the log knows what to fix without opening anything.

## The three runs

1. **Clean build** — a `dist/` of 35 real pages (the 34 Arabic letter pages and the housekeeping page): self-test 4/4, `checked 35 pages, 0 failed`, exit 0.
2. **Tampered build** — the Türkçe switcher link removed from one letter page and one English note put back into the housekeeping page: `checked 35 pages, 2 failed`, both named with the exact reason, exit 1, deploy stopped.
3. **Restored** — back to `0 failed`, exit 0.

The self-test runs on every build with four fixtures: the pre-fix switcher (must fail), the pre-fix English notes (must fail), and the two current pages (must pass). If the gate itself breaks, the self-test fails and the build stops — a disabled gate and a working gate must not look alike.

## notes.json

All ten notes of `/الروسي-للهاوس-كيبينج` with their card ids, Russian phrase, Arabic text and HTML. Three of them carry `english_before`, the English they replaced (`hotel-reception-041/045/046`). Nothing is null: the page had ten notes and all ten are recorded.

This is still the only content record of those notes outside the page HTML — `data/phrases.json` has no note field at all.

## Still true

There is no generator for these pages, in the repo or here. The gate makes a silent revert impossible; it does not create the source. If these pages are ever rebuilt from something other than their current HTML, the notes and the switcher will be lost again — the gate will just refuse to ship it.
