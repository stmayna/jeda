# Jeda

**Jeda** ("pause") is a drop-in yoga class finder for Banjarbaru and Banjarmasin, South Kalimantan. Open it, see where you can do yoga today, tap through to ask the studio on WhatsApp, and put the class in your calendar.

Status: MVP — the studio directory is live on GitHub Pages. Schedules for 2 studios (EONNI Studio, REBATIQ Club) are in `data/schedules/`; the schedule view + Rezerv scraper are next.

## Live app

**https://stmayna.github.io/jeda/** — static, Bahasa Indonesia, no accounts, no analytics, no cookies.

- City filter (Semua / Banjarbaru / Banjarmasin), shareable via `?kota=banjarbaru` — applies to the schedule and the cards
- **Weekly schedule** (`#jadwal`, from `data/schedules/`): **Daftar** (per day, starts at today with a "Hari ini" badge) and **Kalender** (rows = start time, columns = Senin–Minggu); share via `?tampilan=kalender`
- Each class row / calendar block links to a wa.me chat prefilled with that class (day, time, studio)
- Each studio card: "Tanya jadwal via WhatsApp" button with a prefilled message, schedule/booking link, Instagram, map
- Nothing is invented: unknown values show as "tanya studio"

### Rebuild

After editing `data/studios.yaml`:

```sh
uv run --with pyyaml python scripts/build_site.py
```

Commit `data/` and the regenerated `docs/`, then push to `main`. GitHub Pages serves `docs/`.

## Repo contents

| Path | What it is |
|---|---|
| `AGENTS.md` | Project context + rules for coding agents (incl. §7a colour palette) |
| `data/studios.yaml` | 8 studios — contacts, booking links, schedule source |
| `data/schedules/` | Weekly class templates per studio (approved) |
| `data/inbox/` | Raw schedule photos (source_ref for `data/schedules/`); new photos land here first |
| `site/` | Page template, `style.css`, `app.js` (source) |
| `scripts/build_site.py` | Builds `docs/` from `site/` + `data/studios.yaml` + `data/schedules/*.yaml` |
| `docs/` | Generated static site — served by GitHub Pages |

## Schedules (`data/schedules/`)

Weekly class templates (ClassTemplate fields), approved by Mayna 2026-12-18 from photos kept in `data/inbox/`. Not shown in the app yet.

| File | Source images (`source_ref`) | Classes |
|---|---|---|
| `data/schedules/eonni-studio.yaml` | `data/inbox/eonni-studio__jadwal-mingguan.jpg`, `data/inbox/eonni-studio__samap-yoga.jpg` | 21 |
| `data/schedules/rebatiq-club.yaml` | `data/inbox/rebatiq-club__jadwal-olahraga.jpg` | 4 |

All `source: image`, `confidence: medium`, `last_verified: 2026-12-18`. Samap Yoga is EONNI Studio's programme (appended to `eonni-studio`).

## Data rules

- **Nothing is invented.** Unknown stays `null` (or `price_note: unknown`) and the app shows "tanya studio".
- `id` — stable kebab-case, `<name>-<city>`.
- `whatsapp` — international format, digits only (`628…`).
- `categories` — `yoga`, `pilates`, …; `[]` means not confirmed yet.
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
- Categories for Agape, Sama Sculpt, REBATIQ and EONNI are not confirmed yet.
