# The Raid page, its DPS sim and the Cloudflare Worker

Read this before changing `/raid`, the Raid DPS Sim or `worker/`.

- [Composition](#composition)
- [Raid DPS Sim](#raid-dps-sim): what it sims, how it picks buffs, what the box shows
- [Refreshing the engine and builds](#refreshing-the-engine-and-builds)
- [The Worker](#the-worker): link previews, short links, shared sims

## Composition

`tc/raid.html` (layout, style, script) is wrapped by `raidcomp.page()` (`experiment.CSS`, then `experiment.SKIN`;
`window.__RAID` holds the specs and `raidcomp.build()`'s result); `build.py` writes `web/raid.html`. It has been its own
page since Dec 4, 2026, in the 2008 frame ([frame.md](frame.md)); the main page's old `#raid:<code>` links are sent on to
`/raid?<code>`.

`tc/raidcomp.json` holds:

- the buff / debuff / other categories, each with its stacking `note`, and the utility / cooldown / crowd control lists;
- `party`: the buffs and effects that reach only the caster's group, shown under each group (utility ones too);
- `choose`: the ones a caster runs one of at a time (a Paladin's aura, a Shaman's Water and Earth totems), shown as one
  framed set and counted once per caster. **The cleansing, Windwall and Grounding totems are left out on purpose**;
- `extra`: only what neither the spellbook nor a talent tree has (pet abilities). Until Dec 24, 2026 it also held text
  newer than the spellbook's, which went stale and overrode the right text: **don't put a spell's text there**.

Spells are named as in the spellbook or a talent tree. `raidcomp.py` works out each one's class, icon, text and specs (a
talent: its tree; a trainer spell: all three), and `build.py` prints `raid comp problems: [...]` for a name that no longer
matches (should be `[]`). Stacking questions still open: `tc/raidcomp-uncertain.md`.

**The link** is one character per raid slot: `/raid?036-9ce`, the spec index `0-9a-r` (`RC_CODE`) in class order, `-` empty.
Feral is split into Bear (`1`) and Cat (`r`). Then optionally `~` and the player names typed over the slots,
comma-separated in slot order, spaces as `_` (`/raid?036~Bob,,Ann_Lee`). A name is one or two words of up to 12
characters. The code ends at the first `&`; what follows is a shared sim (`&sim=<id>`) or another site's tracking tag,
ignored (`linkCode` here, `rosterQuery` in `worker/src/request.js`: **change both together**).

## Raid DPS Sim

The box under Raid Groups (no title), since Dec 5, 2026. It sims the roster in WoWSims Forever's raid sim in the
visitor's browser: nothing is sent anywhere, the engine is a static file.

### What it sims

- **Builds**: each DPS player and tank plays its spec's top Sims-page build (DPS: the highest average over races at 3 min
  in `experiment/data/sims.json`; tanks: the Tanks tab's builds, Protection Warrior's "Pre-BiS (Balanced)", with their
  healing model), in pre-raid gear unless the Gear switch says otherwise.
- **Gear switch** (owner, Dec 29, 2026): Pre-raid (the default) or Raid BiS, WoWSims' raid sets, as on the Sims page. Pre-raid stays the
  default: against 49 top kills of Dec 2026 (without Del'lynar Songwood, 36% off by itself) it came out 6 to 8.5% high, raid sets 19 to
  22%, and raid sets told rosters apart no better. A spec WoWSims has no raid set for (none since Dec 30, 2026) stays in pre-raid
  gear; a line under the chart and its row's tooltip say so. A raid gear result holds `gear: "bis"`; one without it is pre-raid, as every
  result shared before the switch. Results in different gear are never added together or compared. `build.py` works
  out those specs from the two builds files, so a new set needs only `sync_raidsim.py` and a rebuild.
- **Buffs and debuffs come from who is in the raid**: party buffs from the player's own group, Greater Blessings per
  class, one per Paladin, one Judgement per Paladin, one Curse per Warlock. Gift of Arthas is on every target, as the Sims
  page assumes (a tank's consumable that takes no other's place). Healers count for their buffs only.
- **Scenarios**: Patchwerk (1 target), Cleave (2), Council (3), AoE (5), copies of the Sims page's level 63 boss, tank n
  tanking target n. A target with no tank of its own is trash hitting for 30% of the boss's damage (`ADD_DAMAGE`) on the
  tanks in turn, each tank's healing raised to match, as the Tanks tab's extra targets; with no tank in the raid it deals
  no damage. Fights of 1 / 2 / 3 / 5 min.
- **200 fights** split over up to 8 web workers, one engine call each. The workers' seeds are 1,000,003 apart
  (`WORKER_SEEDS`): the engine seeds fight i with seed + i, so workers 1 apart replayed almost the same fights (until
  Dec 6, 2026: about 32 different ones, the ± about 8x too small). More than 8 workers saved about 13% at 100% CPU, so
  **the cap stays 8**. Measured on a 16-thread PC with 20 players (Dec 6, 2026): about 8 s; with one Paladin and a
  Judgement to pick, 23 s.

### How it picks buffs

Every sim first finds the best buffs when the Paladins (1 or 2) or Warlock (one) have a choice (`optimize` in
`raidsim.js`):

1. every Curse x Judgement pick at 100 fights. With a Druid, one Warlock casts Elements untried and any others no Curse
   (Faerie Fire fills the armor slot Recklessness shares);
2. with one Paladin only, the Blessings in two runs of 100, each class keeping its own best (Might or Kings for a physical
   class, Kings or Wisdom for casters). Two Paladins give the usual two (Might and Kings, or Kings and Wisdom) untried:
   the full search always agreed;
3. the winner at 200, its 100 fights from its try counted and only 100 more simmed (seed 1500).

- A class's usual pick follows its simmed players' specs, physical or caster by majority, **healers left out** (Dec 12,
  2026: a Resto Druid listed before a Bear gave the Bear Kings and Wisdom).
- **A Ret or Prot Paladin's Judgement is its own rotation's**: the build judges Seal of the Crusader, and a Wisdom pick
  swaps that seal for Seal of Wisdom (`SEAL`). Only other (Holy) Paladins' Judgements are raid debuffs; as a debuff on top
  one Paladin gave two. With no Ret or Prot: Wisdom then Light, untried (nothing deals Holy damage).
- Which Judgement wins depends on the raid (Wisdom's mana goes to everyone hitting the boss): a lone Ret, Crusader by 4%
  at 1 min; 20 players with one Ret, even at 1 min and Wisdom by 2.7% / 5.5% at 3 / 5 min.

### The margin of error

Each engine call returns its average, its fight count and the spread between its fights; `spread` turns them into the
raid's standard error, and the ± shown is 95%. Results shared before Dec 24, 2026 have no per-fight spread, so their ± comes
from the few calls' averages with Student's t, and a single call shows none. **`rcMargin` in `tc/raid.html` and `margin` in
`worker/src/sim.js` work it out alike: change both together.**

### What the box shows

- Before a sim: a line saying how to start. While one runs: the game's log-in dialogs drawn plain, early-2000s web style
  (a black box with a gold double rule and Cancel, no backdrop: Connecting, Retrieving raid information, Logging in to the
  raid, then the fights with a segmented gold bar). Each early stage stays 1.5 s so it can be read. A failure is
  "Disconnected" with Okay.
- **The chart**: a row per simmed player, best first (icon, name, bar, DPS, its change, or NEW for a player swapped in; a
  player moved to another group, matched by spec, keeps their change). Hover a row for its share, rank, change and build.
- **Beside it**: the raid's total with its ±; Missing Buffs first (owner, Dec 13, 2026); the Curse(s), Judgement(s) and
  Blessings used, "Best ..." when the sim had a choice. **Judgements are listed in a fixed order, Wisdom first** (owner,
  Dec 6, 2026: Crusader first read as the better one). Then the players in, out and moved since the last sim.
- **Missing Buffs**: the damage buffs and debuffs a DPS player's preset counts on that this raid doesn't give them, by
  buff slot (`RC_SLOT`: Moonkin Aura and Leader of the Pack are one in Forever, as are Sunder / Expose Armor and Faerie
  Fire / Curse of Recklessness), most missed first, the slot's usual spell shown (`RC_MISS_PREF`). Left out: tanks, what
  the raid's Warlock or Paladin chose against (`RC_MISS_CHOSEN`), a spec's own buffs (`RC_OWN`), `RC_MISS_SKIP` (mana
  regeneration, the boss's hit...) and what the engine finds can't change that spec's damage (`noHelp` in `builds.json`;
  a guess by class until Dec 8, 2026 listed Hunter's Mark for Enhancement).
- **Sim Raid again with nothing changed** adds 200 more fights to the result (new seeds, the same buffs). Changes show
  only between comparable sims: the same scenario, fight length, gear, number of players and sim files.
- **Revert changes** brings back the previous sim's roster, names and result; the current one becomes the previous, so it
  toggles.
- **DPS Over Time** (no heading since Dec 21, 2026): a line per simmed player, pets included, in the class colour (a
  second of a class dashed, a third dotted), each second averaged over the fights and smoothed (`RC_TL_SIGMA`, Gaussian: a
  5-second rolling average looked jagged). The raid's Total line is off at first.
- **A player's breakdown** (click a bar): a breadcrumb "Raid DPS › player ▾ › build › View Setup", their abilities as the
  Sims page's breakdown, counted as WoWSims' results page counts them. View Setup opens the build's Setup view on the Sims
  page (`/sims?setup=<spec>|<build>&fight=<seconds>`, `&gear=bis` for raid gear, `#tanks` for a tank). **No one-item menus**: with one player the name
  is plain text (owner, Dec 12, 2026). The column comparing it with the Sims page's DPS was removed Dec 24, 2026.
- Build names lose the gear tags as on the Sims page: `RC_BUILDN` here, `BUILD_NAMES` / `BUILD_DEFAULT` in `experiment.py`.
- A result carries the version of the sim files it ran on (`v`, `RC_SIMV`: `build.py`'s hash of the files, line endings
  evened out, also in their `?v=` addresses). A result from other files is shown but never added to or compared.
- `simraid/names.json` (`{action key: [name, icon]}`) names the abilities.

## Refreshing the engine and builds

`tc/simraid/` holds `raidsim.js` (builds the request, runs the pool and the best-pick search), `worker.js` (runs the
engine), `wasm_exec.js` (Go's loader), `builds.json`, `builds-bis.json` (raid gear, only the specs with a raid set) and `names.json`; `build.py` copies them to `web/simraid/`. The engine
is `simraid/lib.wasm.gz` in the repo root (about 6.8 MB), published as it is, not through `web/`.

**Run `py sync_raidsim.py --work <harness work folder>` after every sims rerun**, so the raid sim matches the Sims page. The
current one is commit `30d602a` (`_commit` in `builds.json`), work folder
`C:\Users\austi\Documents\GitHub\race-sims-harness\work\dec30-30d602a`. It rewrites `builds.json`, `builds-bis.json`, `names.json`,
`wasm_exec.js` and the engine. The pre-raid tank builds come from the harness's newest `results/<date>-<commit>/tankdump/`, never a
`-bis` one; the raid gear builds all come from `<work>/bis/`. Options: `--no-wasm`, `--wasm-only`, `--nohelp-only`, `--bis-only`,
`--tanks <folder>`.

- **`noHelp`** (`write_nohelp`, about 5 minutes for each gear): every buff and debuff the raid sim can give, added alone to the build with
  no others, at 1 and 3 targets; under 0.1% change counts as none. Hunter's Mark and Trueshot Aura help nobody (Hunters use
  their own mark; the engine ignores Trueshot as a raid buff), Blood Pact and Fortitude no DPS spec, Judgement of the
  Crusader only Paladins.
- **`names.json`**: a Go test added to the checkout for one run (`GO_NAMES`, removed after) names every action each build
  uses, icons too (then the Sims page's `apm_icons.js`; `ICON_FIX` / `NAME_FIX` for the few it lacks); `build.py` puts the icons in `image-list.txt`.
- **`fix_race`**: a DPS preset whose race the class can't play gets the build's best race on the Sims page (WoWSims' Feral
  Cat preset is a Human Druid, which left the engine without base stats, the Cat about 10% low). The Sims page never used
  the preset's race.
- The engine is built with `-tags with_db -trimpath` and patches for the wasm build only:
  - `raidSimJsonProgress`: JSON in and out with progress, the result trimmed to what the page reads (34.5 MB for 20
    players untrimmed);
  - `GO_TIMELINE`: each player's damage per second, handed over in the result's `logs`;
  - `GO_JUDGE`: a Judgement from a Paladin the page doesn't sim is one target at a time, a new one each 8 sec, each lasting
    40 sec, not on every target at once;
  - WoWSims' 200-auras-per-unit guard raised to 5000 (20 players' debuffs passed 200).

## Text for crawlers

`pagetext.py`'s `raid()` writes every spec, buff, debuff and utility spell as plain HTML, as `rcSpecTip`, `rcCatTip` and `rcSpellTip` show them: change both
together. `check_text.py` finds those functions by the line `const tip = $("rcTip");` in `raid.html`. `docs/frame.md`, "Text for crawlers".

## The Worker

`worker/` is a Cloudflare Worker on `foreverinfo.io/raid*` only. Files, setup and how to turn it off: `worker/README.md`.

- `/raid?<code>`: points the page's preview tags at `/raid-preview.png?<code>`, a picture of the roster (`roster.js`).
- `POST /raid-share`: Copy Link's short links, `/raid/<7 characters>`, rosters in Cloudflare KV. Anywhere but the website
  Copy Link copies the long link.
- `POST /raid-sim-share`: stores the raid and its sim result (KV key `sim:<id>`, 8 characters), checked by `sim.js`.
  `/raid/<id>` opens `/raid?<code>&sim=<id>`: its preview is a chart of the result (`/raid-sim.png?<id>`), its page shows
  the result (`window.__RCSIM`) without simming again until the roster changes. Breakdowns and DPS Over Time included.
- **Short links and shared sims are kept with no expiry** (owner, Dec 24, 2026). The privacy page says so.
- `request.js` reads the links and caps the bodies (`MAX_ROSTER`, `MAX_SIM`).
- `worker/src/specs.js` copies the page's specs (link-code order, icons, class colours) from `tc/raid.html`: **change both
  together**.
- Changing a picture's design: bump `PREVIEW_VERSION` in `worker/src/index.js`.
- `.github/workflows/raid-preview.yml` runs `worker/test/checks.mjs` and `worker/test/render.mjs`, then the Worker against
  the live site, on every push that changes `worker/`, and deploys from `main`. A wrong answer blocks the deploy; the live
  site being out of reach doesn't.
