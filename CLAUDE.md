# Forever Info (foreverinfo.io)

A fan site for World of Warcraft: Forever: talent calculator, spellbook, racials, Class Changes, raid planner with an
in-browser DPS sim, race and spec sims, population census. Static, hosted on GitHub Pages (`seos-a/forever-info`, branch
`main`), behind Cloudflare. The pages in the repo root are generated: **don't hand-edit them. Make changes in `tc/` and
rebuild.**

## Read first, by task

| Working on | Read |
|---|---|
| Layout, styling, the home page, the 2008 frame, tooltips, 404 and footer pages | `docs/frame.md` |
| `/raid`, the Raid DPS Sim, `worker/` (link previews, short links) | `docs/raid.md` |
| `/sims`, a sims rerun, Sims vs Logs | `docs/sims.md` |
| `/census`, "refresh the census" | `docs/census.md` |
| Talents, spells, racials, Legacy, Class Changes, Advanced tooltips, a "Data sync" pull request | `docs/data-sync.md` |
| Logos, icons, backgrounds, murlocs, link-preview picture | `docs/art.md` |

They hold the owner's choices, the "don'ts" and the reasons. Keep them true: when a change makes a line here or there wrong,
fix the line in the same commit. Say what is, not what was, unless the history stops someone undoing it.

## Layout

Published (the repo root):

- `index.html` and the same page once per section, so each has its own address: the nine classes, `legacy.html`,
  `racials.html`, `spellbook.html`, `changes.html` (about 0.5 MB each)
- `raid.html`, `sims.html`, `census.html`; `experiment.html` (forwards the old `/experiment` to `/sims`)
- `404.html`, `privacy.html`, `legal.html`, `policies.html`
- JSON the pages load: `spells.json`, `changes.json` and `adv-tips.json` (the main pages' spellbook, Class Changes and Advanced
  tooltips, loaded after the page shows: `docs/frame.md`), `search-index.json` (the top search), `census-history.json` (the Census graph), and the Sims page's
  `sims-builds.json` (breakdowns, setups, actions per minute), `sims-casts.json` (timelines), `sims-healing.json` and `sims-tanks.json` (those tabs) and
  `sims-bis.json` (raid gear)
- `simraid/`: the raid sim's engine and scripts
- `images/` (`icons/`, `backgrounds/`, `models/`, `flags/`, `oldsite/`), `fonts/`, `sounds/`
- favicons, `site.webmanifest`, `robots.txt`, `sitemap.xml`, `CNAME`, the IndexNow key (`<32 hex characters>.txt`, public on
  purpose)

**Not published** (`_config.yml`'s `exclude` list; `foreverinfo.io/CLAUDE.md` and the like answer 404; the owner asked for this
on Dec 24, 2026): `CLAUDE.md`, `README.md`, `docs/`, `tc/`, `worker/`. **A file the site needs must not go in one of those.** A
new notes file or tool folder in the root must be added to the list. The GitHub repo itself is still public: no secrets
in any file.

Source (`tc/`):

- `template2.html`: the main page's layout, styling and behavior
- `raid.html`, `census.html`, `experiment/page.html`: the other pages; `page404.html`, `pageinfo.html`, `pages/`: the 404 and
  footer pages
- `build.py`: the build. It imports `pagetext.py` (the Census, Raid and Sims pages' text for crawlers), `textfix.py`, `spellbook.py`, `raidcomp.py`, `experiment.py` (the Sims page, and the frame
  and look the other pages share) and `census.py`
- the data (`*.json`) and the `sync_*.py`, `changelog.py`, `client_changes.py`, `talent_meta.py`, `fetch_images.py` scripts:
  `docs/data-sync.md`
- `art/`: picture sources and the scripts that make them; the build doesn't read it

Outside the repo: the race-sims harness (`C:\Users\austi\Documents\GitHub\race-sims-harness`) makes the Sims page's data.

## Rebuilding and checking

On this Windows machine Python is `py` (`python` / `python3` are Store stubs); elsewhere `python3`. In Git Bash:

```bash
cd tc
py build.py          # must run from inside tc/
cp ../web/*.html ../web/*.json ..
cp ../web/simraid/* ../simraid/
```

- It must print `problems: []` and `raid comp problems: []`. An `assert` that fails names what it couldn't find in the
  template.
- It writes to `web/` (gitignored), except `404.html`, `privacy.html`, `legal.html`, `policies.html` and `images/bg.jpg`, which
  go straight to where they are published. **Commit `images/bg.jpg` when it changes.** `simraid/lib.wasm.gz` is published
  from the root as it is.
- After copying, run `py check_build.py`: it builds again and compares every file with the ones about to be published (on
  Dec 24, 2026 a faulty memory stick, since removed, had damaged a published one), and checks that the text for crawlers
  says what the pages show (it needs Chrome or Edge, and the internet). Don't publish when it fails.
- Copy the `.json` files too, not only the pages: the main pages, the search, the Census graph and the Sims page read them.
  The Sims files' and the main pages' data files' addresses carry a hash of their content, so publish them together with the pages.
- New icons: `py fetch_images.py` downloads what `web/image-list.txt` lists and the repo lacks.
- `git diff --stat`: only the published files and the sources you edited should change (and `changes.html` after a census refresh, on
  some days: `docs/census.md`). Rebuilding unchanged sources
  reproduces the published files byte for byte. Files are written as UTF-8 with LF line endings.
- Look at the result in a browser: `.claude/launch.json` has a `site` server for the repo root (`web/` has no images). Check a
  phone width too (the phone layout starts at 820px, 760px on Raid / Sims / Census).

What the build does: loads the data and applies the hand corrections (`TEXT_FIXES`, `WORD_FIXES`); fills `template2.html`'s
placeholders (`/*DATA*/`, `/*BG*/`, `/*RACIALS*/`, `/*PARTS*/`, `/*VERSION*/`, `/*OFCSS*/`); adds the
frame, the GoatCounter analytics, the icon links, the link-preview tags and the tag that names the site "Forever Info" on Google; asserts that no `zamimg` (Wowhead image) address
is left in the page; writes each section's page with its own title, description and preview tags (and with its content as plain
HTML for AI crawlers: `docs/frame.md`), then the other pages. CSS
comments are stripped from the published pages, so notes in the sources cost visitors nothing.

After changing the icons bump `ICONV`, after changing `images/og.png` its `?v=` (both in `build.py`): browsers and chat apps
keep the old ones otherwise.

## Page addresses

- `/rogue`, a build as `/rogue?05-0-55002` (points only), `/racials?nightelf`, `/spellbook?rogue`, `/changes?rogue:70291`,
  `/raid?<roster>`, `/raid/<id>` (short links), `/census?eu,pvp`, `/sims`.
- In `template2.html` each address is one "link" string such as `rogue:05-0-55002` (`linkFor` / `curLink` / `setLink`).
- **Old links must keep working**: `#rogue:05-0-55002` and `#raid:<code>` are moved to the new address, `/spellbook?rogue:human`
  drops the race, `404.html` sends `/rogue/`, `/sims/` and `/spellbook/rogue/human` to the right page.
- Tracking tags other sites add after `&` (`&fbclid=...`) are ignored on every page and in the Worker.
- A build link holds no order, so `loadCode` makes up its Talent Order: the tree with the most points first, each from the
  top row down, every talent filled before the next.
- Tab titles read "Rogue Talents – Forever Info": `PAGES` in `build.py` and `setTitle` in `template2.html` use the same words.
- GoatCounter counts each page by its address (`/rogue`; home is `/`).

## The owner's standing choices

The owner isn't a programmer and reviews by looking at the site: explain in plain words. These hold everywhere; the ones for
a single page are in its docs file.

- **No " · " as a divider in visible text** (Dec 12, 2026: it reads as AI-written). Commas or brackets instead.
- **Show nothing that can't be shown to be accurate or logical** (Dec 13, 2026).
- No one-item menus: a single choice is plain text (Dec 12, 2026).
- No how-to or method lines over charts; notes keep to their point (Dec 7 and 13, 2026).
- One look on every page: the 2008 frame, Verdana, near-black boxes with a thin gold trim, gold titles, red buttons, one
  tooltip style. No Claude-dashboard look (warm greys, white pills).
- The home page stays bare: logo, class icons, three links; nothing in its bottom corners (Dec 11, 2026).
- Racial changes don't go on the Class Changes page.
- Sims use WoWSims' pre-raid preset gear; raid gear only as the Gear switch's view, on `/sims` (Dec 19, 2026) and `/raid` (Dec 29, 2026). Smite Priest is never
  simmed or shown.
- Shared raid links and sims never expire (Dec 24, 2026).
- The murloc-head and murloc-shades pictures are kept though no page loads them.

## Committing

Commit and push straight to `main`: that publishes the site, with GitHub Pages deploying from there. Other sessions may be
working in this checkout: check `git status` first and stage files by name, never `git add -A`.

## Automation (`.github/workflows/`)

- **`beta-sync.yml`** ("Data sync"): twice a day, due 10:17 PM and 10:47 AM US Eastern but really started hours later. Pulls
  the game data, rebuilds and opens a pull request on the `beta-sync` branch. Merging it publishes. `docs/data-sync.md`
- **`indexnow.yml`**: on a push that changes a root page or `sitemap.xml`, tells Bing and the other IndexNow engines about every
  address in `sitemap.xml`. Needs the key file in the root. A new page goes in `sitemap.xml` by hand.
- **`raid-preview.yml`**: on a push that changes `worker/`, tests it and deploys it to Cloudflare. A failed check blocks the
  deploy. `docs/raid.md`

The census and Sims vs Logs can't be refreshed from GitHub, because the sites refuse scripts. A scheduled task in the Claude
app on the owner's PC does both daily at about 6 PM, in Chrome, and pushes to `main`: `docs/census.md`. After a sims rerun, also run
`tc/sync_raidsim.py` so the raid sim matches.
