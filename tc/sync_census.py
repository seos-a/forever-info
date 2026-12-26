"""Refresh the Population Census page's numbers (census.json) from Raider.IO's WoW Forever census.

A scheduled task in the Claude app runs these steps daily (docs/census.md). By hand:

Step 1, in your browser: open https://forever.raiderio.com/population, open the console (F12 > Console), paste
census_snippet.js and press Enter. It asks the page's own data address for each region and ruleset, about a second
apart, at all levels and at level 60, each also for Alliance and Horde alone, and downloads census-raiderio.json.
Step 2, from inside tc/:  py sync_census.py              (reads the newest census-raiderio.json in Downloads)
                          py sync_census.py <file>       (another place)
                          py sync_census.py --dry        (report only, write nothing)
then rebuild (py build.py, cp ../web/*.html ../web/*.json ..: the graph's points are in census-history.json).
A download older than the census the site has is refused.

Nothing here goes on the internet: Raider.IO's site refuses scripts (HTTP 403), so the fetching is done in the
browser, as their own page does it.

census.json gets each region|ruleset's race x class counts (`factionBalance`), `counts60` the same at level 60, `prev` the
class and race counts 7 days before this refresh, for the combinations list's 7D (per level (all, 60) and key,
{date, classes, races, alliance, horde, pairs}; alliance and horde are the classes within each faction, pairs the race x
class counts, for the All Race/Class Combinations list's weekly change, when that day's are kept: see `pairs` below): from census_history.json's
refresh of exactly 7 days earlier, else the nearest one 6 to 8 days earlier, else Raider.IO's latest weekly count at
least 7 days old; `levels` from `classLevels` (per key
[characters, at level 60, median level: the level by which half are counted]) and the snapshot's date (Raider.IO's
`generatedAt`, US Eastern). A key with no characters (Korea and Taiwan have no Roleplay realms) is left out.

census_history.json keeps the counts over time, for those changes and the page's "Over Time" graph: `days`, one entry per
refresh date (a second refresh the same day replaces it; all kept: census.py thins what goes into the page), and `weeks`, Raider.IO's own weekly history (one count per week, taken as its week closes: Raider.IO dates a week
by its Monday, stored here by its Sunday, the day it ends; the live current week is left out). Each is
{date: {level: {key: [Alliance's classes (9), Horde's classes (9), races (10)]}}}, classes and races in census.json's
order. `pairs` holds each refresh's full race x class counts ({date: {level: {key: [class][race]}}}), all kept (about
18 KB a day; until Dec 13, 2026 only the last 14 days, the older ones put back from git history that day). Raider.IO's
weekly history has no race x class counts, so a pair's change over a period needs a refresh of about that long ago.
census.json's `prevPairs` gives the page those counts 1 month, 6 months and 1 year back ({days back: {level: {key:
{date, pairs}}}}, `PAIR_BACK`: the refresh that many days back, else the nearest within its tolerance), for the All
Race/Class Combinations list's 1M / 6M / 1Y buttons (7D uses `prev`) and the page's rising / falling arrows (30 days).

A day with no refresh between two that have one (a skipped day) gets an estimate in `days` and `pairs`: each count on the
straight line between the two refreshes, rounded (a single skipped day: the middle point). `estimated` lists those dates
(copied into census.json, so the page can say so, less any date Raider.IO's weekly history has, whose count the page uses); they are worked out again from the real refreshes on every run.
"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone

REGIONS = ['all', 'us', 'eu', 'kr', 'tw']
RULESETS = {'all': None, 'normal': 'Normal', 'pvp': 'PvP', 'rp': 'Roleplay', 'pvp-rp': 'Roleplay PvP'}
# Raider.IO's ids, in census.json's race and class order
RACE_IDS = {'Human': 1, 'Dwarf': 3, 'Night Elf': 4, 'Gnome': 7, 'High Order Skyborne': 95,
            'Orc': 2, 'Undead': 5, 'Tauren': 6, 'Troll': 8, 'Windshaper Skyborne': 96}
CLASS_IDS = {'Warrior': 1, 'Paladin': 2, 'Hunter': 3, 'Rogue': 4, 'Priest': 5, 'Shaman': 7, 'Mage': 8, 'Warlock': 9, 'Druid': 11}


def shape(stats, races, classes, check=True):
    """the race x class counts and [characters, at level 60, median level] for one region and ruleset"""
    ri = {RACE_IDS[r]: i for i, r in enumerate(races)}
    ci = {CLASS_IDS[c]: j for j, c in enumerate(classes)}
    counts = [[0] * len(races) for _ in classes]
    for x in stats['factionBalance']:
        if x['raceId'] not in ri or x['classId'] not in ci:
            sys.exit(f"Unknown race or class id {x['raceId']} / {x['classId']}: add it to RACE_IDS / CLASS_IDS.")
        counts[ci[x['classId']]][ri[x['raceId']]] += x['characters']
    per_level = [0] * 60
    for c in stats['classLevels']:
        for k, n in enumerate(c['levels'][:60]):
            per_level[k] += n
    total = sum(per_level)
    median, seen = 0, 0
    for k, n in enumerate(per_level):
        seen += n
        if total and seen * 2 >= total:
            median = k + 1
            break
    if check and total != sum(map(sum, counts)):
        sys.exit(f'Counts ({sum(map(sum, counts))}) and levels ({total}) disagree: has the data changed shape?')
    return counts, [total, per_level[59], median]


HISTORY = 'census_history.json'
PAIR_BACK = {30: 3, 182: 7, 365: 7}   # prevPairs: days back, and how many days either side will do


def weekly(weeks, key, ids, today):
    """{week's end date: counts in census.json's order} from a classWeeks / raceWeeks list. Each entry is dated by the
    Monday its week starts but holds the running total at the end of that week (its Sunday); the last one, the week
    still running, is the live total and is left out."""
    out = {}
    for w in weeks or []:
        start = datetime.strptime(w['week'], '%Y-%m-%d').date()
        if start + timedelta(days=7) > today:
            continue
        n = {x[key]: x['characters'] for x in w['classes' if key == 'classId' else 'races']}
        out[(start + timedelta(days=6)).isoformat()] = [n.get(i, 0) for i in ids]
    return out


def lerp(a, b, t):
    """a number, or nested lists of numbers, t of the way from a to b, rounded"""
    return [lerp(x, y, t) for x, y in zip(a, b)] if isinstance(a, list) else round(a + (b - a) * t)


def fill_gaps(hist):
    """estimates for the days between two refreshes that have none of their own, in days and pairs (see the top)"""
    est = set(hist.get('estimated', []))
    D = lambda s: datetime.strptime(s, '%Y-%m-%d').date()
    for part in ('days', 'pairs'):
        for date in est:
            hist[part].pop(date, None)
    est = set()
    for part in ('days', 'pairs'):
        real = sorted(hist[part])
        for a, b in zip(real, real[1:]):
            n = (D(b) - D(a)).days
            A, B = hist[part][a], hist[part][b]
            for i in range(1, n):
                date = (D(a) + timedelta(days=i)).isoformat()
                hist[part][date] = {lvl: {k: lerp(v, B[lvl][k], i / n) for k, v in A[lvl].items() if k in B.get(lvl, {})} for lvl in A}
                est.add(date)
    hist['estimated'] = sorted(est)


def summary(grid):
    """[Alliance's classes, Horde's classes, races] from a [class][race] grid (races 0-4 Alliance, 5-9 Horde)"""
    return [sum(r[:5]) for r in grid] + [sum(r[5:]) for r in grid] + [sum(r[i] for r in grid) for i in range(len(grid[0]))]


def prev_entry(date, s, pairs=None):
    """census.json's prev entry from a history summary (and that day's race x class counts, when kept)"""
    a, h = s[:9], s[9:18]
    e = {'date': date, 'classes': [x + y for x, y in zip(a, h)], 'races': s[18:], 'alliance': a, 'horde': h}
    if pairs:
        e['pairs'] = pairs
    return e


def write_history(hist, path=HISTORY):
    """census_history.json: one line per date, level and key, so a refresh's diff is short"""
    J = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    lines = ['{', f' "_about": {J(hist["_about"])},']
    parts = [p for p in ('weeks', 'days', 'pairs') if p in hist]
    for part in parts:
        lines.append(f' {J(part)}: {{')
        dates = sorted(hist[part])
        for di, date in enumerate(dates):
            lines.append(f'  {J(date)}: {{')
            lvls = list(hist[part][date].items())
            for li, (lvl, block) in enumerate(lvls):
                lines.append(f'   {J(lvl)}: {{')
                items = list(block.items())
                lines += [f'    {J(k)}: {J(v)}' + (',' if ki < len(items) - 1 else '') for ki, (k, v) in enumerate(items)]
                lines.append('   }' + (',' if li < len(lvls) - 1 else ''))
            lines.append('  }' + (',' if di < len(dates) - 1 else ''))
        lines.append(' }' + (',' if part != parts[-1] else ''))
    if 'estimated' in hist:
        lines[-1] += ','
        lines.append(f' "estimated": {J(hist["estimated"])}')
    lines.append('}')
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


def write(d, path='census.json'):
    """census.json as it was laid out by hand: one line per key"""
    J = lambda v: json.dumps(v, ensure_ascii=False, separators=(', ', ': '))
    lines = ['{', f' "_about": {J(d["_about"])},', f' "date": {J(d["date"])},', ' "levels": {']
    lines += [f'  {J(k)}: {J(v)},' for k, v in d['levels'].items()]
    lines[-1] = lines[-1][:-1]
    lines += [' },', f' "source": {J(d["source"])},', f' "races": {J(d["races"])},', f' "classes": {J(d["classes"])},', ' "counts": {']
    lines += [f'  {J(k)}: {J(v)},' for k, v in d['counts'].items()]
    lines[-1] = lines[-1][:-1]
    lines += [' },', ' "counts60": {']
    lines += [f'  {J(k)}: {J(v)},' for k, v in d['counts60'].items()]
    lines[-1] = lines[-1][:-1]
    lines += [' },', ' "prev": {']
    for lvl, block in d['prev'].items():
        lines += [f'  {J(lvl)}: {{']
        lines += [f'   {J(k)}: {J(v)},' for k, v in block.items()]
        lines[-1] = lines[-1][:-1]
        lines += ['  },']
    lines[-1] = lines[-1][:-1]
    lines += [' },']
    if 'prevPairs' in d:   # one line per days back, level and key
        lines += [' "prevPairs": {']
        for back, lvls in d['prevPairs'].items():
            lines += [f'  {J(back)}: {{']
            for lvl, block in lvls.items():
                lines += [f'   {J(lvl)}: {{'] + [f'    {J(k)}: {J(v)},' for k, v in block.items()]
                lines[-1] = lines[-1][:-1]
                lines += ['   },']
            lines[-1] = lines[-1][:-1]
            lines += ['  },']
        lines[-1] = lines[-1][:-1]
        lines += [' },']
    if 'estimated' not in d:
        lines[-1] = lines[-1][:-1]
    if 'estimated' in d:
        lines.append(f' "estimated": {J(d["estimated"])}')
    lines += ['}']
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')


def newest(name):
    """The newest census-raiderio.json in Downloads: a second download is saved beside the first, as "census-raiderio (1).json" """
    stem, ext = os.path.splitext(name)
    folder = os.path.join(os.path.expanduser('~'), 'Downloads')
    found = [os.path.join(folder, f) for f in (os.listdir(folder) if os.path.isdir(folder) else [])
             if re.fullmatch(re.escape(stem) + r'( ?\(\d+\))?' + re.escape(ext), f)]
    return max(found, key=os.path.getmtime, default=os.path.join(folder, name))


def main():
    dry = '--dry' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    path = args[0] if args else newest('census-raiderio.json')
    if not os.path.exists(path):
        sys.exit(f'{path} not found: run census_snippet.js on forever.raiderio.com/population first (see the top of this file).')
    raw = json.load(open(path, encoding='utf-8'))
    # Raider.IO publishes hourly (at :15), but each address is cached on its own (some for over an hour), so one run
    # often mixes two snapshots: fine when they are close (an hour moves shares by hundredths of a point)
    when_all = sorted({v.get('generatedAt') for v in raw.values()})
    t = [datetime.fromisoformat(w.replace('Z', '+00:00')) for w in when_all]
    if t[-1] - t[0] > timedelta(hours=2):
        sys.exit(f'Raider.IO snapshots more than 2 hours apart ({when_all[0]} .. {when_all[-1]}): run the snippet again.')
    d = json.load(open('census.json', encoding='utf-8'))
    counts, counts60, levels = {}, {}, {}
    stamp = max(when_all)   # the newest snapshot in the run
    # their snapshot time, as a US Eastern date (the site's other dates are; -5 h, close enough either side of DST)
    when = datetime.fromisoformat(stamp.replace('Z', '+00:00')).astimezone(timezone(timedelta(hours=-5)))
    today, weeks = when.date(), {}
    if today.isoformat() < d['date']:
        sys.exit(f"{path} is from {today}, older than the census the site has ({d['date']}): run census_snippet.js again.")
    print(f'reading {path}')
    cls_ids, race_ids = [CLASS_IDS[c] for c in d['classes']], [RACE_IDS[r] for r in d['races']]
    for region in REGIONS:
        for slug, name in RULESETS.items():
            stats, s60 = raw.get(f'{region}|{slug}|all'), raw.get(f'{region}|{slug}|60')
            if not stats or not s60:
                sys.exit(f'{path} has no {region} {slug} (all levels and level 60): run the latest census_snippet.js again.')
            c, lv = shape(stats, d['races'], d['classes'])
            if lv[0]:
                key = region if name is None else f'{region}|{name}'
                counts[key], levels[key] = c, lv
                # at level 60 Raider.IO still sends every level's curve: check the counts against that answer's own
                # level-60 slice
                counts60[key], lv60 = shape(s60, d['races'], d['classes'], check=False)
                if sum(map(sum, counts60[key])) != lv60[1]:
                    sys.exit(f'{key}: level 60 counts ({sum(map(sum, counts60[key]))}) and level 60 total ({lv60[1]}) disagree: has the data changed shape?')
                # Raider.IO's weekly history (each faction's classes, and the races), for the 7-day fallback and the graph
                for lvl, st in (('all', stats), ('60', s60)):
                    fa = [weekly((raw.get(f'{region}|{slug}|{lvl}|{f}') or {}).get('classWeeks'), 'classId', cls_ids, today) for f in ('alliance', 'horde')]
                    rw = weekly(st.get('raceWeeks'), 'raceId', race_ids, today)
                    for date in rw:
                        if date in fa[0] and date in fa[1]:
                            weeks.setdefault(date, {'all': {}, '60': {}})[lvl][key] = fa[0][date] + fa[1][date] + rw[date]
    old_total = d['levels'].get('all', [0])[0]
    print(f"Raider.IO snapshot {stamp}: {levels['all'][0]:,} characters, {sum(map(sum, counts60['all'])):,} at level 60 (was {old_total:,} on {d['date']}), {len(counts)} region/ruleset keys")
    for k in d['counts']:
        if k not in counts:
            print(f'  {k}: no longer has characters, dropped')
    for k in counts:
        if k not in d['counts']:
            print(f'  {k}: new')
    # the history: this refresh as today's entry, Raider.IO's weekly counts (kept from earlier runs too, in case
    # Raider.IO ever shortens its list); every daily entry is kept
    hist = json.load(open(HISTORY, encoding='utf-8')) if os.path.exists(HISTORY) else {'_about': '', 'weeks': {}, 'days': {}}
    hist['weeks'].update(weeks)
    hist['days'][today.isoformat()] = {'all': {k: summary(v) for k, v in counts.items()}, '60': {k: summary(v) for k, v in counts60.items()}}
    pairs = hist.setdefault('pairs', {})
    pairs[today.isoformat()] = {'all': counts, '60': counts60}
    fill_gaps(hist)
    # the 7-day comparison: the refresh 7 days back, else 8, else 6, else Raider.IO's latest week ended 7+ days back
    prev, used = {'all': {}, '60': {}}, {}
    for lvl in prev:
        for key in counts:
            for back in (7, 8, 6):
                date = (today - timedelta(days=back)).isoformat()
                s = hist['days'].get(date, {}).get(lvl, {}).get(key)
                if date in hist['estimated'] and key in hist['weeks'].get(date, {}).get(lvl, {}):   # Raider.IO's own count over an estimate
                    s = hist['weeks'][date][lvl][key]
                if s:
                    prev[lvl][key] = prev_entry(date, s, pairs.get(date, {}).get(lvl, {}).get(key))
                    break
            else:
                ok = [w for w in sorted(hist['weeks']) if (today - datetime.strptime(w, '%Y-%m-%d').date()).days >= 7 and key in hist['weeks'][w][lvl]]
                if ok:
                    prev[lvl][key] = prev_entry(ok[-1], hist['weeks'][ok[-1]][lvl][key])
            if key in prev[lvl]:
                used[prev[lvl][key]['date']] = used.get(prev[lvl][key]['date'], 0) + 1
    # the combinations list's longer changes: the race x class counts about 1 month, 6 months and 1 year back
    prev_pairs = {}
    for back, tol in PAIR_BACK.items():
        for lvl in ('all', '60'):
            for key in counts:
                for off in sorted(range(-tol, tol + 1), key=lambda o: (abs(o), -o)):   # exact, then 1 day further back, then 1 nearer...
                    date = (today - timedelta(days=back + off)).isoformat()
                    g = pairs.get(date, {}).get(lvl, {}).get(key)
                    if g:
                        prev_pairs.setdefault(str(back), {}).setdefault(lvl, {})[key] = {'date': date, 'pairs': g}
                        break
    print('combinations list: ' + ', '.join(f'{b} days back {"(none yet)" if b not in prev_pairs else "from " + min(e["date"] for L in prev_pairs[b].values() for e in L.values())}' for b in map(str, PAIR_BACK)))
    print('7-day changes compare against: ' + ', '.join(f'{k} ({(today - datetime.strptime(k, "%Y-%m-%d").date()).days} days back, {n} key/levels{", estimated" if k in hist["estimated"] else ""})' for k, n in sorted(used.items())))
    if dry:
        print('--dry: census.json and census_history.json not written')
        return
    hist['_about'] = ("The Population Census page's counts over time, for its changes and its Over Time graph. days: one entry per refresh date (sync_census.py; all kept, census.py thins the page's copy); "
                      "weeks: Raider.IO's weekly history, dated by the Sunday each week ends. Each: {date: {level (all, 60): {key: [Alliance's classes, "
                      "Horde's classes, races]}}}, in census.json's class and race order. pairs: each refresh's race x class counts {date: {level: {key: [class][race]}}}, all kept, "
                      "for the All Race/Class Combinations list's changes. estimated: the days and pairs dates that are "
                      "no refresh's own but a skipped day's estimate, each count on the straight line between the refreshes either side.")
    write_history(hist)
    d.pop('prevPairs', None)
    if prev_pairs:
        d['prevPairs'] = prev_pairs
    d.update(date=today.isoformat(), counts=counts, counts60=counts60, prev=prev, levels=levels, estimated=[x for x in hist['estimated'] if x not in hist['weeks']])
    write(d)
    print('census.json and census_history.json written. Rebuild: py build.py, then cp ../web/*.html ../web/*.json ..  (Git Bash)')


if __name__ == '__main__':
    main()
