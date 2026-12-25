"""The Advanced tooltips' data (owner, Dec 22, 2026): what the game's client tables say about each rank of every talent
and spellbook spell that no tooltip shows: spell power / attack power coefficients (per tick for a damage or healing over
time effect, with the total), growth per level, the spell school, mechanic, dispel type, diminishing returns group, proc
chance and internal cooldown, an unusual global cooldown, and the spells a talent changes. Written to formulas.json,
which build.py publishes (adv-tips.json) and template2.html shows under a tooltip's text when "Advanced tooltips" is on.

Run from inside tc/ (needs internet the first time a client build is read; client_changes.py caches its tables):
    py sync_formulas.py            the client build in version.json ("client")
    py sync_formulas.py 71542      another build

Where it comes from: client_changes.py's Build (wago.tools' copy of the wowf client's DB2 tables) and site_spells()
(every rank the site shows, by spell id, and the spells they trigger). What the client tables can't tell:
  - a coefficient the server keeps to itself: most attack power scaling (Arcane Shot, Rip, Death Mark...) is in no table;
  - server hotfixes (they reach the game from the realm, not the client), so a value can be out of date;
  - a "coefficient" on a Physical effect (Heroic Strike's 100%) isn't spell power: left out.
formulas.json: {"client": build, "t": {class: {talent: {rank: [[label, value], ...]}}}, "s": {class: {spell: {...}}}};
rank "0" when every rank is the same."""
import json, re, sys, collections
import client_changes as cc

# effect kinds whose spell power coefficient means damage or healing: Effect, or EffectAura when Effect is apply aura (6)
DIRECT = {2: 'Damage', 9: 'Drain', 10: 'Healing'}
AURA = {3: 'Damage per tick', 8: 'Healing per tick', 53: 'Drain per tick', 69: 'Absorb', 15: 'Damage shield'}
HEALS = {'Healing', 'Healing per tick'}


def pct(v):
    return f'{round(v * 100, 2):g}%'


def lines_for(b, sid, site, active, prefix='', hits=0):
    """[label, value] rows for one spell id (a rank, or a spell it triggers)"""
    p, out = b.profile(sid), []
    school = p.get('school', 0)
    dur = p.get('dur', 0)
    lv = b.levels.get(sid, {})
    base_lv, max_lv = cc.num(lv.get('BaseLevel')), cc.num(lv.get('MaxLevel'))
    damaging = False
    for i, e in sorted(b.effects.get(sid, {}).items()):
        eff, aura = p.get(f'kind{i}', (0, 0))
        lab = AURA.get(aura) if eff in (6, 27, 35) else DIRECT.get(eff)   # apply aura, a persistent area aura (Blizzard), an area aura
        if not lab: continue
        damaging = damaging or 'Healing' not in lab
        coef, apc, ppl, per = p.get(f'coef{i}', 0), p.get(f'apcoef{i}', 0), p.get(f'ppl{i}', 0), p.get(f'period{i}', 0)
        parts = []
        if coef and school != 1:
            parts.append(f"{pct(coef)} of {'bonus healing' if lab in HEALS else 'spell power'}")
        if apc:
            parts.append(f'{pct(apc)} of attack power')
        if parts and per and dur > 0 and 'tick' in lab:
            ticks = round(dur / per)
            total = ' and '.join(f'{pct((coef if "spell" in x or "healing" in x else apc) * ticks)}' for x in parts)
            parts[-1] += f' every {cc.secs(per)} ({ticks} ticks: {total} in all)'
        if parts and hits > 1:   # fired again and again by its caster (Arcane Missiles' missiles)
            parts[-1] += f' ({hits} hits: ' + ' and '.join(pct(v * hits) for v in (coef if coef and school != 1 else 0, apc) if v) + ' in all)'
        if parts:
            out.append([prefix + lab, ' and '.join(parts)])
        top = min(max_lv, 60)   # growth past level 60 can't happen
        if ppl and top > base_lv > 0:
            out.append([prefix + lab.replace(' per tick', '') + ' per level', f'{ppl:g} more each level from {base_lv} to {top}'])
    if prefix: return out   # a triggered spell: its scaling only
    if damaging and school:
        out.insert(0, ['School', cc.school(school)])
    if p.get('mech'): out.append(['Mechanic', cc.MECHANICS.get(p['mech'], str(p['mech'])).capitalize()])
    if p.get('dispel'): out.append(['Dispel type', cc.DISPELS.get(p['dispel'], str(p['dispel']))])
    if 0 < p.get('proc', 0) < 100: out.append(['Chance to trigger', f"{p['proc']:g}%"])
    if p.get('icd'): out.append(['Internal cooldown', cc.secs(p['icd'])])
    if active and sid in b.cd:   # a rank with no cooldown row says nothing about its global cooldown (Lightning Bolt's lower ranks)
        if p.get('gcd') == 0:   # none started; a spell in the global cooldown's category still waits for one already running (Bestial Wrath, Concussion Blow)
            waits = b.cat.get(sid, {}).get('StartRecoveryCategory') == '133'
            out.append(['Global cooldown', "none, but can't be used during one" if waits else 'none'])
        elif p.get('gcd') and p['gcd'] != 1500: out.append(['Global cooldown', cc.secs(p['gcd'])])
    return out


def main():
    ver = sys.argv[1] if len(sys.argv) > 1 else json.load(open('version.json', encoding='utf-8'))['client']
    # wago.tools down (or no trainer feed to tell a spell's copies apart): the rows of the last run stay, and so does the
    # rest of the daily job; the next run catches up
    try:
        if '.' not in ver: ver = next(v for v in cc.builds() if v.endswith('.' + ver))
        b = cc.Build(ver)
        if not cc.talent_feed(): raise RuntimeError("no Wowhead talent feed")
    except Exception as e:
        try: have = json.load(open('formulas.json', encoding='utf-8')).get('client')
        except Exception: have = 'none'
        print(f'NOT UPDATED: could not read the client tables of {ver} ({e}). formulas.json is kept as it was (client {have}); the next run tries again')
        return
    site, missing = cc.site_spells(b)
    if missing: print('not found in the client tables:', ', '.join(missing))
    name_of = lambda x: site[x]['name'] if x in site else b.name.get(x, x)

    def dr_group(sid, dr):
        return sorted({name_of(x) for x in site if x != sid and b.cat.get(x, {}).get('DiminishType') == str(dr)
                       and name_of(x) != name_of(sid) and 'via' not in site[x]})

    def affects(sid, mask):
        fam = b.family(sid)
        if not fam or not mask: return set()
        return {name_of(x) for x in site if site[x].get('kind') != 'talent' and cc.is_own(b, site, x)
                and (f := b.family(x)) and f[0] == fam[0] and any(m & n for m, n in zip(mask, f[1]))}

    passive = {(c, s[0]) for c, L in cc.SPELLS.items() for s in L if s[4] == 'Passive'}
    kids = collections.defaultdict(list)   # root rank -> the spells it triggers (two steps deep)
    for sid, info in site.items():
        if 'via' in info and info.get('parent'):
            root = info['parent']
            while root in site and site[root].get('parent'): root = site[root]['parent']
            kids[root].append(sid)
    out = {'client': ver, 't': {}, 's': {}}
    for sid, info in sorted(site.items(), key=lambda kv: (kv[1]['name'], kv[1]['rank'] or 0)):
        if 'via' in info or info['kind'] == 'racial': continue
        for c in info['classes']:
            kind = 't' if info['kind'] == 'talent' else 's'
            active = (c, info['name']) not in passive if kind == 's' else bool(cc.TALENT_META.get(c, {}).get(info['name']))
            rows = lines_for(b, sid, site, active)
            pr = b.profile(sid)
            own = [k for k in kids.get(sid, []) if site[k].get('half')]
            for k in own:   # what the spell only points to (Holy Nova's heal): rows of its own, the school first
                have = {x[0] for x in rows}
                new = [x for x in lines_for(b, k, site, False) if x[0] not in have]
                rows = [x for x in new if x[0] == 'School'] + [x for x in rows if x[0] == 'School'] + \
                       [x for x in rows if x[0].startswith(tuple(DIRECT.values()))] + [x for x in new if x[0].startswith(tuple(DIRECT.values()))] + \
                       [x for x in rows + new if x[0] != 'School' and not x[0].startswith(tuple(DIRECT.values()))]
            for k in kids.get(sid, []):
                if k in own or (own and b.name.get(k) == info['name']): continue
                via = site[k].get('via') or b.name.get(k, '')
                # fired every few seconds by the rank's own aura (periodic trigger, aura 23): how many times
                hits = next((round(pr.get('dur', 0) / cc.num(e['EffectAuraPeriod'])) for e in b.effects.get(sid, {}).values()
                             if e['EffectAura'] == '23' and e['EffectTriggerSpell'] == k and cc.num(e['EffectAuraPeriod']) > 0 and pr.get('dur', 0) > 0), 0)
                rows += lines_for(b, k, site, False, prefix=(via + ': ' if via and via != info['name'] else 'Each hit: '), hits=hits)
            p = b.profile(sid)
            if p.get('dr'):
                g = dr_group(sid, p['dr'])
                rows.append(['Diminishing returns', ('shared with ' + ', '.join(g[:6]) + (f' and {len(g) - 6} more' if len(g) > 6 else '')) if g else 'its own group'])
            if kind == 't':
                names = set()
                for i in sorted({int(k[4:]) for k in p if k.startswith("mask")}):   # every effect (Eclipse keeps its in the fifth)
                    names |= affects(sid, p.get(f'mask{i}'))
                names.discard(info['name'])
                if names:
                    n = sorted(names)
                    rows.append(['Affects', ', '.join(n[:10]) + (f' and {len(n) - 10} more' if len(n) > 10 else '')])
            if rows:
                out[kind].setdefault(c, {}).setdefault(info['name'], {})[str(info['rank'] or 0)] = rows
    # every rank the same: one entry, "0"
    for kind in ('t', 's'):
        for c, names in out[kind].items():
            for n, ranks in names.items():
                vals = list(ranks.values())
                if len(vals) > 1 and all(v == vals[0] for v in vals): names[n] = {'0': vals[0]}
    json.dump(out, open('formulas.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'), sort_keys=True)
    n = sum(len(v) for k in ('t', 's') for v in out[k].values())
    print(f'formulas.json: client {ver}, {n} talents and spells')


if __name__ == '__main__':
    main()
