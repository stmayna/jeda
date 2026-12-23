# Security & responsible use — Jeda

Jeda is a **static** site (no accounts, no database, no server) that lists public drop-in
yoga/pilates schedules and studio contact details for Banjarbaru & Banjarmasin.

## Report a vulnerability

- Use GitHub's private vulnerability reporting:
  https://github.com/stmayna/jeda/security/advisories/new
  (Security tab → Report a vulnerability)
- Please don't open a public issue for security problems. Best effort reply: a few days.
- In scope: https://jeda.mayden.id (and the `stmayna/jeda` repo, including its Pages build).
- Out of scope: third-party services we link to (WhatsApp, Instagram, Rezerv, GitHub Pages,
  GoatCounter, OpenStreetMap/OpenFreeMap), and reports that only need the public schedule data
  (it is public on purpose).

## Official site

Only **https://jeda.mayden.id** (mirror: https://stmayna.github.io/jeda/) is Jeda.
Any other domain, APK, or account using the name/logo/wordmark "jeda." is not ours.

## How Jeda behaves (what is *not* us)

- Jeda **never sends WhatsApp messages automatically** and never contacts studios on a user's behalf.
  Every "Tanya" link only opens `wa.me` with a **prefilled text written by the person tapping it**;
  the person still has to press send from their own WhatsApp number.
- We never scrape behind logins, send bulk messages, or DM studios from brands.
- The "Ajak" button only shares a public link (`?kelas=…`) to a class; it doesn't message anyone by itself.

## Responsible use of studio data & message templates

`data/studios.yaml`, `data/schedules/*`, the studio phone numbers and the prefilled message
templates are published to help **an individual ask a studio about a class**.

**Do not:**
- scrape/bulk-collect the contact list or prefilled links for spam, cold outreach, or re-selling;
- use the "Tanya" template for mass messaging, bots, or impersonating Jeda/a student;
- copy or mirror the site so it looks like the official Jeda (phishing/spoofing), or frame it elsewhere;
- overload the site or the studio's WhatsApp with automated requests.

Repository default is "all rights reserved" (no open-source license); code and copy are
© Siti Mayna. Fair use: read the site, share class links with friends.

## Studio owners: correction / removal

Data comes from public schedules (Rezerv, Instagram posts, studio posters, studio messages)
and is checked by hand. Want a fix or a removal?

1. Open an issue: https://github.com/stmayna/jeda/issues/new?title=Koreksi%20data%20studio
   (mention the studio name, what to change/remove), or
2. Use the studio's existing channel to reach Mayna.

No explanations needed — removal requests are honoured.

## Hardening in place (2026-12-21)

- Static hosting only; no cookies, no login, no server data store.
- CSP meta tag (`default-src 'self'`, scripts limited to self + GoatCounter, `object-src 'none'`,
  `base-uri 'self'`, `form-action 'none'`), `strict-origin-when-cross-origin` referrer policy.
- All external links use `rel="noopener noreferrer"`.
- No secrets in the repo or history (checked); GitHub **secret scanning + push protection** enabled,
  Dependabot alerts + security updates enabled, private vulnerability reporting enabled,
  Actions restricted to local-only/read-only, `main` protected against force-push & deletion
  (ruleset `protect-main`), Pages HTTPS enforced.
- `robots.txt` allows search engines, disallows common bulk/AI scrapers;
  `/.well-known/security.txt` for reports.
- Analytics (optional GoatCounter) only counts page/“Tanya” clicks — no cookies, no personal data.
