# Jeda

**Jeda** ("pause") is a drop-in yoga class finder for Banjarbaru and Banjarmasin, South Kalimantan. Open it, see where you can do yoga today, tap through to ask the studio on WhatsApp, and put the class in your calendar.

Status: MVP — live on GitHub Pages. Weekly schedule covers all 8 studios: 3 scraped from Rezerv (Agape Movement Banjarbaru, Sama Sculpt Banjarbaru, Sama Sculpt Banjarmasin), 2 from schedule photos (EONNI Studio, REBATIQ Club) and 3 from Instagram schedule posts (Lotus Studio, Shavasana Studio, Sunshine Yoga Studio).

## Live app

**https://stmayna.github.io/jeda/** — static, Bahasa Indonesia, no accounts, no analytics, no cookies.

- City filter (Semua / Banjarbaru / Banjarmasin), shareable via `?kota=banjarbaru` — applies to the schedule and the cards
- Category filter chips (Semua jenis / Yoga / Pilates / Mat Pilates / Hot Pilates) built from studio `categories`, shareable via `?jenis=yoga`; combines with the city filter (AND) and applies to cards, schedule rows (`data-cats`) and map markers. Chip counts are recalculated against the other active filter (e.g. Banjarbaru → Yoga 3 · Pilates 2 · Mat Pilates 1 · Hot Pilates 1); the map/schedule sub lines follow the filtered totals.
- **Schedule studio picker** (`#studio-pick` inside `#jadwal`, under the view toggle; options `Semua studio` + `Name · City` for the 8 studios with classes): filters the schedule only — Daftar rows, day-tab counts, Kalender blocks, and `#sched-sub` becomes `N kelas · <Studio>`; `?studio=lotus-studio`; `.sched__legend` hides while a studio is picked (it comes back on `Semua studio`). Every studio card's `Lihat jadwal mingguan: N kelas →` link carries `data-pick-studio` and selects that studio before jumping to `#jadwal`. Cards, map and chip counts stay city/category-scoped (studio choice is schedule-scoped).
- **Weekly schedule** (`#jadwal`, from `data/schedules/`): **Daftar** (day tabs Senin–Minggu, defaults to today with a "Hari ini" badge; `?hari=0..6`) and **Kalender** (rows = start time, columns = Senin–Minggu; `?tampilan=kalender`)
- **Peta studio** (`#peta`, right under the city filter, above the schedule): interactive Leaflet map (vendored Leaflet 1.9.4 + leaflet.markercluster in `site/vendor/`). Base map: **MapLibre GL vector (OpenFreeMap "Positron")** loaded lazily from `site/vendor/maplibre/` and drawn inside Leaflet (`L.maplibreGL`) — crisp on any DPR; if WebGL is missing or the vector style fails, it falls back to OSM raster tiles with `detectRetina` (tiles one zoom deeper). Markers clustered per city (Banjarbaru purple, Banjarmasin rose — same colours as the legend). Tap a cluster to zoom, tap a pin to jump to that studio card (`#studio-id`, highlighted). The city + category filters toggle markers inside two prebuilt cluster groups (one per city; `showMapFilter(city, cat)`) and refit bounds instantly (`fitBounds(..., { animate: false })`), so switching filters does not replay a zoom animation.
- Every class row shows the drop-in price when known (`Rp 75.000` etc.)
- Each class row / calendar block links to a wa.me chat prefilled with that class (day, time, studio)
- Each studio card: "Tanya jadwal via WhatsApp" button with a prefilled message, schedule/booking link, Instagram, map
- Nothing is invented: unknown values show as "tanya studio"

### Rebuild

After editing `data/studios.yaml`:

```sh
uv run --with pyyaml python scripts/build_site.py
```

After refreshing the Rezerv schedules (public API, ~30 s, 0.4 s between calls):

```sh
uv run --with pyyaml python scripts/rezerv_scrape.py   # rewrites 3 Rezerv files in data/schedules/
uv run --with pyyaml python scripts/build_site.py
```

Commit `data/` and the regenerated `docs/`, then push to `main`. GitHub Pages serves `docs/`. Raw API responses are cached in `data/raw/rezerv/` (git-ignored).

## Repo contents

| Path | What it is |
|---|---|
| `AGENTS.md` | Project context + rules for coding agents (incl. §7a colour palette) |
| `data/studios.yaml` | 8 studios — contacts, booking links, schedule source |
| `data/schedules/` | Weekly class templates per studio (approved) — with `price` per class |
| `data/prices/` | Price lists collected 2026-12-18 (data only; `class price` already copied into schedules) |
| `data/sources.yaml` | Registry: where every schedule & price record came from (URLs, IG posts, files, dates) |
| `data/inbox/` | Raw schedule photos (source_ref for `data/schedules/`); new photos land here first |
| `site/` | Page template, `style.css`, `app.js` (source) |
| `scripts/build_site.py` | Builds `docs/` from `site/` + `data/studios.yaml` + `data/schedules/*.yaml` |
| `scripts/rezerv_scrape.py` | Scrapes Rezerv timetables (3 studios) into `data/schedules/<studio>.yaml` |
| `site/vendor/` | Leaflet 1.9.4 + leaflet.markercluster + MapLibre GL 4/5 + leaflet-maplibre-gl (vendored from the Teduh fork; no CDN at runtime). MapLibre scripts are injected lazily by `app.js` after first paint. |
| `docs/` | Generated static site — served by GitHub Pages |

## Schedules (`data/schedules/`)

Weekly class templates (ClassTemplate fields). Two sources:

**From schedule photos** (`source: image`, `confidence: medium`, `last_verified: 2026-12-18`), approved by Mayna from photos kept in `data/inbox/`:

| File | Source images (`source_ref`) | Classes |
|---|---|---|
| `data/schedules/eonni-studio.yaml` | `data/inbox/eonni-studio__jadwal-mingguan.jpg`, `data/inbox/eonni-studio__samap-yoga.jpg` | 21 |
| `data/schedules/rebatiq-club.yaml` | `data/inbox/rebatiq-club__jadwal-olahraga.jpg` | 4 |
| `data/schedules/lotus-studio.yaml` | `data/inbox/lotus-studio__jadwal-instagram.jpg` (IG post `DgAUmMCj2pS`) | 17 |
| `data/schedules/shavasana-studio.yaml` | `data/inbox/shavasana-studio__jadwal-kelas-desember.jpg`, `data/inbox/shavasana-studio__jadwal-reformer-desember.jpg` (IG carousel `DgOdazkkvbz`) | 36 (22 classes + 14 reformer) |
| `data/schedules/sunshine-yoga.yaml` | `data/inbox/sunshine-yoga__jadwal-instagram.jpg` (IG post `DfjrDkXTlPI`) | 8 |

Samap Yoga is EONNI Studio's programme (appended to `eonni-studio`). Shavasana's other carousel slides (pricelists, package rules, promo) are kept in `data/inbox/` as `shavasana-studio__pricelist-*.jpg`, `__aturan-paket-reformer.jpg`, `__promo-reformer.jpg` — reference only.

**From Rezerv** (`source: rezerv`, `confidence: high`, regenerated by `scripts/rezerv_scrape.py` from the next 7 days WITA — `valid_from` / `valid_until` mark that window; coach = Rezerv trainer name, style derived from class name/category, level mapped from Rezerv class level):

| File | `source_ref` | Classes |
|---|---|---|
| `data/schedules/agape-movement-bjb.yaml` | `https://agapemovement-id.rezerv.co/timetable` | 29 |
| `data/schedules/sama-sculpt-bjb.yaml` | `https://samasculptbjb.rezerv.co/timetable` | 15 |
| `data/schedules/sama-sculpt-bjm.yaml` | `https://sama-sculpt.rezerv.co/timetable` | 30 |

Rezerv's API: `POST https://customer-api.rezerv.co/v1/schedule/multi-select-filter` with `{"selectedDate": "YYYY-MM-DD"}` and `Origin`/`Referer` headers of the studio's `*.rezerv.co` site.

## Prices (`data/prices/`)

Collected 2026-12-18 → 2026-12-20 — price rows are copied into the schedule `price` field (see below). One YAML per studio: `studio_id`, `currency: IDR`, `source` (`image` | `rezerv` | `whatsapp`), `source_ref`, `last_verified`, `confidence`, `drop_in_price` (single-class price when one exists, else `null`), `location`, `notes`, and `lists[]` (`name`, optional `title`/`source_ref`, `items[]` = `name`, `price`, `sessions`, `per_session`, `terms`). `per_session` is derived (price ÷ sessions) unless the poster prints it.

| File | Source | Items |
|---|---|---|
| `data/prices/rebatiq-club.yaml` | `data/inbox/rebatiq-club__pricelist.jpg` (from Mayna) | 3 — REGULER 75.000 / PREMIUM 325.000 / GOLD 490.000 |
| `data/prices/lotus-studio.yaml` | `data/inbox/lotus-studio__pricelist-instagram.jpg` (IG post `DgAUmMCj2pS`, slide 2) | 11 — AERO KEGEL 25.000 … PRENATAL YOGA 100.000 |
| `data/prices/sunshine-yoga.yaml` | WhatsApp reply from Sunshine Studio (Mayna, 18 Dec; no printed price list) | 2 — Yoga 55.000 · Aerial Hammock 80.000 |
| `data/prices/shavasana-studio.yaml` | Shavasana IG carousel slides in `data/inbox/` | 25 — 17 classes price list · 4 reformer · 3 reformer private · 1 promo |
| `data/prices/agape-movement-bjb.yaml` | `https://agapemovement-id.rezerv.co/package` (Rezerv) | 73 packages · 12 categories |
| `data/prices/sama-sculpt-bjb.yaml` | `https://samasculptbjb.rezerv.co/package` (Rezerv) | 4 — Class Pass |
| `data/prices/sama-sculpt-bjm.yaml` | `https://sama-sculpt.rezerv.co/package` (Rezerv) | 5 — Class Pass + promo 12.12 |
| `data/prices/eonni-studio.yaml` | PRICE LIST SAMAP YOGA + price list EONNI Studio lainnya — text from Mayna, chat 20 Dec 2026 | 18 — Samap 4 (per datang 80.000 · member 10x 700.000 · Private 200.000/500.000) · 9 kelas per datang 45.000–85.000 · 5 paket 4x |

Rezerv packages: `GET https://customer-api.rezerv.co/v1/pricing/package` with the studio's `Origin`/`Referer` headers; price = `packagePricing.price` (some end in odd digits — as shown on the site). Raw JSON cached in `data/raw/rezerv/packages/<studio>.json` (git-ignored).

The drop-in price is copied into each class row's `price` (IDR) in `data/schedules/<studio>.yaml` and shown in the schedule — **Daftar**: under the time; **Kalender**: last line of the block. 156 of 160 rows have a price; still `null` (no price shown): EONNI's `Mat Pilates Spine Corrector` ×2 + `Mat Pilates Konnecting Band` (not in the price list) and Sunshine's `Poundfit x Mat Pilates`. Matching used: Agape group class 413.402, `… with Trainee` 299.969; Sama Sculpt 182.301; REBATIQ 75.000; Lotus per class price list (HATHA BY HERFA 60k, HATHA / VINYASA 65k, …); Shavasana per class list + reformer 200.000 (single drop-in, promo 150k not used); Sunshine yoga 55.000; EONNI Samap Yoga 80.000 (per datang), Yoga 70.000, Mat Pilates 50.000, Hatha Yoga 70.000, Barre Intensity 50.000, Trampoline 50.000, Yoga Prenatal 85.000, Pound Fit 50.000 (Rip Stix studio; 45.000 if own; paket 4x 150.000–300.000 stored in the price file only).

EONNI Studio: **Samap Yoga** (7 `Alignment Yoga Lv. 1` rows @ 80.000) and the other weekly-grid classes are priced from the 20 Dec 2026 text (Yoga 70.000 · Mat Pilates 50.000 · Hatha Yoga 70.000 · Barre Intensity 50.000 · Trampoline 50.000 · Yoga Prenatal 85.000 · Pound Fit 50.000); 3 EONNI rows still have no price (Mat Pilates Spine Corrector ×2, Mat Pilates Konnecting Band). **Bollywood** (45.000) is on the price list but not on the current schedule; the 4x packages are stored in the price file only. The 15 EONNI price-list uploads saved as `data/inbox/eonni-studio__pricelist-01..15.jpg` (chat upload 2026-12-20 15:13 that never reached the chat) are archived for reference only — not transcribed (Mayna: the new poster is not used; WA stays 0812-5599-6773).

## Data rules

- **Nothing is invented.** Unknown stays `null` (or `price_note: unknown`) and the app shows "tanya studio".
- `id` — stable kebab-case, `<name>-<city>`.
- `whatsapp` — international format, digits only (`628…`).
- `lat` / `lng` — studio coordinates (matched from Google Maps search, 2026-12-18); used by the Peta map markers.
- `categories` — `yoga`, `pilates`, `mat_pilates`, … (rendered as chips on the studio card); set by Mayna 2026-12-18: `lotus-studio` = yoga + mat_pilates, `shavasana-studio` = yoga + pilates, `agape-movement-bjb` = pilates, `sama-sculpt-bjb` + `sama-sculpt-bjm` = hot_pilates, `rebatiq-club` = yoga ("lebih ke yoga"), `eonni-studio` = pilates + yoga — all 8 studios now tagged; `[]` would mean not confirmed.
- `schedule_source` — a URL, or `image` when the schedule is a picture in `data/inbox/`.
- `price_note` — `unknown`, `check Rezerv`, or a short free-text note.
- One YAML list item per studio; keep the field order.

## Studios

| Studio | City | Booking |
|---|---|---|
| [Lotus Studio](https://www.instagram.com/lotus.studio.id/) | Banjarbaru | Instagram |
| [Shavasana Studio](https://www.instagram.com/shavasana.wellness) | Banjarbaru | Instagram |
| [Agape Movement Banjarbaru](https://agapemovement-id.rezerv.co/timetable) | Banjarbaru | Rezerv |
| [Sama Sculpt Banjarbaru](https://samasculptbjb.rezerv.co/timetable) | Banjarbaru | Rezerv |
| [REBATIQ Club](https://www.instagram.com/rebatiq_club/) | Banjarbaru | WhatsApp |
| [Sama Sculpt Banjarmasin](https://sama-sculpt.rezerv.co/timetable) | Banjarmasin | Rezerv |
| [Sunshine Yoga Studio](https://www.instagram.com/sunshine_yoga23/) | Banjarmasin | Instagram |
| [EONNI Studio](https://www.instagram.com/eonnistudio_bjm/) | Banjarmasin | WhatsApp |

## Notes from the seed sheet

- Shavasana's WhatsApp number (`628134016669`, 12 digits) is ready — confirmed by Mayna, 18 Dec 2026; no warning shown.
- Sama Sculpt's Instagram is shared by both branches — noted in the app.
- Categories: all 8 studios tagged 2026-12-18 (Agape = pilates, Sama Sculpt = hot_pilates, REBATIQ = yoga, EONNI = pilates + yoga, …).
