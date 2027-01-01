# The data files and the sync scripts

Read this before changing talents, spells, racials, Legacy, Class Changes or the Advanced tooltips, before reviewing a "Data
sync" pull request, and before touching a script here. Each script's docstring has its options. Run them from `tc/`; they
need internet.

## Data files in `tc/`

| File | Holds | Kept current by |
|---|---|---|
| `<class>.json` (nine) | talent trees, each rank's full text as the 9th field, shown as it is | `sync_talents.py` |
| `talent_meta.json` | cost / range / cast time / cooldown per rank of active talents | `talent_meta.py` |
| `spells_raw.json`, `ranks_raw.json`, `rank_tips.json` | the spellbook: spells, each rank's text, each rank's cost / range / cast time / cooldown (a single-rank spell's as rank 1) | `sync_spells.py` |
| `racials.json`, `racials_wh.json` | racials as the site words them; Wowhead's wording at the last run | `sync_racials.py` |
| `legacy_raw.json` | the account-wide Legacy tree | `sync_legacy.py` |
| `formulas.json` | the Advanced tooltips' rows | `sync_formulas.py` |
| `changes.json`, `changes_fixes.json`, `version.json` | Class Changes, its hand corrections, the version stamp | `changelog.py` (the fixes by hand) |
| `assets.json` | the hand list of icons and talent backgrounds for `image-list.txt` | by hand |
| `raidcomp.json` | Raid Composition ([raid.md](raid.md)) | by hand |

## When Wowhead is wrong

Its data is sometimes wrong (Thick Hide, Oct 8: 180 armor per level at every rank, in game 1 / 2 / 3). Check in game, then
correct it by hand, so the next sync doesn't undo it:

- a wrong talent text: `TEXT_FIXES` in `build.py` (a wording slip: `WORD_FIXES`). Each stops by itself once Wowhead is right;
- a wrong cost / range / cast time / cooldown row of a talent: `META_FIXES` in `build.py` (Oath of Light's cost). Stops by itself too;
- a wrong Class Changes entry: `changes_fixes.json`, applied on every run, so rebuilds keep it. **`build` names the id of the
  update the entry is in**, a late hotfix's (`71346-1215`) included.

Formulas left in the text ("[20.3077 + (0.2 * Attack Power)] to [...]") are worked out by `tidy_formula` in `textfix.py`
(`tidy_linear`) as "20 to 24 (plus 20% of your Attack Power)", for talents and, through `clean` in `spellbook.py`, the
spellbook.

## The scripts

**`sync_talents.py`**: position, ranks, icon, prerequisite and each rank's text, from Wowhead's WoW Forever talent feed.
**`talent_meta.py`**: re-run it when talents change; `build.py` flags any name that no longer matches.

**`sync_spells.py`**: the spellbook holds what the class trainers teach (the talent feed).

- Which tooltip is which rank comes from the client's own "Rank N" (`Build.copies` in `client_changes.py`: the spell the
  player casts, not a copy an effect casts). With wago.tools down, ranks are matched by level that run.
- A new spell is added when Wowhead's spellbook page gives its tab (a Classic spell). A brand-new Forever spell has no tab
  there, so it is listed under "To check by hand" to be placed by hand.
- **Listed under "To check by hand", never changed or deleted**: a spell no longer taught, ranks and levels that differ from
  the trainers', tooltips that couldn't be fetched. What has been reviewed is in `KNOWN_EXTRA` and `KNOWN_LEVELS`.
- Wowhead's spellbook pages also list spells Forever removed (Detect Magic, Curse of Shadow...): rightly left out.
  `DROP` in `spellbook.py` leaves out the ones no trainer has.

**`sync_racials.py`** (after `changelog.py`): compares each trait's Wowhead tooltip (`TRAIT_IDS`) with `racials_wh.json`.

- A trait the site shows exactly as Wowhead words it is updated by itself.
- **One worded by hand is never overwritten**: Eureka! and Expansive Mind merge their per-class versions, Touch of the Grave
  its two proc chances. A change to one goes on the pull request's "Needs a look" list and stays there (`pending` in
  `racials_wh.json`) until `racials.json` is edited; when no edit is needed, delete its `pending` entry.
- Touch of Weakness and Hex of Weakness fix Wowhead's typos; Priest racial spells follow the spellbook's text.
- **Racial changes are never put on the Class Changes page**, only in the pull request's report: the developers don't plan
  to change racials after launch. A racial added or removed on Wowhead's race pages is listed there too.

**`sync_legacy.py`**: Wowhead's Legacy Calculator feed. Positions are Wowhead's grid of 750 units a slot, stored as
14 + slot * 92. The feed doesn't say how many points an arrow needs: existing links keep the site's number (1; Reagent
Economy 2), a new link gets 1 and is listed to check.

**`fetch_images.py`** (after a build): downloads icons the repo lacks; what fails goes on "Needs a look".

## Class Changes: `changelog.py`

Reads Wowhead's change pages (`wowhead.com/forever/changes/talents/<class>?vs=<build>` and the spellbook's), which hold every
build's tooltips, and marks each change a buff, nerf or other as a best guess from the numbers. `--dry` previews.

- **One update per day with a build**, dated the day the build came out in US Eastern (wago.tools' time). Builds of the same
  day are one update; `merged` lists the earlier ones, whose old `/changes?<class>:<build>` links still open it.
- **The page's menu lists a class's updates from the last month only, and only those that changed it** (owner, Dec 31, 2026),
  counted back from the visitor's own date. The file keeps them all: a link to an older update still opens it.
- **Late hotfixes**: Wowhead keeps rewriting the live build's data as hotfixes land. What it adds after the site recorded the
  build becomes an update of its own, dated the day the sync first saw it: id `71346-1215` (the build, then month and day),
  `source: "hotfix"`. It joins an update already dated that day. Blizzard's hotfix list is the check for these.
- **"Needs a look"** (`../needs-a-look.md`, put at the top of the pull request): changes that look like data errors (a number
  changing 3x or more, every rank suddenly the same, values becoming 0, leftover formulas, removals), late hotfixes,
  hand-worded racials that changed and icons that couldn't be downloaded. It only flags.
- `--rebuild --date=YYYY-MM-DD` rebuilds the history as far back as Wowhead has builds (its last four or so); older updates
  are kept as recorded.
- `version.json`: the version, build and its date, shown bottom left like WoW's login screen, kept in step with Blizzard's
  patch server; `client` is the last client build compared.
- The line under an entry's name uses a comma, never " · ".

### The client tables: `client_changes.py`

The second source: WoW Forever's DB2 tables, served as CSV by wago.tools for each build of Blizzard's `wowf` product. It
compares two builds for the spells the site shows (and what they trigger) and words what no tooltip shows: diminishing
returns, mechanic, dispel type, coefficients, global and internal cooldown, the spells a talent affects.

- Each sentence ends with "†" (the page's footnote) and joins Wowhead's entry, or becomes its own.
- What a tooltip quotes, and the cost / range / cast time / cooldown / level rows, are left to Wowhead.
- **Server hotfixes are in no client table** (they come from the realm), so where the client disagrees with the site's tooltip
  row the server decides and nothing is listed: Blood Fury's 2 min cooldown was still 3 min in 70685's table.
- A client build Wowhead has no build for becomes an update of its own (`source: "client"`).
- `entries()` leaves racials out; `racials=True`, the script's own report, keeps them.
- `py changelog.py --dry --client=70658` checks the merge from build 70658 on. Client changes before 70532 aren't recorded.

### Advanced tooltips: `sync_formulas.py`

After `sync_legacy.py`. For each rank of every talent and spellbook spell: spell power / attack power coefficients (per tick
with the total; a triggered spell's too, Arcane Missiles' missiles), growth per level up to 60, school, mechanic, dispel
type, diminishing returns group, proc chance, internal cooldown, an unusual global cooldown, and the spells a talent changes
(`Affects`). `build.py` publishes it as `adv-tips.json`.

- Not in the client: most attack power scaling and the server-scripted ground effects (Blizzard, Rain of Fire, Hurricane,
  Consecration). A Physical effect's "coefficient" isn't spell power and is left out.
- With wago.tools (or the trainer feed) down, `formulas.json` is kept as it was and the next run catches up.
- The client holds several copies of some spells; `Build.copies` picks the one players cast, the same one every run.

## The daily job

`.github/workflows/beta-sync.yml` ("Data sync" in the Actions tab; the file and its `beta-sync` branch keep their beta-era
names) runs the scripts, `talent_meta.py`, the build and `fetch_images.py`, and opens or updates a pull request with a
report. **Merging it publishes the update.**

- Due 10:17 PM and 10:47 AM US Eastern; GitHub really starts it hours later (lately about 5 AM and 4 PM). Each time is listed
  twice in UTC, for summer and winter time; the `when` job skips the one that doesn't apply, so **change a time in both
  places**. It can also be run by hand from the Actions tab.
- Each run starts again from `main` and reads the open pull request's `changes.json`, so a late hotfix keeps the day it was
  first seen.
- The pull request holds the root pages and JSON, `tc/*.json` and `images/**`. A new kind of output needs adding to
  `add-paths` (`search-index.json` was left out until Dec 24, 2026).
- The repo setting "Allow GitHub Actions to create and approve pull requests" must be on.
- **Review the buff / nerf guesses and the "Needs a look" list before merging.**
