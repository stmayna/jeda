#!/usr/bin/env python3
"""Generate tiny pixel-art sprite sheets for Jeda (palette §7a colours only)."""
from PIL import Image, ImageDraw
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "site" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

BG = (253, 246, 247)
PINK_LIGHT = (251, 225, 231)
PINK = (244, 182, 194)
ROSE = (169, 88, 106)
ROSE_DEEP = (142, 68, 86)
INK = (74, 59, 62)
WHITE = (255, 255, 255)
LAV = (200, 184, 219)
PEACH = (251, 230, 212)
SAGE = (143, 174, 154)
SAGE_DARK = (79, 107, 90)  # --lvl-beginner-text
SAGE_LIGHT = (220, 235, 224)


def mask_of(size, fn):
    img = Image.new("1", size, 0)
    fn(ImageDraw.Draw(img))
    w, h = size
    px = img.load()
    return {(x, y) for y in range(h) for x in range(w) if px[x, y]}


def outline_of(mask):
    out = set()
    for (x, y) in mask:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in mask:
                out.add((x, y))
                break
    return out


def compose(size, mask, paints, outline_col=INK):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    px = img.load()
    out = outline_of(mask)
    for (x, y) in out:
        px[x, y] = outline_col + (255,)
    for pix, col in paints:
        for (x, y) in pix & (mask - out):
            px[x, y] = col + (255,)
    return img


def sheet(frames, w, h):
    s = Image.new("RGBA", (w * len(frames), h), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.paste(f, (i * w, 0))
    return s


# ============================================================ CAT 18x18
CW = CH = 18
CANVAS_W = 20  # extra room for the tail


def cat_frame(tail, blink):
    sz = (CANVAS_W, CH)

    def shapes(d):
        d.line(tail, fill=1, width=3, joint="curve")
        d.polygon([(2, 5), (4, 0), (7, 3)], fill=1)
        d.polygon([(10, 3), (13, 0), (15, 5)], fill=1)
        d.ellipse((1, 2, 15, 11), fill=1)
        d.ellipse((4, 9, 12, 16), fill=1)

    mask = mask_of(sz, shapes)
    inner_ear = mask_of(sz, lambda d: (
        d.polygon([(3, 4), (4, 2), (5, 3)], fill=1),
        d.polygon([(12, 3), (13, 2), (13, 4)], fill=1),
    ))
    # pink tail tip (2 pixels at the end of the curve)
    tipx, tipy = tail[-1]
    tail_tip = {(x, y) for x in range(tipx - 1, tipx + 2) for y in range(tipy - 1, tipy + 2)}

    paints = [
        (mask, WHITE),
        (inner_ear, PINK),
        (tail_tip, PINK),
    ]
    feats = [
        ({(3, 8), (4, 8), (12, 8), (13, 8), (3, 9), (13, 9)}, PINK),  # cheeks
        ({(8, 14), (8, 15)}, INK),  # split between front paws
    ]
    if blink:
        feats.append(({(5, 7), (6, 7), (10, 7), (11, 7), (5, 8), (6, 8), (10, 8), (11, 8)}, INK))
        feats.append(({(5, 7), (6, 7), (10, 7), (11, 7)}, INK))
    else:
        eyes = {(5, 6), (6, 6), (5, 7), (6, 7), (10, 6), (11, 6), (10, 7), (11, 7)}
        feats.append((eyes, INK))
        feats.append(({(5, 6), (10, 6)}, WHITE))  # glint
    feats.append(({(8, 8)}, ROSE))  # 1px nose
    feats.append(({(7, 9), (9, 9), (8, 10)}, INK))  # tiny ω mouth
    return compose(sz, mask, paints + feats)


tails = [
    [(12, 14), (15, 15), (17, 14), (18, 12), (18, 10)],
    [(12, 14), (15, 15), (17, 13), (18, 11), (18, 9)],
    [(12, 14), (15, 15), (17, 14), (18, 12), (18, 9)],
]
cat_sheet = sheet(
    [cat_frame(tails[0], False), cat_frame(tails[1], False), cat_frame(tails[2], True), cat_frame(tails[1], False)],
    CANVAS_W, CH,
)
cat_sheet.save(OUT / "px-cat.png")

# ============================================================ RABBIT 16x16
RW = RH = 16


def rabbit_frame(twitch):
    sz = (RW, RH)

    def shapes(d):
        d.rounded_rectangle((3, 1, 5, 7), radius=1, fill=1)
        if twitch:
            d.polygon([(10, 7), (10, 2), (11, 1), (13, 2), (13, 5), (12, 7)], fill=1)
        else:
            d.rounded_rectangle((10, 1, 12, 7), radius=1, fill=1)
        d.ellipse((12, 12, 14, 14), fill=1)   # puff tail behind
        d.ellipse((2, 5, 12, 11), fill=1)     # head (10..11 wide)
        d.ellipse((4, 9, 11, 15), fill=1)     # body

    mask = mask_of(sz, shapes)
    inner_ear = mask_of(sz, lambda d: (
        d.line([(4, 2), (4, 5)], fill=1),
        (d.line([(11, 2), (11, 5)], fill=1) if not twitch else d.line([(11, 2), (11, 5)], fill=1)),
    ))
    tail = mask_of(sz, lambda d: d.ellipse((12, 12, 14, 14), fill=1))
    paints = [
        (mask, WHITE),
        (tail, WHITE),
        (inner_ear, PINK),
    ]
    feats = [
        ({(4, 7), (5, 7), (5, 8), (4, 8), (9, 7), (10, 7), (10, 8), (9, 8)}, INK),  # eyes 2x2
        ({(4, 7), (9, 7)}, WHITE),  # glint
        ({(7, 8)}, ROSE),           # nose
        ({(6, 9), (8, 9), (7, 10)}, INK),  # ω mouth
        ({(3, 9), (12, 9)}, PINK),  # cheeks
        ({(5, 14), (5, 15), (9, 14), (9, 15)}, INK),  # feet separations
    ]
    return compose(sz, mask, paints + feats)


rab_sheet = sheet([rabbit_frame(0), rabbit_frame(1)], RW, RH)
rab_sheet.save(OUT / "px-rabbit.png")

# ============================================================ FLOWER 12x14
FW, FH = 12, 14

# tulip-ish blossom at dx=0, 12 wide x 6 tall
BLOSSOM_ROWS = [
    "...PP.PP....",
    "..PPPPPPP...",
    ".PPPccPPP...",
    ".PPPccPPP...",
    "..PPPPPPP...",
    "....PPP.....",
]


def flower_frame(dx, petal):
    sz = (FW, FH)
    img = Image.new("RGBA", sz, (0, 0, 0, 0))
    px = img.load()

    # leaves first (behind stem), drawn with their own outline
    for rows, colL in (([(3, 9), (2, 10), (1, 10), (1, 11), (2, 11)], SAGE_LIGHT),):
        pass

    def leaf(d, poly):
        d.polygon(poly, fill=1)

    leaf_l = mask_of(sz, lambda d: leaf(d, [(4, 10), (2, 9), (0, 10), (2, 12)]))
    leaf_r = mask_of(sz, lambda d: leaf(d, [(7, 9), (9, 8), (11, 9), (9, 11)]))

    def paint_mask(m, fill, outline):
        out = outline_of(m)
        for (x, y) in out:
            px[x, y] = outline + (255,)
        for (x, y) in m - out:
            px[x, y] = fill + (255,)

    paint_mask(leaf_l, SAGE, SAGE_DARK)
    paint_mask(leaf_r, SAGE, SAGE_DARK)

    # stem (1px, soft sage; slight lean)
    sx_top = 5 + dx
    for y in range(6, 14):
        t = (y - 6) / 7
        x = round(sx_top + (5 - sx_top) * t)
        px[x, y] = SAGE + (255,)

    # blossom mask from rows shifted by dx
    blossom = set()
    for ry, row in enumerate(BLOSSOM_ROWS):
        for rx, ch in enumerate(row):
            if ch in ("P", "c"):
                blossom.add((rx + dx, ry))
    out = outline_of(blossom)
    for (x, y) in out:
        if 0 <= x < FW and 0 <= y < FH:
            px[x, y] = ROSE_DEEP + (255,)
    for ry, row in enumerate(BLOSSOM_ROWS):
        for rx, ch in enumerate(row):
            x, y = rx + dx, ry
            if (x, y) in out:
                continue
            if 0 <= x < FW and 0 <= y < FH and ch == "P":
                px[x, y] = petal + (255,)
            elif 0 <= x < FW and 0 <= y < FH and ch == "c":
                px[x, y] = PEACH + (255,)
    return img


flower_pink = sheet([flower_frame(dx, PINK) for dx in (-1, 0, 1)], FW, FH)
flower_lav = sheet([flower_frame(dx, LAV) for dx in (-1, 0, 1)], FW, FH)
flower_pink.save(OUT / "px-flower-pink.png")
flower_lav.save(OUT / "px-flower-lav.png")
print("wrote px-cat.png, px-rabbit.png, px-flower-pink.png, px-flower-lav.png -> site/assets")
