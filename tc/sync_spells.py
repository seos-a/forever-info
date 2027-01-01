"""Bring the spellbook data up to date with Wowhead's WoW Forever data.

Run from inside tc/:  py sync_spells.py          (needs internet; fetches ~1,500 tooltips, a few minutes)
                      py sync_spells.py feed.json (use a talent feed saved earlier for the spell list)

The talent feed lists every trainable spell rank (id + level) per class. This fetches each rank's tooltip, groups
the ranks by spell name, and for every spell already in the spellbook updates:
  spells_raw.json  levels, "Rank N" label, top-rank id and description
  ranks_raw.json   each rank's description (written as full text when it changed)
  rank_tips.json   each rank's cost / range / cast time / cooldown (a single-rank spell's as rank 1)
A spell the trainers teach that the spellbook doesn't have yet is added when Wowhead's spellbook page says which
tab it's on (a Classic spell); a brand-new Forever spell comes without a tab there, so it's listed for placing by hand.
Which tooltip belongs to which rank comes from the game's client tables (client_changes.py's Build.copies: the spell the
player casts that is called "Rank N"); the top rank is the spellbook's own id. Without them (wago.tools down) a rank is
matched by its level, and one that shares its level with another is left alone until the next run.
Only listed under "To check by hand", never changed: ranks and levels that differ from the trainers', a spell no longer
taught, and tooltips that could not be fetched. Prints what changed.
"""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
import talent_meta as tm
import client_changes as cc
import spellbook

CLASS_IDS = {'1': 'warrior', '2': 'paladin', '3': 'hunter', '4': 'rogue', '5': 'priest', '7': 'shaman', '8': 'mage',
             '9': 'warlock', '11': 'druid'}

# Already reviewed, so not listed under "To check by hand" again.
# Names in the trainer feed that rightly aren't spellbook spells: talents that were changed, merged or removed, still in
# the class's skill line in the client.
KNOWN_EXTRA = {'warrior': {'Improved Cleave', 'Improved Overpower', 'Toughness'},
               'paladin': {'One-Handed Weapon Specialization'},
               'mage': {'Arcane Focus', 'Improved Blink', 'Magic Attunement', 'Piercing Ice'}}
# (class, spell, rank) -> the trainer level in the feed when reviewed, where the spellbook rightly shows another one
# (rank 0: a spell of one rank). A different level later is listed again.
KNOWN_LEVELS = {('paladin', 'Righteous Fury', 0): 16}   # the feed still says 16; learned at 10 since the Oct 23 hotfix

def desc_of(tip):
    m = re.findall(r'<div class="q">(.*?)</div>', tip, re.S)
    return m[-1].replace('&nbsp;', ' ') if m else None

def header_of(tip):
    """cost / range / cast time / cooldown from the lines under the spell name -> {"c","r","t","cd"}"""
    head = re.sub(r'<!--.*?-->', '', tip.split('<div class="wowhead-tooltip-requirements">')[0])
    head = re.sub(r'<a class="whtt-name".*?</a>', '', head, flags=re.S)
    head = re.sub(r'<b class="q0">.*?</b>', '', head, flags=re.S)                  # "Rank 3" / "Level 60"
    bits = [re.sub(r'<[^>]+>', '', b).replace('&nbsp;', ' ').strip()                 # split at line / cell edges,
            for b in re.split(r'<br\s*/?>|</?(?:td|th|tr|table|div)\b[^>]*>', head)]   # then drop inline tags
    out = {}
    for b in filter(None, bits):
        if 'cooldown' in b: out['cd'] = b
        elif re.search(r'Mana|Rage|Energy|Focus|of base (?:mana|health)|Health', b): out['c'] = re.sub(r' / \d+ to \d+ Combo Points', '', b)
        elif re.search(r'range|Melee Range|yards', b, re.I): out['r'] = b
        elif re.search(r'Instant|cast|Channeled|Next melee', b, re.I): out['t'] = 'Channeled' if b.startswith('Channeled') else b
    # the client's stand-in range on what is never cast at a target by hand (a pet's passives and Growl, what a Seal's
    # Judgement does): no cost, 100 yd. Hunter's Mark (which costs mana) really reaches that far
    if out.get('r') == '100 yd range' and 'c' not in out: del out['r']
    return out

_wh = {}
def wowhead_spells(cls):
    """Wowhead's spellbook for a class ({"tabs": [{id, name}], "spells": [{name, tab, icon, ...}]}), from its change page"""
    if cls not in _wh:
        import changelog
        _wh[cls] = changelog.page('spellbook', cls, None)['data']
    return _wh[cls]

def same(a, b):
    n = lambda x: re.sub(r'\s+', ' ', spellbook.clean(x).replace('&nbsp;', ' ')).strip()
    return n(a) == n(b)

def on_page(cls, known):
    """The names on Wowhead's spellbook page of a class; when it can't be read, the names we have (nothing is then
    called removed)"""
    try: return {s['name'] for s in wowhead_spells(cls)['spells']}
    except Exception: return known

def differs(b, cls, s, cur, cp, taught):
    """Where a spellbook spell's ranks and levels differ from the trainers' (the client's rank numbers, the feed's
    levels), as sentences for "To check by hand"."""
    name, out = s[0], []
    want = {r: taught.get(v[0]) for r, v in cp.items()}   # None: a rank no trainer teaches (a talent's own, a book's)
    if len(cur) < 2:
        have = want.get(0, want.get(max(want), None)) if want else None
        if have is not None and s[3] and have not in s[3] and KNOWN_LEVELS.get((cls, name, 0)) != have:
            out.append(f'learned at {s[3][-1]} in the spellbook, at {have} from the trainers')
        more = [r for r in want if r and want[r] is not None]
        if len(more) > 1: out.append(f'one rank in the spellbook, {len(more)} from the trainers')
        return out
    mine = {r: lv for r, lv, *_ in cur}
    for r, lv in sorted(want.items()):
        if not r or lv is None: continue
        if r not in mine: out.append(f'rank {r} (level {lv}, spell {cp[r][0]}) is missing from the spellbook')
        elif mine[r] != lv and KNOWN_LEVELS.get((cls, name, r)) != lv: out.append(f'rank {r} is learned at {mine[r]} in the spellbook, at {lv} from the trainers')
    gone = [r for r in mine if r not in want]
    if gone and max(want, default=0): out.append(f"rank {cc.rank_list(gone)}: not in the game's client files")
    last = max(mine)
    if last in cp and str(s[6]) != cp[last][0]: out.append(f'the top rank is spell {s[6]} in the spellbook, {cp[last][0]} in the client files')
    if sorted(set(mine.values())) != sorted(set(s[3])): out.append(f'levels {s[3]} in spells_raw.json, {sorted(set(mine.values()))} in ranks_raw.json')
    return out

def worse(old, new):
    """Wowhead sometimes serves a tooltip with its formula variables left in ($apm for Attack Power): keep the worded
    text rather than flip back and forth between the two from run to run."""
    return bool(re.search(r'\$[a-zA-Z]', new)) and not re.search(r'\$[a-zA-Z]', old)

def load(path):
    s = open(path, encoding='utf-8').read()
    return json.loads(s), (', ', ': ') if '", "' in s[:2000] or '": ' in s[:2000] else (',', ':')

def save(path, data, sep):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(data, separators=sep))

def main():
    feed = json.load(open(sys.argv[1], encoding='utf-8')) if len(sys.argv) > 1 else tm.talent_feed()
    raw, sep_raw = load('spells_raw.json')
    rk, sep_rk = load('ranks_raw.json')
    rt, sep_rt = load('rank_tips.json')
    spellbook.RK, spellbook.RKD = rk, rt
    # the client's tables of its latest build say which spell id is which rank
    cc.FEED[:] = [feed]
    try: b = cc.Build(cc.builds()[-1])
    except Exception as e:
        b = None; print(f'could not read the client tables from wago.tools ({e}): ranks matched by level this time')
    taught = cc.trainer_levels()
    copies = {(c, s[0]): b.copies(c, s[0], s[2]) if b else {} for c, L in raw.items() for s in L}
    abil = [(CLASS_IDS[k], a['id'], a['level']) for k, v in feed['abilities'].items() if k in CLASS_IDS for a in v]
    have = {x[1] for x in abil}
    for c, L in raw.items():   # top ranks and ranks the list leaves out
        for s in L:
            for sid in [s[6]] + [int(v[0]) for v in copies[c, s[0]].values()]:
                if sid and sid not in have and s[0] not in spellbook.DROP: abil.append((c, sid, None)); have.add(sid)
    def fetch(x):
        try: return x, json.loads(tm.get(f'{tm.BASE}/tooltip/spell/{x[1]}'))
        except Exception: return x, None
    with ThreadPoolExecutor(6) as ex:
        tips = list(ex.map(fetch, abil))
    failed = [x for x, t in tips if t is None or not t.get('name')]
    by_id, groups = {}, {}
    for (cls, sid, lvl), t in tips:
        if not t or not t.get('name'): continue
        d = desc_of(t.get('tooltip', ''))
        if d is None: continue
        e = (lvl, sid, d, header_of(t['tooltip']))
        by_id[sid] = e
        if lvl is not None: groups.setdefault(cls, {}).setdefault(t['name'], []).append(e)

    changes, check = [], []
    for cls, spells in raw.items():
        known = {s[0] for s in spells}
        for s in spells:
            name, icon, skill, levels, label, desc, sid = s
            top = by_id.get(sid)
            if top and not same(desc, top[2]) and not worse(desc, top[2]):
                s[5] = top[2]; changes.append(f'{cls} {name}: text')
            g, cp = groups.get(cls, {}).get(name, []), copies[cls, name]
            if name not in spellbook.DROP and not g and name not in on_page(cls, known):
                check.append(f'{cls} {name}: no trainer teaches it and Wowhead\'s spellbook doesn\'t list it any more (removed from the game?)')
                continue
            cur = spellbook.ranks(cls, name, s[5]) or []
            single = len(cur) < 2
            if b: check += [f'{cls} {name}: {x}' for x in differs(b, cls, s, cur, cp, taught[cls])]
            # each rank's own tooltip: its text and its cost / range / cast time / cooldown as they are now
            texts, tipmap, moved = [], {}, False
            if single and top and top[3]: tipmap['1'] = top[3]   # one rank: the top rank's header, stored as rank 1
            for row in [] if single else cur:
                r, lv, text = row[0], row[1], row[2]
                if r == cur[-1][0] and top: e = top
                elif b: e = by_id.get(int(cp[r][0])) if r in cp else None
                else:
                    at = [e for e in g if e[0] == lv and e[1] != s[6]]
                    e = at[0] if len(at) == 1 and sum(x[1] == lv for x in cur) == 1 else None
                if e and not same(text, e[2]) and not worse(text, e[2]): texts.append([r, lv, e[2]]); moved = True
                else: texts.append([r, lv, text])
                if e and e[3]: tipmap[str(r)] = e[3]
            if moved:
                rk.setdefault(cls, {})[name] = {'r': texts}
                changes.append(f'{cls} {name}: per-rank text')
            old = rt.get(cls, {}).get(name, {})
            ranks = {'1'} if single else {str(x[0]) for x in cur}
            new = {**{r: v for r, v in old.items() if r in ranks}, **tipmap}   # a rank whose tooltip couldn't be read keeps its row
            if tipmap and new != old:
                rt.setdefault(cls, {})[name] = new
                changes.append(f'{cls} {name}: per-rank cost / range / cast time / cooldown')
        extra = sorted(set(groups.get(cls, {})) - known - spellbook.DROP - KNOWN_EXTRA.get(cls, set()))
        # a spell the trainer now teaches that the spellbook doesn't have: added when Wowhead's spellbook page says which
        # tab it's on (a Classic spell); a brand-new Forever spell comes without a tab there, so it's listed to place by hand
        unplaced = []
        for name in extra:
            wh = next((s for s in wowhead_spells(cls)['spells'] if s['name'] == name), None)
            tab = wh and wh.get('tab')
            if tab not in spellbook.SKILL[cls]: unplaced.append(name); continue
            by_rank = {r: by_id[int(v[0])] for r, v in b.copies(cls, name, tab).items() if int(v[0]) in by_id and v[0] in taught[cls]} if b else {}
            if not by_rank:   # no client tables: one entry per level, the castable one, counted from 1
                by_lv = {}
                for e in sorted(groups[cls][name], key=lambda e: (e[0], 'c' not in e[3], e[1])): by_lv.setdefault(e[0], e)
                by_rank = {i + 1: by_lv[lv] for i, lv in enumerate(sorted(by_lv))}
            nos = sorted(by_rank)
            rows = [by_rank[r] for r in nos]
            top = rows[-1]
            spells.append([name, wh['icon'], tab, [r[0] for r in rows], f'Rank {nos[-1]}' if len(rows) > 1 else '', top[2], top[1]])
            if len(rows) > 1:
                rk.setdefault(cls, {})[name] = {'r': [[n, r[0], r[2]] for n, r in zip(nos, rows)]}
                tips = {str(n): r[3] for n, r in zip(nos, rows) if r[3]}
                if tips: rt.setdefault(cls, {})[name] = tips
            tab_name = next((t['name'] for t in wowhead_spells(cls)['tabs'] if t['id'] == tab), tab)
            changes.append(f'{cls} {name}: new spell, added to the {tab_name} tab (learned at {", ".join(str(r[0]) for r in rows)})')
        if unplaced: check.append(f'{cls}: taught by trainers but not in the spellbook, and Wowhead doesn\'t say which tab (a new Forever '
                                  'spell, or a pet or passive skill): ' + ', '.join(unplaced))
    save('spells_raw.json', raw, sep_raw)
    save('ranks_raw.json', rk, sep_rk)
    save('rank_tips.json', rt, sep_rt)
    print('\n'.join(changes) or 'no spell changes')
    if check: print('\nTo check by hand (not changed automatically):\n' + '\n'.join(check))
    if failed:
        of = {s[6]: s[0] for L in raw.values() for s in L}
        print(f'{len(failed)} tooltips could not be fetched: ' + ', '.join(sorted({f"{c} {of.get(i) or (b and b.name.get(str(i))) or 'spell'} ({i})" for c, i, _ in failed})))
    print(f'{len(changes)} spell changes')

if __name__ == '__main__':
    main()
