"""The Census, Raid and Sims pages' content as plain HTML, for whatever reads a page without running its script (AI crawlers,
mostly): worked out here from the pages' own data as their scripts do it, in the words the pages show. census.py, raidcomp.py and
experiment.py put it in their pages with section(); check_text.py opens those pages and fails when the two differ.
docs/frame.md, "Text for crawlers"; build.py has the main pages' text."""
import json, math, re
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

# hides the text before anything is drawn (the page's head); section() removes it before the page is ready
HEAD = '<script>document.documentElement.classList.add("js")</script><style>.js #page-text{display:none}</style>\n'
def section(body):
    return ('<section id="page-text">\n' + body + '</section>\n'
            '<script>document.getElementById("page-text").remove();document.currentScript.remove()</script>\n')

esc = lambda x: str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
byname = lambda n: ([(0, " _-,;:!?.'\"()".index(ch)) if ch in " _-,;:!?.'\"()" else (1, ch) for ch in n.lower()], n.swapcase())   # the pages' localeCompare
def entry(name, lines):
    return f'<dt>{esc(name)}</dt>\n' + ''.join('<dd>' + esc(p).replace('\n', '<br>') + '</dd>\n' for p in lines if p)
def table(head, rows):
    row = lambda cells, tag: '<tr>' + ''.join(f'<{tag}>{esc(c)}</{tag}>' for c in cells) + '</tr>\n'
    return '<table>\n' + row(head, 'th') + ''.join(row(r, 'td') for r in rows) + '</table>\n'

# numbers rounded and added up as JavaScript does, so a figure never differs in its last digit
def fx(v, d=0): return f'{Decimal(v).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP):.{d}f}'   # toFixed
def intl(v, d=0): return f'{Decimal(repr(v)).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP):,.{d}f}'   # Intl.NumberFormat
def rnd(x): return math.floor(x + 0.5)   # Math.round
def total(a):   # not sum(): Python's corrects the rounding errors JavaScript keeps
    t = 0
    for x in a: t += x
    return t
mean = lambda a: total(a) / len(a)
sign = lambda v, d: ('+' if v > 0 else '−' if v < 0 else '') + fx(abs(v), d)
def group(rows, key):
    out = {}
    for r in rows: out.setdefault(key(r), []).append(r)
    return out


# ---- Census: the page as it opens (all regions, rulesets and levels), and its All Race/Class Combinations list ----
def census(C):
    names = {'High Order Skyborne': '(A) Skyborne', 'Windshaper Skyborne': '(H) Skyborne'}
    races, classes, g = [names.get(r, r) for r in C['races']], C['classes'], C['counts']['all']
    pct = lambda a, b: a / b * 100 if b else 0
    txt = lambda v: '0%' if v == 0 else fx(v, 1) + '%'
    by_race, by_class = [sum(r[i] for r in g) for i in range(len(races))], [sum(r) for r in g]
    everyone = sum(by_class)
    month = C.get('prevPairs', {}).get('30', {}).get('all', {}).get('all')
    was = month and month['pairs']
    def move(now, before):   # move()
        if not was or everyone < 1000 or sum(map(sum, was)) < 1000: return ''
        dv = rnd((pct(now, everyone) - pct(before, sum(map(sum, was)))) * 10) / 10
        return f'{"up" if dv > 0 else "down"} {fx(abs(dv), 1)} points over the past 30 days' if abs(dv) >= .2 else ''
    def ranking(title, items):
        return f'<h3>{title}</h3>\n<dl>\n' + ''.join(entry(n, [', '.join(filter(None, [txt(pct(v, everyone)), move(v, b), f'{v:,} characters']))])
                                                  for n, v, b in sorted(items, key=lambda x: -x[1])) + '</dl>\n'
    y, m, d = map(int, C['date'].split('-'))
    out = f'<h2>Population Census</h2>\n<p>{everyone:,} characters</p>\n'
    out += ranking('Classes', [(c, by_class[j], sum(was[j]) if was else 0) for j, c in enumerate(classes)])
    out += ranking('Races', [(r, by_race[i], sum(x[i] for x in was) if was else 0) for i, r in enumerate(races)])
    fac = [sum(by_race[:5]), sum(by_race[5:])]
    out += '<h3>Factions</h3>\n<dl>\n' + ''.join(entry(n, [f'{fx(pct(v, everyone), 1)}%, {v:,} characters']) for n, v in zip(('Alliance', 'Horde'), fac)) + '</dl>\n'
    # the list: every pair that exists, most played first
    week = C['prev'].get('all', {}).get('all', {}).get('pairs')
    week_all = sum(map(sum, week)) if week else 0
    show = week and everyone >= 1000 and week_all >= 1000
    rows = sorted(((g[j][i], f'{r} {c}', i, j) for j, c in enumerate(classes) for i, r in enumerate(races) if g[j][i]), key=lambda x: (-x[0], byname(x[1])))
    def change(n, i, j):
        mv = rnd((pct(n, everyone) - pct(week[j][i], week_all)) * 100) / 100
        return ('+' if mv > 0 else '-' if mv < 0 else '') + fx(abs(mv), 2)
    out += '<h3>All Race/Class Combinations</h3>\n' + table(
        ['#', 'Race and Class', 'Characters', '% of all', '% of class', '% of race'] + (['7-day change'] if show else []),
        [[k + 1, n, f'{v:,}', txt(pct(v, everyone)), txt(pct(v, by_class[j])), txt(pct(v, by_race[i]))] + ([change(v, i, j)] if show else [])
         for k, (v, n, i, j) in enumerate(rows)])
    a, top, med = C['levels']['all']
    return out + f'<h3>Notes</h3>\n<p>{fx(top / a * 100, 1)}% of all characters are currently level 60, and the median level is {med}.</p>\n'


# ---- Raid: what every spec brings, and every buff, debuff and utility spell, as the tooltips say it ----
def raid(classes, rc, notes):
    sp, order = rc['spells'], list(classes)
    tree = lambda e: classes[e['c']]['trees'][e['s'][0]][0]
    def why(e):
        if e.get('t'): return f'{tree(e)} talent' + (f' (other specs: {e["need"]} points in {tree(e)})' if e.get('o') else '')
        return f'Needs the {e["p"]} pet' if e.get('p') else f'{e["r"]} Priests only' if e.get('r') else ''
    def short(d):
        t = re.sub(r'(?i)^Summons an? [^.]*? Totem with \d+ health at the feet of the caster(?: for [\d.]+ (?:sec|min))?\.?\s*(?:that |The totem )?', '', (d or '').split('\n')[0])
        t = t[:1].upper() + t[1:]
        m = re.match(r'.{20,}?\.(?=\s|$)', t)
        return m[0] if m else t
    name = lambda e: f'{e["n"]} ({classes[e["c"]]["name"]})'
    kind = lambda e: [why(e), "Reaches only the caster's group" if e.get('g') else '', rc['choose'][e['ch']]['note'] if 'ch' in e else '']
    kinds = ('Buffs', 'Debuffs', 'Other')
    # the specs, in the page's order: Feral twice, Cat last of the Druid's
    specs = []
    for k in order:
        for ti, (n, _) in enumerate(classes[k]['trees']):
            if k == 'druid' and ti == 1: specs += [(k, ti, 'Feral (Bear)'), (k, ti, 'Feral (Cat)')]
            else: specs.append((k, ti, n))
    out = '<h2>Raid Composition</h2>\n<h3>Specs</h3>\n<dl>\n'
    for k, ti, n in specs:
        mine = [i for i, e in enumerate(sp) if e['c'] == k and ti in e['s']]
        may = [i for i, e in enumerate(sp) if e['c'] == k and ti in e.get('o', [])]
        lines = []
        for g in kinds:
            c = [c['n'] for c in rc['cats'] if c['g'] == g and any(i in mine for i in c['s'])]
            if c: lines.append(f'{g}: ' + ', '.join(c))
        grp = [sp[i]['n'] for i in mine if sp[i].get('g')]
        if grp: lines.append('Group Buffs: ' + ', '.join(grp))
        for s in rc['secs']:
            l = [sp[i]['n'] for i in s['s'] if i in mine]
            if l: lines.append(f'{s["n"]}: ' + ', '.join(l))
        may = [sp[i] for i in may if any(i in c['s'] for c in rc['cats'] + rc['secs'])]
        if may: lines.append('Can also talent into: ' + ', '.join(f'{e["n"]} ({e["need"]} in {tree(e)})' for e in may))
        out += entry(f'{n} {classes[k]["name"]}', lines)
    out += '</dl>\n'
    for g in kinds:
        out += f'<h3>{g}</h3>\n'
        for c in rc['cats']:
            if c['g'] != g: continue
            out += f'<h4>{esc(c["n"])}</h4>\n<dl>\n' + ''.join(entry(name(sp[i]), kind(sp[i]) + [short(sp[i]['d'])]) for i in c['s']) + '</dl>\n'
            if c['note']: out += f'<p>{esc(c["note"])}</p>\n'
    for s in rc['secs']:
        out += f'<h3>{esc(s["n"])}</h3>\n<dl>\n'
        for e in sorted((sp[i] for i in s['s']), key=lambda e: (order.index(e['c']), byname(e['n']))):
            out += entry(name(e), kind(e) + [e['d']])
        out += '</dl>\n'
    return out + '<h3>About the Data</h3>\n' + notes + '\n'


# ---- Sims: each tab as it opens (pre-raid gear, all races, all fight lengths, 1 target), every spec's row with its tooltip ----
CLASS = lambda spec: spec.split()[-1].lower()
CLASS_SORT = lambda spec: (CLASS(spec), byname(spec))
MEASURES = [('dps', 'DPS', 'DPS'), ('tps', 'Threat', 'TPS'), ('dtps', 'Damage taken', 'DTPS'), ('tmi', 'Spikes', 'TMI')]
NOTE = {'dtps': 'Lower is better.', 'tmi': 'How spiky a tank’s incoming damage is. Lower is better.'}
FIGHTS = (60, 120, 180, 300)
VIEW = '<p>Pre-raid, 1 target, all fight lengths</p>\n'   # the switches, as the page opens
HEALER = {'holy': 'Holy Priest', 'disc': 'Discipline Priest', 'paladin': 'Holy Paladin', 'druid': 'Restoration Druid', 'shaman': 'Restoration Shaman'}
ENCOUNTERS = [('tank', 'Tank damage only'), ('rot', 'Raid-wide rot'), ('hits', 'Raid hits'), ('mixed', 'Tank, rot and raid hits')]

def ranking(rows, more, val, up, unit):
    """a spec's best build and race, best spec first (specItems, targetScale and the tooltip in drawSpecCompare)"""
    d = 2 if unit == 'TMI' else 1
    acc = group(rows, lambda r: (r['spec'], r['build'], r['race']))
    v = {k: mean([r[val] for r in g]) for k, g in acc.items()}
    better, specs = (lambda a, b: a > b) if up else (lambda a, b: a < b), {}
    for (spec, build), ks in group(v, lambda k: k[:2]).items():
        best = worst = ks[0]
        for k in ks[1:]:
            if better(v[k], v[best]): best = k
            if better(v[worst], v[k]): worst = k
        cur = specs.get(spec)
        if cur and not better(v[best], v[cur['best']]): cur['n'] += 1; continue
        specs[spec] = {'best': best, 'worst': worst, 'n': (cur['n'] if cur else 0) + 1}
    at = group(more, lambda r: (r['spec'], r['build'], r['race'], r['targets']))
    out = '<dl>\n'
    for spec, s in sorted(specs.items(), key=lambda x: v[x[1]['best']] * (-1 if up else 1)):
        b, w = v[s['best']], v[s['worst']]
        scale = [b] + [mean([r[val] for r in at[s['best'] + (n,)]]) if s['best'] + (n,) in at else None for n in (2, 3, 4, 5)]
        out += entry(spec, [f'Best race: {s["best"][2]}, {fx(b, d)} {unit}', f'Weakest race: {s["worst"][2]}, {fx(w, d)} {unit}',
                            f'{"Best race adds" if up else "Weakest race takes"}: {fx(abs(b - w) / (w if up else b) * 100, 2)}%{"" if up else " more"}',
                            f'Build: {s["best"][1]}' + (f' (best of {s["n"]})' if s['n'] > 1 else ''),
                            '1 / 2 / 3 / 4 / 5 targets: ' + ' / '.join('–' if x is None else str(rnd(x)) for x in scale)])
    return out + '</dl>\n'

def averages(rows, val, up, places):
    """each spec's races, averaged over its builds and fight lengths (scopeSims and specAverages; scopeTanks and tankAverages)"""
    out = {}
    for g in group(rows, lambda r: (r['spec'], r['build'], r['fight'])).values():
        best = g[0]
        for r in g[1:]:
            if (r[val] > best[val]) if up else (r[val] < best[val]): best = r
        for r in g:
            a = out.setdefault((r['spec'], r['race']), {'dps': [], 'pct': [], 'gain': []})
            a['dps'].append(r[val]); a['gain'].append(r['gain'])
            a['pct'].append(rnd((r[val] / best[val] if up else best[val] / r[val]) * 10000) / 100)
    scale = {'dps': 10 ** places, 'pct': 100, 'gain': 100}
    return {k: {f: rnd(mean(a[f]) * n) / n for f, n in scale.items()} for k, a in out.items()}

def races(avg, names={}):
    """the race table's two halves and Top Race for Each Spec (drawMatrix, bestBySpec, drawCards)"""
    specs = sorted({s for s, _ in avg}, key=CLASS_SORT)
    pct = {r: rnd(mean([avg[k]['pct'] for k in ks]) * 100) / 100 for r, ks in group(avg, lambda k: k[1]).items()}
    order = sorted(pct, key=lambda r: -pct[r])
    top = '<dl>\n'
    for s in specs:
        l = sorted((k for k in avg if k[0] == s), key=lambda k: (-avg[k]['pct'], -avg[k]['dps']))
        tied = [k[1] for k in l if avg[k]['pct'] == avg[l[0]]['pct']]
        top += entry(s, ['Skyborne' if len(tied) == 2 and all(r.endswith('Skyborne') for r in tied) else l[0][1]])
    cells = lambda f: table(['Race'] + [names.get(s, s) for s in specs], [[r] + [f(avg[(s, r)]) if (s, r) in avg else '' for s in specs] for r in order])
    return top + '</dl>\n', cells(lambda a: fx(a['pct'], 2) + '%'), cells(lambda a: sign(a['gain'], 2) + '%')

def logs(L, role, data):
    """Sims vs Logs, every raid in its menu (logs.js: builds, sims, simsAtLength, rowsFor)"""
    unit = 'HPS' if role == 'heal' else 'DPS'
    if role == 'heal': runs = [(HEALER[r['cls']], '', r['fight'], r['size'], r['eff'] / r['fight']) for r in data['healSolo'] if r['cls'] in HEALER]
    elif role == 'tank': runs = [(r['spec'], r['build'], r['fight'], 0, r['value']) for r in data['tankRuns'] if r['measure'] == 'dps']
    else: runs = [(r['spec'], r['build'], r['fight'], 0, r['dps']) for r in data['sims']]
    def sims(fight, size):
        by = {k: mean([r[4] for r in g]) for k, g in group([r for r in runs if r[2] == fight and r[3] in (0, size)], lambda r: r[:2]).items()}
        return {s: max(by[k] for k in ks) for s, ks in group(by, lambda k: k[0]).items()}
    def at_length(t, size):
        c = min(300, max(60, t)); hi, lo = min(x for x in FIGHTS if x >= c), max(x for x in FIGHTS if x <= c)
        a, b = sims(lo, size), sims(hi, size)
        return a if lo == hi else {s: v + (c - lo) / (hi - lo) * (b[s] - v) for s, v in a.items() if s in b}
    out = ''
    for z in L['zones']:
        by, bosses = {}, []
        for b in z['bosses']:
            t = b.get(role, {}).get('99') or {} if role == 'heal' or b['profile'] == 'single' else {}
            if not t: continue
            bosses.append(b)
            sim, w = at_length(b.get('kill') or 180, z['size']), sum(x[1] for x in t.values())
            log_top, sim_top = max(x[0] for x in t.values()), max(sim[s] for s in t if s in sim)
            for s, (lv, n, *_) in t.items():
                if s in sim: by.setdefault(s, []).append((w, lv, lv / log_top * 100, sim[s], sim[s] / sim_top * 100, n))
        out += f'<h4>{z["size"]}-man</h4>\n'
        if not bosses: out += '<p>Warcraft Logs has no statistics for these bosses yet.</p>\n'; continue
        heal = role == 'heal'
        out += (f'<p>99th percentile parses on {f"all {len(bosses)} bosses" if heal else f"{len(bosses)} single-target boss" + ("" if len(bosses) == 1 else "es")} vs {"healing" if heal else "Patchwerk-style"} sims of comparable '
                f'fight length. The last column shows how many places each {"healer" if heal else "spec"} ranks higher (+) or lower (-) in the logs than in its sims.</p>\n')
        rows = {s: [total([x[f] * x[0] for x in bs]) / total([x[0] for x in bs]) for f in (1, 2, 3, 4)] + [sum(x[5] for x in bs)] for s, bs in by.items()}
        rank = lambda f: {s: i + 1 for i, s in enumerate(sorted(rows, key=lambda s: -rows[s][f]))}
        in_logs, in_sims = rank(1), rank(3)
        few = [s for s in in_logs if rows[s][4] < 300]
        out += table(['Spec', f'Sim {unit}', 'Sim % of Best', 'Sim Rank', f'Logs {unit}', 'Logs % of Best', 'Logs Rank', 'Parses', '+/-'],
                     [[s + (' *' if s in few else ''), intl(rows[s][2]), intl(rows[s][3], 1) + '%', in_sims[s], intl(rows[s][0]), intl(rows[s][1], 1) + '%', in_logs[s], intl(rows[s][4]), f'{in_sims[s] - in_logs[s]:+d}'.replace('+0', '0')]
                      for s in in_logs])
        out += ''.join(f'<p>* {s}: Only {intl(rows[s][4])} parses on these bosses: its rank can move a lot.</p>\n' for s in few)
    return f'<h3>Sims vs Logs</h3>\n<p>Logs updated {date.fromisoformat(L["date"]):%b} {int(L["date"][8:])}, {L["date"][:4]}</p>\n' + out

def healing(data):
    out = ''
    deaths = lambda v: '' if v < .05 else f' ({fx(v, 0 if v >= 10 else 1)} death{"" if fx(v, 1) == "1.0" else "s"})'
    for size, n in ((20, 3), (10, 1)):   # each raid size as its box opens: Heavy damage, 3 minutes, the fewer healers
        rows = [r for r in data['healSolo' if n == 1 else 'healTeam'] if r['size'] == size and r.get('n', 1) == n and r['level'] == 3 and r['fight'] == 180]
        out += f'<h3>{size}-Man Raid – Healing Per Second</h3>\n<p>{n} healer{"s" if n > 1 else ""}, Heavy, 3 min</p>\n'
        for enc, label in ENCOUNTERS:
            items = sorted((r for c in HEALER for r in rows if r['cls'] == c and r['enc'] == enc), key=lambda r: -rnd(r['eff'] / r['fight']))
            out += f'<h4>{label}</h4>\n<dl>\n' + ''.join(entry(HEALER[r['cls']], [f'{rnd(r["eff"] / r["fight"]):,}' + deaths(r['deaths'])]) for r in items) + '</dl>\n'
    # each race's extra healing over no racials, fight by fight (raceGains)
    cell, avg = lambda r: tuple(r[3:7]), {}
    for c in HEALER:
        rows = [r for r in data['healRace'] if r[0] == c and r[6] in (3, 4)]
        none = {cell(r): r[7] for r in rows if r[1] == 'No racials'}
        top = {k: max(r[7] for r in g) for k, g in group([r for r in rows if r[1] != 'No racials'], cell).items()}
        got = {k: (mean([(r[7] / none[cell(r)] - 1) * 100 for r in g]), mean([r[7] / top[cell(r)] * 100 for r in g]))
               for k, g in group([r for r in rows if r[1] != 'No racials' and none.get(cell(r))], lambda r: r[1]).items()}
        for k in sorted(got, key=lambda k: -got[k][0]): avg[(c, k)] = got[k]
    out += '<h3>Top Race for Each Spec</h3>\n<dl>\n' + ''.join(entry(HEALER[c], [next(k[1] for k in avg if k[0] == c)]) for c in HEALER) + '</dl>\n'
    for f, title, text in ((1, '% of best', lambda v: fx(v, 2) + '%'), (0, 'Gain over no racials', lambda v: sign(v, 2) + '%')):
        best = {r: max(avg[k][f] for k in ks) for r, ks in group(avg, lambda k: k[1]).items()}
        out += f'<h3>{title}</h3>\n' + table(['Race'] + list(HEALER.values()), [[r] + [text(avg[(c, r)][f]) if (c, r) in avg else '' for c in HEALER] for r in sorted(best, key=lambda r: -best[r])])
    return out + logs(data['logs'], 'heal', data)

def sims(data):
    top, pct, gain = races(averages(data['sims'], 'dps', True, 1))
    out = ('<h2>DPS Simulations</h2>\n<h3>Damage Per Second</h3>\n' + VIEW + ranking(data['sims'], data['simsTargets'], 'dps', True, 'DPS')
           + '<h3>Top Race for Each Spec</h3>\n' + top + '<h3>% of best</h3>\n' + pct + '<h3>Gain over no racials</h3>\n' + gain + logs(data['logs'], 'dps', data))
    out += '<h2>Healing Simulations</h2>\n' + healing(data) + '<h2>Tank Simulations</h2>\n'
    for m, label, unit in MEASURES:
        rows, up = [r for r in data['tankRuns'] if r['measure'] == m], m in ('tps', 'dps')
        top, pct, gain = races(averages(rows, 'value', up, 2), {'Feral Druid': 'Feral (Bear) Druid'})
        out += (f'<h3>{label}</h3>\n' + VIEW + (f'<p>{NOTE[m]}</p>\n' if m in NOTE else '') + ranking(rows, [r for r in data['tankRunsTargets'] if r['measure'] == m], 'value', up, unit)
                + f'<h4>Top Race for Each Spec</h4>\n{top}<h4>% of best</h4>\n{pct}<h4>Gain over no racials</h4>\n{gain}')
    return out + logs(data['logs'], 'tank', data)
