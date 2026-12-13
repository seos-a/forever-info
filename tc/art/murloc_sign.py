"""The two murlocs holding the logo sign over the sidebar's Classes box (website only; owner's design, Dec 13, 2026).
Run from the repo root:  py tc/art/murloc_sign.py   It writes:
  images/models/murloc_sign_l.png / _r.png (Alliance / Horde: Wowhead's 441 and 983) and _l_hw.png / _r_hw.png
    (Hallow's End: 540 and 1005, unarmed): each murloc cut across its middle and its top lifted (not stretched), the
    gap left hidden behind the sign; feet and hands stay where they were
  images/logo-sign.png / logo-hallow-sign.png: the logos on a taller canvas so their letters (rows 16-153), not their
    sparkles, are centred when the picture is
  images/sign-plank.svg: the cartoon plank (tc/art/murloc_sign/plank.svg: hand-drawn outline, chipped corner, grain,
    the logo's purple as a flat shadow down and to the left)
  images/models/murloc_sign_thumbs.png / _hw.png: the claw tips over the sign's bottom edge, painted by hand by the
    owner on a 2x render of the page (tc/art/murloc_sign/owner_thumbs*.png over base*.png): the pixels changed are
    cut out as they are, and the CSS that places them is printed (paste it into template2.html's frame block)"""
from PIL import Image, ImageChops, ImageFilter
import shutil
M = 'images/models/'
# cut row and lift (px of the 300 x 300 thumbnail): the smaller blue murloc lifts more so its grin clears the sign
for src, out, cut, lift in [('441', 'l', 225, 36), ('983', 'r', 210, 58), ('540', 'l_hw', 225, 36), ('1005', 'r_hw', 210, 58)]:
    m = Image.open(f'{M}{src}.png').convert('RGBA')
    o = Image.new('RGBA', (300, 300 + lift), (0, 0, 0, 0))
    o.paste(m.crop((0, 0, 300, cut)), (0, 0)); o.paste(m.crop((0, cut, 300, 300)), (0, cut + lift))
    o.save(f'{M}murloc_sign_{out}.png', optimize=True)
for src, out in [('logo-bang', 'logo-sign'), ('logo-hallow-bang', 'logo-hallow-sign')]:
    m = Image.open(f'images/{src}.png').convert('RGBA')
    o = Image.new('RGBA', (m.width, m.height + 60), (0, 0, 0, 0)); o.paste(m, (0, 60)); o.save(f'images/{out}.png', optimize=True)
shutil.copy('tc/art/murloc_sign/plank.svg', 'images/sign-plank.svg')
# the owner's renders: 2x, cropped at (620, 60) from a 1850px-wide window whose Classes box (.side .sgrp) started at
# x 338.23, y 148.79 CSS px (found by matching the placed patch against the owner's pixels); the frame's zoom is .684,
# so CSS px / .684 = the template's px
X0, Y0, GX, GY, Z = 620, 60, 338.23, 148.79, .684
for base, own, out in [('base', 'owner_thumbs', ''), ('base_hallow', 'owner_thumbs_hallow', '_hw')]:
    a = Image.open(f'tc/art/murloc_sign/{own}.png').convert('RGBA'); b = Image.open(f'tc/art/murloc_sign/{base}.png').convert('RGBA')
    d = ImageChops.difference(a.convert('RGB'), b.convert('RGB')).convert('L').point(lambda v: 255 if v > 24 else 0)
    d = d.filter(ImageFilter.MaxFilter(3))   # the edge pixels round each stroke too
    # what the owner painted: the claw tips over the sign's shadow and the bit of claw bridging the gap down to the real
    # claw; below the shadow only claw-coloured pixels (the dark background copied too showed as dark edges wherever the
    # page lands a pixel off the render)
    bp = b.load(); ap = a.load(); dp = d.load()
    def purple(c): return 70 < c[0] < 140 and c[1] < 50 and c[2] > 100
    for x in range(d.width):
        low = max((y for y in range(d.height) if purple(bp[x, y])), default=-1)   # the shadow's bottom in this column
        for y in range(low + 1, d.height):
            if dp[x, y] and sum(ap[x, y][:3]) < 200: dp[x, y] = 0
    x0, y0, x1, y1 = d.getbbox()
    p = a.copy(); p.putalpha(d); p = p.crop((x0, y0, x1, y1)); p.save(f'{M}murloc_sign_thumbs{out}.png', optimize=True)
    left = ((X0 + x0) / 2 - GX) / Z; width = (x1 - x0) / 2 / Z; above = (GY - (Y0 + y1) / 2) / Z
    print(f'thumbs{out}: left:{left:.1f}px;width:{width:.1f}px;margin-bottom:{above:.1f}px')
