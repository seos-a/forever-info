"""Raid Composition data for the page: raidcomp.json, with each spell's class, icon, text and specs worked out from the
talent trees and the spellbook. build.py calls build(data, sbk) and embeds the result as /*RAIDCOMP*/."""
import json

HYBRID = 51 - 31   # points left for another tree once a spec has its 31-point talent
ORDER = ["druid", "hunter", "mage", "paladin", "priest", "rogue", "shaman", "warlock", "warrior"]

def build(data, sbk):
    R = json.load(open('raidcomp.json', encoding='utf-8'))
    racials = json.load(open('racials.json', encoding='utf-8'))
    race_of = {}   # Priest racial spell -> races
    for r in racials:
        for p in r.get('priest', []):
            race_of.setdefault(p[0], []).append(r['name'])
    talents, book = {}, {}
    for c in ORDER:
        for ti, tr in enumerate(data[c]['trees']):
            for t in tr['t']:
                text = t[9][-1] if len(t) > 9 and t[9] else (t[5].replace('{v}', t[7][-1]) if t[7] else t[5])
                talents[(c, t[3])] = (t[4], text, ti, t[0])
        for s in sbk[c]['spells']:
            book[(c, s[0])] = (s[1], s[5])
    problems, spells, index = [], [], {}

    def ref(name):
        if name in index:
            return index[name]
        c, n = name.split(':', 1) if ':' in name else (None, name)
        x = R['extra'].get(n, {})
        if 'class' in x:
            c = x['class']
        hits = [k for k in ORDER if (k, n) in talents or (k, n) in book] if not c else [c]
        if len(hits) != 1 or ('icon' not in x and (hits[0], n) not in talents and (hits[0], n) not in book):
            problems.append(('raid comp: no single class has', name, hits))
            return None
        c = hits[0]
        e = {'n': n, 'c': c}
        if 'icon' in x:   # a pet ability or a renamed spell
            e['i'], e['d'], e['s'] = x['icon'], x.get('d', ''), [0, 1, 2]
        elif (c, n) in talents:   # a talent (its trainer ranks may be in the spellbook too): that tree's spec only
            icon, text, ti, row = talents[(c, n)]
            e['i'], e['d'], e['s'], e['t'] = icon, x.get('d') or (book.get((c, n)) or (0, text))[1], [ti], 1
            # the other two specs can take it too when it sits low enough in the tree: with 31 points in their own tree
            # they have 20 left, and a talent on row r needs r * 5 points in its tree first (plus its own point)
            if row * 5 + 1 <= HYBRID:
                e['o'], e['need'] = [k for k in (0, 1, 2) if k != ti], row * 5 + 1
        else:
            icon, text = book[(c, n)]
            e['i'], e['d'], e['s'] = icon, x.get('d') or text, [0, 1, 2]
        if 'pet' in x:
            e['p'] = x['pet']
        if c == 'priest' and n in race_of:
            e['r'] = ' / '.join(race_of[n])
        if n in R['party']:
            e['g'] = 1
        index[name] = len(spells)
        spells.append(e)
        return index[name]

    cats = []
    for k in R['categories']:
        cats.append({'g': k['g'], 'n': k['n'], 's': [i for i in map(ref, k['s']) if i is not None],
                     'note': k.get('note', '')})
    secs = [{'n': s['n'], 's': [i for i in map(ref, s['s']) if i is not None]} for s in R['sections']]
    for p in R['party']:
        if p not in index:
            ref(p)
    for name, i in index.items():   # group-only buffs and effects (utility ones too): the icons under each group
        if spells[i].get('g'):
            spells[i]['b'] = 1
    # party effects a caster runs one of at a time (a Paladin's aura, a Shaman's totem of each element): one set under a group
    choose = []
    for k, c in enumerate(R.get('choose', [])):
        ids = [i for i in map(ref, c['s']) if i is not None]
        for i in ids:
            spells[i]['ch'] = k
        choose.append({'n': c['n'], 's': ids, 'note': c.get('note', '')})
    return {'spells': spells, 'cats': cats, 'secs': secs, 'choose': choose}, problems


def page(data, rcd, head_extra='', stamp=''):
    """The standalone Raid Composition page (foreverinfo.io/raid): raid.html in the Sims and Census pages' frame
    (experiment.CSS, then experiment.SKIN after the page's own styles), with the classes' specs and build()'s result as
    window.__RAID. build.py adds the analytics snippet and the link-preview tags."""
    import base64, os
    import experiment
    classes = {c: {'name': data[c]['name'], 'color': data[c]['color'], 'trees': [[t['n'], t['i']] for t in data[c]['trees']]} for c in ORDER}
    blob = json.dumps({'classes': classes, 'rc': rcd}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\/')
    body = open('raid.html', encoding='utf-8').read()
    bg = ''
    if os.path.exists('bg.jpg'):
        bg = ('body{background:url("data:image/jpeg;base64,' + base64.b64encode(open('bg.jpg', 'rb').read()).decode()
              + '") top center/auto 540px repeat-x,var(--color-bg)}')
    bg += experiment.HALLOW_BG
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Raid Composition – Forever Info</title>
<link rel="canonical" href="https://foreverinfo.io/raid">
<link rel="icon" type="image/png" sizes="32x32" href="favicon.png">
{experiment.HALLOW_JS}<style>{experiment.CSS}{bg}</style>
<script>window.__RAID = {blob};</script>
{head_extra}</head>
<body>
<div id="dash-root">
{body}
</div>
<style>{experiment.SKIN}{experiment.OLDFRAME_CSS}</style>
{experiment.oldframe('raid', [('raid', 'Raid', 'raid'), ('talents', 'Talents', '/'), ('spellbook', 'Spellbook', 'spellbook'), ('sims', 'Sims', 'sims'), ('census', 'Census', 'census')])}
<script>(() => {{   // the top search: this page's spell search, or another page in a new tab, the words left for it in
  // localStorage ("ofSearch": {{page, q, t}}; not in its address: the main site reads a #hash as an old link)
  const f = document.getElementById("ofSearch"), q = document.getElementById("ofQ"), w = document.getElementById("ofWhere"), own = document.getElementById("rcQ");
  const here = () => w.value === "raid";
  q.placeholder = "Search spells";
  w.addEventListener("change", () => {{ q.placeholder = here() ? "Search spells" : "Search " + w.selectedOptions[0].textContent; }});
  q.addEventListener("input", () => {{ if (here() && own) {{ own.value = q.value; own.dispatchEvent(new Event("input")); }} }});
  if (own) own.addEventListener("input", () => {{ if (here()) q.value = own.value; }});
  f.addEventListener("submit", e => {{ e.preventDefault(); const v = q.value.trim();
    if (here()) {{ if (own) {{ own.value = v; own.dispatchEvent(new Event("input")); own.closest("section").scrollIntoView({{ behavior: "smooth", block: "start" }}); }} return; }}
    try {{ localStorage.setItem("ofSearch", JSON.stringify({{ page: w.value, q: v, t: Date.now() }})); }} catch (err) {{}}
    window.open(w.selectedOptions[0].dataset.href, "_blank", "noopener"); }});
}})();</script>
<div class="xp-stamp">{stamp}</div>
<a class="xp-quit xp-up2" href="census">Census</a>
<a class="xp-quit xp-up" href="sims">Sims</a>
<a class="xp-quit" href="/">Home</a>
</body>
</html>
"""
