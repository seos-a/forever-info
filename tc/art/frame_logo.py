"""The ForeverInfo logo for the 2008 frame (owner, 2026-12-07): the main logo's two words stacked ("Forever" over "Info")
on a dark iron crest with a gold edge, so it reads as one emblem over the top iron, as the old site's WoW logo did.
Run from the repo root:  py tc/art/frame_logo.py
Writes images/logo-frame.png and images/logo-frame-hallow.png (from logo-nobeta.png / logo-hallow-nobeta.png)."""
from PIL import Image, ImageDraw, ImageFilter, ImageChops

SPLIT = 636          # the column between "Forever" (ends 624) and "Info" (starts 648) in the 980px logo
PAD_X, TOP, TUCK = 40, 26, 34   # crest margin each side, above the words, and how far "Info" tucks up under "Forever"


def words(src):
    im = Image.open(src).convert('RGBA')
    a, b = im.crop((0, 0, SPLIT, im.height)), im.crop((SPLIT, 0, im.width, im.height))
    return a.crop(a.getbbox()), b.crop(b.getbbox())


def crest(w, h):
    """Shield outline: flat top with clipped corners, straight sides, a point at the bottom."""
    c, p = 34, int(h * .24)
    return [(c, 0), (w - c, 0), (w, c), (w, h - p), (w // 2, h), (0, h - p), (0, c)]


def build(src, out):
    fo, info = words(src)
    W = fo.width + 2 * PAD_X
    y_info = TOP + fo.height - TUCK
    H = y_info + info.height + 44
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))

    poly = crest(W - 1, H - 1)
    mask = Image.new('L', (W, H), 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
    # iron: the frame's own studded strip, tiled and darkened, over a dark gradient
    iron = Image.open('images/oldsite/ironframe-bg.jpg').convert('RGB')
    tile = Image.new('RGB', (W, H))
    for y in range(0, H, iron.height):
        for x in range(0, W, iron.width):
            tile.paste(iron, (x, y))
    grad = Image.new('RGB', (W, H))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = y / H
        gd.line([(0, y), (W, y)], fill=(int(34 - 20 * t), int(30 - 18 * t), int(40 - 22 * t)))
    body = Image.blend(grad, ImageChops.multiply(tile, Image.new('RGB', (W, H), (90, 86, 96))), .45)
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse((W * .08, H * .05, W * .92, H * .78), fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    # edges, as nested crests filled from the outside in: black, gold rim, dark bronze, black, then the body again with a
    # faint gold line just inside (the site's boxes' trim); eroded on a padded canvas so the edges stay whole
    def inset(k):
        m = Image.new('L', (W + 40, H + 40), 0); ImageDraw.Draw(m).polygon([(x + 20, y + 20) for x, y in poly], fill=255)
        if k: m = m.filter(ImageFilter.MinFilter(2 * k + 1))
        return m.crop((20, 20, W + 20, H + 20))
    for k, col in [(0, (0, 0, 0)), (2, (201, 162, 76)), (6, (122, 86, 24)), (8, (0, 0, 0))]:
        img.paste(Image.new('RGBA', (W, H), col + (255,)), (0, 0), inset(k))
    inner = inset(10); img.paste(body.convert('RGBA'), (0, 0), inner)
    img.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 110), Image.new('L', (W, H), 30),
                                             Image.new('L', (W, H), 150), ImageChops.multiply(glow, inner).point(lambda v: v * 6 // 10)]))
    trim = ImageChops.subtract(inner, inset(11)).point(lambda v: v * 45 // 100)
    img.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), 184), Image.new('L', (W, H), 145), Image.new('L', (W, H), 63), trim]))
    # the words
    img.alpha_composite(info, ((W - info.width) // 2, y_info))
    img.alpha_composite(fo, ((W - fo.width) // 2, TOP))
    img = img.resize((340, round(H * 340 / W)), Image.LANCZOS)   # shown 170px wide: 2x for sharp screens
    img.save(out, optimize=True)
    print(out, img.size)


build('images/logo-nobeta.png', 'images/logo-frame.png')
build('images/logo-hallow-nobeta.png', 'images/logo-frame-hallow.png')
