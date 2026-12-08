"""The home page logo, "Forever Info!" (Dec 7, 2026: the turning murloc head moved down to the page's bottom).

Writes art/banner_title_bang.png: both words and the "!" redrawn with banner2.py's own letters at the letter spacing
art/murloc_logo.py gives "Forever <head> Info.io" (its glyphs() and word(), reused as they are), with banner2.py's
sparkles; the image is padded so the letters' centre is its centre (the page centres the image and its tagline).
Then the Hallow's End copy:
  HALLOW_SRC=art/banner_title_bang.png HALLOW_OUT=art/banner_hallow_bang.png HALLOW_BAT3=<x,y printed below> py art/hallow_logo.py
and copy both to images/logo-bang.png / images/logo-hallow-bang.png.
Run from tc/:  py art/logo_bang.py"""
import os, random
from PIL import Image, ImageFont

# murloc_logo.py's letters, word() and sparkle(), without its head (which needs the model viewer's frames)
src = open('art/murloc_logo.py', encoding='utf-8').read()
src = src[src.index('# ---- the words'):src.index('# ---- the still logo ----')]
g = {'__file__': os.path.abspath('art/murloc_logo.py'), 'Image': Image, 'random': random, 'os': os}
from PIL import ImageDraw; g['ImageDraw'] = ImageDraw
exec(src, g)
G, word, sparkle, letter, META, DY = g['G'], g['word'], g['sparkle'], g['letter'], g['META'], g['DY']

TOP = 14    # headroom, as murloc_logo.py has, so the sparkles over the letters fit and the page's tagline rule (82.2% down) holds
GAP = 46    # px (2x) of clear space between the words' ink, about banner_title_nobeta.png's
PAD = 40

# "Info!": "Info" as drawn, then "!" on its baseline (the letters' own font, a little taller, tilted a touch)
info = list(G[7:11])
L = letter('!', 60, 4)
f2 = ImageFont.truetype(META, 60); a2, _ = f2.getmetrics()
ref = G[8]   # "n": put the "!"'s foot level with it
fn = ImageFont.truetype(META, 56); an, _ = fn.getmetrics()
yy = ref[2] + (an - fn.getbbox('n')[1]) - (a2 - f2.getbbox('!')[1]) + 2
info.append(('!', L, yy, L.width - 33))

fe, fb, fpl = word(G[:7]); io, ib, ipl = word(info)
fw, iw = fb[2] - fb[0], ib[2] - ib[0]
FX = PAD - fb[0]
IX = PAD + fw + GAP - ib[0]
W, H = PAD + fw + GAP + iw + PAD, TOP + 215
out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
out.alpha_composite(fe, (FX, TOP + DY)); out.alpha_composite(io, (IX, TOP + DY))
f0 = FX - 2 * fpl[0][1] - 36
def put(s_, x, y): out.alpha_composite(s_, (x, max(-2, y)))   # a sparkle whole: its ink starts 4 px into its image
for (sx, sy, r) in [(24, 14, 7), (205, 8, 5), (40, 88, 4)]:
    s_, c_ = sparkle(r); put(s_, f0 + sx * 2 - c_, TOP + DY + sy * 2 - c_)
Lo, pxo = ipl[3][0], ipl[3][1]   # over "Info"'s "o"
s_, c_ = sparkle(6); put(s_, IX + (pxo + Lo.width // 2 - 10) * 2 - c_, TOP + DY + 4 * 2 - c_ + 4)
s_, c_ = sparkle(6); put(s_, IX + ib[2] + 4 - c_, TOP + DY + 96 * 2 - c_)
bb = out.getbbox()
m = max(0, 2 - bb[0], bb[2] - (W - 2))
if m:
    big = Image.new('RGBA', (W + 2 * m, H), (0, 0, 0, 0)); big.alpha_composite(out, (m, 0)); out = big; W += 2 * m
# the letters' centre (their ink, the sparkles left out) the image's centre
a = out.getchannel('A'); cols = [x for x in range(W) if a.crop((x, TOP + 40, x + 1, TOP + 150)).getbbox()]
d = round(W - cols[0] - cols[-1])   # > 0: add d px on the left
big = Image.new('RGBA', (W + abs(d), H), (0, 0, 0, 0)); big.alpha_composite(out, (max(d, 0), 0)); out = big; W += abs(d); IX += max(d, 0)
out.save('art/banner_title_bang.png', optimize=True)
a = out.getchannel('A'); cols = [x for x in range(W) if a.crop((x, TOP + 40, x + 1, TOP + 150)).getbbox()]
print(f'logo {W}x{H}, letters centred at {(cols[0] + cols[-1]) / 2 / W * 100:.1f}%')
print(f'HALLOW_BAT3={IX + (ipl[1][1] + ipl[1][0].width // 2) * 2},{TOP + DY + 30}')   # over "Info"'s "n"
