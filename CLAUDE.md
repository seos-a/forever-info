# WoW Forever talent calculator

Static site hosted on GitHub Pages (`seos-a/forever-info`, branch `main`).
The live page is `index.html` in the repo root. It is a generated, self-contained
file (~830 KB): do not hand-edit it. Make changes in `tc/` and rebuild.

## Layout

- `index.html`: the published site (build output, copied here by hand)
- `<section>.html` (`rogue.html`, `legacy.html`, `spellbook.html`, `changes.html`...): the same page once per section, so each
  has its own address (`foreverinfo.io/rogue`; GitHub Pages serves `rogue.html` for it). Build output too, copied with `index.html`
- `images/`: icons, talent-tree backgrounds and NPC model thumbnails, served
  next to `index.html` (`images/icons/`, `images/backgrounds/`, `images/models/`)
- `tc/`: the source folder
  - `template2.html`: page layout, styling and behavior (this is what the live site uses)
    - The website wears the 2008 worldofwarcraft.com frame (since Dec 6, 2026; see Raid below for the frame itself): its
      style block at the end of the template's style (`/*OF{*/ ... /*}OF*/`, with `/*OFCSS*/` where `build.py` puts
      `experiment.OLDFRAME_CSS`), left out of the offline `Forever-Talents*.html`. `build.py` puts `oldframe('', OF_PAGES,
      own='search')` first in the body and `OLDFRAME_JS` just before the page's script. The home page keeps its look from
      before (logo, tagline and class icons on the forest; no blue bar, iron or search: `body:has(#landing:not([hidden]))`),
      with only the old footer, theme buttons, version stamp and red buttons at the bottom. Elsewhere, the owner's choices: no logo over the top iron (a small one over the sidebar was tried and removed on Dec 7, 2026; the sidebar's top lines up with the talent trees'); not the big home-page logo (the
      banner, its tagline and the critters round it hidden, the ogre too since Dec 7, 2026, but since Dec 12, 2026 the logo's two murlocs stand on the Classes box's title, over the top iron (the green and red one left and a little larger, the blue one right, side by side across the title as in the owner's mockup; Hallow's End swaps in the dark pair, unarmed since Dec 21, 2026 (a spear and scimitar until then); all four in sunglasses since Dec 21, 2026: `tc/art/murloc_glasses.py` draws them on Wowhead's thumbnails, `images/models/murloc_<id>_shades.png`), the sidebar lowered 64px for them while the talent trees still start on the iron; the gold ForeverInfo.io
      link goes home and is left out on the home page), the statue standing on the bottom iron under the sidebar only when
      the script finds room (left of the sidebar and below its boxes, and since Dec 12, 2026 only with the talent area's last box reaching its shoulders, so it never stands alone under a short page: `body.of-stat`, which also stops the sidebar being
      sticky), no Build Code box (the address is the build: a Copy
      Link button by Reset All, as on Raid; `.of-only` shows it on the website only, and the script that lined Build Code
      up with Talent Order is skipped there), the status bar on desktop as the sidebar's Talent Info box under Quick Info (its rows the Classes buttons' size; Talented set with − / + buttons, `.tal-step`, the dropdown kept hidden, no icon since Dec 12, 2026 so they have room; hovering it shows the Legacy talent's tooltip at that rank). Every tooltip (`.tip`) wears the Sims / Census / Raid frame since Dec 12, 2026 (2px grey between black rings, 10px text on desktop)
      (Legacy Info on Legacy; moved there by the script, `#infoGrp`; phones keep it over the trees; since Dec 7, 2026, the
      wide bar wrapping badly on narrower windows), the top Search button the plain red one of Raid / Sims / Census
      whatever the theme, the theme buttons (30px) bottom left between the bottom iron and the version stamp (phones: the
      blue bar's left end). From 1181px the talent area is centred on the page (under the footer) with the sidebar off its
      left side and an empty column as wide on the right, and `--of-w` is 855px so the top search ends on its right edge;
      narrower, the sidebar and talent area are centred together in 1000px. Content starts on the top iron; the bottom
      iron, old footer, version stamp (`.home-stamp` on every page) and red buttons sit at the page's bottom; the
      template's disclaimer line is hidden (Legal Documents has it). The top search's picker follows the section shown
      (`ofSetHere`, from a MutationObserver on `#app`'s `hidden` / `data-mode`; Legacy and Class Changes add an option of
      their own while shown): that option drives the sidebar's search box, hidden on desktop, whose results
      (`#searchInfo`) are moved under the top box (`.of-drop`; back in the sidebar under 821px); another option lists
      `search-index.json` matches and opens the pick in this tab (`window.ofGo`: pushState, `route()`, then `ofApply`, the
      hand-off a pick from Raid / Sims / Census gets through localStorage). Phones (up to 820px): the blue bar only, over
      the tab bar; the sidebar search stays
  - `template.html`: an older layout; still built, but not published
  - `build.py`: the build script
  - `ranks.py`, `spellbook.py`, `raidcomp.py`: helpers imported by `build.py`
  - Data:
    - `<class>.json` (druid, hunter, mage, paladin, priest, rogue, shaman, warlock, warrior): talent trees
    - `legacy_raw.json`: the account-wide Legacy tree (kept current by `sync_legacy.py`)
    - `racials.json`: racials (traits and Priest racial spells, worded for the site; kept current by `sync_racials.py`)
    - `spells_raw.json`, `ranks_raw.json`, `rank_tips.json`: spellbook (`rank_tips.json` holds each rank's cost / range / cast time / cooldown, a single-rank spell's as rank 1)
    - `assets.json`: icon and spec lists used to write `image-list.txt`
    - `formulas.json`: the "Advanced tooltips" rows (since Dec 22, 2026), written by `sync_formulas.py` (run by the data sync after
      `sync_legacy.py`; needs internet the first time it reads a client build): for each rank of every talent and spellbook spell,
      what the game's client tables (wago.tools, through `client_changes.py`'s `Build` and `site_spells()`) say and no tooltip shows:
      spell power / attack power coefficients (per tick with the total; a triggered spell's too, Arcane Missiles' missiles), growth
      per level up to 60, school, mechanic, dispel type, diminishing returns group, proc chance, internal cooldown, an unusual
      global cooldown and the spells a talent changes (`Affects`). `build.py` embeds it as `/*ADV*/`; `template2.html` shows the rows
      under a tooltip's text (talents, spellbook, Class Changes) when the setting is on: one switch in the Talent Info box and one beside
      "Show All Spell Ranks", saved as localStorage `advTips`. A talent or spell with nothing there shows no section (since Dec 22, 2026; a "Nothing more in the game's client files" line until then). Not in the client: most attack power scaling and the
      server-scripted ground effects (Blizzard, Rain of Fire, Hurricane, Consecration); a Physical effect's "coefficient" is left out
    - `talent_meta.json`: cost / range / cast time / cooldown rows per rank for active
      talents, shown in talent tooltips. Generated by `talent_meta.py`, which pulls
      Wowhead's WoW Forever talent feed and spell tooltips. Re-run `py talent_meta.py`
      (needs internet) when talents change; `build.py` flags any name that no longer matches.
    - `raidcomp.json`: the Raid Composition page (`/raid`): buff / debuff / other categories with each one's stacking note,
      the utility / cooldown / crowd
      control lists, which buffs and effects reach only the caster's group (`party`, shown under each group, utility ones too), the ones a caster runs one of at a time
      (`choose`: a Paladin's aura, a Shaman's Water and Earth totems; shown as one framed set, counted once per caster; the cleansing, Windwall and Grounding totems left out on purpose), and `extra` for pet abilities, renamed spells and
      text newer than the spellbook's. Spells are named as in the spellbook or a talent tree; `raidcomp.py` works out each
      one's class, icon, text and specs (a talent: its tree; a trainer spell: all three) and `build.py` prints
      `raid comp problems: [...]` (should be `[]`) for a name that no longer matches. The page's link is one character
      per raid slot (`/raid?036-9ce`: spec index 0-9a-q in class order, `r` for Feral (Cat) (Feral is split into Bear and Cat buttons; `1` is Bear), `-` empty),
      then optionally `~` and the player names typed over the slots, comma-separated in slot order, spaces as `_` (`/raid?036~Bob,,Ann_Lee`).
      Since Dec 4, 2026 it is its own page, framed like Sims and Census: `raid.html` (layout, style, script) wrapped by
      `raidcomp.page()` (`experiment.CSS`, then `experiment.SKIN`; window.__RAID holds the specs and `raidcomp.build()`'s result);
      `build.py` writes `web/raid.html`. Since Dec 6, 2026 it wears the 2008 worldofwarcraft.com frame (`experiment.OLDFRAME_CSS` /
      `oldframe(here, pages, own, cur)`, also on Sims (since Dec 6, 2026, the owner's mockup: its role tabs and faction crests (30px, the crests zoomed past the black edge in their images, all 3px below the frame's centre to allow for its lit top rim) sit on the iron in the search box's frame, mirrored and scaled to 48px tall so the icons and the picked one's glow sit well inside (its foot level with the search box's, its top over the blue bar's lower part) (its three images, the slant facing the page), at the first box's top-left corner as the old site's logo, its left end on the box's left border as the search box's right end is on the right one, the first box starting on the iron; on phones a title box, the tab's "DPS / Healing / Tank Simulations" over them), Census (one box touching the iron holds the filters (the character count and All / 60 Only switch on the left, the filters on the right) and, under them, Classes, Races and Faction balance, parted by thin gold lines (the owner's mockup, Dec 6, 2026); the Classes and Races charts' gridlines always stand in the same five places (0, ¼, ½, ¾ and the end), each chart on its own round step so its bars fill the box (0 5 10 15 20% beside 0 10 20 30 40%; since Dec 11, 2026, a shared scale until then; whole-number steps only since Dec 12, 2026, the longest bar's label allowed into the box's right padding so a 37% race still gets 0-40)), each page's head carrying `OLDFRAME_HEAD_CSS` (the content width: the pages draw while loading, before `OLDFRAME_CSS` applies, and Census fitted its bar labels to the old 1200px until Dec 6, 2026), the 404 and footer pages (`OF_PAGES`: Talents / Spellbook / Racials in the picker); its exact images, from the Wayback Machine's 16 May 2008 copy, in
      `images/oldsite/`): the blue top bar with gold links (ForeverInfo.io, Raid, Sims, Census, less the page you're on: `cur`), the leather, spikes and iron under
      it (`page-bg-top.jpg`'s top 58px, without the fel-green band) with a search box and page picker (`experiment.OLDFRAME_JS`; Raid: drives the
      page's own spell search, whose box lower down is then hidden on desktop, and picking another page clears its highlights;
      Talents / Spellbook / Racials: a dropdown from `search-index.json` (every talent and spellbook spell as [name, class, icon, tree,
      top rank's text]; every racial trait and Priest racial spell as [name, race key, icon, race, text, faction colour], written by `build.py`, loaded once; every word typed must be in the name, class, tree or text, name
      matches first, a text match showing its words in their sentence; up to 30, drawn small as the site's boxes, "Priest (Discipline)" under the name, "No talents found."; the box's text 10px), a pick opening the class page, `spellbook?<class>` or `racials?<race>` in a new tab with the name left in
      localStorage `ofSearch` ({page, q, pick, t}), which `template2.html` reads after `route()`: the name goes in its search box
      and the result of that exact name is opened; not in the address: the main site reads a #hash as an old link), the iron strip at the
      bottom over the old footer (Online Privacy Policy | Legal Documents | Policies, "©2026 Forever Info Entertainment") and the
      Burning Crusade statue left of the content once the window has room (from 1480px on the Raid page). The content is
      `--of-w` wide (Raid: 1000px since Dec 6, 2026, nearer the old site's 981 than the 1200 before) and its last box ends on the
      bottom iron. The frame's paths are absolute (`/images/oldsite/...`), so the 404 page can use it at any depth; its JS is a
      plain Python string, so it has no backslashes (no regex escapes); phones: the blue bar and links only. A red "Raid" button sits above Census on every page; the main page's Quick Info
      button links to it, and its old `#raid:<code>` links are sent on to `/raid?<code>`
    - Raid DPS Sim (the box under Raid Groups, no title: its scenario and fight-length buttons on the left of its top row, Sim Raid on the right; since Dec 5, 2026): sims the roster in WoWSims Forever's
      raid sim right in the visitor's browser (nothing is sent anywhere; the engine is a static file Cloudflare caches). Each
      DPS player and tank is its spec's top Sims-page build (DPS: the highest average over races at 3 min in
      `experiment/data/sims.json`; tanks: the Tanks tab's builds, Protection Warrior's "Pre-BiS (Balanced)", with their
      healing model); every buff and debuff comes from who is in the raid (party buffs from the player's own group, Greater
      Blessings per class, one per Paladin, one Judgement per Paladin, one Curse per Warlock; Gift of Arthas on every
      target, as the Sims page assumes, since Dec 5, 2026: a tank's consumable that takes no other's place); healers count for their buffs
      only. Scenarios: Patchwerk (1 target), Cleave (2), Council (3), AoE (5), copies of the Sims page's level 63 boss, tank n
      tanking target n (since Dec 8, 2026 a target with no tank of its own is trash hitting for 30% of the boss's damage,
      `ADD_DAMAGE`, on the tanks in turn, each tank's healing raised to match, as the Tanks tab's extra targets; with no
      tank in the raid it deals no damage); fight 1 / 2 / 3 / 5 min. 200 fights split over up to 8 web
      workers, one engine call each, with live progress. Every sim first finds the best buffs when the Paladins (1 or 2) or Warlock (one) have a choice (an "Optimize Buffs" switch until Dec 5, 2026). A Ret or Prot Paladin's Judgement is its own rotation's (since Dec 6, 2026): its build judges Seal of the Crusader, and a Wisdom pick swaps that seal for Seal of Wisdom (`SEAL` in `raidsim.js`); only other (Holy) Paladins' Judgements are raid debuffs. Before, the pick was a debuff on top, a second Judgement from one Paladin. Which wins depends on the raid (Wisdom's mana goes to everyone hitting the boss): a lone Ret, Crusader by 4% at 1 min; a 20-player raid with one Ret, even at 1 min and Wisdom 2.7% / 5.5% of the raid at 3 / 5 min. With no Ret or Prot, Wisdom then Light, untried (nothing deals Holy damage). Then every Curse x Judgement pick at 100 fights (with a Druid, one Warlock casts Elements untried and any others no Curse: Faerie Fire fills the armor slot Recklessness shares), then, with one Paladin only, the Blessings in two
      runs of 100 (each class keeps its own best: Might or Kings for a physical class, Kings or Wisdom for casters; two Paladins
      give the usual two, Might and Kings or Kings and Wisdom, untried since Dec 6, 2026: the full search always agreed; a class's usual pick follows its simmed players' specs, physical or caster by majority, healers left out, since Dec 12, 2026: the class's first player in the roster decided before, so a Resto Druid listed before a Bear gave the Bear Kings and Wisdom), then
      the winner at 200, its 100 fights from its try counted and only 100 more simmed (seed 1500) when it was one of the tries.
      The 8 workers' seeds are 1,000,003 apart (the engine seeds fight i with seed + i: until Dec 6, 2026 workers 1 apart
      replayed almost the same fights, 200 fights being about 32 different ones and the ± about 8x too small). Measured on a
      16-thread PC, a 20-player raid: 200 fights about 8 s, 1000 about 33 s, a sim with 2 Paladins 7 s, with 1 Paladin and
      a Judgement to pick 23 s (before the engine's result was trimmed, Dec 6, 2026: 13.5 s, 44 s, 20 s, 58 s); more than 8
      workers saved about 13% at 100% CPU, so the cap stays 8. Before a sim the box says "Select a raid composition above and click \"Sim Raid\""; while one runs, the game's log-in dialogs drawn plain, early-2000s web style (a
      black box with a gold double rule and Cancel, no backdrop: Connecting, Retrieving raid information, Logging in to the
      raid, then the fights with a segmented gold progress bar, its % to the right; each early stage stays 1.5 s so it can be read; a failure is "Disconnected" with Okay); then a chart like the Sims page's DPS chart (a
      row per simmed player, best first: icon, name, a bar in the class colour, the DPS and its change, or NEW for a player swapped in (a player moved to another group, matched by spec, keeps their change and is listed as moved under Since the Last Sim); rows grow to the box's height; hover a row for its share of
      the raid, rank, change in DPS and % and build) and beside it the
      raid's total with its ± (95% margin, beside it), the Curse(s), Judgement(s) and Blessings used, a heading each ("Best ..." when the sim had a choice; spells with their icons, hoverable, in yellow; classes in their
      colours), beside the Curse / Judgements "Missing Buffs" (since Dec 6, 2026: the damage buffs and debuffs a DPS player's Sims-page preset counts on that this raid doesn't give them, by `RC_SLOT` slot, most missed first; a slot's usual spell shown (`RC_MISS_PREF`: Sunder Armor, Faerie Fire, Leader of the Pack), the others in its tooltip with who brings each and who misses it; left out: tanks, a Curse / Judgement / Blessing the raid's Warlock or Paladin chose against, a spec's own buffs, `RC_MISS_SKIP` and what the engine finds can't change that spec's damage: `builds.json`'s `noHelp`, below; until Dec 8, 2026 a guess by class, which listed Hunter's Mark for Enhancement) and the players out and in since the last sim. Sim Raid again with nothing changed (roster, scenario, length) adds 200 more fights to the result
      (new seeds, the buffs it already found; averages and ± over all of them, "400 fights"). Changes (green / red) show only between comparable sims: the same scenario,
      fight length and number of players; beside the raid's change ("over previous raid comp") a Revert changes button (WoWSims' swap arrows, white, gold on hover)
      (since Dec 6, 2026) brings back the previous sim's roster, names and result, the current one becoming the previous
      (so it toggles). The scenario and fight-length buttons have the page's own tooltips (what each fights). Under the chart
      and buffs, "DPS Over Time" (since Dec 11, 2026, after Warcraft Logs' damage graph; no heading since Dec 21, 2026): a line per simmed player (pets
      included) in the class colour, a second player of a class dashed, a third dotted, each second averaged over the
      fights and smoothed (a Gaussian average, 5 seconds either side: `RC_TL_SIGMA`; a 5-second rolling average looked jagged) and drawn as curves, the raid's Total line off at first; the legend toggles lines (hover
      one to pick it out), hover the plot for every line's DPS at that second. The engine counts it: `GO_TIMELINE` in
      `sync_raidsim.py` (patched into `dealDamageInternal`, `Cleanup` and `Simulation.run` for the wasm build only) totals
      each player's damage to the enemies per second, handed to the page in the result's `logs`; shared sims keep it
      (`tl` / `cover`, checked in `worker/src/sim.js`). Click a bar (Enter on it, or tap on a phone) for that player's breakdown in the chart's place (since Dec 11, 2026 headed as the Sims page's breakdown: a breadcrumb "Raid DPS › player ▾ › build › View Setup", Raid DPS going back to the chart, the player a menu of every simmed player, best first, and View Setup (the race until Dec 13, 2026) opening the build's Setup view on the Sims page in a new tab (`/sims?setup=<spec>|<build>&fight=<seconds>`, `#tanks` for a tank, read by `experiment.py`'s runtime and then dropped from the address), and on the right "Total DPS:" as the Sims page shows it): their abilities as the Sims
      page's breakdown (columns sort by clicking a heading; no Total row) (DPS, %, casts, average hit, crit, counted as WoWSims' own results page counts them; pets' abilities
      too), and beside them the Sims page's DPS for the same build, race and fight length (`builds.json` `pageDps`) and the
      buffs each has that the other hasn't, compared by the engine's buff slots (Moonkin Aura and Leader of the Pack are one
      in Forever, as are Sunder / Expose Armor and Faerie Fire / Curse of Recklessness: `RC_SLOT`), leaving out a spec's own
      buffs (an MM Hunter's Trueshot Aura: `RC_OWN`) and buffs that can't change its damage (melee ones for a caster, mana
      ones for a Warrior or Rogue). That column is drawn like the Curses / Judgements column above it (outlined gold headings,
      character-sheet lines, icon rows with names under), not the Claude dashboard look. The
      workers return each player's ability metrics; `simraid/names.json` (`{action key: [name, icon]}`) names them. Copy Link beside Sim Raid once there is a result
      (on foreverinfo.io only; breakdowns included) stores the raid and that result through the Worker (`worker/src/sim.js`) under an 8-character short link
      (`/raid/<id>` -> `/raid?<code>&sim=<id>`): its link preview is a chart of the result (`/raid-sim.png?<id>`) and its page shows the
      result (`window.__RCSIM`, "shared sim from <date>") without simming again, until the roster changes. Files: `tc/simraid/` (`raidsim.js` builds the request from the roster and runs the pool and the best-pick search,
      `worker.js` runs the engine, `wasm_exec.js` is Go's loader, `builds.json` the builds), copied by `build.py` to
      `web/simraid/`, and the engine `simraid/lib.wasm.gz` in the repo root (about 6.4 MB, published as it is, not through
      `web/`). `tc/sync_raidsim.py --work <harness work folder>` rewrites `builds.json`, `wasm_exec.js` and the engine from
      the race-sims harness's last rerun (its WoWSims checkout and `builds/`, the tank builds from
      `results/<date>-<commit>/tankdump/`): run it after every sims rerun so the raid sim matches the Sims page
      (`--no-wasm` refreshes only the builds, `--wasm-only` only the engine; the Nov 30 work folder,
      `rr/` in a Claude scratchpad, rebuilt the published engine byte for byte on Dec 6, 2026). It also measures each build's `noHelp` (`write_nohelp`, `--nohelp-only` alone, about 5 minutes: every buff and debuff the raid sim can give added alone to the build with no other buffs, at 1 and 3 targets; under 0.1% change counts as none. Dec 8, 2026: Hunter's Mark and Trueshot Aura help nobody (Hunters use their own mark; the engine ignores Trueshot as a raid buff), Blood Pact and Fortitude no DPS spec, Judgement of the Crusader only Paladins). It also writes `names.json`: a Go test it adds to the checkout for one native
      run (`GO_NAMES`, `sim/zzraidnames/`, removed after) sims each build alone at 1 and 5 targets and names every action
      it uses from the engine's spell data and the UI's item / spell database (icons too; `ICON_FIX` / `NAME_FIX` for the few
      it lacks); `build.py` puts those icons in `image-list.txt` for `fetch_images.py`. A DPS preset whose race the class can't play (WoWSims' Feral Cat preset is a
      Human Druid, which left the engine without base stats and the Cat about 10% low until Dec 5, 2026) gets the build's best
      race on the Sims page (`fix_race`); the Sims page itself never used the preset's race (it sims every race). The engine is built with `-tags with_db` (the item database inside),
      `-trimpath`, and one Go file the script adds for the build only (`raidSimJsonProgress`: the raid sim with JSON in and
      out and a progress callback, returning a Promise; the result trimmed first to what the
      page reads: every ability rank kept a row against every unit in the raid, 34.5 MB of JSON for 20 players that took
      about 4 s per call to write; and, since Dec 6, 2026, the raid's Judgements (`GO_JUDGE`: from a Paladin the page
      doesn't sim) no longer on every target: one Paladin judges the first target before the pull and a new one each
      8 sec (Judgement's 10 sec cooldown with Improved Judgement), round the targets, each lasting the debuff's 40 sec, so
      all 5 of the AoE scenario stay covered once judged; one target unchanged, results identical). It also raises WoWSims' 200-auras-per-unit guard to 5000 for the
      build (the boss holds every player's debuffs and DoTs, one aura per rank, and 20 players passed 200: "Over 200
      registered auras when registering Fireball Rank 12-17!")
  - Data sync scripts (run from `tc/`, need internet):
    - `sync_talents.py`: updates the `<class>.json` files from Wowhead's WoW Forever talent feed
      (position, ranks, icon, prerequisite and each rank's full text, stored as a 9th field
      that `build.py` shows as-is)
    - `sync_spells.py`: updates the spellbook (`spells_raw.json`, `ranks_raw.json`,
      `rank_tips.json`) from each rank's tooltip. The spellbook holds what the beta's class trainers teach (Wowhead's
      talent feed). A spell a trainer now teaches that the spellbook lacks is added when Wowhead's spellbook change page
      gives its tab (a Classic spell); a brand-new Forever spell has no tab there (tab 0), so it is listed under "To check
      by hand" to be placed by hand, as are rank-count and level changes of spells already in the spellbook. Wowhead's
      spellbook pages also list spells Forever removed (Detect Magic, Curse of Shadow...): those are rightly left out
    - `sync_racials.py` (after `changelog.py`): compares each racial trait's Wowhead tooltip (spell ids in `TRAIT_IDS`)
      with the copy saved last run in `racials_wh.json`. A trait the site shows exactly as Wowhead words it is updated in
      `racials.json` automatically; one worded by hand (Eureka! and Expansive Mind merge their per-class versions, Touch of
      the Grave its two proc chances; Touch of Weakness and Hex of Weakness fix
      Wowhead's typos) is never overwritten but listed under "Racials: needs a look" in the pull request. Racial changes are
      summarised in the pull request report only, not on the Class Changes page (the developers don't plan to change
      racials after launch; what `client_changes.py` finds in a racial's client files isn't shown there either, only in its
      own section of the pull request). It also reads Wowhead's race pages and lists any racial added or removed there. Priest racial spells
      follow the spellbook text (`spells_raw.json`)
    - `sync_legacy.py`: rewrites `legacy_raw.json` from Wowhead's Legacy Calculator data feed (nodes, ranks, rank texts,
      points needed, cast time / cooldown, the arrows between nodes; positions are Wowhead's grid of 750 units a slot,
      stored as 14 + slot * 92) and lists what changed. The feed doesn't say how many points an arrow needs, so existing
      links keep the site's number (1; Reagent Economy 2) and a new link gets 1 and is listed to check
    - Formulas left in Wowhead's text ("[20.3077 + (0.2 * Attack Power)] to [...]") are worked out by `textfix.tidy_formula`
      (`tidy_linear`, Dec 22, 2026) as "20 to 24 (plus 20% of your Attack Power)", for talents and (through `spellbook.clean`) the
      spellbook
    - `fetch_images.py`: after a build, downloads any icon in `web/image-list.txt` the repo lacks
    - `changelog.py`: when Wowhead has a new beta build, adds its talent and spell changes per class to
      `changes.json` (shown on the Class Changes page, one entry per build, with a picker for older ones). It reads
      Wowhead's WoW Forever change pages (`wowhead.com/forever/changes/talents/<class>?vs=<build>` and
      `.../spellbook/...`), which hold every build's tooltips, and marks each change a buff, nerf or other change as a
      best guess from the numbers. It also keeps `version.json` (beta version, build and the date it appeared, shown
      bottom left like WoW's login screen) in step with Blizzard's patch server. `--dry` previews;
      `--rebuild --date=YYYY-MM-DD` rebuilds the history (the date is the latest build's, which Wowhead doesn't list) as far back
      as Wowhead still has builds (only its last four or so, from the oldest one an update of ours ends on); older updates are
      kept as recorded. Builds released the same day are one update (`merged` lists the day's earlier builds, whose old
      `/changes?<class>:<build>` links still open it).
      Its "Needs a look" scan flags changes that look like data errors (a number changing 3x or more, every rank suddenly
      showing the same number, values becoming 0, leftover formulas, removals); the daily job puts that list at the top
      of the pull request. Wowhead's data is sometimes wrong (Thick Hide, Oct 8: 180 armor per level at every rank, in
      game 1 / 2 / 3): once checked in game, a wrong Class Changes entry is corrected in `changes_fixes.json` (applied on
      every run, so rebuilds keep it) and a wrong talent text in `TEXT_FIXES` in `build.py` (a wording slip, such as Booming Voice's "Rage cost by of", in `WORD_FIXES`)
    - `client_changes.py` (run by `changelog.py`; on its own it prints what the next run adds): the Class Changes page's
      second source, WoW Forever's client tables (DB2), which wago.tools serves as CSV for each build of Blizzard's `wowf`
      product (`wago.tools/api/builds`, `wago.tools/db2/<table>/csv?build=1.60.1.70685`). It compares two builds for the
      spells the site shows (every rank of the talents, matched by Wowhead's talent feed's spell ids, the spellbook, the
      racial traits in `sync_racials.TRAIT_IDS`, and the spells they trigger, e.g. a talent's root) and words what no
      tooltip shows: diminishing returns group, mechanic, dispel type, spell power / attack power coefficient, global and
      internal cooldown, the spells a talent affects, a triggered effect's values. It leaves to Wowhead a number a tooltip
      quotes (`$s1`, `$d`... in the client's descriptions) and the cost / range / cast time / cooldown / level rows (the
      site shows Wowhead's, hotfixes included). Each sentence ends with a "†" (the page's footnote "found in the game's
      client files") and joins Wowhead's entry for that talent or spell, or becomes its own entry. Racial traits are compared too, but `entries()` leaves them out of the page
      (`racials=True`, used by the script's own report, keeps them). `version.json`'s `client` is the last client build compared, each `changes.json` update
      lists the client builds it covers (`client`), and a client build Wowhead has no build for becomes an update of its
      own (`source: "client"`). `py changelog.py --dry --client=70658` checks the merge for builds 70658 → latest.
      Server hotfixes are in no client table (they come from the realm, cached in the game's DBCache.bin): Blood Fury's
      2 min cooldown is still 3 min in 70685's table, so a client change that disagrees with the site's tooltip row is the
      server's to decide and isn't listed. Client changes before 70532 aren't recorded (wowf builds start at 70245)
  - `experiment.py` + `experiment/`: the Simulations page (`/sims`, linked bottom right on every page by a red "Sims" button, flat like the pages' other red buttons since Dec 6, 2026: `.xp-link` in `template2.html`, `.xp-quit` in `experiment.CSS`): DPS /
    Healing / Tanks race sims. `experiment/` is the only source: the page (`page.html`), its scripts and its datasets
    (`data/<id>.json`); edit them there and rebuild. `experiment.py` stands in for the dashboard runtime the page was first
    written for and `build.py` writes `web/sims.html` (since Dec 11, 2026 it renames the builds as it embeds the datasets: `BUILD_NAMES` / `BUILD_DEFAULT`, WoWSims' preset names less their gear tag, "Fury (Pre-BiS)" -> "Fury DW", the tanks' "Default" -> Bear / Protection; the datasets keep the harness's names, and the Raid page's `RC_BUILDN` does the same for `builds.json`) (listed in `sitemap.xml`), plus `web/experiment.html`, which forwards the old `/experiment` address to `/sims`. The home page's theme carries over: with Hallow's End picked (localStorage `theme` = `w`), Sims and Census show the
    graveyard background too (`experiment.HALLOW_BG` / `HALLOW_JS`, used by `census.py` as well). Since Dec 21, 2026 Sims, Census and Raid
    have the three theme buttons too (`experiment.theme_buttons()`: bottom left over the version stamp, phones at the blue bar's left end). The page began as the "Forever Race/Spec
    Comparison" dashboard artifact (https://claude.ai/artifact/KhLhWEBf6f1ceiUyotPXUB), which is now an archive (last
    synced Oct 28, 2026, before the build renames): don't update it or copy from it. Every build is simmed in its WoWSims preset pre-raid gear (a "Classic pre-raid" Gear switch
    and its `data/pb_<id>.json` datasets were removed Nov 30, 2026) and, since Dec 19, 2026, in WoWSims' raid best-in-slot sets:
    the DPS and Tanks tabs' ranking boxes have a Gear switch (Pre-raid / Raid BiS, `params.gear`, the whole tab follows it but
    Sims vs Logs). Raid BiS reads `data/bis_<id>.json` where one exists (`dash.data(id, gear)` in `experiment.py`'s runtime),
    which `experiment.py` doesn't embed: it writes them to `web/sims-bis.json` (about 4.7 MB, published next to `sims.html`),
    fetched the first time Raid BiS is picked. Specs WoWSims has no raid set for stay in the ranking, greyed, "No raid set from
    WoWSims yet" (`addPreRaid` in `page.html`, which also gives each BiS bar's tooltip its pre-raid value and what raid gear adds).
    The Dwarf hit trade differs per gear (`DWARF_TRADE_BIS`; Tanks: `REGEAR_TIP_BIS`). The harness's `gen_builds.py gear=bis` and
    `RACE_GEAR=bis` make the BiS sims (its README, "Dec 19 rerun"). The datasets come from the race-sims harness
    (`C:\Users\austi\Documents\GitHub\race-sims-harness`). `data/setup.json` (and `tankSetup.json` for the Tanks tab) hold each build's gear, talents, consumables, buffs and
    settings, and each race's character sheet (`stats`, from the harness's `scripts/shape_stats.py`), for the ability breakdown's "Setup" view (item icons saved in `images/icons/`; its links go to
    Wowhead and show Wowhead's tooltips, loaded in `experiment.py`'s head), written by the harness's
    `scripts/shape_setup.py`. `data/timeline.json` / `tankTimeline.json` hold the breakdown's "Timeline" (damage over time) and
    "Casts" views (10 single runs per build and fight length, read from the sim's combat log), written by the harness's
    `scripts/shape_timeline.py` (README "Casts and damage over time"). The Racial Bonus boxes' target switch (1 to 5 targets) reads `data/simsTargets.json` and
    `tankRunsTargets.json`: every race and the no-racials baseline at 2 to 5 targets, from the harness's
    `scripts/shape_race_targets.py` (README "Every race at 2 to 5 targets"). The DPS / Tanks ranking chart keeps each spec's 1-target build (its best at 1 target for the fight length picked) at 2 to 5 targets too (`targetItems` in `page.html`, since Dec 13, 2026), so the bar and its tooltip's "1 / 2 / 3 / 4 / 5 targets" row are the same build; until then each target count took its own best build (Arcane at 5 targets showed Arcane's 1951 on the bar beside Arcane Fire's 1704 in the tooltip)
  - Sims vs Logs (Dec 13, 2026): a box on each Sims tab (under Sim Results by Build on DPS and Tanks, which is now open at
    first too: `data-fold` makes a box foldable but open; over About the Data on Healing), drawn by `experiment/logs.js` from
    `experiment/data/logs.json`: each spec's rank in the sims beside its rank in Warcraft Logs Forever's parses, and a
    colour-graded +/− of the places it moved. Both sides are shares of each boss's best spec (100%), averaged over the bosses
    picked, each weighted by its parses (logs are raid gear and real fights: never compared as raw numbers). Single-target
    bosses only (`profile` 'single' in logs.json: Hyjal Summit's Time-Lost Battalion, Anara Chillwind, Tracker Stillwind,
    Ancient of Decay; Barrow Deeps' Amethrax, Chillhowl, and since Dec 17, 2026 Del'lynar Songwood), against the 1-target sims: since Dec 13, 2026, the owner wanting
    nothing shown that can't be shown to be accurate. Earlier that day Cleave / AoE / All bosses buttons compared add
    bosses with a blend of the 1- and 2-target sims by the boss's damage ratio (1.4 = the 1-target sim plus 40% of the
    spec's gain at 2), but the ratio can't tell switching to an add (no extra damage) from cleaving it: the typical spec
    gains about 13% from a second target all fight, yet Bandalar's adds took 42% extra, so the blend was a guess. The
    title is a breadcrumb, "Sims vs Logs › 20-man ▾", a menu of the raids (Hyjal Summit 20 / Barrow Deeps 10); the only
    box has no buttons: each boss is compared with the sims at its kill length (`kill` in logs.json: the median length of
    its top 300 damage parses, from Warcraft Logs' Rankings tables, measured since Dec 13, 2026; the sims' 1 / 2 / 3 / 5
    minute values joined by a straight line, held at 5 min for longer kills such as Time-Lost Battalion's 5:24). A fight
    length switch until then let a 1 minute sim stand against kills of 2:18 to 5:24. 99th percentile only (owner, Dec 13, 2026: the sims play perfectly, so
    the logs' best players are the match; the data still holds the 95th). The table is styled as Sim Results by Build
    (gold headings, 11px); the note "99th percentile parses on 4 single-target bosses vs Patchwerk-style sims of comparable fight length. The last column ..." (owner's wording) (hover the boss
    count for the bosses and their kill lengths). Warcraft Logs is credited in each tab's About the Data (a Logs block, since Dec 13, 2026; the box's own note leaves the source out on purpose, owner's choice) and on Legal Documents.
    Each spec's sims value is its best build at one target at that fight length, kept at every target count (since Dec 13, 2026, as on the DPS chart). Healers against the healing sim's solo HPS at the raid's size, every encounter and damage level averaged; tanks by DPS. A spec with under 300 parses on the bosses
    picked is greyed. Refreshed by hand like the census: paste `tc/logs_snippet.js` into the console on
    forever.warcraftlogs.com (past its "I am a human" check; about 170 requests), then `py sync_logs.py` (reads
    Downloads/wcl-forever.json) and rebuild. The snippet also reads each boss's Rankings (3 pages of 100) for `kill`. `sync_logs.py` sorts the bosses by the DPS specs' median damage over their
    median damage to the boss (1.0 single target, to 1.12 still single, to 1.5 cleave, above AoE; a council set by hand in
    `PROFILE_FIX`: Council of Thorns and, since Dec 17, 2026, Barrow Deeps' Ravus and Darlissa, whose ratio can't see their other bosses, and since Dec 24, 2026 Sylvestris Dusksong and Khalith the Dreadspinner, whose adds Warcraft Logs began counting as boss damage; `targets` / `TARGETS_FIX` are no longer read) and leaves out bosses with no statistics yet (Warcraft Logs waits for 50 kills). A script outside the
    browser gets Warcraft Logs' bot check; their API needs a client key the owner would make, for a scheduled refresh
  - `census.py` + `census.html` + `census.json` + `census_history.json`: the Population Census page (`/census`, a red "Census" button stacked
    above "Sims" on every page): characters by race and class per region and ruleset, from Raider.IO's census
    (https://forever.raiderio.com/population: the characters Raider.IO tracks, levels 10-60). `census.json` is a hand-saved snapshot (`date`,
    `counts[region or region|ruleset][class][race]`, `counts60` the same at level 60 only (the page's one All / 60 Only switch, top right next to the filtered character count; the boxes' titles show only the filters picked), `prev` the class and race counts of the copy taken 7 days earlier, from `census_history.json` (the green / red arrows on the class and race bars: change in share over those 7 days; the nearest copy 6 to 8 days back if that day was skipped, else Raider.IO's latest weekly count at least 7 days old; shown from 0.2 points, never under 1,000 characters), and `levels`: characters, level 60 and median level per key), refreshed by
    hand in two steps: paste `census_snippet.js` into the browser console on forever.raiderio.com/population (150 requests, about
    2.5 minutes; it downloads `census-raiderio.json` with the data their page loads), then `py sync_census.py` (reads it from Downloads, `--dry` to
    preview) and rebuild. Their site refuses scripts (HTTP 403), so the fetching stays in the browser; nothing refreshes it
    automatically. Refreshed daily (from Nov 23, 2026). `census_history.json` (written by `sync_census.py`, embedded in the page) keeps
    the counts over time: `days`, one entry per refresh date (all kept), and `weeks`, Raider.IO's weekly history (dated by the
    Sunday each week ends; Raider.IO labels a week by its Monday but stores the total at its end), each
    `{date: {level: {key: [Alliance's classes, Horde's classes, races]}}}`, plus `pairs`, each refresh's full race x class counts
    (Raider.IO's weekly history has none), all kept since Dec 13, 2026 (about 18 KB a day; only 14 days until then, the
    older ones put back from git history, so they start Nov 19), copied into `prev` as `pairs` for the All Race/Class
    Combinations list's change column at 7D (a refresh 6 to 8 days back) and into census.json's `prevPairs` for its 1M / 6M /
    1Y buttons (`PAIR_BACK` in `sync_census.py`: 30 days back give or take 3, 182 and 365 give or take 7; a button greyed
    until a refresh that far back exists, its tooltip saying from when: 1M about Dec 19, 2026, 6M May 2027, 1Y Nov 2027); it feeds the arrows and the "Over Time" graph. A skipped day (no refresh between two that have one) gets an estimate in `days` and `pairs`, each count on the
    straight line between the refreshes either side (one skipped day: their midpoint), listed in `estimated` (since Dec 6, 2026;
    redone from the real refreshes every run); the page says "(estimated)" on the graph and in the arrows' tooltips, and
    Raider.IO's own weekly count wins for a date it has. The graph's
    points aren't in the page: `build.py` writes `web/census-history.json` (`census.history()`: every point of the last 90 days, one a
    week before that), published next to `census.html` and loaded once the page shows (Factions /
    Classes / Races, Characters / Share; time ranges 7D / 1M / 3M / 1Y / All, each
    greyed out until the history is longer; zoom by scrolling over the graph (which never scrolls the page) or a pinch, then drag or use the scrollbar under it).
    Under the race x class table, "All Race/Class Combinations" (folded at first, like the Sims page's "Sim Results by Build"; for the region, ruleset, faction and levels picked, as the boxes above): one row per
    race and class, ranked by characters, searchable and sortable, with % of all / class / race and the change in % of all over 7 days, 1 month, 6 months or 1 year (buttons beside the search box). Drawn as the Sims page's Sims vs Logs table. Framed like the Sims page (`experiment.CSS`, then `experiment.SKIN` after each page's own styles: the main site's look, Verdana, near-black boxes with a thin gold trim, gold titles, red / iron switches; keep both pages free of the Claude dashboard's warm greys, white pills and token names); `build.py` writes
    `web/census.html`. Links pick filters: `/census?mage,eu,pvp,horde,60` (a class, a race slug such as `nightelf`, one or more regions (`us,eu`: their counts are added up),
    one or more rulesets (`pvp,rppvp`, the same), a faction, `60` for level 60 only; the older per-box `classes60` / `races60` / `factions60` / `table60` / `list60` / `graph60` turn it on too)
  - Legacy tree art (Dec 11, 2026): the in-game Legacy window has none, so each tree wears a crop of an original loading
    screen (Professions: Deeprun Tram's gnome; Adventure: the "Dungeon" torch-bearer; Resourcefulness: Blackrock Spire's
    orc), made by `art/legacy_bg.py` from the game files on wago.tools: `images/backgrounds/legacy-<tree>.jpg` (tall: side
    by side from 1181px and on phones, the subject below the icons) and `legacy-<tree>-wide.jpg` (stacked, 821-1180px).
    `build.py`'s `LEGACY_ART` names them; `template2.html` sets `--art` / `--art-w` and picks one by width (`--art-x`)
  - `bg.jpg`: page background, embedded as base64 (`bg.orig.jpg` and `bg_source.png` are originals)
  - `art/`: logo/banner, fonts, cursors and favicon source files. `build.py` does
    not read these; they are already inlined in `template2.html` as data URIs.
    To change one, re-encode it and replace the data URI in the template. `art/skyborne_icon.py` makes the Horde Skyborne
    portrait (`images/icons/race_bloodelf_female_skyborne.jpg`, a female Blood Elf recoloured Skyborne blue, also embedded in
    `experiment/race_icons.js`); `art/bloodelf_icon.py` the Alliance one (`race_bloodelf_male_tbc.jpg`). Gnome and Night Elf use
    the female portraits. The home page logo (since Dec 7, 2026; desktop and phones) is "Forever Info!":
    `images/logo-bang.png` / `images/logo-hallow-bang.png` (copies of `art/banner_title_bang.png` / `art/banner_hallow_bang.png`,
    made by `art/logo_bang.py`, which reuses `art/murloc_logo.py`'s letters and spacing; it prints the Hallow's End
    command). The turning murloc head (`images/murloc-head.png`: 24 frames side by side, stepped through by CSS, after
    the 2006 worldofwarcraft.com logo's turning globe; `art/murloc_logo.py <frames dir>` made it from 24 turntable frames
    of Wowhead's 3D viewer, how they were taken in its docstring, the frames not kept) wears sunglasses like the box logo's
    (`images/murloc-shades.webp`, full resolution: `art/murloc_shades.py` turns one 3D model of the shades with the head, its eyes fitted to positions measured by hand, over the viewer's frames, kept cropped in `art/murloc_frames/`) and peeks up
    from the home page's bottom right corner (`.home-mur`, 96px tall; desktop only; the home page has no footer; centred
    and 120px until Dec 7, 2026). From
    earlier that day the logo was "Forever <head> Info.io" (`images/logo-io.png`, the head turning in a gap in it).
    The earlier logo without the BETA! sticker (`images/logo-nobeta.png`, `art/banner_title_nobeta.png`) is the source
    it is cut from and is still what the link preview (`art/og_image.py`) uses.

## How the build works

`build.py` must be run from inside `tc/` (it uses relative paths):

1. Loads the class JSON files, fixes Wowhead placeholder values (`fix_desc`),
   applies the hand `OVERRIDES`, and works out per-rank values (`ranks.per_rank`).
   It prints `problems: [...]`. This should be `[]`.
2. Builds the Legacy tree and the spellbook (`spellbook.build()`).
3. Replaces the placeholders `/*DATA*/`, `/*BG*/`, `/*RACIALS*/` and `/*SPELLBOOK*/` in each template and writes:
   - `../Forever-Talents.html` (from `template.html`)
   - `../Forever-Talents-Classic-Style.html` (from `template2.html`)
4. Turns the Classic-Style page into the web version: Wowhead image URLs
   (`wow.zamimg.com`) become local `images/...` paths, and the GoatCounter
   analytics snippet is added before `</head>`, along with the icon links and the link-preview (Open Graph) tags,
   which point at `https://foreverinfo.io/`. The preview picture `images/og.png` is made by `tc/art/og_image.py`;
   `favicon.png`, `favicon.ico`, the larger icons (`apple-touch-icon.png` for iPhone bookmarks, `favicon-48.png` / `favicon-96.png` for Google results, `icon-192.png` / `icon-512.png` for Android; all made by `tc/art/touch_icon.py`; the browser-tab icons (`favicon.png`, `favicon.ico`) are transparent behind the murloc, the rest sit on black, since home screens and Google fill transparency with white; after changing them, bump `ICONV` in `build.py` so browsers fetch the new files), `site.webmanifest` (Android home screen), `404.html` (GitHub Pages shows it for any address that doesn't exist; `build.py` writes it from `tc/page404.html` with the main page's parchment textures, styled after the Burning Crusade-era WoW site's 404 page: our red-bar parchment panel inside the 2008 frame (`experiment.oldframe`, filled in by `build.py`'s `_framed()`) with the site's background along the top, the panel running from the top iron down to the bottom iron), `privacy.html`, `legal.html` and `policies.html` (the Raid page footer's Online Privacy Policy, Legal Documents (credits and disclaimers: Blizzard, Wowhead, WoWSims, Raider.IO, wago.tools) and Policies (a joke code of conduct); `build.py` writes them from `tc/pageinfo.html`, framed as the 404 page, with their text in `tc/pages/<name>.html`), `robots.txt` and `sitemap.xml` sit in the repo root. The head also gets a WebSite structured-data tag naming the site "Forever Info" for Google results. It asserts that no `zamimg` URLs
   remain, then writes:
   - `../web/index.html`: the site
   - `../web/<section>.html`: the same page for each class, `legacy`, `racials`, `spellbook` and `changes`, with its own
     title, description and link-preview tags
   - `../web/image-list.txt`: `url|local path` lines for every image the site needs

Because `tc/..` is the repo root, all of these outputs land in the repo root
(`Forever-Talents*.html`, `web/`). `.gitignore` excludes them; only `index.html`
is published.

All text files are read and written as UTF-8 with LF line endings, so the output
is the same on every OS.

## Rebuilding the site

On this Windows machine, Python is `py` (`python`/`python3` are Store stubs).
Elsewhere use `python3`.

```bash
cd tc
py build.py
cp ../web/*.html ../web/*.json ..
cp ../web/simraid/* ../simraid/
```

Check with `git diff --stat`: normally only the published pages (`index.html` and the section pages) and the source files you
edited should change. If you add talents or spells with new icons, check
`web/image-list.txt` and add any missing images under `images/`.

Sanity check: rebuilding the current, unchanged sources reproduces the committed
`index.html` byte for byte.

## Page addresses

On the website every page has its own address: `/rogue`, a build as `/rogue?05-0-55002`, `/racials?nightelf`,
`/spellbook?rogue` (one spellbook per class, no race: older `?rogue:human` links drop the race), `/changes?rogue:70291` (`linkFor` / `curLink` / `setLink` in `template2.html`; inside the page
each address is still one "link" string such as `rogue:05-0-55002`). Old `#rogue:05-0-55002` links still open and are
moved to the new address; the offline `Forever-Talents*.html` files keep the `#` form. A build link holds points only,
so `loadCode` makes up its Talent Order (since Dec 13, 2026): the tree with the most points first, each tree from the top
row down, every talent filled before the next. A build opened from the Sims page (told by `document.referrer`) starts with
Talent Order folded. `404.html` sends section addresses
with a slash after them (`/rogue/`, `/spellbook/rogue/human`) to the right page. GoatCounter counts each page by its
address (`/rogue`; home is `/`).

## Committing

Commit and push straight to `main`. GitHub Pages deploys from there.

## IndexNow (Bing)

`.github/workflows/indexnow.yml` runs after every push to `main` that changes `index.html` (including merged sync pull
requests): once GitHub Pages has published, it tells IndexNow (Bing, Yandex...) that https://foreverinfo.io/ changed. It
needs the IndexNow key file in the repo root, `<32 hex characters>.txt` containing that same key (public on purpose);
without it the workflow does nothing.

## Raid link previews (Cloudflare Worker)

`worker/` is a Cloudflare Worker on `foreverinfo.io/raid*` only: it gives a shared raid link a picture of its roster
(`/raid-preview.png?<code>`, drawn by `worker/src/roster.js`) in the page's link-preview tags, stores shared Raid DPS Sim
results (`POST /raid-sim-share`, KV key `sim:<id>`, chart `/raid-sim.png?<id>` drawn by `worker/src/sim.js`), and makes the page's
Copy Link short links (`/raid/<id>`, rosters kept in Cloudflare KV; anywhere else Copy Link copies the long link). `worker/src/specs.js`
copies the page's specs (link-code order, icons, class colours) from `tc/raid.html`: change both together.
`.github/workflows/raid-preview.yml` tests it on every push to `worker/` and deploys from `main` once the
`CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` secrets exist. Setup (moving DNS to Cloudflare) is in `worker/README.md`.

## Automatic data sync

`.github/workflows/beta-sync.yml` ("Data sync" in the Actions tab; the file and its `beta-sync` branch keep their beta-era names) runs twice a day, 10:00 PM and 10:30 AM US Eastern (and on demand from the Actions tab): it runs the
sync scripts, `talent_meta.py`, the build and `fetch_images.py`, and if anything changed opens a
pull request on the `beta-sync` branch with a report of what changed. Merging it publishes the
update. The repo setting "Allow GitHub Actions to create and approve pull requests" must be on.
