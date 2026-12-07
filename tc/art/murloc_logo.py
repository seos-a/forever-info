"""The home page logo with a turning murloc head: "Forever <head> Info.io".

Writes
  art/banner_title_io.png   the still logo: "Forever", a transparent gap for the head, "Info.io" (the ".io" drawn with
                            banner2.py's own letter(), the corner sparkle moved past it); 14 px of headroom on top,
                            since the crest rises above the letters
  images/murloc-head.png    the head's 24 turning frames side by side (a sprite strip; the page steps through it)
and prints the numbers template2.html's .site-banner rules use. Then make the Hallow's End copy:
  HALLOW_SRC=art/banner_title_io.png HALLOW_OUT=art/banner_hallow_io.png HALLOW_BAT3=1310,30 py art/hallow_logo.py
and copy both to images/logo-io.png / images/logo-hallow-io.png.

The frames: Wowhead's 3D viewer (wow.zamimg.com/modelviewer/classic, display 441, the Murloc Forager), run inside a
wowhead.com page (its files refuse other sites), idle animation frozen, camera turned 15 degrees at a time from the
front, each frame read off the WebGL canvas as a 512 x 512 transparent PNG (f00.png .. f23.png). Like Blizzard's 2006
worldofwarcraft.com logo, whose globe was a 24-frame GIF set into a still logo.
Run from tc/:  py art/murloc_logo.py <frames dir>"""
import sys, glob, os, random
from PIL import Image, ImageDraw

FR = sys.argv[1]
CROP = (46, 20, 466, 302)   # head and crest, centred on the turning axis (x 256 of 512); wide enough for the side view
ART_H = 80                  # head height in art pixels; the logo's art is drawn at 1x and doubled
COLORS = 28                 # one palette for every frame, so nothing flickers
SPLIT, GAP = 635, -45       # "Forever" ends before x 635 of banner_title_nobeta.png; the words overlap the head's box by
                            # 45 px either side: the front view stays clear of them, the side view's snout and crest go
                            # behind the "r" and the "I" (the page draws the head behind the still logo)
TOP = 14                    # headroom above the letters for the crest
BASE = 162                  # the head's bottom edge, level with the letters' shadow

# ---- the head ----
frames = [Image.open(f).convert('RGBA').crop(CROP) for f in sorted(glob.glob(FR + '/f*.png'))]
assert len(frames) == 24, len(frames)
aw = round(frames[0].width * ART_H / frames[0].height)
small = []
for im in frames:
    s = im.resize((aw, ART_H), Image.LANCZOS)
    s.putalpha(s.getchannel('A').point(lambda v: 255 if v > 100 else 0))   # hard edges, as the letters
    small.append(s)
strip = Image.new('RGB', (aw * 24, ART_H))
for i, s in enumerate(small): strip.paste(s.convert('RGB'), (i * aw, 0))
pal = strip.quantize(COLORS, method=Image.MEDIANCUT)
sheet = Image.new('RGBA', (aw * 2 * 24, ART_H * 2))
for i, s in enumerate(small):
    q = s.convert('RGB').quantize(palette=pal, dither=Image.Dither.NONE).convert('RGBA'); q.putalpha(s.getchannel('A'))
    sheet.paste(q.resize((aw * 2, ART_H * 2), Image.NEAREST), (i * aw * 2, 0))
sheet.save('../images/murloc-head.png', optimize=True)
FW, FH = aw * 2, ART_H * 2

# ---- ".io" after "Info", with banner2.py's letter() ----
code = open('art/banner2.py', encoding='utf-8').read().split('x=18; y0=14')[0]
g = {'__file__': os.path.abspath('art/banner2.py')}
exec(code, g)
letter = g['letter']
logo = Image.open('art/banner_title_nobeta.png').convert('RGBA')
info = logo.crop((SPLIT, 0, logo.width, logo.height))
ImageDraw.Draw(info).rectangle((280, 172, 320, 214), fill=(0, 0, 0, 0))    # the corner sparkle, moved past ".io" below

def ink(im):   # the letter's fill and outline, not its purple shadow
    a = Image.new('L', im.size, 0); px = im.load(); pa = a.load()
    for y in range(im.height):
        for x in range(im.width):
            r, gg, b, al = px[x, y]
            if al > 128 and (r, gg, b) not in ((110, 20, 140), (55, 10, 70)): pa[x, y] = 255
    return a.getbbox()

ob = ink(info.crop((250, 40, 345, 172))); ob = (ob[0] + 250, ob[3] + 40)   # the existing "o": left, bottom
rnd = random.Random(11)
ref = letter('o', 56, 0); rb = ink(ref)
ox, oy = ob[0] / 2 - rb[0], ob[1] / 2 - rb[3]
x = ox + ref.width - 33
parts = []
for ch in '.io':
    L = letter(ch, 56, rnd.uniform(-5, 5)); lb = ink(L)
    if ch == '.':
        parts.append((L, x + 1, oy + rb[3] - lb[3])); x += L.width - 33 - 5
    else:
        yy = oy + rb[3] - lb[3] + (0 if ch == 'i' else rnd.randint(-2, 2))
        parts.append((L, x, yy)); x += L.width - 33 + rnd.randint(-2, 2)
iw = max(int((px + L.width) * 2) for L, px, _ in parts) + 30
io = Image.new('RGBA', (iw, info.height), (0, 0, 0, 0)); io.alpha_composite(info)
for L, px, py in parts:
    io.alpha_composite(L.resize((L.width * 2, L.height * 2), Image.NEAREST), (int(px) * 2, int(py) * 2))
sp = Image.new('RGBA', (20, 20), (0, 0, 0, 0)); d = ImageDraw.Draw(sp); d.fontmode = '1'   # banner2.py's sparkle
c, r, w = 10, 6, (255, 255, 255, 255)
d.line([(c - r, c), (c + r, c)], fill=w, width=2); d.line([(c, c - r), (c, c + r)], fill=w, width=2)
d.line([(c - r // 2, c - r // 2), (c + r // 2, c + r // 2)], fill=w, width=1); d.line([(c - r // 2, c + r // 2), (c + r // 2, c - r // 2)], fill=w, width=1)
io.alpha_composite(sp.resize((40, 40), Image.NEAREST), (int(x * 2) - 20, 176))
io = io.crop((0, 0, io.getbbox()[2] + 4, io.height))

# ---- the still logo ----
HX = SPLIT + GAP
W, H = HX + FW + GAP + io.width, TOP + logo.height
out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
out.alpha_composite(logo.crop((0, 0, SPLIT, logo.height)), (0, TOP))
out.alpha_composite(io, (HX + FW + GAP, TOP))
out.save('art/banner_title_io.png', optimize=True)
HY = TOP + BASE - FH
# where the letters are centred (their ink, sparkles left out), for the banner's translateX and the tagline
a = out.getchannel('A'); cols = [x for x in range(W) if a.crop((x, TOP + 20, x + 1, TOP + 165)).getbbox()]
mid = (cols[0] + cols[-1]) / 2 / W
print(f'logo {W}x{H}  head {FW}x{FH} at ({HX},{HY})  sheet {sheet.size} {os.path.getsize("../images/murloc-head.png")} bytes')
print(f'css: left {HX/W*100:.3f}%  top {HY/H*100:.3f}%  width {FW/W*100:.3f}%  height {FH/H*100:.3f}%  letters centred at {mid*100:.1f}%')
