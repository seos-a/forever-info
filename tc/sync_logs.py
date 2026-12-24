"""Refresh the Sims page's "Sims vs Logs" boxes (experiment/data/logs.json) from Warcraft Logs Forever, by hand.

Step 1, in your browser: open https://forever.warcraftlogs.com/zone/statistics/3002 (get past its "I am a human" check),
open the console (F12 > Console), paste logs_snippet.js and press Enter. It reads the site's own Statistics tables boss by
boss (about 170 requests, under two minutes) and downloads wcl-forever.json.
Step 2, from inside tc/:  py sync_logs.py              (reads Downloads/wcl-forever.json)
                          py sync_logs.py <file>       (another place)
                          py sync_logs.py --dry        (report only, write nothing)
then rebuild (py build.py, cp ../web/*.html ..).

Warcraft Logs answers a script (no browser) with its bot check, so the fetching is done in the browser, as with the
census. Its official API needs a client key: that would let a scheduled job do this, once the owner makes one.

logs.json: {date, sample (days of logs), zones: [{id, name, size, bosses: [{id, name, ratio, profile, dps, tank, heal}]}]},
kill: the median kill length in seconds of the boss's top 300 damage parses (Warcraft Logs' Rankings).
dps / tank / heal: {"95" | "99": {spec: [DPS or HPS, parses]}} (tanks' DPS; healers' HPS). Warcraft Logs calls the bear
tank Guardian Druid; the page calls it Feral Druid, as the Tanks tab does. A boss with no statistics yet (Warcraft Logs
waits for 50 public kills) is left out.

`ratio` is the DPS specs' median damage over their median damage to the boss itself, weighted by parses: 1.0 is a pure
single-target fight; above it, the share of the damage that went to adds. `profile` sorts the bosses for the page's boss
filter (single target, cleave, AoE) by it; a council (several bosses at once: their damage all counts as boss damage, so
the ratio can't see it) is set by hand in PROFILE_FIX. `targets` is the boss's effective target count for the page, which
blends the sims at the whole numbers either side of it (1.4: the 1-target sim plus 40% of the spec's gain at 2 targets):
the ratio itself, kept between 1 and 5, or TARGETS_FIX for a council. A 2-target sim has a second full-health target all
fight, which overstates a boss whose adds take a third of the damage; the blend follows how much really goes to adds.
"""
import json, os, sys

D = 'experiment/data/logs.json'
SINGLE_MAX, CLEAVE_MAX = 1.12, 1.5          # ratio up to 1.12: single target; to 1.5: cleave; above: AoE
PROFILE_FIX = {'Council of Thorns': 'cleave', 'Ravus and Darlissa': 'cleave',   # several bosses fought at once
               # since about Dec 20, 2026 their adds count as boss damage on Warcraft Logs: ratios fell from 1.68 / 2.61 to
               # 1.0 by Dec 24 while the DPS stayed the same, so the ratio can't see the adds any more
               'Sylvestris Dusksong': 'aoe', 'Khalith the Dreadspinner': 'aoe'}
TARGETS_FIX = {'Council of Thorns': 2}   # its ratio can't see the other bosses: a guess of two at once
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


def main():
    dry = '--dry' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    path = args[0] if args else os.path.join(os.path.expanduser('~'), 'Downloads', 'wcl-forever.json')
    src = json.load(open(path, encoding='utf-8'))
    specs = src.get('specs') or []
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
            row['targets'] = TARGETS_FIX.get(b['name'], round(min(5, max(1, r or 1)), 2))
            if b.get('kill'):
                row['kill'] = b['kill'][0]   # median kill length (s) of its top 300 damage parses: the page sims it at this
            zone['bosses'].append(row)
            n = sum(x[1] for x in row['dps'].get('95', {}).values())
            print(f"  {z['name']}: {b['name']:28} ratio {r}  {row['profile']:6}  {row['targets']} targets  kill {row.get('kill')} s  {n} DPS parses")
        out['zones'].append(zone)
    if dry:
        print('--dry: logs.json not written')
        return
    with open(D, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    print(f'wrote {D} ({out["date"]})')


if __name__ == '__main__':
    main()
