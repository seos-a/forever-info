"""The turning murloc head in sunglasses, like the box logo's (art/fav_shades.png): images/murloc-shades.webp.

The head: art/murloc_frames/f00.png .. f23.png, the 24 turntable frames of Wowhead's 3D viewer that art/murloc_logo.py
turned into the logo's pixel art (see its docstring), here cropped to the head (420 x 282, its CROP) and kept at full
resolution. Each frame is scaled to OUT_H px tall.

The shades are one rigid 3D model turned with the head, so they hold still on its face from frame to frame:
  - head space, in the logo art's units (art/murloc_logo.py drew the head 80 px tall; 1 unit = 282/80 source px):
    X across the head (the viewer's right in the front view), Y down, Z forward (the snout); the head turns 15 degrees
    a frame, snout to the viewer's left, about a vertical axis at screen x CX, so a point lands on screen at
    x = CX + X cos(t) - Z sin(t), and faces the viewer when its normal has X sin(t) + Z cos(t) > 0;
  - the eyes, fitted to their places measured by hand on every frame where they show (within about 1 unit): X = X0 +/- EX,
    Z = EZ, Y = EY;
  - a lens over each eye, turned BETA forward from the eye's sideways look (wraparound shades), the bridge between the
    lenses' nose edges over the snout, and an arm from each lens's outer edge back along the head toward the ear.
Which parts show: a lens in the frames where its eye (or the lens standing out in front of it) shows, the bridge while the
snout faces the viewer, an arm while its side of the head does (and only over the head). Drawn SS times over and scaled
down, for smooth edges. Run from tc/:  py art/murloc_shades.py"""
import math, glob
from PIL import Image, ImageDraw, ImageFilter

FR = 'art/murloc_frames'
OUT = '../images/murloc-shades.webp'   # WebP: about 470 KB, the PNG 2 MB
N = 24
OUT_H = 240                     # px; the page shows it 120 px tall, so it is sharp on 2x screens
ART_W, ART_H = 119, 80          # the frame in art units (as murloc_logo.py scaled it)
K = OUT_H / ART_H               # px per art unit
SS = 4                          # drawn this many times larger, then scaled down

CX, X0, EX, EZ, EY = 60, -3.5, 8.5, 30, 59     # turning axis, eyes (fitted)
BETA_NOSE, BETA_OUT = math.radians(55), math.radians(8)   # wraparound: the nose half turned well forward, the outer half barely
BETA = math.radians(35)         # the lens's middle (its normal, for which way it faces)
OUTWARD = 1.6                   # lenses stand this far out from the eye
BACK = 1.0                      # and sit this far back of it along the head, so the side view's lens covers the whole eye
# a lens in its own plane: a along it toward the nose, b down; the "deal with it" shape, flat top, the lower corner
# toward the outside rounded off
LENS = [(-8.5, -5.2), (0, -5.2), (8.5, -5.2), (8.5, -1.5), (7.6, 2.4), (5.2, 5.0), (0, 5.4), (-1.0, 5.4), (-5.6, 4.6), (-8.0, 2.0), (-8.5, -1.0)]
ARM_BACK = -14                  # the arms reach back to this Z
# where each lens shows over its eye; in FAR frames the far lens also peeks out past the snout (owner's mockup, Dec 7,
# 2026): there it is drawn flat, just past the near lens's nose edge with the bridge between, narrower the further the
# head is turned from the front (the 3D model would put it almost on top of the near lens)
LENS_FRAMES = {1: [23, 0, 1, 2, 3, 4, 5, 6, 7, 8], -1: [16, 17, 18, 19, 20, 21, 22, 23, 0, 1]}
FAR = {19: -1, 20: -1, 21: -1, 22: -1, 2: 1, 3: 1, 4: 1, 5: 1}   # frame: the near lens's side
EYE_FRAMES = LENS_FRAMES   # arms only with these
BLACK, RIM = (6, 6, 8, 255), (58, 62, 72, 255)

def proj(p, t):
    X, Y, Z = p
    return ((CX + X * math.cos(t) - Z * math.sin(t)) * K * SS, Y * K * SS)

def facing(n, t):
    return n[0] * math.sin(t) + n[2] * math.cos(t)

def lens_geo(side):
    """centre, nose-ward tangent u and normal n of the lens on side +1 (A, the viewer's right in the front view) or -1"""
    n = (side * math.cos(BETA), 0, math.sin(BETA))
    u = (-side * math.sin(BETA), 0, math.cos(BETA))
    c = (X0 + side * EX + n[0] * OUTWARD - u[0] * BACK, EY, EZ + n[2] * OUTWARD - u[2] * BACK)
    return c, u, n

def at(c, u, a, b, side=None):
    """a point of the lens: a along it (nose-ward), b down; the lens bends at its middle, so each half has its own tangent"""
    if side is not None:
        be = BETA_NOSE if a >= 0 else BETA_OUT
        u = (-side * math.sin(be), 0, math.cos(be))
    return (c[0] + u[0] * a, c[1] + b, c[2] + u[2] * a)

frames = sorted(glob.glob(FR + '/f*.png')); assert len(frames) == N, len(frames)
FW = round(ART_W * K)
sheet = Image.new('RGBA', (FW * N, OUT_H), (0, 0, 0, 0))
for k, f in enumerate(frames):
    t = math.radians(15 * k)
    head = Image.open(f).convert('RGBA').resize((FW * SS, OUT_H * SS), Image.LANCZOS)
    arms = Image.new('RGBA', head.size, (0, 0, 0, 0)); da = ImageDraw.Draw(arms)
    glass = Image.new('RGBA', head.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(glass)
    W = lambda units: max(1, round(units * K * SS))
    parts = []                   # (depth, draw function) drawn far to near
    nose = {}
    for side in (1, -1):
        c, u, n = lens_geo(side)
        nose[side] = at(c, u, 8.5, -4.4, side)
        # the arm: from the lens's outer top corner straight back along the head, a little downhill to the ear
        if k in EYE_FRAMES[side] and facing((side, 0, 0), t) > 0.1:
            p0, p1 = at(c, u, -8.0, -4.2, side), (c[0] + side * 3, EY - 2.2, ARM_BACK)
            da.line([proj(p0, t), proj(p1, t)], fill=BLACK, width=W(1.7))
        if k in LENS_FRAMES[side]:
            fa = facing(n, t)
            def draw_lens(c=c, u=u, fa=fa, side=side):
                pts = [proj(at(c, u, a, b, side), t) for a, b in LENS[:3]] + [proj(at(c, u, a, b, side), t) for a, b in LENS[3:]]
                dg.polygon(pts, fill=BLACK)
                # the frame's top bar, a touch thicker, and a faint rim of light along it
                top = [proj(at(c, u, a, -5.2, side), t) for a in (-8.5, 0, 8.5)]
                dg.line(top, fill=BLACK, width=W(1.6))
                dg.line([(x, y + W(0.9)) for x, y in top], fill=RIM, width=W(0.35))
                if fa > 0.25:   # the glint: two short white strokes, as on the box logo
                    for (a0, b0, a1, b1, w) in ((-5.6, -2.6, -3.6, -0.6, 0.9), (-2.8, -2.6, -2.0, -1.8, 0.7)):
                        dg.line([proj(at(c, u, a0, b0, side), t), proj(at(c, u, a1, b1, side), t)], fill=(255, 255, 255, 235), width=W(w))
            parts.append((facing(c, t), draw_lens))
    if k in FAR:   # the far lens past the snout, and the bridge to it
        side = FAR[k]; c, u, n = lens_geo(side)
        x0, y0 = proj(at(c, u, 8.5, -5.2, side), t)             # the near lens's nose edge, top
        d = 1 if proj(at(c, u, 8.5, 0, side), t)[0] > proj(at(c, u, -8.5, 0, side), t)[0] else -1   # toward the snout
        cf = abs(math.cos(t)); wf = 17 * 0.8 * (cf - 0.12) * K * SS; gap = (3.2 + 1.2 * cf) * K * SS
        def draw_far(x0=x0, y0=y0, d=d, wf=wf, gap=gap, cf=cf):
            xa = lambda a: x0 + d * (gap + (8.5 - a) / 17 * wf)
            yb = lambda b: y0 + (b + 5.2) * K * SS
            dg.polygon([(xa(a), yb(b)) for a, b in LENS], fill=BLACK)
            dg.line([(x0, y0), (xa(8.5), y0)], fill=BLACK, width=W(1.6))
            dg.line([(xa(8.5), y0), (xa(-8.5), y0)], fill=BLACK, width=W(1.6))
            if cf > 0.6:
                for (a0, b0, a1, b1, w) in ((-5.6, -2.6, -3.6, -0.6, 0.9), (-2.8, -2.6, -2.0, -1.8, 0.7)):
                    dg.line([(xa(-a0), yb(b0)), (xa(-a1), yb(b1))], fill=(255, 255, 255, 235), width=W(w * .8))
        parts.append((99, draw_far))
    # the bridge over the snout, between the nose edges, arched a little up, while both lenses face the viewer
    elif math.cos(t) > 0.1:
        a, b = nose[1], nose[-1]
        mid = ((a[0] + b[0]) / 2, EY - 5.0, max(a[2], b[2]) + 1.0)
        def draw_bridge():
            pts = [proj(p, t) for p in (b, mid, a)]
            dg.line(pts, fill=BLACK, width=W(1.6), joint='curve')
        parts.append((facing(mid, t), draw_bridge))
    for _, fn in sorted(parts, key=lambda q: q[0]):
        fn()
    # the arms lie along the head, so only over it; the lenses and bridge stand out in front
    mask = head.getchannel('A').point(lambda v: 255 if v > 128 else 0).filter(ImageFilter.MinFilter(2 * SS + 1))
    arms.putalpha(Image.composite(arms.getchannel('A'), Image.new('L', arms.size, 0), mask))
    head.alpha_composite(arms); head.alpha_composite(glass)
    sheet.paste(head.resize((FW, OUT_H), Image.LANCZOS), (k * FW, 0))

sheet.save(OUT, 'WEBP', quality=80, alpha_quality=90, method=6)
print(OUT, sheet.size)
