"""Refresh the Sims page's "Sims vs Logs" boxes (experiment/data/logs.json) from Warcraft Logs Forever.

A scheduled task in the Claude app runs these steps daily (docs/census.md). By hand:

Step 1, in your browser: open https://forever.warcraftlogs.com/zone/statistics/3002 (get past its "I am a human" check),
open the console (F12 > Console), paste logs_snippet.js and press Enter. It reads the site's own Statistics tables boss by
boss (about 230 requests, two to three minutes) and downloads wcl-forever.json.
Step 2, from inside tc/:  py sync_logs.py              (reads the newest wcl-forever.json in Downloads)
                          py sync_logs.py <file>       (another place)
                          py sync_logs.py --dry        (report only, write nothing)
then rebuild (py build.py, cp ../web/*.html ../web/*.json ..). A download older than logs.json is refused.

Warcraft Logs answers a script (no browser) with its bot check, so the fetching is done in the browser, as with the
census. Its official API's docs list ranked players but no percentiles by spec, so it can't replace this (docs/sims.md).

logs.json: {date, sample (days of logs), zones: [{id, name, size, bosses: [{id, name, ratio, profile, dps, tank, heal}]}]},
kill: the median kill length in seconds of the boss's top 300 damage parses (Warcraft Logs' Rankings).
dps / tank / heal: {"95" | "99": {spec: [DPS or HPS, parses]}} (tanks' DPS; healers' HPS). Warcraft Logs calls the bear
tank Guardian Druid; the page calls it Feral Druid, as the Tanks tab does. A boss with no statistics yet (Warcraft Logs
waits for 50 public kills) is left out.

`ratio` is the DPS specs' median damage over their median damage to the boss itself, weighted by parses: 1.0 is a pure
single-target fight; above it, the share of the damage that went to adds. `profile` sorts the bosses by it (single,
cleave, aoe): the page compares the single-target ones with the sims at one target and leaves out the rest. A council (several bosses at once: their damage all counts as boss damage, so
the ratio can't see it) is set by hand in PROFILE_FIX.
"""
import json, os, re, sys

D = 'experiment/data/logs.json'
SINGLE_MAX, CLEAVE_MAX = 1.12, 1.5          # ratio up to 1.12: single target; to 1.5: cleave; above: AoE
PROFILE_FIX = {'Council of Thorns': 'cleave', 'Ravus and Darlissa': 'cleave',   # several bosses fought at once
               # since about Dec 20, 2026 their adds count as boss damage on Warcraft Logs: ratios fell from 1.68 / 2.61 to
               # 1.0 by Dec 24 while the DPS stayed the same, so the ratio can't see the adds any more
               'Sylvestris Dusksong': 'aoe', 'Khalith the Dreadspinner': 'aoe',
               # its ratio crept from 1.153 (Dec 13) to 1.119 (Dec 25, 2026) as kills got faster, just under SINGLE_MAX:
               # still an add fight (Elemental Shaman 1.28, Frost Mage 1.27)
               'Well of Sorrow': 'cleave',
               # right on SINGLE_MAX (1.122 on Dec 26, 1.120 on Dec 30, 2026), so set by hand or it would flip from day to
               # day (owner, Dec 30, 2026: single target, as Method's guide has it)
               'Nythus the Dreambound': 'single'}
SINGLE_WARN = 1.15                          # a boss set to single by hand is reported once its ratio passes this
RENAME = {'Guardian Druid': 'Feral Druid'}


def profile(name, ratio):
    if name in PROFILE_FIX:
        return PROFILE_FIX[name]
    return 'single' if ratio <= SINGLE_MAX else 'cleave' if ratio <= CLEAVE_MAX else 'aoe'


def table(t, specs):
    """{spec: [value, parses]} from the snippet's table (a dict) or the compact form ([[spec index, value, parses]])."""
    if isinstance(t, dict):
        items = [(s, v, n) for s, (v, n) in t.items()]
    else:
        items = [(specs[i], v, n) for i, v, n in t]
    return {RENAME.get(s, s): [round(v, 1), int(n)] for s, v, n in items if v and n}


def ratio_of(b, specs):
    if b.get('ratio') is not None:
        return b['ratio']
    med, boss = table(b.get('med') or {}, specs), table(b.get('medBoss') or {}, specs)
    ta = sum(v * n for s, (v, n) in med.items() if s in boss)
    tb = sum(boss[s][0] * n for s, (v, n) in med.items() if s in boss)
    return round(ta / tb, 3) if tb else None


def newest(name):
    """The newest wcl-forever.json in Downloads: a second download is saved beside the first, as "wcl-forever (1).json" """
    stem, ext = os.path.splitext(name)
    folder = os.path.join(os.path.expanduser('~'), 'Downloads')
    found = [os.path.join(folder, f) for f in (os.listdir(folder) if os.path.isdir(folder) else [])
             if re.fullmatch(re.escape(stem) + r'( ?\(\d+\))?' + re.escape(ext), f)]
    return max(found, key=os.path.getmtime, default=os.path.join(folder, name))


def main():
    dry = '--dry' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    path = args[0] if args else newest('wcl-forever.json')
    if not os.path.exists(path):
        sys.exit(f'{path} not found: run logs_snippet.js on forever.warcraftlogs.com first (see the top of this file).')
    src = json.load(open(path, encoding='utf-8'))
    had = json.load(open(D, encoding='utf-8'))['date'] if os.path.exists(D) else ''
    if src['date'] < had:
        sys.exit(f"{path} is from {src['date']}, older than the logs the site has ({had}): run logs_snippet.js again.")
    print(f'reading {path}')
    specs = src.get('specs') or []
    warn = []
    out = {'date': src['date'], 'sample': src.get('sample', 14), 'zones': []}
    for z in src['zones']:
        zone = {'id': z['id'], 'name': z['name'], 'size': z['size'], 'bosses': []}
        for b in z['bosses']:
            row = {'id': b['id'], 'name': b['name']}
            for k in ('dps', 'tank', 'heal'):
                row[k] = {p: table(t, specs) for p, t in (b.get(k) or {}).items()}
            if not any(row['dps'].values()):
                print(f"  {z['name']}: {b['name']} has no statistics yet, left out")
                continue
            r = ratio_of(b, specs)
            row['ratio'], row['profile'] = r, profile(b['name'], r or 1)
            if PROFILE_FIX.get(b['name']) == 'single' and (r or 1) > SINGLE_WARN:
                warn.append(f"WARNING: {b['name']} is set to single target by hand, but its ratio is now {r} "
                            f"(over {SINGLE_WARN}): more damage is going to adds. Tell the owner.")
            if b.get('kill'):
                row['kill'] = b['kill'][0]   # median kill length (s) of its top 300 damage parses: the page sims it at this
            zone['bosses'].append(row)
            n = sum(x[1] for x in row['dps'].get('95', {}).values())
            print(f"  {z['name']}: {b['name']:28} ratio {r}  {row['profile']:6}  kill {row.get('kill')} s  {n} DPS parses")
        out['zones'].append(zone)
    for w in warn:
        print(w)
    if dry:
        print('--dry: logs.json not written')
        return
    with open(D, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    print(f'wrote {D} ({out["date"]})')


if __name__ == '__main__':
    main()
