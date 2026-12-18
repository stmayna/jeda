#!/usr/bin/env python3
"""Build the static studio maps (one PNG per city) from OpenStreetMap tiles.

- Reads lat/lng from data/studios.yaml.
- Fetches the minimal set of OSM tiles (zoom picked so it is <= 6 tiles per city),
  stitches them into site/assets/map-<city>.png and writes bbox meta to site/assets/map-meta.json.
- Run once (or when studio coordinates change):  python3 scripts/make_map.py
- The generated PNGs are committed; build_site.py only reads them (no network at build time).

Tile data © OpenStreetMap contributors, ODbL — attribution is rendered next to the map.
"""
from __future__ import annotations

import json
import math
import time
import urllib.request
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
STUDIOS = ROOT / "data" / "studios.yaml"
ASSETS = ROOT / "site" / "assets"
META = ASSETS / "map-meta.json"
UA = "JedaSiteMapBuilder/1.0 (static site build; one-off tile fetch)"


def deg2num(lat: float, lng: float, z: int) -> tuple[float, float]:
    n = 2 ** z
    x = (lng + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def tile_bounds(x0: int, y0: int, x1: int, y1: int, z: int) -> dict:
    n = 2 ** z
    west = x0 / n * 360.0 - 180.0
    east = (x1 + 1) / n * 360.0 - 180.0
    north = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y0 / n))))
    south = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y1 + 1) / n))))
    return {"north": north, "south": south, "west": west, "east": east}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main() -> None:
    studios = [s for s in yaml.safe_load(STUDIOS.read_text(encoding="utf-8")) if s.get("lat") is not None]
    cities = sorted({s["city"] for s in studios})
    meta = {}

    for city in cities:
        pts = [s for s in studios if s["city"] == city]
        lats = [p["lat"] for p in pts]
        lngs = [p["lng"] for p in pts]
        pad_lat = max(0.0015, (max(lats) - min(lats)) * 0.18)
        pad_lng = max(0.0015, (max(lngs) - min(lngs)) * 0.18)
        north, south = max(lats) + pad_lat, min(lats) - pad_lat
        west, east = min(lngs) - pad_lng, max(lngs) + pad_lng

        z = 16
        while z > 11:
            x0 = math.floor(deg2num(north, west, z)[0])
            x1 = math.floor(deg2num(south, east, z)[0])
            y0 = math.floor(deg2num(north, west, z)[1])
            y1 = math.floor(deg2num(south, east, z)[1])
            cols, rows = x1 - x0 + 1, y1 - y0 + 1
            if cols * rows <= 6:
                break
            z -= 1

        img = Image.new("RGB", (cols * 256, rows * 256))
        for iy, ty in enumerate(range(y0, y1 + 1)):
            for ix, tx in enumerate(range(x0, x1 + 1)):
                url = f"https://tile.openstreetmap.org/{z}/{tx}/{ty}.png"
                data = fetch(url)
                tile_path = ROOT / "data" / "raw" / "tiles" / f"{z}-{tx}-{ty}.png"
                tile_path.parent.mkdir(parents=True, exist_ok=True)
                tile_path.write_bytes(data)
                img.paste(Image.open(tile_path).convert("RGB"), (ix * 256, iy * 256))
                time.sleep(0.4)
        out = ASSETS / f"map-{city}.png"
        img.save(out)
        meta[city] = {**tile_bounds(x0, y0, x1, y1, z), "zoom": z, "width": img.width, "height": img.height,
                      "tiles": [f"{z}/{tx}/{ty}" for ty in range(y0, y1 + 1) for tx in range(x0, x1 + 1)]}
        print(f"{city}: z{z} tiles {cols}x{rows} -> {out.name} {img.width}x{img.height}")

    META.write_text(json.dumps(meta, indent=2) + "\n")
    print("wrote", META.relative_to(ROOT))


if __name__ == "__main__":
    main()
