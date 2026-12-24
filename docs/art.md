# Art and pictures

Read this before changing a logo, icon, background, murloc or cursor. `build.py` reads nothing in `tc/art/`: a picture
there is either copied to `images/` or already inlined in `tc/template2.html` as a data URI. To change an inlined one,
re-encode it and replace the data URI. `docs/`, `tc/` and `worker/` aren't published, so **whatever a page loads must be in
`images/`** (or `fonts/`, `sounds/`).

## Where pictures come from

- `tc/fetch_images.py` downloads every icon in `web/image-list.txt` the repo lacks (run after a build). `tc/assets.json`
  adds a hand list of icons and the talent backgrounds.
- The page background is `tc/bg.jpg`; `build.py` writes it to `images/bg.jpg` (**commit it**) with its hash in the address.
  `tc/bg.orig.jpg` and `tc/bg_source.png` are its originals. Hallow's End: `images/hallow-bg2.jpg`.
- `images/oldsite/`: the 2008 frame's pictures ([frame.md](frame.md)). `images/flags/`: the Census region flags
  (`tc/art/flags.py`).

## The home page logo

"Forever Info!" (owner, Dec 7, 2026; desktop and phones): `images/logo-bang.png` / `images/logo-hallow-bang.png`, copies of
`tc/art/banner_title_bang.png` / `tc/art/banner_hallow_bang.png`, made by `tc/art/logo_bang.py`, which reuses
`tc/art/murloc_logo.py`'s letters (which replays `banner2.py`) and prints the Hallow's End command. The older logo without
the BETA! sticker, `tc/art/banner_title_nobeta.png`, is still what the link preview uses.

## The murlocs

- The two on the Classes box: `images/models/murloc_441_shades.png` and `murloc_983_shades.png` (Alliance / Horde),
  `murloc_540_shades.png` and `murloc_1005_shades.png` (Hallow's End, unarmed since Dec 21, 2026). `tc/art/murloc_glasses.py`
  draws the sunglasses on Wowhead's thumbnails `images/models/441.png`, `983.png`, `540.png` and `1005.png`, its sources.
- **Kept, though no page loads them (owner's wish)**: the turning murloc head, `images/murloc-head.png` (24 frames side by
  side, after the 2006 worldofwarcraft.com logo's turning globe; `murloc_logo.py`) and `images/murloc-shades.webp` (the same
  in sunglasses at full resolution; `tc/art/murloc_shades.py` turns one 3D model of the shades over the viewer's frames in
  `tc/art/murloc_frames/`). It peeked up from the home page's corner until Dec 11, 2026.

## Icons

- `tc/art/touch_icon.py` makes `favicon.png`, `favicon.ico`, `favicon-48.png` / `favicon-96.png` (Google results),
  `apple-touch-icon.png` (iPhone) and `icon-192.png` / `icon-512.png` (Android). The browser-tab icons are transparent
  behind the murloc; **the rest sit on black**, since home screens and Google fill transparency with white. After changing
  them bump `ICONV` in `build.py`.
- `tc/art/og_image.py` (run from `tc/art`) makes the link preview, `images/og.png`. After changing it bump its `?v=` in
  `build.py` (twice: the main pages and `SIMS_OG`).
- Skyborne portraits: `tc/art/skyborne_icon.py` makes the Horde one (`images/icons/race_bloodelf_female_skyborne.jpg`, a
  female Blood Elf recoloured blue, also embedded in `tc/experiment/race_icons.js`), `tc/art/bloodelf_icon.py` the Alliance
  one (`race_bloodelf_male_tbc.jpg`). Neither is on Wowhead, so neither is in `image-list.txt`. Gnome and Night Elf use the
  female portraits.

## Legacy tree art

The in-game Legacy window has none, so each tree wears a crop of an original loading screen (since Dec 11, 2026).
Professions: Deeprun Tram's gnome; Adventure: the "Dungeon" torch-bearer; Resourcefulness: Blackrock Spire's orc.
`tc/art/legacy_bg.py` makes them from the game files on wago.tools: `images/backgrounds/legacy-<tree>.jpg` (tall: side by
side from 1181px and on phones, the subject below the icons) and `legacy-<tree>-wide.jpg` (stacked, 821-1180px).
`LEGACY_ART` in `build.py` names them; `template2.html` sets `--art` / `--art-w` and picks one by width (`--art-x`).

## Other scripts

`webs.py` (Hallow's End cobwebs), `torn_edge.py` (the parchment's torn edges), `hallow_logo.py` (a logo's Hallow's End
version). `murloc_weapons.py` (the armed Hallow's End pair) and `pirate_goblin.py` make pictures no longer shown.
