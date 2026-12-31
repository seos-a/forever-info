# The Population Census page

Read this before changing `/census` or refreshing its numbers.

Characters by race and class per region and ruleset, from Raider.IO's census
(https://forever.raiderio.com/population: the characters Raider.IO tracks, levels 10-60). `tc/census.html` is the page,
`tc/census.py` builds it (`web/census.html`), framed like the Sims page (`experiment.CSS`, then `experiment.SKIN` after the
page's own styles).

## Refreshing (daily; by itself since Dec 26, 2026)

The Claude app's scheduled task `forever-info-daily-refresh` ("Daily census and logs refresh") refreshes the census and Sims
vs Logs at about 6 PM and pushes to `main`. Its instructions are on the owner's PC, not in the repo.

- The PC must be awake with the Claude app open; if it was closed, the task runs when the app next opens.
- It starts Chrome itself and closes it again. **Chrome only**: Opera GX can't be used (its tabs fail
  with "No group with id"), and the app's built-in browser gets the sites' human checks.
- It never clicks a human check: that site is skipped for the day and the other still published.
- It holds the census back if the total fell or moved over 10%, and the logs if a boss changed between single target, cleave and AoE.
  A WARNING line from `sync_logs.py` (a boss set to single target by hand is taking more add damage) goes in its report; it holds nothing back.
- Each run reports in its own chat. Look there and at `git log` before refreshing by hand.

By hand, if it is ever needed:

1. Paste `tc/census_snippet.js` into the browser console on forever.raiderio.com/population (150 requests, about 2.5
   minutes; it downloads `census-raiderio.json`).
2. From `tc/`: `py sync_census.py` (`--dry` previews). It reads the newest copy in Downloads and refuses one older than
   the census the site has.
3. Rebuild, and copy the `.json` files too: the graph's points are in `census-history.json`. On some days `changes.html` changes with the
   census, and is to be committed with it: its text for crawlers drops the updates older than a month, counted from the newest refresh.
   `census.html` has its own text for crawlers (`tc/pagetext.py`), which follows the numbers by itself.

Their site refuses scripts (HTTP 403), so the fetching stays in the browser. The
arrows and the graph need the daily refresh. Sims vs Logs is refreshed the same way ([sims.md](sims.md)).

## The data

- **`census.json`**: the snapshot. `counts[region or region|ruleset][class][race]`, `counts60` (level 60 only), `levels`
  (characters, level 60s, median level), `prev` (the counts 7 days earlier, for the combinations list's 7D: the nearest copy 6 to 8 days
  back, else Raider.IO's latest weekly count at least 7 days old) and `prevPairs` (race x class counts 30 days back, also for the arrows, give or
  take 3, 182 and 365 give or take 7: `PAIR_BACK` in `sync_census.py`).
- **`census_history.json`**: the counts over time. `days`, one entry per refresh, and `pairs`, each refresh's full race x
  class counts (since Nov 19, 2026; about 18 KB a day): **all kept, never thinned**. `weeks`: Raider.IO's weekly history,
  which has no pairs, dated by the Sunday each week ends (Raider.IO labels a week by its Monday but stores the total at
  its end).
- **A skipped day** gets an estimate on the straight line between the refreshes either side, listed in `estimated` and
  redone from the real refreshes every run. The page says "(estimated)". Raider.IO's own weekly count wins for a date it
  has.
- `census.history()` writes `web/census-history.json`: every point of the last 90 days, one a week before that. The page
  loads it once it shows.

## The page

- One box touching the iron holds the filters (owner's mockup, Dec 6, 2026: the character count and the page's one
  All / 60 Only switch on one side, the filters on the other) and under them Classes, Races and Faction balance. No gold
  lines between the parts (owner, Dec 12, 2026). Box titles show only the filters picked.
- **Classes and Races charts**: gridlines always stand in the same five places (0, ¼, ½, ¾, the end), each chart on its own
  round step so its bars fill the box (owner, Dec 11, 2026), whole-number steps only (owner, Dec 12, 2026); the longest
  bar's label may run into the box's right padding, so a 37% race still gets 0-40.
- **Arrows**: the change in share over 30 days (owner, Dec 24, 2026: over 7 few moved enough to show), All and 60 Only
  alike, shown from 0.2 points, never when either count is under 1,000 characters.
- The faction is picked only by the crests at the top (owner, Dec 12, 2026). Each box keeps one height whether a class or
  race is open or not (same day). No one-item menus (same day).
- **All Race/Class Combinations** (folded at first): one row per race and class, ranked, searchable, sortable, with the
  change in % of all over 7D / 1M / 6M / 1Y. A button is greyed until a refresh that far back exists, its tooltip saying
  from when (6M: May 2027, 1Y: Nov 2027). Drawn as the Sims page's Sims vs Logs table (owner, Dec 13, 2026).
- **Population Over Time**: Class / Race / Faction, characters or share, 7D / 1M / 3M / 1Y / All (each greyed until the
  history is longer). Scrolling over the graph zooms and never scrolls the page; then drag or use the scrollbar.
- Text in Verdana, table numbers too (owner, Dec 12 and 14, 2026: Tahoma looked cramped).

**Links pick filters**: `/census?eu,pvp,horde,60`: one or more regions (`us,eu`: added up), one or more rulesets (`pvp,rppvp`), a faction, `60` for level 60 only. The older per-box `classes60`
/ `races60` / `factions60` / `table60` / `list60` / `graph60` turn it on too. An opened class or race isn't in the link.
Words it doesn't know, other sites' tracking tags included, are ignored.
