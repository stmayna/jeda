# Jeda

**Jeda** ("pause") is a drop-in yoga class finder for Banjarbaru and Banjarmasin, South Kalimantan. Open it, see where you can do yoga today, tap through to ask the studio on WhatsApp, and put the class in your calendar.

Status: MVP — the studio directory is live on GitHub Pages. Class schedules are the next step.

## Live app

**https://stmayna.github.io/jeda/** — static, Bahasa Indonesia, no accounts, no analytics, no cookies.

- City filter (Semua / Banjarbaru / Banjarmasin), shareable via `?kota=banjarbaru`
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
| `data/inbox/` | Raw schedule pictures (e.g. WhatsApp catalogue) + vision-extracted drafts awaiting review |
| `site/` | Page template, `style.css`, `app.js` (source) |
| `scripts/build_site.py` | Builds `docs/` from `site/` + `data/studios.yaml` |
| `docs/` | Generated static site — served by GitHub Pages |

## Schedule drafts (`data/inbox/`)

Raw schedule photos, plus vision-extracted drafts next to them. Drafts are **not in the app** yet — review the cells, then approve by moving `<studio>.draft.yaml` → `data/schedules/<studio>.yaml`.

| Draft | Images | Classes |
|---|---|---|
| `data/inbox/eonni-studio.draft.yaml` | `eonni-studio__jadwal-mingguan.jpg`, `eonni-studio__samap-yoga.jpg` | 21 |
| `data/inbox/rebatiq-club.draft.yaml` | `rebatiq-club__jadwal-olahraga.jpg` | 4 |

All `source: image`, `confidence: medium`, `last_verified: 2026-12-18`.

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
