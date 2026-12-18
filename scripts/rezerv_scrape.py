#!/usr/bin/env python3
"""Scrape Rezerv timetables -> data/schedules/<studio>.yaml (weekly ClassTemplate lists).

Studios taken from data/studios.yaml where booking_platform == "rezerv".
Uses the same public API the Rezerv timetable page calls:
    POST https://customer-api.rezerv.co/v1/schedule/multi-select-filter
    {"selectedDate": "YYYY-MM-DD"}  with Origin/Referer of the studio's rezerv.co site.

Window: today (WITA) .. today + 6 days -> one entry per weekday (deduped by weekday/start/name/coach/level).
Polite: one request every ~0.4 s. Raw responses cached in data/raw/rezerv/ (git-ignored).

Usage:  uv run --with pyyaml python scripts/rezerv_scrape.py
"""
from __future__ import annotations

import json
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parent.parent
STUDIOS = ROOT / "data" / "studios.yaml"
OUT = ROOT / "data" / "schedules"
RAW = ROOT / "data" / "raw" / "rezerv"
API = "https://customer-api.rezerv.co/v1/schedule/multi-select-filter"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/159.0.0.0 Safari/537.36")
DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
LEVEL_MAP = {"beginner": "beginner", "intermediate": "intermediate", "advanced": "advanced",
             "open to all": "all"}
BIDI = dict.fromkeys(map(ord, "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"), None)


def wita_now() -> datetime:
    return datetime.now(timezone(timedelta(hours=8)))


def clean_text(s: str | None) -> str:
    return " ".join(str(s or "").translate(BIDI).split())


def clean_coach(name: str | None) -> str | None:
    s = clean_text(name)
    if s.lower().startswith("with "):
        s = s[5:].strip()
    return s or None


def map_level(v) -> str:
    return LEVEL_MAP.get(clean_text(v).lower(), "unknown")


def map_style(name: str, category: str | None) -> str:
    n = name.lower()
    c = clean_text(category).lower()
    if "reformer" in n or "reformer" in c:
        return "reformer"
    if "pilates" in n or "pilates" in c:
        return "mat_pilates"
    if "barre" in n:
        return "barre"
    if "prenatal" in n:
        return "prenatal"
    if any(w in n for w in ("sculpt", "booty", "glow")):
        return "sculpt"
    if "yoga" in n:
        return "other"
    return "other"


def fetch(host: str, day: str) -> dict:
    body = json.dumps({"selectedDate": day}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": f"https://{host}",
        "Referer": f"https://{host}/timetable",
        "User-Agent": UA,
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def add_minutes(start: str, duration: str | None) -> str:
    h, m = int(start[:2]), int(start[3:5])
    dur = duration or "01:00:00"
    total = h * 60 + m + int(dur[:2]) * 60 + int(dur[3:5])
    return f"{(total // 60) % 24:02d}:{total % 60:02d}"


def scrape_studio(studio: dict, days: list[str]) -> list[dict]:
    host = urlparse(str(studio.get("booking_url") or studio.get("schedule_source"))).netloc
    out: list[dict] = []
    for day in days:
        payload = fetch(host, day)
        rawdir = RAW / studio["id"]
        rawdir.mkdir(parents=True, exist_ok=True)
        (rawdir / f"{day}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        for c in (payload.get("data") or {}).get("data") or []:
            if c.get("isCancelled"):
                continue
            start = str(c.get("startTime") or "")[:5]
            if len(start) != 5:
                continue
            trainers = [clean_coach(t.get("trainerName")) for t in (c.get("trainers") or [])]
            coach = ", ".join(t for t in trainers if t) or None
            out.append({
                "weekday": datetime.strptime(day, "%Y-%m-%d").weekday(),
                "start": start,
                "end": add_minutes(start, c.get("duration")),
                "name": clean_text(c.get("className")),
                "style": map_style(clean_text(c.get("className")), c.get("categoryName")),
                "level": map_level(c.get("classLevelName")),
                "coach": coach,
                "capacity": c.get("totalSlot") if isinstance(c.get("totalSlot"), int) else None,
            })
        time.sleep(0.4)
    return out


def dedupe(rows: list[dict]) -> list[dict]:
    seen: dict[tuple, dict] = {}
    for r in rows:
        key = (r["weekday"], r["start"], r["name"], r["coach"] or "", r["level"])
        seen.setdefault(key, r)
    return sorted(seen.values(), key=lambda r: (r["weekday"], r["start"], r["name"]))


def write_yaml(studio: dict, rows: list[dict], first_day: str, last_day: str, scraped: str) -> Path:
    ref = str(studio.get("booking_url") or studio.get("schedule_source"))
    lines = [
        f"# data/schedules/{studio['id']}.yaml — generated by scripts/rezerv_scrape.py (Rezerv feed).",
        f"# Source: {ref} (public customer-api.rezerv.co timetable endpoint)",
        f"# Scraped {scraped} (WITA) for {first_day} … {last_day}; Rezerv schedules can change week to week.",
        "# weekday: 0 = Senin … 6 = Minggu. start/end: WITA. coach: Rezerv trainer name (\"With \" trimmed).",
        "# style: derived from class name/category (Rezerv has no style field). level: Rezerv class level.",
        "",
    ]
    for r in rows:
        lines += [
            f"- studio_id: {studio['id']}",
            f"  name: {json.dumps(r['name'], ensure_ascii=False)}",
            f"  style: {r['style']}",
            f"  level: {r['level']}",
            f"  coach: {json.dumps(r['coach'], ensure_ascii=False) if r['coach'] else 'null'}",
            f"  weekday: {r['weekday']}                 # {DAYS[r['weekday']]}",
            f"  start: \"{r['start']}\"",
            f"  end: \"{r['end']}\"",
            "  price: null",
            f"  capacity: {r['capacity'] if r['capacity'] is not None else 'null'}",
            "  women_only: null",
            f"  valid_from: {first_day}",
            f"  valid_until: {last_day}",
            "  source: rezerv",
            f"  source_ref: {ref}",
            f"  last_verified: {scraped}",
            "  confidence: high",
            "",
        ]
    dst = OUT / f"{studio['id']}.yaml"
    dst.write_text("\n".join(lines), encoding="utf-8")
    return dst


def main() -> None:
    studios = yaml.safe_load(STUDIOS.read_text(encoding="utf-8")) or []
    rezerv = [s for s in studios if s.get("booking_platform") == "rezerv"]
    now = wita_now()
    today = now.date()
    days = [(today + timedelta(days=i)).isoformat() for i in range(7)]
    print(f"Rezerv scrape: {len(rezerv)} studios · {days[0]} … {days[-1]} (WITA {now:%Y-%m-%d %H:%M})")
    for s in rezerv:
        rows = dedupe(scrape_studio(s, days))
        dst = write_yaml(s, rows, days[0], days[-1], today.isoformat())
        print(f"  {s['id']}: {len(rows)} weekly classes -> {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
