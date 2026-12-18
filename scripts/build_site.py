#!/usr/bin/env python3
"""Build the Jeda static site into docs/ (served by GitHub Pages).

Source:  site/  +  data/studios.yaml
Output:  docs/index.html, docs/assets/*, docs/data/studios.json

Usage:
    uv run --with pyyaml python scripts/build_site.py
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "studios.yaml"
SRC = ROOT / "site"
OUT = ROOT / "docs"

CITY_LABEL = {"banjarbaru": "Banjarbaru", "banjarmasin": "Banjarmasin"}
PLATFORM_LABEL = {"instagram": "Instagram", "rezerv": "Rezerv", "whatsapp": "WhatsApp"}
MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
REQUIRED = [
    "id", "name", "city", "maps_url", "instagram", "whatsapp",
    "booking_url", "booking_platform", "schedule_source",
    "categories", "amenities", "drop_in_price", "price_note", "notes",
]


def esc(value) -> str:
    return html.escape(str(value), quote=True)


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


def render_card(s: dict) -> str:
    name = s["name"]
    city = s["city"]

    cats = s.get("categories") or []
    if cats:
        chips = "\n".join(
            f'        <li class="chip chip--known">{esc(str(c).title())}</li>' for c in cats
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
            f'        <a class="btn btn--ghost" href="{esc(booking_url)}" target="_blank" rel="noopener">'
            f"Lihat jadwal di {esc(platform)}</a>"
        )
    elif schedule_url and schedule_url != "image":
        ghost = (
            f'        <a class="btn btn--ghost" href="{esc(schedule_url)}" target="_blank" rel="noopener">'
            "Lihat jadwal di Instagram</a>"
        )
    else:
        ghost = ""

    notes = []
    if schedule_url == "image":
        notes.append("Jadwal kelas ada di katalog WhatsApp — minta fotonya lewat chat.")
    if str(s.get("notes") or "").strip():
        notes.append(str(s["notes"]).strip())
    note_html = "\n".join(f'      <p class="note">{esc(n)}</p>' for n in notes)

    links = []
    if s.get("instagram"):
        links.append(f'<a href="{esc(s["instagram"])}" target="_blank" rel="noopener">Instagram</a>')
    if s.get("maps_url"):
        links.append(f'<a href="{esc(s["maps_url"])}" target="_blank" rel="noopener">Peta</a>')
    link_html = f'        <p class="links">{" ".join(links)}</p>'

    return f"""    <article class="studio" id="{esc(s['id'])}" data-city="{esc(city)}">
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
      </dl>
{note_html}
      <div class="actions">
        <a class="btn btn--primary" href="{esc(wa)}" target="_blank" rel="noopener">Tanya jadwal via WhatsApp</a>
{ghost}
{link_html}
      </div>
    </article>"""


def updated_label() -> str:
    """Last commit date of the data file, in WITA (UTC+8)."""
    try:
        ts = subprocess.check_output(
            ["git", "-C", str(ROOT), "log", "-1", "--format=%ct", "--", "data/studios.yaml"],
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

    template = (SRC / "index.html").read_text(encoding="utf-8")
    cards = "\n".join(render_card(s) for s in studios)
    n_all = len(studios)
    n_bjb = sum(1 for s in studios if s["city"] == "banjarbaru")
    n_bjm = sum(1 for s in studios if s["city"] == "banjarmasin")

    page = (
        template.replace("{{STUDIO_CARDS}}", cards)
        .replace("{{N_ALL}}", str(n_all))
        .replace("{{N_BJB}}", str(n_bjb))
        .replace("{{N_BJM}}", str(n_bjm))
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
            dst.mkdir(parents=True, exist_ok=True)
            for f in sorted(src.iterdir()):
                if f.is_file():
                    shutil.copy2(f, dst / f.name)
        elif src.is_file():
            shutil.copy2(src, dst)

    data_out = OUT / "data"
    data_out.mkdir(exist_ok=True)
    (data_out / "studios.json").write_text(
        json.dumps(studios, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Built docs/index.html — {n_all} studios ({n_bjb} Banjarbaru, {n_bjm} Banjarmasin)")


if __name__ == "__main__":
    main()
