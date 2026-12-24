"""The home page logo with a turning murloc head: "Forever <head> Info.io".

Writes
  art/banner_title_io.png   the still logo: "Forever", a transparent gap for the head, "Info.io", all redrawn with
                            banner2.py's own letters (its loop replayed, so they are the letters it drew) a little
                            further apart, and its sparkles; 14 px of headroom on top, since the crest rises above
  images/murloc-head.png    the head's 24 turning frames side by side (a sprite strip; the page steps through it)
and prints the numbers template2.html's .site-banner rules use. Then make the Hallow's End copy:
  HALLOW_SRC=art/banner_title_io.png HALLOW_OUT=art/banner_hallow_io.png HALLOW_BAT3=1390,34 py art/hallow_logo.py
(the site stopped showing this logo; both stay here only, not in images/).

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

# ---- the words: banner2.py's own letters, replayed (seed 7, so every letter is the one it drew), with ".io" added ----
code = open('art/banner2.py', encoding='utf-8').read().split('x=18; y0=14')[0]
g = {'__file__': os.path.abspath('art/banner2.py')}
exec(code, g)
letter, META, ImageFont = g['letter'], g['META'], g['ImageFont']

def glyphs():
    """banner2.py's loop for "Forever Info" unchanged (letter, y, advance at 1x), then ".io" on "Info"'s baseline"""
    random.seed(7)
    y0 = 14; text = "Forever Info"; sp = text.index(' ')
    fn = ImageFont.truetype(META, 56); _a, _d = fn.getmetrics()
    base = y0 + (64 - 56) // 2 + 14 + (_a - fn.getbbox('n')[1])
    out = []; x = 18; xs = {}
    for i, ch in enumerate(text):
        if ch == ' ': x += 14; continue
        if i < sp:
            size = random.choice([52, 56, 58]) if ch not in 'FI' else 68
            L = letter(ch, size, random.uniform(-9, 9))
            yy = y0 + random.randint(-4, 4) + (64 - size) // 2 + (0 if ch not in 'FI' else -4)
        else:
            size = 68 if ch == 'I' else 56
            L = letter(ch, size, random.uniform(-5, 5))
            f2 = ImageFont.truetype(META, size); a2, _ = f2.getmetrics()
            yy = int(base - (a2 - f2.getbbox(ch)[1]) - 14) + random.randint(-3, 3)
        adv = L.width - 33 + random.randint(-2, 2)
        xs.setdefault(ch if i >= sp else 'F' + ch, x)
        out.append((ch, L, yy, adv)); x += adv
    rnd = random.Random(11)
    for ch in '.io':
        L = letter(ch, 56, rnd.uniform(-5, 5))
        f2 = ImageFont.truetype(META, 56); a2, _ = f2.getmetrics()
        yy = int(base - (a2 - f2.getbbox(ch)[1]) - 14) + (rnd.randint(-2, 2) if ch == 'o' else 0)
        out.append((ch, L, yy, L.width - 33 + rnd.randint(-2, 2) - (5 if ch == '.' else 0)))
    return out, xs

G, XS = glyphs()
SPACE = 5   # extra px (1x) between letters, the same in both words, so their letters stand apart alike (owner, Dec 7, 2026)

def word(gl):
    """a word at 1x, SPACE between its letters, doubled; returns it and its ink box (2x, y from banner2.py's canvas top)"""
    x = 0; pl = []
    for k, (ch, L, yy, adv) in enumerate(gl):
        pl.append((L, x, yy)); x += adv + (SPACE if k + 1 < len(gl) else 0)
    w = max(px + L.width for L, px, _ in pl); h = max(py + L.height for L, _, py in pl) + 4
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for L, px, py in pl: im.alpha_composite(L, (px, py))
    im = im.resize((w * 2, h * 2), Image.NEAREST)
    return im, im.getchannel('A').getbbox(), pl

def sparkle(r):   # banner2.py's sparkle, drawn at 1x and doubled; returns it and its centre
    n = 2 * r + 4; im = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.fontmode = '1'; c = n // 2
    w = (255, 255, 255, 255)
    d.line([(c - r, c), (c + r, c)], fill=w, width=2); d.line([(c, c - r), (c, c + r)], fill=w, width=2)
    d.line([(c - r // 2, c - r // 2), (c + r // 2, c + r // 2)], fill=w, width=1); d.line([(c - r // 2, c + r // 2), (c + r // 2, c - r // 2)], fill=w, width=1)
    return im.resize((n * 2, n * 2), Image.NEAREST), c * 2

fe, fb, fpl = word(G[:7]); io, ib, ipl = word(G[7:])
# vertically: the letters where banner_title_nobeta.png has them (its "F" ink starts 14 px down), so the head's BASE holds
old = Image.open('art/banner_title_nobeta.png').convert('RGBA').crop((4, 0, 148, 215))
DY = old.getchannel('A').getbbox()[1] - fe.crop((0, 0, 150, fe.height)).getchannel('A').getbbox()[1]

# ---- the still logo ----
# the head GAPI px (2x) from each word's ink: the front view clear of the letters, the side view's snout and crest behind
# them (the page draws the head behind the still logo). "Info.io" is the shorter word, so the head sits a little right of
# the letters' centre; the image is padded so the letters' centre is its centre (the page centres the image and tagline)
GAPI = 84
fw, iw = fb[2] - fb[0], ib[2] - ib[0]
PAD = 40
FX = PAD - fb[0]                                     # "Forever"'s box left
hc = PAD + fw + GAPI                                 # the head's centre
IX = round(hc + GAPI - ib[0])                        # "Info.io"'s box left
W, H = round(hc + GAPI + iw + PAD), TOP + 215
HX = round(hc - FW / 2)
out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
out.alpha_composite(fe, (FX, TOP + DY)); out.alpha_composite(io, (IX, TOP + DY))
# banner2.py's sparkles: three about "Forever", one over "Info"'s "o", one past the end, lower down
f0 = FX - 2 * fpl[0][1] - 36                         # banner2.py's canvas x 0 (its "F" was at x 18), in this image
for (sx, sy, r) in [(24, 14, 7), (205, 8, 5), (40, 88, 4)]:
    s_, c_ = sparkle(r); out.alpha_composite(s_, (f0 + sx * 2 - c_, TOP + DY + sy * 2 - c_))
_, Lo, pxo, _ = (None,) + ipl[3]
s_, c_ = sparkle(6); out.alpha_composite(s_, (IX + (pxo + Lo.width - 6) * 2 - c_, TOP + DY + 4 * 2 - c_ + 4))
s_, c_ = sparkle(6); out.alpha_composite(s_, (IX + ib[2] + 4 - c_, TOP + DY + 96 * 2 - c_))
bb = out.getbbox()
if bb[0] < 2 or bb[2] > W - 2:                        # keep the sparkles inside, and the letters centred
    m = max(0, 2 - bb[0], bb[2] - (W - 2))
    big = Image.new('RGBA', (W + 2 * m, H), (0, 0, 0, 0)); big.alpha_composite(out, (m, 0)); out = big
    HX += m; W += 2 * m
out.save('art/banner_title_io.png', optimize=True)
HY = TOP + BASE - FH
a = out.getchannel('A'); cols = [x for x in range(W) if a.crop((x, TOP + 20, x + 1, TOP + 165)).getbbox()]
mid = (cols[0] + cols[-1]) / 2 / W
print(f'"Forever" {fw} px, "Info.io" {iw} px, letter spacing +{SPACE}, head {GAPI} px from each word')
print(f'logo {W}x{H}  head {FW}x{FH} at ({HX},{HY})  sheet {sheet.size} {os.path.getsize("../images/murloc-head.png")} bytes')
print(f'css: left {HX/W*100:.3f}%  top {HY/H*100:.3f}%  width {FW/W*100:.3f}%  height {FH/H*100:.3f}%  letters centred at {mid*100:.1f}%')
