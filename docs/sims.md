# The Sims page (`/sims`)

DPS / Healing / Tanks race sims, with a Sims vs Logs box on each tab. `/experiment` (its first address) forwards here.

## Where it lives

- **`tc/experiment/` is the only source.** `page.html` is the markup, the styles and the DPS and Tanks tabs' scripts (two
  near-identical copies: a fix to one usually belongs in the other). `healing.js` is the Healing tab, `apm.js` the Actions per
  Minute view, `logs.js` Sims vs Logs, `matrix_fit.js` the race tables' fit, `xzoom.js` the zoom and the loading message;
  `ability_icons.js`, `apm_icons.js` and `race_icons.js` hold pictures. `data/<id>.json` is one dataset each.
- `tc/experiment.py` puts it together. The page was first written as a dashboard artifact
  (https://claude.ai/artifact/KhLhWEBf6f1ceiUyotPXUB), now an archive: **don't update it or copy from it.** `RUNTIME` stands in for
  the parts of the dashboard's runtime the page uses (`window.dash`).
- `experiment.py` also holds the 2008 frame and the look that Census and Raid share (`docs/frame.md`).
- Filters start on `PARAMS`; the spec shown first is the top DPS spec, worked out at each build (`top_spec`).

## What is published

| File | Holds | Loaded |
|---|---|---|
| `sims.html` | the page and the datasets it opens with | at once |
| `sims-builds.json` | ability breakdowns, setups, actions per minute | when a build is opened or APM is picked |
| `sims-casts.json` | the Timeline and Casts views | when one is opened |
| `sims-healing.json`, `sims-tanks.json` | the Healing and Tanks tabs' datasets (since Dec 25, 2026) | at once when the page opens on that tab, else quietly once it is idle, or when the tab is opened |
| `sims-bis.json` | every Raid BiS dataset | when Raid BiS is first picked |

- `LAZY` in `experiment.py` says which dataset goes in which file. Each address carries a hash of its content (`?v=`), so a page
  never reads an older cached copy: **publish `sims.html` and the five files together.**
- While a file loads the box says so; if it fails, it says so with a "Try again" button (`dash.retry`). For Raid BiS a message
  stands beside the Gear switch, and picking it again retries.
- **The page works out only what shows** (owner, Dec 25, 2026: a faster page). It opens on 1 target, so the averages at 2 to 5 targets are made
  when a switch asks for them (`byTargets`, `specTargets` in `page.html`); making them all at once was most of the wait. The Skyborne races get
  the page's names in the build (`RACE_NAME` in `experiment.py`), not in the browser.
- `trim()` leaves out of the published page what it never reads, and `used_icons()` the icons no ability uses. The files in
  `data/` stay whole. **A view that needs a new field may find it dropped there.**
- Back, Forward and an edited address (`#dps`, `#healing`, `#tanks`) switch the tab and step through the opened breakdowns.
- `/sims?setup=<spec>|<build>&fight=<seconds>` (with `#tanks` for a tank) opens that build's Setup: the Raid page's sim uses
  it. The query is then dropped from the address.

## Datasets

All come from the race-sims harness (`C:\Users\austi\Documents\GitHub\race-sims-harness`, its README has a section per rerun).

- `sims` / `tankRuns`: every race and the no-racials baseline at 1 target. `simsTargets` / `tankRunsTargets`: the same at 2 to 5
  targets (`shape_race_targets.py`), read by Racial Bonus and by Sim Results by Build. `targets` / `tankTargets`: each build's
  best race only, kept in `data/` but not published.
- `breakdown` / `tankBreakdown`, `apm`.
- `setup` / `tankSetup`: gear, talents, consumables, buffs, and each race's character sheet (`shape_setup.py`, `shape_stats.py`).
  Item links go to Wowhead and show its tooltips; the icons are in `images/icons/`.
- `timeline` / `tankTimeline`: 10 single runs per build and length (`shape_timeline.py`). 1-target runs; at 2 to 5 targets
  Casts and Timeline say so.
- `healRace`, `healSolo`, `healTeam`, `healSetup`: the healing sim, a separate one (harness `healing/README.md`). Last run
  Dec 25, 2026 (Dec 15 tuning). Raid spell choices follow top players' logs, not sim-only tricks.
- `logs`: Sims vs Logs, below.
- `bis_<id>`: the same in raid gear.

The datasets keep the harness's build names; the page's are given when it is built (`BUILD_NAMES`, `BUILD_DEFAULT`; owner,
Dec 11, 2026: WoWSims' preset names without the gear tag). The Raid page's `RC_BUILDN` must match. The bear tank is called Feral
Druid.

## Gear

- Each build wears its WoWSims preset pre-raid gear. The Gear switch on the DPS and Tanks ranking boxes shows WoWSims' raid
  best-in-slot sets (Dec 19, 2026); the whole tab follows it but Sims vs Logs. The old "Classic pre-raid" set was removed on Nov 30,
  2026: don't bring it back.
- A spec WoWSims has no raid set for stays at the bottom of the ranking, greyed, "No raid set from WoWSims yet" (owner's choice;
  `addPreRaid`). Its opened breakdown says the same. None does since Dec 30, 2026.
- **Bear's raid set is a draft** (owner, Dec 29, 2026: "sim the bear draft too"): the Phase 1 gear of WoWSims' unreleased
  https://github.com/wowsims/forever/pull/1754, unchanged from commit `65507f0` to `a580931` (checked Dec 31, 2026). The ranking's tooltip
  (`BIS_DRAFT` in `page.html`, once per tab) and the Setup's Gear line say it is a draft. Once WoWSims releases it, take those out (and
  rerun it if it changed). Cat's and Protection Paladin's are WoWSims' released sets since Dec 31, 2026: Cat's Phase 1 set isn't the
  draft's, which it wore here for two days and which did about 4% more. Cat's Hybrid build has none.
- Protection Paladin's pre-raid set is WoWSims' "Pre-BiS" (Balanced; owner, Dec 31, 2026), not its "Default", a placeholder the site used until
  then: about 16% more damage and 20% more threat. The data still calls the build "Default".
- **Every race wears the same gear** (owner, Dec 24, 2026). A Dwarf's +1% hit past the hit cap used to be traded for Agility or crit;
  don't bring that back, nor Dwarf-only sets: WoWSims makes none. Where Dwarf lands below no racials (only there), its asterisk and
  tooltip on the Racial Bonus chart say on which builds the hit is over the cap: `HIT_CAPPED`, and the Tanks tab's `cappedNote`. Recheck them at each rerun.

## Ability tooltips

- In every breakdown, Casts table and Casts timeline, an ability's icon and name show what it is, in the site's own tooltip
  (rank, cost, range, text), and light the row as the bar does; the bar shows its numbers (owner, Dec 24, 2026). They used to be
  Wowhead links, whose tooltips were blank for hidden effect spells and looked different: don't bring those back. The Setup view's
  gear still has Wowhead's.
- The texts are the site's own spellbook, talents (at full rank) and racials, put together by `ability_tips` in `experiment.py`;
  what those lack (item procs, enchants, consumables, pets, poisons) is `tc/experiment/ability_tips.json`, fetched by
  `sync_ability_tips.py`.
- One name can be two things: a Warrior's Shadow Bolt is Deathbringer's, a Shaman's is Shadow Oil's (`name#class`), a pet's Claw
  isn't the Druid's (`name#pet`).
- An ability's icon is its own in Forever's data, not its item's (Eskhandar's Rake; owner, Dec 24, 2026). An effect with only a blank or
  generic one takes a fitting icon (Flame Lash, Fiery Weapon: Fireball's).
- Breakdown rows are at least 26 px tall: the box grows for a long list (owner, Dec 24, 2026).
- Melee, mana gained and rage gained have no ability behind them: their names show the numbers.
- Pets' abilities have white names like the rest, and the whole bar in Warcraft Logs' pet teal (#5aaab4) with a "Pet" key, not the damage type's color (`PET_COLOR`; owner, Dec 24, 2026: a teal border was hard to see on white bars).

## Owner's choices

Data shown:

- The ranking keeps each spec's 1-target build (its best at the fight length picked) at 2 to 5 targets, so the bar and its
  tooltip's targets row are the same build (Dec 13, 2026; `targetItems`). The APM ranking picks its build the same way.
- Every view of a breakdown shows one fight length (Dec 12, 2026).
- Holy and Discipline Priest are two healers, always both shown. 10-man: 1 or 2 healers; 20-man: teams of 3 or 4 (Dec 3, 2026).
  No 40-man. Overhealing is left out of Healing per second; About the Data says so (Dec 6, 2026).
- Smite Priest is never simmed or shown.
- Racial Bonus has one scale per spec, not one for all (Dec 7, 2026), and its name column is as wide as the longest race name, so
  the chart stays put from spec to spec.
- The spec for Sim Results by Build is picked in Top Race for Each Spec, the healer in Best Race for Each Healer: no menu of
  their own in the boxes that follow (Dec 3 and 4, 2026).

Look and wording:

- No how-to or method lines over the charts (Dec 7), no note over the APM ranking (Dec 12), no "Before the pull: Aspect of the
  Hawk." line (Dec 11).
- One build is plain text, not a menu (Dec 12).
- A breadcrumb's spec and build menus open the same way, over the name with the current choice on it (both below it where the spec menu has no room above), and both have a tooltip
  ("Choose a spec", "Choose a build"; owner, Dec 24, 2026), which goes away while the menu is open so it covers no choice.
- No zoom on Race Standings over Time: its reset button broke the box (Dec 6). The wheel over a chart never scrolls the page, and
  boxes aren't resized by their edges.
- Titles are breadcrumbs: "Sim Results by Build › spec › build" (Dec 14). A bar's click turns the same box into that spec's
  breakdown, and the switch between damage and APM keeps the spec open (Dec 12).
- Breakdown bars take the spell school's colour, striped for damage over time; Physical is tan. No divider between the schools
  and the kinds in the legend, and no Direct key (Dec 4 and 12). "Total DPS:" is gold with a white number (Dec 11).
- The view switch comes first, the legend under it (Dec 11); APM's breakdown has Actions / Setup as that switch, since a lone
  Setup button read as greyed out (Dec 12).
- Setup has no thin dividers; Settings sit at the foot of the first column; talents and race are rows under the stats; buffs,
  debuffs and professions are chips headed as Before the pull / During the fight (Dec 11 and 12).
- The Timeline's − / + / Fit are red buttons, their signs drawn rather than typed (Dec 11 and 21). Cast icons grow with zoom.
- Races are portraits framed in their faction's colour; gain bars take the faction's colours. Bar values are regular weight, white.
- Every table keeps its first column (race, spec or ability) in view when scrolled sideways (owner, Dec 27, 2026). That cell needs a
  solid background and can't be `display: flex` or see-through.
- Race tables, Sim Results by Build and Sims vs Logs: Verdana, 11px, names and numbers alike, on a phone too (Dec 12, 14 and 31). On a phone
  a wide table scrolls, and the Tanks race table's headings are "Feral (Bear)", "Prot Paladin", "Prot Warrior" (Dec 31); only on a narrow desktop window does the DPS one shrink.
- On a phone a title fills its first line before taking a second. Sim Results by Build has its measures at the top, then the targets on the left and
  Talents on the right, the same size; the three measures keep their own widths, as equal ones would need 9px type (owner, Dec 31, 2026).
- No Timeline on a phone (up to 760px): the stacked damage was too squeezed to read (owner, Dec 31, 2026). Casts stays.
- About the Data: headings and text no larger than the box's title, two notes a row, one on a phone (Dec 6, 7 and 14). DPS and
  Tanks share wording where they can. Tanks' left side: Sim, Measures, Targets; right: Builds, Logs (owner, Dec 24).
  DPS has Sim, Builds, Logs. No Gear note on either: its line is in Sim, and Sim and Logs keep the owner's wording (Dec 25);
  DPS's Sim also says some rotations are adjusted by us (Dec 29: `aoe_rotations.py` in the harness; none for tanks).
- Boxes marked `data-fold` fold and start open; the title folds them too. The small + / − buttons follow the owner's mockup
  (Dec 14 and 15).
- Wider than a phone, the role tabs and the faction crests stand over the iron strip with no title box (Dec 6 mockup); on a phone,
  over the first box (Dec 12). Phones get taller bars, desktop doesn't (Dec 4). On a phone the Gear switch stands under the targets and
  fight length (Dec 26), centred (Dec 31), and Top Race for Each Spec on the Tanks tab has its measures (DPS, Threat...) above them (Dec 31).
  The Healing tab's raid box has its damage levels first too, and a fight length alone in its row stands on the right (Dec 31).

The comments marked "owner" in `tc/experiment/` and `tc/experiment.py` hold the exact sizes.

## Sims vs Logs (owner, Dec 13, 2026)

Each spec's rank in the sims beside its rank in Warcraft Logs' parses, and how many places it moved (`logs.js`,
`data/logs.json`).

- **Never compare raw numbers**: logs are raid gear and real fights. On each boss the best spec is 100% and the others a share of
  it, averaged over the bosses, each weighted by its parses.
- **DPS and tanks: single-target bosses only, against the 1-target sims.** Matching add bosses with a blend of the 1- and 2-target sims was
  tried and dropped: the damage ratio can't tell switching to an add from cleaving it, so the blend was a guess. Don't bring
  back Cleave / AoE / All bosses.
- **Healers count every boss** (owner, Dec 30, 2026): they heal the raid, so adds don't change who does well. The ranks came out the
  same either way, on about 2.5 times the parses.
- Each boss is compared at its own kill length (`kill`: the median of its top 300 parses), on the straight line between the
  1, 2, 3 and 5 minute sims, held at the ends. No fight length switch: it set a 1 minute sim against much longer kills.
- 99th percentile only: the sims play perfectly. `logs.json` also holds the 95th; it isn't published.
- The logs cover two weeks (owner, Dec 25, 2026: one week was considered). About the Data says, on all three tabs, that parses from
  before a patch or hotfix count until two weeks after it: the Dec 22 Mage buffs were in the sims at once, but not yet in most parses.
- "Logs updated Dec 31, 2026" stands right of the title, from `logs.json`'s date, so visitors see how fresh the logs are (owner, Dec 31, 2026).
- A spec under 300 parses is greyed. Healers are compared by solo healing per second at the raid's size, tanks by DPS. Always
  pre-raid sims, whatever the Gear switch says.
- The title is a breadcrumb with a raid menu ("Sims vs Logs › 20-man"); all specs in view with no scrolling; a plain hyphen for
  minus. The note's wording is the owner's. It leaves the source out on purpose: Warcraft Logs is credited in About the Data and on
  Legal Documents.

**Refreshing**: daily with the census, by the same scheduled task ([census.md](census.md)). Their site refuses scripts, and their
API's docs list ranked players but no percentiles by spec (read Dec 25, 2026), so a client key wouldn't replace the browser. By hand:

1. On forever.warcraftlogs.com, past the "I am a human" check (the owner clears it), run `tc/logs_snippet.js` in the console. It
   makes about 230 requests and downloads `wcl-forever.json`.
2. In `tc/`: `py sync_logs.py`. It takes the newest such file in Downloads and refuses one older than the data.
3. Rebuild and copy (`CLAUDE.md`).

`sync_logs.py` sorts the bosses by the damage done over the damage done to the boss: up to 1.12 single target, to 1.5 cleave,
above that AoE. `PROFILE_FIX` holds the ones set by hand, because the ratio can't see their other enemies: Council of Thorns, Ravus
and Darlissa (several bosses at once), Sylvestris Dusksong and Khalith the Dreadspinner (Warcraft Logs began counting their adds
as boss damage about Dec 20, 2026), Well of Sorrow (an add fight whose ratio slid just under 1.12 on Dec 25, 2026). Nythus the
Dreambound is set to single target (owner, Dec 30, 2026, as Method's guide has it): it sits right on 1.12 and would flip from day to
day. `sync_logs.py` prints a WARNING if its ratio passes 1.15: tell the owner. **After a refresh, check that no add boss has turned "single".** Bosses under 50 kills have no
statistics yet and are left out.

## Text for crawlers

`tc/pagetext.py` writes the three tabs' default views as plain HTML from the same datasets (`docs/frame.md`, "Text for crawlers"), so a rerun or a logs refresh
needs nothing more. A change to the sums, rounding or tooltips in `page.html`, `healing.js` or `logs.js` goes there too.

## A sims rerun

The harness README has the steps: "Next rerun", then the newest dated section. The run in use is WoWSims `66acb1d`,
Dec 31, 2026: only the builds that version changed were rerun (Hunters, Combat Rogues, Arcane Fire, Frostfire, Fire, Cat, Hybrid, Arms, Fire
Brand Demonology, Destruction, Elemental, Enhancement, Protection Paladin). The rest keep their Dec 24 and 30 rows, checked to
come out the same on it, or within 0.15%, which is chance. Afterwards:

1. Copy the new datasets into `tc/experiment/data/`, both gears.
2. Update `SIMS_BUILD`, `SIMS_DATE` in `experiment.py` (healing: `HEAL_BUILD`, `HEAL_DATE`); they show bottom left. About the Data's Sim note on the
   DPS and Tanks tabs (`page.html`) names the version too, with its commit's date (US) and the last hotfixes in it: the build stops when the version differs.
3. Recheck which builds sit at the hit cap (`HIT_CAPPED`), new builds' names (`BUILD_NAMES`, `RC_BUILDN`) and icons for new abilities (`apm_icons.js`, by hand). The build prints
   `no tooltip for: [...]`: trace each name to the item, set, enchant or spell behind it in the sim's code, add it to `SOURCES` in
   `tc/sync_ability_tips.py` and run that. Check a proc's item is in the gear of the build that shows it.
4. Run `tc/sync_raidsim.py` so the raid sim matches (`docs/raid.md`), then rebuild.
