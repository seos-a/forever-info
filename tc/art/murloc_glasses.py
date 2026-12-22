"""Sunglasses for the two murlocs on the Classes box (owner, 2026-12-21), like the home page's turning head
(images/murloc-shades.webp): drawn on Wowhead's 300 x 300 model thumbnails, the Alliance / Horde pair (441, 983) and the
unarmed Hallow's End pair (540, 1005; their armed copies, murloc_spear.png / murloc_scimitar.png from
murloc_weapons.py, are no longer shown). 983 and 1005 are shown mirrored, which these symmetric shades don't mind.
The eyes, measured by hand, sit at about the same place in all four. Run from the repo root:  py tc/art/murloc_glasses.py"""
from PIL import Image, ImageDraw

SS = 4
SRC = {'441': (0, 0), '983': (0, 1), '540': (0, 0), '1005': (1, 0)}   # small per-image nudge (dx, dy) in thumbnail px
L_EYE, R_EYE = (129, 128), (167, 128)
K = 1.25   # the lenses this much larger than the eyes, so they read at the sidebar's size (the murlocs drawn about 80px wide)


def P(x, y):
    return (x * SS, y * SS)


def lens(cx, cy, side):
    """A wraparound lens: wide at the top, its top edge dipping toward the nose (the murloc's frown), rounded below."""
    s = side   # -1 left lens, +1 right lens; inner is the nose side
    inner, outer = cx - s * 11, cx + s * 12
    top_in, top_out = cy - 6, cy - 10
    pts = [(inner, top_in), (outer, top_out), (outer + s * 1, cy - 1), (outer - s * 3, cy + 7),
           (cx, cy + 9), (inner + s * 2, cy + 6), (inner - s * 0.5, cy)]
    return [(cx + (x - cx) * K, cy + (y - cy) * K) for x, y in pts]


def draw(src, out, nudge):
    im = Image.open(src).convert('RGBA')
    L = Image.new('RGBA', (300 * SS, 300 * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    dx, dy = nudge
    (lx, ly), (rx, ry) = (L_EYE[0] + dx, L_EYE[1] + dy), (R_EYE[0] + dx, R_EYE[1] + dy)
    # arms back toward the ears, then the bridge over the snout
    d.line([P(lx - 14, ly - 10), P(lx - 24, ly - 12)], fill=(12, 12, 14, 255), width=3 * SS)
    d.line([P(rx + 14, ry - 10), P(rx + 24, ry - 12)], fill=(12, 12, 14, 255), width=3 * SS)
    d.line([P(lx + 12, ly - 6), P((lx + rx) / 2, ly - 8), P(rx - 12, ry - 6)], fill=(12, 12, 14, 255), width=3 * SS, joint='curve')
    for (cx, cy), s in (((lx, ly), -1), ((rx, ry), 1)):
        pts = lens(cx, cy, s)
        d.polygon([P(*q) for q in pts], fill=(14, 14, 18, 255), outline=(48, 48, 56, 255), width=SS)
        # a glint across the upper outer part
        gx = cx + s * 4
        d.line([P(gx - 4, cy - 4), P(gx + 3, cy - 6)] if s > 0 else [P(gx - 3, cy - 6), P(gx + 4, cy - 4)],
               fill=(235, 240, 255, 230), width=2 * SS)
        d.line([P(cx - s * 5, cy + 3), P(cx - s * 2, cy + 2)], fill=(150, 160, 190, 180), width=SS)
    L = L.resize((300, 300), Image.LANCZOS)
    im.alpha_composite(L)
    im.save(out, optimize=True)


for k, n in SRC.items():
    draw(f'images/models/{k}.png', f'images/models/murloc_{k}_shades.png', n)
