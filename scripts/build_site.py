#!/usr/bin/env python3
"""Build the Jeda static site into docs/ (served by GitHub Pages).

Source:  site/ + data/studios.yaml + data/schedules/*.yaml
Output:  docs/index.html, docs/assets/*, docs/data/studios.json, docs/data/schedules.json

Usage:
    uv run --with pyyaml python scripts/build_site.py
"""
from __future__ import annotations

import html
import json
import math
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "studios.yaml"
SCHED_DIR = ROOT / "data" / "schedules"
SRC = ROOT / "site"
OUT = ROOT / "docs"

CITY_LABEL = {"banjarbaru": "Banjarbaru", "banjarmasin": "Banjarmasin"}
PLATFORM_LABEL = {"instagram": "Instagram", "rezerv": "Rezerv", "whatsapp": "WhatsApp"}
CAT_LABEL = {"yoga": "Yoga", "pilates": "Pilates", "mat_pilates": "Mat Pilates", "hot_pilates": "Hot Pilates", "barre": "Barre", "sculpt": "Sculpt", "aerial": "Aerial", "other": "Lainnya"}
MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
DAY_NAMES = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
LEVEL_LABEL = {"beginner": "Pemula", "all": "Semua level", "intermediate": "Menengah", "advanced": "Mahir"}
REQUIRED = [
    "id", "name", "city", "maps_url", "instagram", "whatsapp",
    "booking_url", "booking_platform", "schedule_source",
    "categories", "amenities", "drop_in_price", "price_note", "notes",
]
SCHED_REQUIRED = [
    "studio_id", "name", "style", "level", "coach", "weekday", "start", "end",
    "price", "capacity", "women_only", "valid_from", "valid_until",
    "source", "source_ref", "last_verified", "confidence",
]
TIME_RE = re.compile(r"^\d{2}:\d{2}$")
UNKNOWN_DURATION = 60   # minutes drawn on the calendar when a poster lists only the start time

# Tanya click counts (optional, privacy-friendly): put your GoatCounter site code here (e.g. "jeda" ->
# https://jeda.goatcounter.com/count). Empty = tracker off (no third-party script is loaded).
GOATCOUNTER_SITE = "jeda"


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def date_label(v) -> str:
    if isinstance(v, str):
        return v
    return f"{v.day} {MONTHS_ID[v.month - 1]} {v.year}"


def check(studios: list[dict]) -> None:
    seen = set()
    for s in studios:
        missing = [k for k in REQUIRED if k not in s]
        if missing:
            raise SystemExit(f"{s.get('id', '?')}: missing fields {missing}")
        if s["id"] in seen:
            raise SystemExit(f"duplicate id: {s['id']}")
        seen.add(s["id"])
        if s["city"] not in CITY_LABEL:
            raise SystemExit(f"{s['id']}: unknown city {s['city']!r}")


def wa_link(number: str, text: str) -> str:
    return f"https://wa.me/{number}?text={quote(text, safe='')}"


def to_min(value: str) -> int:
    h, m = str(value).split(":")
    return int(h) * 60 + int(m)


def load_schedules(studios_by_id: dict) -> list[dict]:
    classes: list[dict] = []
    if not SCHED_DIR.is_dir():
        return classes
    for path in sorted(SCHED_DIR.glob("*.yaml")):
        rows = yaml.safe_load(path.read_text(encoding="utf-8")) or []
        for i, c in enumerate(rows):
            where = f"{path.name}[{i}]"
            missing = [k for k in SCHED_REQUIRED if k not in c]
            if missing:
                raise SystemExit(f"{where}: missing fields {missing}")
            if c["studio_id"] not in studios_by_id:
                raise SystemExit(f"{where}: unknown studio_id {c['studio_id']!r}")
            if c["weekday"] not in range(7):
                raise SystemExit(f"{where}: weekday must be 0-6")
            if not TIME_RE.match(str(c["start"])):
                raise SystemExit(f"{where}: start must be HH:MM")
            if c["end"] and not TIME_RE.match(str(c["end"])):
                raise SystemExit(f"{where}: end must be HH:MM or null")
            c["_s"] = to_min(c["start"])
            c["_e"] = to_min(c["end"]) if c["end"] else c["_s"] + UNKNOWN_DURATION
            if c["_e"] <= c["_s"]:
                raise SystemExit(f"{where}: end must be after start")
            classes.append(c)
    return classes


def class_ask_link(studio: dict, c: dict) -> str:
    # Neutral wording: no brand name, no app link (Mayna 2026-12-20) — reads like a normal customer.
    text = (
        f"Halo {studio['name']}, saya lihat jadwal {c['name']} hari {DAY_NAMES[c['weekday']]} "
        f"jam {c['start']}. Masih ada slot drop-in? Terima kasih."
    )
    return wa_link(str(studio["whatsapp"]), text)


def _tanya_slug(value) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-") or "kelas"


def class_tanya_event(studio: dict, c: dict) -> tuple[str, str]:
    """Stable event path + readable title for one class's Tanya link (Daftar & Kalender share it)."""
    path = f"/tanya/{studio['id']}/{c['weekday']}-{str(c['start']).replace(':', '')}-{_tanya_slug(c['name'])}"
    title = f"Tanya {c['name']} · {studio['name']} · {DAY_NAMES[c['weekday']]} {c['start']}"
    return path, title


def class_key(studio: dict, c: dict) -> str:
    """Stable id for one class row: ?kelas= deep link + data-kelas."""
    return f"{studio['id']}--{c['weekday']}-{str(c['start']).replace(':', '')}-{_tanya_slug(c['name'])}"


def class_ajak_text(studio: dict, c: dict) -> str:
    """Opener of the "Ajak" chat template (app.js appends the ?kelas= link)."""
    when = f"{DAY_NAMES[c['weekday']]} {time_label(c)}"
    price = f" ({rupiah(c['price'])})" if c.get("price") else ""
    city = CITY_LABEL.get(studio["city"], studio["city"])
    place = studio["name"] if city.lower() in studio["name"].lower() else f"{studio['name']}, {city}"
    return f"Yuk ikut {c['name']} bareng! {when} · {place}{price}."


def source_label(classes: list[dict]) -> str:
    parts = []
    if any(c.get("source") == "rezerv" for c in classes):
        parts.append("Rezerv")
    if any(c.get("source") == "image" for c in classes):
        parts.append("foto poster studio")
    return " & ".join(parts) or "data studio"


def rupiah(amount) -> str:
    return "Rp " + f"{int(amount):,}".replace(",", ".")


def time_label(c: dict) -> str:
    return f'{c["start"]}–{c["end"]}' if c.get("end") else str(c["start"])


def studio_short(name: str) -> str:
    """Short label for tight timetable blocks (BJB/BJM instead of the full city name)."""
    for suffix in (" Studio", " Club"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    name = name.replace(" Movement ", " ")
    name = name.replace("Banjarbaru", "BJB").replace("Banjarmasin", "BJM")
    return name


def pretty_name(name: str) -> str:
    """Keep "Lv. 1" together when the name wraps (non-breaking space)."""
    return re.sub(r"Lv\.\s*(\d+)", "Lv.\u00a0\\1", str(name))


def price_fact(studio: dict) -> tuple[str, bool]:
    """Return (label, is_unknown) for the drop-in price."""
    price = studio.get("drop_in_price")
    if price not in (None, ""):
        return str(price), False
    note = str(studio.get("price_note") or "").strip()
    low = note.lower()
    if low in ("", "unknown"):
        return "tanya studio", True
    if low == "check rezerv":
        return "cek di Rezerv", True
    return note, True


def render_card(s: dict, sched_count: int = 0) -> str:
    name = s["name"]
    city = s["city"]

    cats = s.get("categories") or []
    if cats:
        chips = "\n".join(
            f'        <li class="chip chip--known">{esc(CAT_LABEL.get(str(c), str(c).replace("_", " ").title()))}</li>'
            for c in cats
        )
    else:
        chips = '        <li class="chip chip--unknown">jenis kelas belum dikonfirmasi</li>'

    price, price_unknown = price_fact(s)
    dd_class = ' class="unknown"' if price_unknown else ""
    platform = PLATFORM_LABEL.get(str(s.get("booking_platform")), str(s.get("booking_platform") or "—"))

    msg = f"Halo {name}, boleh tanya jadwal kelas yoga hari ini? Terima kasih."
    wa = wa_link(str(s["whatsapp"]), msg)

    schedule_url = str(s.get("schedule_source") or "").strip()
    booking_url = s.get("booking_url")
    if booking_url:
        ghost = (
            f'        <a class="btn btn--ghost" href="{esc(booking_url)}" target="_blank" rel="noopener noreferrer">'
            f"Jadwal di {esc(platform)}</a>"
        )
    elif schedule_url and schedule_url != "image":
        ghost = (
            f'        <a class="btn btn--ghost" href="{esc(schedule_url)}" target="_blank" rel="noopener noreferrer">'
            "Jadwal di Instagram</a>"
        )
    else:
        ghost = ""

    notes = []
    if schedule_url == "image" and not sched_count:
        notes.append("Jadwal kelas ada di katalog WhatsApp — minta fotonya lewat chat.")
    if str(s.get("notes") or "").strip():
        notes.append(str(s["notes"]).strip())
    note_html = "\n".join(f'      <p class="note">{esc(n)}</p>' for n in notes)

    schedline = (
        f'\n      <p class="schedlink"><a href="#jadwal" data-pick-studio="{esc(s["id"])}">Lihat jadwal mingguan: {sched_count} kelas →</a></p>'
        if sched_count
        else ""
    )

    links = []
    if s.get("instagram"):
        links.append(f'<a href="{esc(s["instagram"])}" target="_blank" rel="noopener noreferrer">Instagram</a>')
    if s.get("maps_url"):
        links.append(f'<a href="{esc(s["maps_url"])}" target="_blank" rel="noopener noreferrer">Peta</a>')
    link_html = f'        <p class="links">{" ".join(links)}</p>'

    return f"""    <article class="studio" id="{esc(s['id'])}" data-city="{esc(city)}" data-cats="{esc(' '.join(cats))}">
      <div class="studio__top">
        <h2>{esc(name)}</h2>
        <span class="city-badge">{esc(CITY_LABEL[city])}</span>
      </div>
      <ul class="chips" aria-label="Jenis kelas">
{chips}
      </ul>
      <dl class="facts">
        <div><dt>Harga drop-in</dt><dd{dd_class}>{esc(price)}</dd></div>
        <div><dt>Booking</dt><dd>{esc(platform)}</dd></div>
      </dl>{schedline}
{note_html}
      <div class="actions">
        <a class="btn btn--primary" data-tanya="/tanya/{esc(s['id'])}/studio-wa" data-tanya-title="Tanya {esc(name)} via WhatsApp" href="{esc(wa)}" target="_blank" rel="noopener noreferrer">Tanya via WhatsApp</a>
{ghost}
{link_html}
      </div>
    </article>"""


# --------------------------------------------------------------------------- schedule views

def render_list_item(c: dict, studio: dict) -> str:
    lvl = LEVEL_LABEL.get(str(c.get("level")))
    chip = f' <span class="chip chip--lvl">{esc(lvl)}</span>' if lvl else ""
    coach = f' · <span class="sclass__coach">{esc(c["coach"]).replace(" ", "&nbsp;")}</span>' if c.get("coach") else ""
    aria = f'Tanya {c["name"]} hari {DAY_NAMES[c["weekday"]]} jam {c["start"]} ke {studio["name"]} via WhatsApp'
    tpath, ttitle = class_tanya_event(studio, c)
    key = class_key(studio, c)
    ajak_msg = class_ajak_text(studio, c)
    price = f'<span class="sclass__price">{rupiah(c["price"])}</span>' if c.get("price") else ""
    return f"""      <li class="sclass" data-kelas="{esc(key)}" data-city="{esc(studio['city'])}" data-cats="{esc(' '.join(studio.get('categories') or []))}" data-studio-id="{esc(studio['id'])}">
        <div class="sclass__when">
          <span class="sclass__time">{esc(time_label(c))}</span>
          {price}
        </div>
        <div class="sclass__body">
          <p class="sclass__name">{esc(pretty_name(c['name']))}{chip}</p>
          <p class="sclass__meta">{esc(studio['name'])}{coach}</p>
        </div>
        <div class="sclass__actions">
          <a class="sclass__ask" data-tanya="{esc(tpath)}" data-tanya-title="{esc(ttitle)}" href="{esc(class_ask_link(studio, c))}" target="_blank" rel="noopener noreferrer" aria-label="{esc(aria)}">Tanya</a>
          <button type="button" class="sclass__ajak" data-ajak="{esc(key)}" data-ajak-text="{esc(ajak_msg)}" aria-label="Ajak teman ikut {esc(c['name'])} · {esc(DAY_NAMES[c['weekday']])} {esc(c['start'])} di {esc(studio['name'])}">Ajak</button>
        </div>
      </li>"""


def render_day_block(day: int, items: list[dict], studios_by_id: dict) -> str:
    name = DAY_NAMES[day]
    empty = '      <p class="sday__empty"{hidden}>Belum ada kelas. <a href="#studios">Lihat daftar studio →</a></p>'
    if items:
        rows = "\n".join(render_list_item(c, studios_by_id[c["studio_id"]]) for c in items)
        body = (f'      <ul class="sday__list">\n{rows}\n      </ul>\n      '
                + empty.format(hidden=" hidden"))
    else:
        body = empty.format(hidden="")
    return f"""    <section class="sday" data-day="{day}" aria-label="{name}">
      <div class="sday__head">
        <h3 class="sday__name">{name}</h3>
        <span class="sday__count">{len(items)} kelas</span>
        <span class="sday__today">Hari ini</span>
      </div>
{body}
    </section>"""


def render_tt_block(c: dict, studio: dict) -> str:
    short = studio_short(studio["name"])
    coach = f'<span class="ttblk__coach">{esc(c["coach"])}</span>' if c.get("coach") else ""
    price = f'<span class="ttblk__price">{rupiah(c["price"])}</span>' if c.get("price") else ""
    aria = (
        f'{c["name"]} — {DAY_NAMES[c["weekday"]]} {c["start"]}, {studio["name"]}. '
        "Buka WhatsApp untuk tanya."
    )
    tpath, ttitle = class_tanya_event(studio, c)
    key = class_key(studio, c)
    return (
        f'<a class="ttblk" data-kelas="{esc(key)}" data-tanya="{esc(tpath)}" data-tanya-title="{esc(ttitle)}" data-city="{esc(studio["city"])}" data-cats="{esc(" ".join(studio.get("categories") or []))}" data-studio-id="{esc(studio["id"])}" '
        f'href="{esc(class_ask_link(studio, c))}" target="_blank" rel="noopener noreferrer" aria-label="{esc(aria)}">'
        f'<span class="ttblk__name">{esc(pretty_name(c["name"]))}</span>'
        f'<span class="ttblk__studio">{esc(short)}</span>{coach}{price}</a>'
    )


def render_timetable(classes: list[dict], studios_by_id: dict) -> str:
    """Kalender view: rows = class start times (WITA), columns = Senin..Minggu."""
    starts = sorted({c["_s"] for c in classes})
    head_cells = "".join(
        f'<th scope="col" class="tt__day" data-day="{day}">{DAY_NAMES[day]}</th>'
        for day in range(7)
    )
    rows = []
    for s in starts:
        label = f"{s // 60:02d}:{s % 60:02d}"
        cells = []
        for day in range(7):
            items = sorted(
                (c for c in classes if c["weekday"] == day and c["_s"] == s),
                key=lambda c: (c["studio_id"], c["name"]),
            )
            blocks = "".join(render_tt_block(c, studios_by_id[c["studio_id"]]) for c in items)
            cells.append(f'          <td>{blocks}</td>')
        rows.append(
            "        <tr>\n"
            f'          <th scope="row" class="tt__time">{label}</th>\n'
            + "\n".join(cells)
            + "\n        </tr>"
        )
    return "\n".join(
        [
            '    <div class="cal">',
            '      <div class="cal__scroll">',
            '        <table class="tt">',
            '          <caption class="sr-only">Jadwal mingguan: kelas per hari dan jam (WITA)</caption>',
            "          <thead>",
            f'            <tr><th scope="col" class="tt__corner">WITA</th>{head_cells}</tr>',
            "          </thead>",
            "          <tbody>",
            *rows,
            "          </tbody>",
            "        </table>",
            "      </div>",
            "    </div>",
        ]
    )


def render_map_section(studios: list[dict]) -> str:
    pts = [s for s in studios if s.get("lat") is not None and s.get("lng") is not None]
    if not pts:
        return ""
    n_bjb = sum(1 for s in pts if s["city"] == "banjarbaru")
    n_bjm = sum(1 for s in pts if s["city"] == "banjarmasin")
    data = json.dumps(
        [{"id": s["id"], "name": s["name"], "city": s["city"], "lat": s["lat"], "lng": s["lng"],
          "cats": " ".join(s.get("categories") or [])} for s in pts],
        ensure_ascii=False,
    ).replace("</", "<\\/")
    return f'''  <section class="mapsection" id="peta" aria-labelledby="peta-title">
    <div class="sched__head">
      <div>
        <h2 class="sched__title" id="peta-title">Peta studio</h2>
        <p class="sched__sub" id="peta-sub">{len(pts)} studio · Banjarbaru {n_bjb} · Banjarmasin {n_bjm} · ketuk pin untuk buka studio</p>
      </div>
    </div>
    <div id="map" class="leafmap" role="region" aria-label="Peta lokasi studio yoga"></div>
    <script type="application/json" id="mapdata">{data}</script>
  </section>'''


def render_schedule_section(classes: list[dict], studios: list[dict], studios_by_id: dict) -> str:
    if not classes:
        return ""
    have = [s for s in studios if any(c["studio_id"] == s["id"] for c in classes)]
    names = " &amp; ".join(esc(s["name"]) for s in have)
    others = len(studios) - len(have)
    other_line = f' · <a href="#studios">{others} studio lain belum ada jadwal →</a>' if others else ""
    sub = f"{len(classes)} kelas dari {len(have)} studio{other_line}"
    last = max(c["last_verified"] for c in classes)

    days = []
    for day in range(7):
        items = sorted(
            (c for c in classes if c["weekday"] == day),
            key=lambda c: (c["_s"], c["_e"], c["studio_id"], c["name"]),
        )
        days.append(render_day_block(day, items, studios_by_id))

    legend = " ".join(
        f'<span class="legend"><span class="legend__dot" data-city="{esc(s["city"])}"></span>{esc(s["name"])}</span>'
        for s in have
    )
    studio_opts = "\n".join(
        f'        <option value="{esc(s["id"])}">{esc(s["name"])} · {esc(CITY_LABEL.get(s["city"], s["city"]))}</option>'
        for s in have
    )
    cal = render_timetable(classes, studios_by_id)
    day_counts = {d: sum(1 for c in classes if c["weekday"] == d) for d in range(7)}
    tabs = "\n".join(
        f'      <button type="button" class="daytab" data-day="{d}" aria-pressed="false">{DAY_NAMES[d]} '
        f'<span class="n">{day_counts[d]}</span></button>'
        for d in range(7)
    )

    return f"""  <section class="sched" id="jadwal" aria-labelledby="sched-title">
    <div class="sched__head">
      <div>
        <h2 class="sched__title" id="sched-title">Jadwal mingguan</h2>
        <p class="sched__sub" id="sched-sub">{sub}</p>
        <p class="sched__note">Sumber: {esc(source_label(classes))} · {esc(date_label(last))} — jadwal bisa berubah; konfirmasi dulu sebelum berangkat.</p>
      </div>
      <div class="sched__view" role="group" aria-label="Tampilan jadwal">
        <button type="button" class="viewbtn" data-view="list" aria-pressed="true">Daftar</button>
        <button type="button" class="viewbtn" data-view="kalender" aria-pressed="false">Kalender</button>
      </div>
    </div>
    <div class="schedpick">
      <label class="schedpick__label" for="studio-pick">Studio</label>
      <select id="studio-pick" class="schedpick__select" aria-label="Pilih studio untuk jadwal">
        <option value="all">Semua studio</option>
{studio_opts}
      </select>
    </div>
    <p class="sched__legend">{legend}</p>
    <p class="ajakbanner" id="ajak-banner" role="status" hidden></p>

    <div class="daytabs" role="group" aria-label="Pilih hari">
{tabs}
    </div>

    <div id="sched-list" class="sched-list">
{chr(10).join(days)}
    </div>

    <div id="sched-cal" class="sched-cal" hidden>
      <p class="cal__hint">Geser ke kanan untuk hari lainnya · ketuk kelas untuk tanya via WhatsApp.</p>
{cal}
    </div>

  </section>"""


def updated_label() -> str:
    """Last commit date of anything under data/, in WITA (UTC+8)."""
    try:
        ts = subprocess.check_output(
            ["git", "-C", str(ROOT), "log", "-1", "--format=%ct", "--", "data"],
            text=True,
        ).strip()
        if ts:
            dt = datetime.fromtimestamp(int(ts), tz=timezone(timedelta(hours=8)))
            return f"{dt.day} {MONTHS_ID[dt.month - 1]} {dt.year}"
    except Exception:
        pass
    return ""


def main() -> None:
    studios = yaml.safe_load(DATA.read_text(encoding="utf-8")) or []
    check(studios)

    studios_by_id = {s["id"]: s for s in studios}
    classes = load_schedules(studios_by_id)
    counts: dict[str, int] = {}
    for c in classes:
        counts[c["studio_id"]] = counts.get(c["studio_id"], 0) + 1

    template = (SRC / "index.html").read_text(encoding="utf-8")
    cards = "\n".join(render_card(s, counts.get(s["id"], 0)) for s in studios)
    n_all = len(studios)
    n_bjb = sum(1 for s in studios if s["city"] == "banjarbaru")
    n_bjm = sum(1 for s in studios if s["city"] == "banjarmasin")
    studios_sub = f"{n_all} studio · Banjarbaru {n_bjb} · Banjarmasin {n_bjm}"

    cat_counts: dict[str, int] = {}
    for s in studios:
        for c in (s.get("categories") or []):
            cat_counts[str(c)] = cat_counts.get(str(c), 0) + 1
    cat_order = [c for c in ("yoga", "pilates", "mat_pilates", "hot_pilates") if c in cat_counts]
    cat_order += sorted(c for c in cat_counts if c not in cat_order)
    cat_btns = ['      <button type="button" class="filter" data-cat="all" data-label="Semua jenis" aria-pressed="true">Semua jenis</button>']
    for c in cat_order:
        label = CAT_LABEL.get(c, str(c).replace("_", " ").title())
        cat_btns.append(
            f'      <button type="button" class="filter" data-cat="{esc(c)}" data-label="{esc(label)}" aria-pressed="false">'
            f'{esc(label)} <span class="n">{cat_counts[c]}</span></button>'
        )
    cat_filters = "\n".join(cat_btns)

    n_sched = sum(1 for s in studios if counts.get(s["id"], 0))
    missing = len(studios) - n_sched
    if classes:
        tail = f" — {missing} studio lain belum, ditandai <em>tanya studio</em>." if missing else "."
        sched_notice = (
            f"jadwal mingguan sudah ada untuk {n_sched} dari {len(studios)} studio "
            f"(sumber: {source_label(classes)}, {date_label(max(c['last_verified'] for c in classes))})" + tail
        )
    else:
        sched_notice = "jadwal kelas belum ada — semua studio ditandai <em>tanya studio</em>."

    if GOATCOUNTER_SITE:
        track_script = (
            f'<script data-goatcounter="https://{GOATCOUNTER_SITE}.goatcounter.com/count" '
            'async src="https://gc.zgo.at/count.js"></script>'
        )
    else:
        track_script = ""

    page = (
        template.replace("{{STUDIO_CARDS}}", cards)
        .replace("{{TRACK_SCRIPT}}", track_script)
        .replace("{{MAP_SECTION}}", render_map_section(studios))
        .replace("{{SCHEDULE_SECTION}}", render_schedule_section(classes, studios, studios_by_id))
        .replace("{{SCHED_NOTICE}}", sched_notice)
        .replace("{{N_ALL}}", str(n_all))
        .replace("{{N_BJB}}", str(n_bjb))
        .replace("{{N_BJM}}", str(n_bjm))
        .replace("{{STUDIOS_SUB}}", studios_sub)
        .replace("{{CAT_FILTERS}}", cat_filters)
        .replace("{{UPDATED}}", updated_label())
    )
    if "{{" in page:
        raise SystemExit("unfilled placeholder left in page")

    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(page, encoding="utf-8")

    # copy everything under site/ except the template itself (assets/, manifest…)
    for src in sorted(SRC.iterdir()):
        if src.name == "index.html":
            continue
        dst = OUT / src.name
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif src.is_file():
            shutil.copy2(src, dst)

    data_out = OUT / "data"
    data_out.mkdir(exist_ok=True)
    (data_out / "studios.json").write_text(
        json.dumps(studios, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    sched_json = [
        {
            "studio_id": c["studio_id"],
            "studio_name": studios_by_id[c["studio_id"]]["name"],
            "city": studios_by_id[c["studio_id"]]["city"],
            "name": c["name"],
            "style": c["style"],
            "level": c["level"],
            "coach": c["coach"],
            "weekday": c["weekday"],
            "start": c["start"],
            "end": c["end"],
            "source": c["source"],
            "source_ref": c["source_ref"],
            "last_verified": c["last_verified"].isoformat()
            if hasattr(c["last_verified"], "isoformat")
            else str(c["last_verified"]),
            "confidence": c["confidence"],
        }
        for c in classes
    ]
    (data_out / "schedules.json").write_text(
        json.dumps(sched_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(
        f"Built docs/index.html — {n_all} studios ({n_bjb} Banjarbaru, {n_bjm} Banjarmasin), "
        f"{len(classes)} classes from {len(counts)} studio(s)"
    )


if __name__ == "__main__":
    main()
