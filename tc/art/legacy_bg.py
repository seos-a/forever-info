"""Makes the Legacy trees' background art (images/backgrounds/legacy-<tree>.jpg and legacy-<tree>-wide.jpg).

The in-game Legacy window has no art, so these are cut from WoW's original loading screens, read from the game
files on wago.tools (interface/glues/loadingscreens/*.blp; Pillow reads BLP):
  Professions      Deeprun Tram (the gnome engineer)
  Adventure        the generic "Dungeon" screen (a torch-bearer walking into a lit doorway)
  Resourcefulness  Blackrock Spire (the orc with his war hammer)
Each tree gets two shapes: tall (400x585, the 269x393 panels side by side from 1181px and on phones) with the
subject below the talent icons, and wide (1000x491, the 800x393 panels stacked at 821-1180px). build.py's
LEGACY_ART names the files and template2.html picks one by window width (--art / --art-w).

Run from tc/art (needs internet and Pillow, numpy):  py legacy_bg.py
"""
import io, os, urllib.request
import numpy as np
from PIL import Image, ImageEnhance

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'images', 'backgrounds')
FDID = {'deepruntram': 131834, 'dungeon': 131838, 'blackrockspire': 131825}
# Boxes are in 1024x768 coordinates of the screen (the 2048x2048 texture is 4:3 art stored square), clear of the
# World of Warcraft logo and the frame. pad: share of the tall panel's top left dark, to drop the subject lower.
TALL = {  # tree: source, box, colour, brightness, pad
    'professions':     ('deepruntram', (676, 146, 995, 612), 1.1, 1.0, 0),
    'adventure':       ('dungeon', (664, 172, 968, 616), 1.1, 1.15, 0),
    'resourcefulness': ('blackrockspire', (148, 178, 533, 617), 1.1, 1.05, 0.22),
}
WIDE = {
    'professions':     ('deepruntram', (24, 135, 996, 612), 1.15, 1.0),
    'adventure':       ('dungeon', (100, 182, 984, 616), 1.1, 1.15),
    'resourcefulness': ('blackrockspire', (0, 182, 886, 617), 1.1, 1.05),
}
DARK = np.array([12, 11, 10.0])


def screen(name, cache={}):
    if name not in cache:
        req = urllib.request.Request(f'https://wago.tools/api/casc/{FDID[name]}?download', headers={'User-Agent': 'Mozilla/5.0'})
        im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=120).read())).convert('RGB')
        cache[name] = im.resize((2048, 1536), Image.LANCZOS)
    return cache[name]


def tone(im, sat, br):
    im = ImageEnhance.Contrast(im).enhance(1.1)
    im = ImageEnhance.Color(im).enhance(sat)
    return np.asarray(ImageEnhance.Brightness(im).enhance(br)).astype(float)


def vignette(a):
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    return a * np.clip(1.05 - 0.4 * d ** 2, 0.5, 1)[..., None]


def save(a, name):
    Image.fromarray(vignette(a).clip(0, 255).astype('uint8')).save(os.path.join(OUT, name), quality=84)
    print(name)


for tree, (src, box, sat, br, pad) in TALL.items():
    W, H = 400, 585; ah = round(H * (1 - pad))
    a = tone(screen(src).crop(tuple(v * 2 for v in box)).resize((W, ah), Image.LANCZOS), sat, br)
    if pad:  # fade the art's top into the dark space above it
        r = np.linspace(0, 1, 150)[:, None, None] ** 1.5
        a[:150] = a[:150] * r + DARK * (1 - r)
        a = np.concatenate([np.tile(DARK, (H - ah, W, 1)), a])
    save(a, f'legacy-{tree}.jpg')
for tree, (src, box, sat, br) in WIDE.items():
    save(tone(screen(src).crop(tuple(v * 2 for v in box)).resize((1000, 491), Image.LANCZOS), sat, br), f'legacy-{tree}-wide.jpg')
