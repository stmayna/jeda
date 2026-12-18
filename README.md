# Jeda

**Jeda** ("pause") is a drop-in yoga class finder for Banjarbaru and Banjarmasin, South Kalimantan. Open it, see where you can do yoga today, tap through to ask the studio on WhatsApp, and put the class in your calendar.

Status: seed stage. This repo holds the studio data while the app is being built.

## Repo contents

| Path | What it is |
|---|---|
| `data/studios.yaml` | 8 studios — contacts, booking links, schedule source |
| `data/inbox/` | Raw schedule pictures (e.g. WhatsApp catalogue) waiting to be transcribed |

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

- Shavasana's WhatsApp number (`628134016669`) is only 12 digits — double-check before making it a tap-to-chat link.
- Sama Sculpt's Instagram is shared by both branches.
- Categories for Agape, Sama Sculpt, REBATIQ and EONNI are not confirmed yet.
