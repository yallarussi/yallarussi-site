# Email signup + weekly letter (NOT WIRED — do not enable yet)

The code here is the content team's package `email-push-v3` (20 Dec 2026). It is stored, not
connected. Nothing in `functions/` runs, because it sits under `docs/` rather than the site
root, so Cloudflare Pages does not deploy it.

Why it is parked: it needs pieces on the Cloudflare account that the deploy lane cannot reach
with its Pages-only token — a D1 database, `schema.sql` applied, the `DB` binding on the
project, six secrets (`RESEND_API_KEY`, `MAIL_FROM`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`,
`SITE_ORIGIN`), cron triggers, and the `web-push` dependency. There is also no list yet
(zero subscribers), so a form posting to a missing endpoint would only look broken.

To enable later: move `functions/` to the site root, add `public/subscribe.html` as a section
on the home page and the 20 pages `spec.md` lists, append `sw-push-handler.js` to `sw.js`,
add `<script src="/assets/push-prompt.js" data-vapid>` with the public key, create D1, set the
secrets, add the crons, then run one full subscribe → confirm → send → unsubscribe test.
