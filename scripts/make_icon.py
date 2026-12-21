#!/usr/bin/env python3
"""Generate Jeda's app icon + share image (chibi pixel "jeda." wordmark on pink).

Outputs (site/assets/):
  favicon.svg            vector favicon (rounded pink square, pixel wordmark)
  icon-192.png           192x192 PWA icon (pixel-exact block 6)
  icon-512.png           512x512 PWA icon (pixel-exact block 16)
  icon-maskable-512.png  512x512 maskable icon (art shrunk to safe zone)
  apple-touch-icon.png   180x180 iOS home-screen icon
  og-image.png           1200x630 link-preview card (WhatsApp/IG/etc.)

Palette: AGENTS.md §7a only (pink #F4B6C2, pink-light #FBE1E7, rose-deep #8E4456, ink #4A3B3E…).
Run:  python3 scripts/make_icon.py   (needs Pillow + DejaVu fonts for the og image)
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "assets"
N = 32

PINK = (244, 182, 194)          # --pink
PINK_LIGHT = (251, 225, 231)    # --pink-light
ROSE_DEEP = (142, 68, 86)       # --rose-deep
ROSE = (169, 88, 106)           # --rose
INK = (74, 59, 62)              # --text
MUTED = (118, 99, 106)          # --text-muted
WHITE = (255, 255, 255)

COLORS = {".": PINK, "r": ROSE_DEEP, "w": WHITE}

# --- glyphs: 6x8 chubby pixel lowercase + j (5 wide), heart dot, heart period -------------
G = {
    "j": [
        ".....", ".....", ".....",
        "..##.", "..##.", "..##.", "..##.", "..##.", "..##.", "..##.", "..##.",
        "###..", ".##..",
    ],
    "jdot": ["#.#", "###", ".#."],
    "e": [
        ".####.",
        "######",
        "##..##",
        "##....",
        "######",
        "##....",
        "##....",
        ".#####",
    ],
    "d": [
        "....##", "....##", "....##",
        ".#####",
        "######",
        "##..##",
        "##..##",
        "##..##",
        "##..##",
        "######",
        ".####.",
    ],
    "a": [
        ".####.",
        "##..##",
        "....##",
        ".#####",
        "##..##",
        "##..##",
        "##..##",
        ".#####",
    ],
    "heart": ["#.#", "###", ".#."],
}


def build_grid() -> list[list[str]]:
    """32x32 art grid. '.' = pink bg, 'r' = rose-deep ink, 'w' = white accent."""
    grid = [["." for _ in range(N)] for _ in range(N)]

    def put(glyph, x0, y0, ch="r"):
        for dy, row in enumerate(glyph):
            for dx, c in enumerate(row):
                if c != ".":
                    x, y = x0 + dx, y0 + dy
                    if 0 <= x < N and 0 <= y < N:
                        grid[y][x] = ch

    dy = 4  # optically center the block (content rows 7..24)
    put(G["j"], 1, 8 + dy)
    put(G["jdot"], 2, 7 + dy)          # heart-shaped dot on the j
    put(G["e"], 7, 11 + dy)
    put(G["d"], 14, 8 + dy)
    put(G["a"], 21, 11 + dy)
    put(G["heart"], 28, 16 + dy)       # ink heart period (same ink as letters)
    for cx, cy in ((4, 4 + dy), (26, 5 + dy)):
        for ox, oy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
            if 0 <= cx + ox < N and 0 <= cy + oy < N:
                grid[cy + oy][cx + ox] = "w"
    return grid


GRID = build_grid()


def draw_icon(block: int, size: int | None = None) -> Image.Image:
    """Draw the 32-unit grid at `block` px per unit, centered on a pink square."""
    art = N * block
    size = size or art
    im = Image.new("RGB", (size, size), PINK)
    d = ImageDraw.Draw(im)
    off = (size - art) // 2
    for y, row in enumerate(GRID):
        for x, ch in enumerate(row):
            if ch != ".":
                x0, y0 = off + x * block, off + y * block
                d.rectangle((x0, y0, x0 + block - 1, y0 + block - 1), fill=COLORS[ch])
    return im


def favicon_svg() -> str:
    """Vector favicon: rounded pink square + pixel wordmark as run-length paths."""
    runs: dict[str, list[tuple[int, int, int]]] = {"r": [], "w": []}
    for y, row in enumerate(GRID):
        x = 0
        while x < N:
            ch = row[x]
            if ch in ("r", "w"):
                x1 = x
                while x1 < N and row[x1] == ch:
                    x1 += 1
                runs[ch].append((x, y, x1 - x))
                x = x1
            else:
                x += 1

    def path(items):
        return "".join(f"M{x} {y}h{n}v1h-{n}z" for x, y, n in items)

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" shape-rendering="crispEdges">'
        '<clipPath id="r"><rect width="32" height="32" rx="7"/></clipPath>'
        '<g clip-path="url(#r)">'
        f'<rect width="32" height="32" fill="#F4B6C2"/>'
        f'<path fill="#8E4456" d="{path(runs["r"])}"/>'
        f'<path fill="#FFFFFF" d="{path(runs["w"])}"/>'
        "</g></svg>\n"
    )


def font(name: str, size: int):
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)


def og_image() -> Image.Image:
    """1200x630 link-preview card (WhatsApp, Instagram, X, etc.)."""
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), PINK_LIGHT)
    d = ImageDraw.Draw(im)

    # left: rounded pink tile with the icon art
    tx, ty, ts = 72, 105, 420
    d.rounded_rectangle((tx, ty, tx + ts, ty + ts), radius=96, fill=PINK)
    tile = draw_icon(11)  # 352px art; drawn as-is (same bg as tile)
    im.paste(tile, (tx + (ts - tile.width) // 2, ty + (ts - tile.height) // 2))

    # pixel mascots (first frame of the sprite sheets), bottom of the tile
    def sprite_first_frame(path: Path, scale: int):
        sp = Image.open(path).convert("RGBA")
        w = sp.width // {"px-cat.png": 4, "px-rabbit.png": 2}.get(path.name, 3)
        fr = sp.crop((0, 0, w, sp.height))
        near = getattr(Image, "Resampling", Image).NEAREST
        return fr.resize((fr.width * scale, fr.height * scale), near)

    cat = sprite_first_frame(OUT / "px-cat.png", 4)  # 80x72
    flw = sprite_first_frame(OUT / "px-flower-pink.png", 3)  # 36x42
    im.paste(flw, (tx + 28, ty + ts - flw.height - 14), flw)
    im.paste(cat, (tx + ts - cat.width - 22, ty + ts - cat.height - 10), cat)

    # right: text column
    x = 552
    y = 96
    d.text((x, y), "BANJARBARU · BANJARMASIN", font=font("DejaVuSans-Bold.ttf", 24), fill=ROSE_DEEP)
    y += 44
    d.text((x, y), "Jeda", font=font("DejaVuSerif-Bold.ttf", 132), fill=INK)
    y += 168
    d.text((x, y), "Cari kelas yoga yang bisa", font=font("DejaVuSans-Bold.ttf", 40), fill=INK)
    d.text((x, y + 50), "kamu datangi hari ini.", font=font("DejaVuSans-Bold.ttf", 40), fill=INK)
    y += 128
    body = ("Jadwal drop-in, harga, peta, dan tombol Tanya WhatsApp — "
            "8 studio di Banjarbaru & Banjarmasin.")
    # wrap manually on words at ~560 px
    f = font("DejaVuSans.ttf", 26)
    words, line, lines = body.split(), "", []
    for w in words:
        t = (line + " " + w).strip()
        if d.textlength(t, font=f) > 570 and line:
            lines.append(line)
            line = w
        else:
            line = t
    if line:
        lines.append(line)
    for ln in lines[:3]:
        d.text((x, y), ln, font=f, fill=MUTED)
        y += 36
    # url pill
    py = 548
    uf = font("DejaVuSans-Bold.ttf", 30)
    uw = int(d.textlength("jeda.mayden.id", font=uf))
    d.rounded_rectangle((x, py, x + uw + 48, py + 58), radius=29, fill=WHITE)
    d.text((x + 24, py + 11), "jeda.mayden.id", font=uf, fill=ROSE_DEEP)
    return im


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "favicon.svg").write_text(favicon_svg(), encoding="utf-8")
    draw_icon(6).save(OUT / "icon-192.png")
    draw_icon(16).save(OUT / "icon-512.png")
    draw_icon(11, 512).save(OUT / "icon-maskable-512.png")
    draw_icon(5, 180).save(OUT / "apple-touch-icon.png")
    og_image().save(OUT / "og-image.png")
    for name in ("favicon.svg", "icon-192.png", "icon-512.png",
                 "icon-maskable-512.png", "apple-touch-icon.png", "og-image.png"):
        print(f"wrote site/assets/{name} ({(OUT / name).stat().st_size} bytes)")


if __name__ == "__main__":
    main()
