"""The turning murloc head with sunglasses, like the box logo's (art/fav_shades.png): images/murloc-shades.png.

Reads images/murloc-head.png (24 frames of 2px-block pixel art, made by art/murloc_logo.py) and draws black wraparound
shades on each frame at art scale (1 art px = 2 image px):
  - a lens over each eye the viewer can see, centred on the eye (EYES: measured by hand off each frame, art px);
  - the lenses turned 45 degrees forward from the eye's sideways look, so in the front view both show and in the side
    view one shows nearly flat on; each is as wide as it looks at that angle;
  - a bar across the lens tops and the bridge between the two lenses when both show;
  - the arm from each lens's back edge toward the ear, as long as it looks at that angle, drawn on the head only.
The head turns 15 degrees a frame, its snout to the viewer's left as the frames go on (frame 0 is the front view).
Run from tc/:  py art/murloc_shades.py"""
import math
from PIL import Image, ImageDraw

SRC, OUT = '../images/murloc-head.png', '../images/murloc-shades.png'
N = 24
BETA = math.radians(45)      # the lenses turned this far forward from the eye's sideways look
LW, LH = 16, 11              # a lens seen flat on, art px
ARM = 24                     # an arm's length seen side on
LIFT = 0                     # lens centre this far above the eye's centre

# eye centres (art px, x from the frame's left, y from its top); A is the eye on the viewer's right in the front view
# (the side the head turns toward the viewer), B the other; None where it is out of sight
A = {23: (71, 58), 0: (65, 58), 1: (57.5, 60), 2: (48, 59), 3: (41, 60), 4: (35, 60), 5: (32, 60), 6: (30, 60),
     7: (30.5, 60), 8: (33, 60)}
B = {16: (88, 60), 17: (90, 59), 18: (89.5, 59), 19: (86, 59), 20: (81, 59), 21: (75, 58), 22: (65, 59), 23: (57, 59),
     0: (48, 57), 1: (41, 58)}

sheet = Image.open(SRC).convert('RGBA')
FW, FH = sheet.width // N, sheet.height
aw, ah = FW // 2, FH // 2
small = sheet.resize((aw * N, ah), Image.NEAREST)
out = Image.new('RGBA', (aw * N, ah), (0, 0, 0, 0))
BLACK, GLINT, RIM = (8, 8, 10, 255), (255, 255, 255, 255), (70, 70, 80, 255)

def lens(d, cx, cy, w, front):
    """a lens w wide (art px) centred at cx, cy; front: -1 if its nose edge is on the left, 1 if on the right"""
    x0, x1 = round(cx - w / 2), round(cx + w / 2) - 1
    y0, y1 = round(cy - LH / 2), round(cy + LH / 2) - 1
    d.rectangle([x0, y0, x1, y1 - 2], fill=BLACK)
    # the lower edge rounds off toward the outer side, as the box logo's lenses do
    cut = 2 if w >= 7 else 1
    if front < 0: d.rectangle([x0, y1 - 2, x1 - cut, y1 - 1], fill=BLACK); d.rectangle([x0, y1, x1 - 2 * cut, y1], fill=BLACK)
    else: d.rectangle([x0 + cut, y1 - 2, x1, y1 - 1], fill=BLACK); d.rectangle([x0 + 2 * cut, y1, x1, y1], fill=BLACK)
    # the glint: two white steps near the top, toward the outer side
    if w >= 5:
        gx = x0 + 2 if front > 0 else x1 - 3
        if front < 0: gx = x0 + max(1, round(w * .45))
        else: gx = x1 - max(2, round(w * .45))
        d.point([(gx, y0 + 2), (gx + 1, y0 + 2), (gx + 1, y0 + 3), (gx + 2, y0 + 3)], fill=GLINT)
    return x0, x1, y0

for k in range(N):
    th = math.radians(15 * k)
    head = small.crop((k * aw, 0, (k + 1) * aw, ah))
    frame = head.copy()
    arms = Image.new('RGBA', (aw, ah), (0, 0, 0, 0)); da = ImageDraw.Draw(arms)
    glass = Image.new('RGBA', (aw, ah), (0, 0, 0, 0)); dg = ImageDraw.Draw(glass)
    seen = {}
    for name, eyes, side in (('A', A, 1), ('B', B, -1)):
        if k not in eyes: continue
        ex, ey = eyes[k]
        # the forward tangent of the lens, on screen; its size is how wide the lens looks
        ux = -math.sin(th + BETA) if side > 0 else math.sin(BETA - th)
        w = max(3, LW * abs(ux))
        front = -1 if ux < 0 else 1
        cy = ey - LIFT
        x0, x1, y0 = lens(dg, ex, cy, w, front)
        seen[name] = (x0, x1, y0, front)
        # the arm: from the lens's back edge toward the ear (the head's -Z, on screen +sin(th) * ARM), a little downhill
        L = ARM * math.sin(th)
        bx = x1 if front < 0 else x0
        if abs(L) >= 2:
            ax = bx + L
            for t in (0, 1): da.line([(bx, y0 + 1 + t), (ax, y0 + 3 + t)], fill=BLACK, width=1)
    if 'A' in seen and 'B' in seen:   # the bridge over the snout between the two lenses' nose edges, and the top bar
        bxa, bxb = seen['A'][0], seen['B'][1]
        ya, yb = seen['A'][2], seen['B'][2]
        dg.line([(bxb, yb + 1), (bxa, ya + 1)], fill=BLACK, width=2)
        dg.line([(bxb, yb), (bxa, ya)], fill=BLACK, width=1)
    # the arms only where the head is (they lie along its side); the lenses stand out in front of it
    arms.putalpha(Image.composite(arms.getchannel('A'), Image.new('L', arms.size, 0), head.getchannel('A').point(lambda v: 255 if v else 0)))
    frame.alpha_composite(arms); frame.alpha_composite(glass)
    out.paste(frame, (k * aw, 0))

out.resize((FW * N, FH), Image.NEAREST).save(OUT, optimize=True)
print(OUT, out.size)
