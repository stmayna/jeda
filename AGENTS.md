# AGENTS.md — Jeda (drop-in yoga finder, Banjarbaru & Banjarmasin)

> Project context for any coding agent (Hermes, Claude Code, Codex…). Read fully before touching code.
> Owner: Siti Mayna. Timezone: **Asia/Makassar (WITA, UTC+8)** — every time in this project is WITA.

## 1. What we are building

**Jeda** ("pause" in Indonesian) is a mobile-first web app that answers one question:

> "I want to do yoga on *<day>* around *<time>* — which studio near me has a class I can drop into?"

Target user: a casual, non-member yogi who buys single classes when she feels like it. She wants **one screen** that compares every class across every studio: studio, class name, style, level, coach, day, start–end time, price, area — then lets her **ask the studio on WhatsApp** or **add it to her calendar** in one tap.

Region: Banjarbaru + Banjarmasin (Kalimantan Selatan). UI language: Bahasa Indonesia first, English toggle later.

## 2. Hard constraints (do not violate without asking the owner)

1. **No server database, no login.** Schedule data lives as files in the git repo. Per-user data (favourites, filters, attendance log, cycle settings) lives **only in the browser** (`localStorage`, JSON export/import for backup).
2. **Static hosting.** The site is plain static files (HTML/CSS/JS + JSON). No always-on backend is required to use the app.
3. **Python for everything that isn't the browser**: scrapers, data validation, build script. Python 3.12, `uv`, `pydantic` v2, `ruff`, `pytest`.
4. **Frontend: no build step.** Vanilla JS (ES modules) + plain CSS; Alpine.js vendored locally is allowed. No React/Next/Vite unless the owner approves.
5. **Mobile web first**, installable as a PWA (manifest + service worker, works offline with last-fetched data). Desktop gets a wider table layout of the same data.
6. **Code lives on GitHub** (single remote). Hosting = GitHub Pages, CI = GitHub Actions.
7. **Never invent schedule data.** Unknown = `null` and shown as "?" / "tanya studio". Every class carries its source and a `last_verified` date.

## 3. Architecture

```
            ┌──────────── VPS (Hermes + cron) ────────────┐
 sources →  │ scrapers/ (Rezerv)    ingest/ (schedule      │
            │ manual YAML edits     images → vision LLM)   │
            │            ↓ validate (pydantic)             │
            │      data/*.yaml  →  build.py  →  public/data/*.json
            │            ↓ git commit + push (deploy key)  │
            └──────────────────────┬───────────────────────┘
                                   ↓
              GitHub Actions → GitHub Pages (static site)
                                   ↓
              Browser: fetch JSON, filter client-side, localStorage
```

**Hosting without owning a domain:** GitHub Pages gives a free HTTPS URL `https://<username>.github.io/jeda/`. That is the default. Note: on a free GitHub account, Pages requires the repo to be **public** (private-repo Pages needs GitHub Pro). That's fine here: the data is public studio info and there are no secrets in the repo. If a backend is ever added, use Cloudflare Tunnel / Tailscale Funnel from the VPS. Do **not** expose a raw VPS port.

## 4. Repo layout

```
jeda/
├── AGENTS.md
├── README.md
├── pyproject.toml            # uv-managed
├── data/
│   ├── studios.yaml          # hand-maintained studio directory (seed provided)
│   ├── schedules/            # one YAML per studio: <studio_id>.yaml (recurring weekly classes)
│   ├── overrides.yaml        # one-off changes: cancelled / extra / holiday closures
│   └── inbox/                # raw schedule images + vision-extracted drafts awaiting review
├── jeda/                     # Python package
│   ├── models.py             # pydantic models = the schema (single source of truth)
│   ├── normalize.py          # style/level/coach name normalisation
│   ├── build.py              # YAML → public/data/sessions.json (expands next 21 days)
│   ├── scrapers/
│   │   ├── base.py
│   │   └── rezerv.py         # Agape, Sama Sculpt BJB, Sama Sculpt BJM
│   └── ingest/
│       └── image_schedule.py # schedule photo → draft YAML via vision model
├── public/                   # what gets deployed
│   ├── index.html
│   ├── app.js  ·  styles.css  ·  manifest.webmanifest  ·  sw.js
│   └── data/                 # generated, committed: studios.json, sessions.json, meta.json
├── tests/
└── .github/workflows/
    ├── ci.yml                # lint + tests on every push/PR
    └── pages.yml             # deploy public/ to GitHub Pages on main
```

## 5. Data model (implement in `jeda/models.py`)

**Studio** (`data/studios.yaml`): `id` (slug), `name`, `city` (`banjarbaru|banjarmasin`), `maps_url`, `instagram`, `whatsapp` (E.164 digits, no `+`), `booking_url` (nullable), `booking_platform` (`rezerv|whatsapp|instagram|none`), `categories` (list: `yoga|pilates|mat_pilates|hot_pilates|barre|sculpt|aerial|other`), `amenities` (list, e.g. `mat_rental`, `shower`, `parking`, `prayer_room`, `women_only`), `drop_in_price` (int IDR, nullable), `price_note`, `notes`.

**ClassTemplate** (`data/schedules/<studio>.yaml`, recurring):
`studio_id`, `name`, `style` (`hatha|vinyasa|yin|restorative|power|aerial|prenatal|mat_pilates|reformer|barre|sculpt|other`), `level` (`beginner|all|intermediate|advanced|unknown`), `coach` (nullable), `weekday` (0=Mon…6=Sun), `start` / `end` (`HH:MM` WITA), `price` (IDR, nullable → falls back to studio), `capacity` (nullable), `women_only` (bool|null), `valid_from` / `valid_until` (dates, nullable), `source` (`manual|rezerv|image|whatsapp`), `source_ref` (URL or image filename), `last_verified` (date), `confidence` (`high|medium|low`).

**Session** (generated in `public/data/sessions.json`): concrete dated instances = templates expanded for the next 21 days, minus `overrides.yaml` cancellations, plus extras and live scraper results. Fields: `id`, `studio_id`, `date`, `start`, `end`, all template fields, `spots_left` (nullable, scraper only), `stale` (bool: `last_verified` > 30 days).

`meta.json`: build time, per-studio last update, counts.

## 6. Getting data in (priority order)

1. **Rezerv scraper** (`*.rezerv.co/timetable`, Next.js, client-rendered). Use Playwright, open the timetable, capture the XHR/JSON the page loads, and call that endpoint directly afterwards with `httpx` if it is stable. Map into Session. Polite: ≤1 request/sec, honest User-Agent, run at most every 6 h. Studios: Agape Movement BJB, Sama Sculpt BJB, Sama Sculpt BJM.
2. **Schedule images** (REBATIQ, EONNI, Instagram schedule posts): owner drops the image into `data/inbox/`. `image_schedule.py` sends it to a vision model, gets JSON matching ClassTemplate, writes `data/inbox/<file>.draft.yaml` with `source: image`, `confidence: medium`. **A human approves the draft** (moves it into `data/schedules/`) — never auto-publish vision output.
3. **Manual YAML** for everything else (Lotus, Shavasana, Sunshine). Owner or agent edits after confirming via WhatsApp/IG.
4. **Instagram:** do **not** scrape (login wall, ToS, account-ban risk). Use saved posts → step 2.
5. **WhatsApp catalogue:** no API without WhatsApp Business onboarding; treat as manual source.

## 7. Frontend — the one screen

- **Top bar quick picks:** `Sekarang` (next 3 h) · `Hari ini` · `Besok` · `Akhir pekan` · custom day + time window.
- **Filters (chips):** city, category (yoga vs pilates/barre — several studios are not pure yoga, label clearly), style, level, coach, price max, women-only, beginner-friendly, favourites only.
- **Results:** mobile = cards grouped by time; desktop = sortable table (time, studio, class, style, level, coach, price, freshness). Freshness badge: green ≤7 d, amber ≤30 d, grey "perlu konfirmasi" >30 d.
- **Per-class actions:**
  - **Tanya via WhatsApp** → `https://wa.me/<number>?text=<urlencoded template>` prefilled e.g. "Halo kak, apakah kelas *Vinyasa* hari *Sabtu 20 Des* jam *07:00* masih ada slot untuk 1 orang? Harga drop-in berapa ya? Terima kasih 🙏".
  - **Tambah ke Google Calendar** → `https://calendar.google.com/calendar/render?action=TEMPLATE&text=…&dates=YYYYMMDDTHHMMSS/…&ctz=Asia/Makassar&location=…&details=…` (no OAuth needed).
  - **.ics download** (Apple/other calendars), generated client-side.
  - Favourite ♥, share to a friend (WhatsApp share link to the class).
- **Multi-ask ("blast", the safe way):** select several classes → app builds one prefilled wa.me link per studio and shows them as a checklist; she taps each and presses send. **Do not automate sending** from her number (whatsapp-web.js/Baileys = ToS violation + ban risk). Official WhatsApp Cloud API only if the owner explicitly opts in later.
- **Empty state:** "Belum ada kelas di jam ini" + nearest alternatives (±2 h, next day).

## 7a. Colour palette (soft, pink-dominant; put in styles.css :root, use only these)

```css
:root {
  --bg: #FDF6F7;          /* blush-white page background */
  --card: #FFFFFF;
  --border: #F3E1E5;
  --text: #4A3B3E;        /* 9.9:1 on bg */
  --text-muted: #76636A;  /* 5.2:1 on bg */
  --pink: #F4B6C2;        /* brand colour: outlines, icons, header, selected states */
  --pink-light: #FBE1E7;  /* soft fills, chips, hover */
  --rose: #A9586A;        /* primary buttons + links, white text 4.9:1 */
  --rose-deep: #8E4456;   /* text on pink fills */
  --lavender: #C8B8DB;    /* style tags */
  --sage: #8FAE9A;        /* small calm accent only (beginner, "fresh" data) */
  /* level chips: background / text */
  --lvl-beginner: #DCEBE0;     --lvl-beginner-text: #4F6B5A;
  --lvl-all: #ECE5F3;          --lvl-all-text: #5E4F75;
  --lvl-intermediate: #FBE6D4; --lvl-intermediate-text: #8A5A33;
  --lvl-advanced: #F9D3DB;     --lvl-advanced-text: #8E4456;
  /* freshness badge */
  --fresh: #DCEBE0; --aging: #FBE6D4; --stale: #F3E1E5;
}
```

Rules: pink is the dominant colour; sage/lavender/peach are small accents only. White text only on --rose, never on --pink or the pastels. Chip text uses the darker shade from the same colour family. Rounded corners 10–16 px, no harsh shadows. PWA manifest: theme_color #F4B6C2, background_color #FDF6F7.

## 8. Features for women who do yoga (localStorage only, never sent anywhere)

- **Women-only / female coach filter** and studio amenities (prayer room, shower, mat rental, parking) — practical for hijab-wearing users and evening classes.
- **Cycle-aware suggestions (opt-in):** she enters last period start + cycle length; during period days the app nudges toward yin/restorative and flags inversion-heavy/hot classes. Purely a soft suggestion, with a one-line "not medical advice" note, removable in one tap.
- **Prenatal / postnatal tag** and filter.
- **"Pulang sebelum gelap" toggle:** hide classes ending after a chosen time.
- **Yoga buddy:** share a class to a friend's WhatsApp with date/time/location filled in.
- **Personal log:** mark "aku ikut" → monthly count, spend (IDR), streak, favourite styles. Export/import JSON.
- **What to bring checklist** per style (mat, towel, grip socks for pilates/reformer, water).

## 9. Google Calendar integration — phases

- **Phase 1 (MVP):** add-to-calendar link + .ics. Zero setup.
- **Phase 2 (optional):** "Cocokkan dengan kalenderku" — client-side Google Identity Services (token model, scope `https://www.googleapis.com/auth/calendar.freebusy`), call FreeBusy, grey out classes that clash. Needs a Google Cloud OAuth client with the Pages URL as an authorised JavaScript origin; app stays in "testing" mode (≤100 test users, unverified-app warning). Token stays in memory only. Build only after MVP is used for 2+ weeks.

## 10. Automation on the VPS

- Hermes cron (or a systemd timer) every 6 h: `uv run python -m jeda.scrapers.rezerv && uv run python -m jeda.build && pytest -q` → if `public/data` changed and tests pass, commit `data: refresh <date>` and push to GitHub (VPS already has an SSH key for GitHub).
- Weekly Hermes task: list studios whose data is stale (>30 d) and draft WhatsApp confirmation messages for the owner to send manually.
- Push uses a **GitHub deploy key** (repo Settings → Deploy keys, "Allow write access") for this repo only, not her personal account key. No personal tokens in the repo or CI variables beyond what Pages needs.

## 11. CI (GitHub Actions)

- `ci.yml`: on push + PR → set up `uv`, run `ruff check`, `pytest`, JSON schema check of `public/data`.
- `pages.yml`: on push to `main` → run the same checks, then `actions/upload-pages-artifact` (path `public`) + `actions/deploy-pages`. Repo Settings → Pages → Source = **GitHub Actions**. Validation failure must block deploy.
- Optional fallback for the VPS: a scheduled workflow (`on: schedule`, every 6 h) can run the Rezerv scraper on GitHub's runners instead of the VPS. Playwright works there. Pick one place to run scrapers, not both.

## 12. Milestones

1. **M0 – Skeleton:** repo, models, seed `studios.yaml`, build script, empty UI deployed to Pages.
2. **M1 – MVP:** manual schedules for 3+ studios, one-screen view, filters, wa.me ask, add-to-calendar, favourites. *Ship this before anything else.*
3. **M2 – Automation:** Rezerv scraper + VPS cron + image→draft ingest.
4. **M3 – Women features:** log, cycle-aware nudge, buddy share, checklist.
5. **M4 – Optional:** FreeBusy matching, English UI, studio self-submission via a Google Form → CSV import.

## 13. Working rules for the agent

- Small commits, conventional messages (`feat:`, `fix:`, `data:`, `chore:`). Work on branches; merge to `main` only when CI is green.
- Run `ruff check`, `ruff format`, `pytest` before every commit.
- Ask the owner before: adding a dependency, changing the schema, adding any backend/server, contacting a studio, or anything that costs money.
- Never commit secrets, API keys, `.env`, or personal phone numbers other than the studios' public business numbers.
- Respect each site's robots.txt and ToS; back off on errors; cache raw responses in `data/raw/` (git-ignored) for debugging.
- Accessibility: tap targets ≥44 px, contrast AA, works at 360 px width, works offline with cached data.

## 14. Definition of done (MVP)

On a phone, she opens the Pages URL, taps **Sabtu**, sees every known Saturday class across all studios on one screen with level/coach/time/price/freshness, filters to beginner yoga in Banjarbaru, taps **Tanya via WhatsApp** and gets a prefilled chat, taps **Tambah ke Calendar** and the event lands at the correct WITA time. Favourites survive a reload. No login anywhere.
