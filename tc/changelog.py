"""Record what each game update changed, for the site's Class Changes page.

Run from inside tc/ (needs internet):
    py changelog.py              add the newest build's changes, if it isn't recorded yet, and any late hotfixes (what the
                                 daily job does)
    py changelog.py --rebuild    rebuild the history, one update per day with a build: as far back as Wowhead
                                 still has builds (its last few); older updates are kept as recorded
    py changelog.py --dry        just print what it would record (works with --rebuild too)
    --date=YYYY-MM-DD            with --rebuild: the latest build's date (Wowhead only dates the older builds)

Each run also does a "Needs a look" scan (sanity()) for changes that look like data errors rather than balance changes:
a number growing or shrinking 3x or more, every rank suddenly saying the same number, a value becoming 0, formula text
left in a tooltip, a talent's rank count changing, removals, and numbers moving both ways at once. The daily job puts
the list at the top of the pull request (../needs-a-look.md). It only flags; corrections go in changes_fixes.json.

The changes come from Wowhead's WoW Forever change pages (wowhead.com/forever/changes/talents/<class> and
.../spellbook/<class>). Each page compares the latest build with an older one (?vs=<build>) and lists, per talent or
spell and per rank, the tooltip in both builds plus changes the tooltip doesn't show (threat, icon...). From those
pages every build's tooltips can be rebuilt, and each update is one build compared with the one before it.

changes.json holds one entry per update, newest first:
    {"date", "version", "build", "classes": {class: [[kind, name, icon, where, text, was], ...]}}
was (on reworded, reworked and removed entries, else "") is the old text, shown under "Previous version". A spell
with ranks adds [[rank, text, was], ...] for each rank that changed, highest first (for the rank picker). In reworded
text {*...*} marks the words added and, in was, {~...~} the words removed.
kind is "buff", "nerf" or "other". In the text, {+15%} marks a value that got better (shown green) and {-150}
one that got worse (red). Buff / nerf is a best guess from the wording (a higher cost or cooldown is worse, a
bigger "reduces ... by" is better, other numbers going up are better); anything mixed or reworded goes to
"other". The daily job opens a pull request, so the guesses can be fixed in changes.json before merging.
"build" is Wowhead's build number for the data, which can trail the game client's build in version.json.
"date" is the day the build came out, in US Eastern (the site's daily rhythm): wago.tools' time for that build, or
today when wago.tools doesn't have it or can't be read.
Hotfixes Wowhead writes into a build after the site recorded it (late()) are updates of their own, dated the day the
sync first saw them: {"build": "71346-1215" (the build, then month and day), "source": "hotfix", ...}. They join the
update already dated that day if there is one, and an update for a new build takes in a hotfix update of its own day
(its id goes to "merged"). ../pending-changes.tmp, if there, is changes.json from the sync's open pull request: a
hotfix it lists already keeps that date. A fix in changes_fixes.json for one names the id of the update it is in.
Builds released the same day are one update (Nov 3: 70753 and 70756): the day's last build compared with the build
before the day's first, so a talent changed twice that day is one entry. "merged" lists the day's earlier builds
(the page opens their old /changes?<class>:<build> links on the merged update; changes_fixes.json may name them too).

It also keeps version.json (game version, build number and the date that build came out) up to date from Blizzard's
patch server.

A second source, the game's client tables (client_changes.py, read from wago.tools), adds what no tooltip shows: a
diminishing returns group, a mechanic, a spell power coefficient, the spells a talent affects... version.json's
"client" is the last client build compared, and each update records the client builds it covers ("client": [old, new]).
Their sentences end with a "†" (the page's footnote) and join Wowhead's entry for the same talent or spell, or become
an entry of their own. A client build Wowhead has no build for becomes an update of its own ("source": "client"),
which Wowhead's update for that build joins later. --client=OLD compares the client tables from build OLD again.
"""
import json, re, sys, time, datetime, difflib
import talent_meta as tm
import client_changes as cc
from textfix import clean_html, tidy_formula

CLASSES = ['druid', 'hunter', 'mage', 'paladin', 'priest', 'rogue', 'shaman', 'warlock', 'warrior']
KINDS = ['talents', 'spellbook']
NUM = re.compile(r'\d+(?:\.\d+)?')
WORSE_BEFORE = re.compile(r'(cost|costs|cooldown|cast time|casting time|threat)', re.I)
WORSE_AFTER = re.compile(r'^\s*%?\s*(mana|rage|energy|sec cooldown|min cooldown|sec cast)', re.I)
LESS = re.compile(r'\b(reduc\w*|decreas\w*|lower\w*|less)\b', re.I)
# changes Wowhead lists that the tooltip doesn't show: only these read as news (the rest is internal spell data)
HIDDEN_KEEP = re.compile(r'^(Threat|New icon)')
# mana, rage or energy given rather than spent ("restores 110 mana", "generating 25 Energy"): more is better
GAIN = re.compile(r'\b(restor\w*|gain\w*|generat\w*|regenerat\w*|grant\w*|refund\w*|return\w*|drain\w*|giv\w*)\b[^.]*$', re.I)
# a sentence that depends on a talent, "[Improved Fire Ward: and grants a 0% chance to reflect Fire spells]", with what
# stands there without the talent after a slash; the site's tooltips show the spell without the talent (spellbook.clean)
TALENT_NOTE = re.compile(r'\[[A-Z][^\[\]:]*: [^\[\]]*?(?: / ([^\[\]]*))?\]')

def now(path):
    return json.load(open(path, encoding='utf-8'))

class Lin:
    """a + b * var, for working out Wowhead's leftover formulas"""
    def __init__(s, a=0.0, b=0.0, var=None): s.a, s.b, s.var = a, b, var
    @staticmethod
    def of(o): return o if isinstance(o, Lin) else Lin(float(o))
    def __add__(s, o): o = Lin.of(o); return Lin(s.a + o.a, s.b + o.b, s.var or o.var)
    __radd__ = __add__
    def __sub__(s, o): o = Lin.of(o); return Lin(s.a - o.a, s.b - o.b, s.var or o.var)
    def __rsub__(s, o): return Lin.of(o) - s
    def __mul__(s, o):
        o = Lin.of(o)
        if s.b and o.b: raise ValueError
        return Lin(s.a * o.a, s.a * o.b + s.b * o.a, s.var or o.var)
    __rmul__ = __mul__

def formulas(s):
    """Formulas Wowhead leaves in a tooltip, worked out: '[(430 + Spirit) * (1)]' -> '430 (plus your Spirit)',
    '((((60 - 26) * 1.5) + 14 + (0.078 * ((Shadow spell power)))) * (1 * 1 * 1))' -> '65 (plus about 8% of your
    Shadow spell power)'."""
    out, i = [], 0
    while i < len(s):
        if s[i] in '([':
            depth, j = 0, i
            while j < len(s):
                depth += s[j] in '(['; depth -= s[j] in ')]'
                if depth == 0: break
                j += 1
            g = s[i:j + 1]
            names = set(re.findall(r'[A-Za-z][A-Za-z ]*[A-Za-z]|[A-Za-z]', g))
            if j < len(s) and len(names) <= 1 and re.search(r'[*+]', g) and re.fullmatch(r'[\d\s.+\-*/()\[\]A-Za-z]+', g):
                try:
                    name = next(iter(names), None)
                    expr = g.replace('[', '(').replace(']', ')')
                    if name: expr = expr.replace(name, 'X')
                    v = Lin.of(eval(expr, {'__builtins__': {}}, {'X': Lin(0, 1, name)}))
                    txt = f'{v.a:g}'
                    if v.b:
                        pct = v.b * 100
                        txt += (f' (plus your {v.var})' if abs(v.b - 1) < 1e-9 else
                                f" (plus {'about ' if abs(pct - round(pct)) > 0.05 else ''}{round(pct)}% of your {v.var})")
                    out.append(txt); i = j + 1; continue
                except Exception: pass
        out.append(s[i]); i += 1
    return ''.join(out)

def plain(s):
    s = clean_html(re.sub(r'<!--.*?-->', '', s or ''))
    s = re.sub(r'\[Quick Getaway: (\d+)\] targets?', r'1 target (\1 with Quick Getaway)', s)   # Sap, as in the spellbook
    s = TALENT_NOTE.sub(lambda m: m.group(1) or '', s)
    s = formulas(tidy_formula(re.sub(r'\$apm?\b', 'Attack Power', s, flags=re.I)))   # "$apm": melee attack power
    s = re.sub(r'(?<![\d.])(\d{2,})\.\d{3,}', lambda m: str(round(float(m.group(0)))), s)   # level-scaled damage: 104.473 -> 104, as in game
    s = re.sub(r'\s*<br\s*/?>\s*', ' ', s)
    s = re.sub(r'<[^>]+>', '', s).replace('&nbsp;', ' ')
    s = re.sub(r'[ \t]*\n\s*', '\n', s)   # keep line breaks (a finishing move's "1 point: ..." lines), as the tooltip has them
    return re.sub(r' (?=\.(?:\s|$))', '', re.sub(r'[ \t\r\f\v]+', ' ', s)).strip()

def better(old, new, before, after):
    """Is old -> new an improvement, judging by the words around the number?"""
    up = float(new) > float(old)
    if LESS.search(before[-40:]): return up          # "reduces the cooldown by 2 sec": a bigger reduction is better
    if WORSE_BEFORE.search(before[-30:]): return not up   # "costs 150 mana": higher is worse
    if WORSE_AFTER.search(after) and not GAIN.search(before[-40:]): return not up   # "3 min cooldown", but not "restores 110 mana"
    return up

def text_change(old, new):
    """Same wording, different numbers -> (marked text, set of 'good'/'bad'); otherwise None."""
    old, new = plain(old), plain(new)
    if old == new: return None
    if NUM.sub('#', old) != NUM.sub('#', new): return None   # reworded
    o, n = NUM.findall(old), NUM.findall(new)
    out, verdicts, pos = [], set(), 0
    for m, ov in zip(NUM.finditer(new), o):
        nv = m.group(0)
        out.append(new[pos:m.start()])
        if float(ov) == float(nv): out.append(nv)
        else:
            unit = '%' if new[m.end():m.end() + 1] == '%' else ''
            good = better(ov, nv, new[:m.start()], new[m.end():])
            verdicts.add('good' if good else 'bad')
            out.append(f"{{{'+' if good else '-'}{nv}{unit}}} ({'up' if float(nv) > float(ov) else 'down'} from {ov}{unit})")
            if unit: pos = m.end() + 1; continue
        pos = m.end()
    out.append(new[pos:])
    return ''.join(out), verdicts

def row_change(label, old, new):
    """A cost / cast time / cooldown / range line: '100 Mana' -> '150 Mana'."""
    if (old or '') == (new or ''): return None
    # the row's own word goes, as the label already says it: "from 3 min to 2 min", not "from 3 min cooldown to 2 min cooldown"
    tail = re.compile(r'\s+(?:cooldown|cast|range)$', re.I)
    if old and new: old, new = tail.sub('', old), tail.sub('', new)
    if not old: return f'Now has a {label}: {new}.', {'other'}
    if not new: return f'No longer has a {label} (was {old}).', {'other'}
    o, n = NUM.findall(old), NUM.findall(new)
    if len(o) == 1 and len(n) == 1 and NUM.sub('#', old) == NUM.sub('#', new):
        up = float(n[0]) > float(o[0])
        good = not up if label != 'range' else up
        word = 'increased' if up else 'reduced'
        return f"{label.capitalize()} {word} from {old} to {{{'+' if good else '-'}{new}}}.", {'good' if good else 'bad'}
    return f'{label.capitalize()} changed from {old} to {new}.', {'other'}

def join(notes):
    """Notes one after another; after a text that ends in a list (a finishing move's combo point lines) the next note
    starts on its own line."""
    out = ''
    for n in notes: out += ('\n' if '\n' in out else ' ' if out else '') + n
    return out

def kind_of(verdicts):
    if verdicts == {'good'}: return 'buff'
    if verdicts == {'bad'}: return 'nerf'
    return 'other'

# ---- Wowhead's change pages ----

_cache = {}
def page(kind, cls, vs):
    """The data behind wowhead.com/forever/changes/<kind>/<cls>?vs=<build>: the latest build compared with build vs."""
    if (kind, cls, vs) not in _cache:
        h = tm.get(f'https://www.wowhead.com/forever/changes/{kind}/{cls}' + (f'?vs={vs}' if vs else ''))
        i = h.index('new WH.Wow.Spellbook(')
        _cache[kind, cls, vs] = json.JSONDecoder().raw_decode(h[h.index('{', i):])[0]
        time.sleep(0.5)
    return _cache[kind, cls, vs]

def snapshot(d, which):
    """One build's talents or spells from a change page: which='before' is the compared (older) build, 'after' the
    latest. -> {key: {'icon', 'tab', 'ranks': {rank: tooltip}, 'levels': {rank: level}, 'hidden': set of lines}}"""
    tabs = {t['id']: t['name'] for t in d['data']['tabs']}
    out = {}
    for s in d['data']['spells']:
        e = {'icon': s.get('icon'), 'tab': tabs.get(s.get('tab'), ''), 'ranks': {}, 'levels': {}, 'hidden': {}}
        for r in s['ranks']:
            if which == 'before':
                if r['status'] == 'new': continue
                tip, lvl = r['before'] or r['after'], r['beforeLevel'] if r['before'] else r['afterLevel']
                e['hidden'][r['rank']] = {l for l in r['notShown'] if HIDDEN_KEEP.match(l)}
            else:
                if r['status'] == 'removed' or not r['after']: continue
                tip, lvl = r['after'], r['afterLevel']
            e['ranks'][r['rank']] = tip; e['levels'][r['rank']] = lvl
        if e['ranks']: out[s['key']] = e
    return out

def word_diff(old, new):
    """Mark what a rewording added and removed, as Wowhead does: {*added*} in the new text, {~removed~} in the old
    one. None when the two have too little in common for marks to help (a rewrite)."""
    tok = lambda s: re.findall(r'\d+(?:\.\d+)+|\w+|\s+|[^\w\s]', s)   # "3.0" is one word, not "3", "." and "0"
    a, b = tok(old), tok(new)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    if sm.ratio() < 0.5: return None
    def mark(toks, spans, l, r):
        out, pos = [], 0
        for i, j in spans:
            while i < j and toks[i].isspace(): i += 1           # keep spaces outside the mark
            k = j
            while k > i and toks[k - 1].isspace(): k -= 1
            if k == i: continue
            out.append(''.join(toks[pos:i]) + l + ''.join(toks[i:k]) + r); pos = k
        out.append(''.join(toks[pos:]))
        return re.sub(re.escape(r) + r'(\s+)' + re.escape(l), r'\1', ''.join(out))   # one mark per run of words
    ops = sm.get_opcodes()
    return (mark(a, [(i1, i2) for t, i1, i2, j1, j2 in ops if t in ('replace', 'delete')], '{~', '~}'),
            mark(b, [(j1, j2) for t, i1, i2, j1, j2 in ops if t in ('replace', 'insert')], '{*', '*}'))

def unworked(a, b):
    """Whether two tooltips differ only where one has a formula variable left in and the other its words (Victory Rush:
    "$apm" / "Attack Power"). Wowhead serves either from build to build, so it's no change."""
    for x, y in ((a, b), (b, a)):
        if re.search(r'\$[a-zA-Z]', x) and re.fullmatch(re.sub(r'\\\$[a-zA-Z]\w*', '.+?', re.escape(x)), y): return True
    return False

def rank_change(pt, nt):
    """One rank's tooltip, old -> new: (notes, verdicts, previous text or None, ', reworded' / ', reworked' / '')"""
    notes, verdicts, was, tag = [], set(), None, ''
    if pt['name'] != nt['name']: notes.append(f"Renamed from {pt['name']}."); verdicts.add('other')
    po, no = plain(pt['text']), plain(nt['text'])
    if po != no and not unworked(po, no):
        tc = text_change(po, no)
        if tc: notes.append(tc[0]); verdicts |= tc[1]
        else:
            same_numbers = sorted(map(float, NUM.findall(po))) == sorted(map(float, NUM.findall(no)))
            tag = ', reworded' if same_numbers else ', reworked'
            was, now_ = word_diff(po, no) or (po, no)
            notes.append(now_); verdicts.add('other')
    for field, label in (('cost', 'cost'), ('cast', 'cast time'), ('cooldown', 'cooldown'), ('range', 'range')):
        rc = row_change(label, pt.get(field), nt.get(field))
        if rc: notes.append(rc[0]); verdicts |= rc[1]
    return notes, verdicts, was, tag

def diff(kind, prev, nxt, hidden_prev, hidden_next):
    """Entries for one class's talents or spells between two builds' snapshots. hidden_* are the not-in-tooltip
    lines Wowhead lists when comparing the latest build with each of the two builds: the lines that only appear for
    the older one changed in between. A spell with ranks gets a 7th field, [[rank, text, previous text], ...] for every
    rank that changed, highest first; the entry itself shows the highest."""
    talent = kind == 'talents'
    out = []
    for key, n in nxt.items():
        top = max(n['ranks']); nt = n['ranks'][top]
        where = f"{n['tab']} talent" if talent else 'Spell'
        p = prev.get(key)
        if not p:
            out.append(['other', nt['name'], n['icon'], where + ', new', ('New talent: ' if talent else 'New spell: ') + plain(nt['text'])])
            continue
        extra, xv = [], set()   # notes about the whole talent or spell, shown with every rank
        if len(p['ranks']) != len(n['ranks']):
            extra.append(f"Now has {len(n['ranks'])} ranks (was {len(p['ranks'])})."); xv.add('other')
        pl, nl = p['levels'].get(min(p['ranks'])), n['levels'].get(min(n['ranks']))
        if not talent and pl and nl and pl != nl:
            extra.append(f"Now learned at level {{{'+' if nl < pl else '-'}{nl}}} (was {pl})."); xv.add('good' if nl < pl else 'bad')
        for line in sorted(hidden_prev.get(key, set()) - hidden_next.get(key, set())):
            extra.append(line.rstrip('.') + '.'); xv.add('other')
        if talent and len(p['ranks']) != len(n['ranks']): pairs = [(top, p['ranks'][max(p['ranks'])], nt)]   # top rank to top rank
        else:   # every rank both builds have, highest first (Improved Slam, Oct 1: only rank 1 changed)
            common = sorted(set(p['ranks']) & set(n['ranks']), reverse=True)
            if not common: continue
            pairs = [(r, p['ranks'][r], n['ranks'][r]) for r in common]
        ranks = []
        for r, a, b in pairs:
            notes, v, was, tag = rank_change(a, b)
            if notes: ranks.append((r, notes, v, was, tag, b))
        if not ranks and not extra: continue
        if not ranks: ranks = [(pairs[0][0], [], set(), None, '', pairs[0][2])]   # only a hidden change: show the top rank
        # ranks that got better and ranks that got worse become separate entries (Fireball: higher ranks buffed,
        # low ranks nerfed shows under both Buffs and Nerfs); the whole-spell notes go with each
        groups = {}
        for rk in ranks: groups.setdefault(kind_of(rk[2]), []).append(rk)
        for k, group in groups.items():
            r, notes, v, was, tag, b = group[0]
            entry = [kind_of(v | xv) if len(groups) == 1 else k, b['name'], n['icon'], where + tag, join(notes + extra), was or '']
            if len(n['ranks']) > 1 and not (talent and len(p['ranks']) != len(n['ranks'])):
                entry.append([[rr, join(nn + extra), ww or ''] for rr, nn, vv, ww, tt, bb in group])
            elif not was: entry.pop()
            out.append(entry)
    for key, p in prev.items():
        if key not in nxt:
            pt = p['ranks'][max(p['ranks'])]
            out.append(['other', pt['name'], p['icon'], (f"{p['tab']} talent" if talent else 'Spell') + ', removed',
                        'Removed from the talent tree.' if talent else 'Removed from the spellbook.', plain(pt['text'])])
    return out

LEFTOVER = re.compile(r'[\[\]*$]|\?(?! )|(?<![\w.])\? ')   # formula or placeholder text Wowhead didn't work out
# a formula in Wowhead's raw text that plain() worked out ("(3 /- 3 * 6)", Vindication, Oct 16): its numbers come from
# Wowhead's export, not the tooltip, so a big jump there is more likely a data error than a balance change
RAW_FORMULA = re.compile(r'\([^()]*\d[^()]*[*/][^()]*\)')
def from_formula(*texts): return any(RAW_FORMULA.search(clean_html(re.sub(r'<!--.*?-->', '', t or ''))) for t in texts)

def nums(s): return [float(x) for x in NUM.findall(s)]

def sanity(kind, prev, nxt):
    """The "Needs a look" scan: changes between two builds that look implausible rather than like balance changes, so a
    person checks them in game before they go live (Thick Hide, Oct 8: "3 armor per level" became 180 at every rank, a
    Wowhead data error). Only flags, never changes anything. -> [(name, reason), ...]"""
    flags = []
    for key, n in nxt.items():
        p = prev.get(key)
        if not p: continue
        name = n['ranks'][max(n['ranks'])]['name']
        common = sorted(set(p['ranks']) & set(n['ranks']))
        if kind == 'talents' and len(p['ranks']) != len(n['ranks']):
            flags.append((name, f"now has {len(n['ranks'])} ranks (was {len(p['ranks'])})"))
        # every rank now says the same number where the ranks used to differ (1 / 2 / 3 -> 180 / 180 / 180)
        if len(common) > 1:
            po = [plain(p['ranks'][r]['text']) for r in common]; no = [plain(n['ranks'][r]['text']) for r in common]
            if len({NUM.sub('#', x) for x in po + no}) == 1:
                pv, nv = [nums(x) for x in po], [nums(x) for x in no]
                for i in range(len(nv[0])):
                    was, now_ = [v[i] for v in pv], [v[i] for v in nv]
                    if len(set(was)) > 1 and len(set(now_)) == 1:
                        f = lambda x: f'{x:g}'
                        flags.append((name, f"every rank now says {f(now_[0])} where the ranks said {' / '.join(map(f, was))}")); break
        for r in common[::-1]:   # the highest rank that changed is enough to show
            a, b = p['ranks'][r], n['ranks'][r]
            ta, tb = plain(a['text']), plain(b['text'])
            reasons = []
            # a number that grew or shrank 3x or more, in the text or in the cost / cast time / cooldown / range
            pairs = list(zip(nums(ta), nums(tb))) if NUM.sub('#', ta) == NUM.sub('#', tb) else []
            for field in ('cost', 'cast', 'cooldown', 'range'):
                fa, fb = a.get(field) or '', b.get(field) or ''
                if NUM.sub('#', fa) == NUM.sub('#', fb): pairs += list(zip(nums(fa), nums(fb)))
            for o, v in pairs:
                if o == v: continue
                if v == 0 and o: reasons.append(f'{o:g} became 0'); break
                if o == 0: reasons.append(f'0 became {v:g}'); break
                if max(o, v) / min(o, v) >= 3: reasons.append(f'{o:g} became {v:g} ({max(o, v) / min(o, v):.0f}x {"bigger" if v > o else "smaller"})'
                                                               + (", worked out from a formula in Wowhead's data (compare Wowhead's tooltip)" if from_formula(a['text'], b['text']) else '')); break
            if LEFTOVER.search(tb) and not LEFTOVER.search(ta): reasons.append('the new text has a formula or placeholder left in it')
            notes, v, was, tag = rank_change(a, b)
            if {'good', 'bad'} <= v: reasons.append('some numbers got better and others worse')
            if reasons:
                flags.append((name, ('' if kind == 'talents' or len(n['ranks']) < 2 else f'rank {r}: ') + '; '.join(reasons))); break
    for key, p in prev.items():
        if key not in nxt:
            flags.append((p['ranks'][max(p['ranks'])]['name'], 'removed' + (' from the talent tree' if kind == 'talents' else ' from the spellbook')))
    return flags

FLAGS = {}   # class -> [(name, reason)] for the update being worked out

def update(prev_vs, next_vs):
    """Every class's changes from build prev_vs to build next_vs (None = the latest build)."""
    classes = {}
    FLAGS.clear()
    for c in CLASSES:
        ch = []
        for kind in KINDS:
            a = page(kind, c, prev_vs)
            b = page(kind, c, next_vs) if next_vs else None
            prev = snapshot(a, 'before')
            nxt = snapshot(b, 'before') if b else snapshot(a, 'after')
            top = lambda e: e['hidden'].get(max(e['ranks']), set())   # the top rank's, so each line shows once
            hp = {k: top(e) for k, e in prev.items()}
            hn = {k: top(e) for k, e in nxt.items()} if b else {}
            ch += diff(kind, prev, nxt, hp, hn)
            for name, why in sanity(kind, prev, nxt):   # one line per talent or spell, its reasons joined
                fl = FLAGS.setdefault(c, []); i = next((j for j, (nm, _) in enumerate(fl) if nm == name), None)
                if i is None: fl.append((name, why))
                elif why not in fl[i][1]: fl[i] = (name, fl[i][1] + '; ' + why)
        talents = {e[1] for e in ch if 'talent' in e[3]}
        ch = [e for e in ch if 'talent' in e[3] or e[1] not in talents]   # a talent's spell (Bloodthirst) shows once
        if ch: classes[c] = ch
    return classes

def num(u): return int(u['build'].split('-')[0])   # an update's build number ("71346-1215", a hotfix update: 71346)

def wowhead(u): return not u.get('source')   # not one made from the client files or a late hotfix

def by_date(log): log['updates'].sort(key=lambda u: (u['date'], num(u), wowhead(u)), reverse=True)

def final(t):
    """An entry's text without its marks: the tooltip after the change ("{+20%} (up from 10%)" -> "20%"), and without
    the client files' sentences"""
    t = re.sub(r'\{([+-])([^{}]*)\} \((?:up|down) from [^()]*\)', r'\2', t)
    t = re.sub(r'\{[+\-*~]|[+*~]?\}', '', t)
    return ' '.join(x for x in re.split(r'(?<=[.†]) |\n', t) if not x.endswith(cc.MARK)).strip()

ROWS = re.compile(r'\b(?:increased|reduced|changed) from |^Now |^No longer |^Renamed ', re.M)   # sentences of ours, not the tooltip's

def again(e, seen, fixed):
    """A listed talent or spell whose numbers changed again (Holy Shock, Dec 7 and Dec 15): e, its change since the
    build before, told from what the last entry (seen) said. None when nothing changed since; False when it can't be
    worked out (another wording, a cost or cooldown line, or an entry corrected by hand)."""
    if final(e[4]) == final(seen[4]): return None
    if fixed or ROWS.search(e[4]) or ROWS.search(seen[4]): return False
    rows, old = [], {r[0]: r[1] for r in (seen[6] if len(seen) > 6 else [])}
    verdicts = set()
    for rank, text, was in (e[6] if len(e) > 6 else [[None, e[4], '']]):
        before = old.get(rank, None if old else seen[4])
        if before is None: return False
        if final(before) == final(text): continue
        tc = text_change(final(before), final(text))
        if not tc: return False
        rows.append([rank, tc[0], '']); verdicts |= tc[1]
    if not rows: return None
    out = [kind_of(verdicts), e[1], e[2], re.sub(r', (?:reworded|reworked|new)$', '', e[3]), rows[0][1]]
    return out + ['', rows] if rows[0][0] is not None else out

def late(base, build, u, log):
    """Changes in Wowhead's base -> build (None = the latest) that neither update u nor a later one lists. Wowhead
    keeps rewriting the live build's data as hotfixes land, so a hotfix after we recorded the build shows up only here
    (Dec 4 and Dec 7, 2026: the Hunter nerfs and five classes' tuning went into Wowhead's 71091 after its Nov 24 update
    and no update listed them). A talent or spell listed already is added when its numbers changed again, and only noted
    when that can't be told; one a fix in changes_fixes.json drops is left out.
    -> ({class: [entries]}, [notes], {(class, name): why the "Needs a look" scan flags it})"""
    try: fixes = now('changes_fixes.json')['fixes']
    except FileNotFoundError: fixes = []
    since = [x for x in log['updates'] if x is u or num(x) >= num(u)]   # newest first
    ids = {i for x in since for i in (x['build'], *x.get('merged', []))}
    dropped = {(f['class'], f['name']) for f in fixes if f.get('drop') and f['build'] in ids}
    fixed = {(f['class'], f['name']) for f in fixes if f['build'] in ids and {'text', 'ranks', 'append'} & set(f)}
    out, notes = {}, []
    for c, ch in update(base, build).items():
        for e in ch:
            # the entries that have it, a client files' sentence on its own aside
            listed = next((l for x in since for l in [[y for y in x['classes'].get(c, []) if y[1] == e[1] and final(y[4])]] if l), [])
            if not listed:
                if (c, e[1]) not in dropped: out.setdefault(c, []).append(e)
                continue
            if any(final(e[4]) == final(y[4]) for y in listed): continue
            new = again(e, listed[0], (c, e[1]) in fixed) if len(listed) == 1 and sum(y[1] == e[1] for y in ch) == 1 else False
            if new: out.setdefault(c, []).append(new)
            elif new is False: notes.append(f"{c.capitalize()}: {e[1]}: Wowhead's text differs from the last update that lists it")
    return out, notes, {(c, n): why for c, fl in FLAGS.items() for n, why in fl}

def base_of(log, u, avail):
    """The build Wowhead compares update u from: the newest recorded build before it (and its same-day builds) that
    Wowhead still has, or None"""
    first = min([num(u)] + [int(m) for m in u.get('merged', []) if '-' not in m])
    return max([num(x) for x in log['updates'] if wowhead(x) and num(x) in avail and num(x) < first], default=None)

def add_late(log, u, found, date):
    """Puts the late hotfixes found for update u in the log: in the update dated that day (this one, a client files'
    one...) if there is one, else in an update of their own. Those the sync's open pull request has keep its dates."""
    try: pending = now('../pending-changes.tmp')['updates']
    except (FileNotFoundError, ValueError): pending = []
    days = {}
    for c, ch in found.items():
        for e in ch:
            d = next((x['date'] for x in reversed(pending) if x['date'] >= u['date'] and num(x) >= num(u)
                      for y in x['classes'].get(c, []) if y[1] == e[1] and final(y[4]) == final(e[4])), date)
            days.setdefault(max(d, u['date']), {}).setdefault(c, []).append(e)
    for d, classes in days.items():
        x = next((x for x in log['updates'] if x['date'] == d and num(x) >= num(u)), None)
        if x is None:
            x = {'date': d, 'version': u['version'], 'build': f"{num(u)}-{d[5:7]}{d[8:]}", 'source': 'hotfix', 'classes': {}}
            log['updates'].append(x)
        for c, ch in classes.items(): x['classes'].setdefault(c, []).extend(ch)
        for c, ch in classes.items():
            for e in ch: print(f"{d} build {x['build']}: {c:8} {e[0]:5} {e[1]} [{e[3]}]: {e[4]}")
    by_date(log)

def add_update(log, u):
    """Puts a new build's update in the log. A late hotfix update of the same day becomes part of it."""
    x = next((x for x in log['updates'] if x.get('source') == 'hotfix' and x['date'] == u['date']), None)
    if x:
        carry(u['classes'], x['classes'])
        u['merged'] = u.get('merged', []) + [x['build']]
        log['updates'].remove(x)
    log['updates'].append(u); by_date(log)

def hotfixes(classes):
    """An update's entries that don't come from the client files alone"""
    out = {c: [e for e in ch if final(e[4])] for c, ch in classes.items()}
    return {c: ch for c, ch in out.items() if ch}

def carry(classes, more):
    """Adds the entries of `more` that classes doesn't have"""
    for c, ch in more.items():
        mine = classes.setdefault(c, [])
        mine += [e for e in ch if not any(x[1] == e[1] and x[4] == e[4] for x in mine)]
    for c in [c for c, ch in classes.items() if not ch]: del classes[c]

def without_late(classes, log, u):
    """A build compared again, less what the hotfix entries after update u already tell (u's own entries stay)"""
    told = {(c, e[1]) for x in log['updates'] if x is not u and not wowhead(x) and num(x) >= num(u)
            for c, ch in hotfixes(x['classes']).items() for e in ch}
    told -= {(c, e[1]) for c, ch in u['classes'].items() for e in ch}
    out = {c: [e for e in ch if (c, e[1]) not in told] for c, ch in classes.items()}
    return {c: ch for c, ch in out.items() if ch}

def report_late(found, notes, why):
    """Prints the late hotfixes found and puts them at the top of the pull request report"""
    if not found and not notes: return ''
    rows = [f'- **{c.capitalize()}: {e[1]}**' + (f': {why[c, e[1]]}' if (c, e[1]) in why else '') for c, ch in found.items() for e in ch]
    rows += [f'- {n}' for n in notes]
    txt = ('### Hotfixes Wowhead added late\n'
           'Changes Wowhead wrote into a build it already had, after the site recorded that build. New ones are listed '
           "under the day the sync first saw them: compare Blizzard's hotfix list for the day, and check in game any "
           'with a reason after it (it looks unusual for a balance change).\n\n' + '\n'.join(rows) + '\n')
    print(txt); return txt

def eastern(t):
    """A UTC time as US Eastern (no time zone data needed, which Windows' Python lacks): summer time runs from the second
    Sunday of March, 2 AM, to the first Sunday of November, 2 AM"""
    sunday = lambda month, n: next(d for d in (datetime.datetime(t.year, month, i) for i in range(1, 8)) if d.weekday() == 6) + datetime.timedelta(days=7 * (n - 1))
    summer = sunday(3, 2) + datetime.timedelta(hours=7) <= t < sunday(11, 1) + datetime.timedelta(hours=6)
    return t - datetime.timedelta(hours=4 if summer else 5)

def build_dates():
    """{build: the day it came out, US Eastern} from wago.tools, or {} when it can't be read"""
    try:
        out = {}
        for b in json.loads(tm.get(f'{cc.WAGO}/api/builds'))['wowf']:
            d = eastern(datetime.datetime.strptime(b['created_at'][:19].replace('T', ' '), '%Y-%m-%d %H:%M:%S')).strftime('%Y-%m-%d')
            n = b['version'].rsplit('.', 1)[1]; out[n] = min(d, out.get(n, d))
        return out
    except Exception as e: print('could not read the build dates from wago.tools:', e); return {}

def builds():
    """(live build label, [older builds oldest first as (build, label, release date)]) from Wowhead."""
    cmp = page('talents', 'warrior', None)['compare']
    old = sorted((b['build'], b['label'], datetime.datetime.fromtimestamp(b['released'], datetime.timezone.utc).strftime('%Y-%m-%d'))
                 for b in cmp['builds'])
    return cmp['live'], old

def client_build():
    """(version, build) of WoW Forever's client from Blizzard's patch server, e.g. ('1.60.1', '70685').
    The game is listed as wowf."""
    txt = tm.get('http://us.patch.battle.net:1119/wowf/versions')
    row = next(l for l in txt.splitlines() if l.startswith('us|')).split('|')
    name = row[5]   # VersionsName, e.g. 1.60.1.70338
    return name.rsplit('.', 1)[0], name.rsplit('.', 1)[1]

def apply_fixes(log):
    """Hand corrections from changes_fixes.json, applied every run so a rebuild keeps them: an entry Wowhead's data got
    wrong (checked in game) is dropped, or its kind / where / text / was / ranks replaced, or a sentence appended to it and its ranks
    ("append": a cooldown change Wowhead's change page leaves out); "add" is a whole entry Wowhead's change pages
    don't have (Sonic Blast, Oct 15: the patch notes' nerf, missing from the Hunter page). Each fix names the
    update's build, the class and the talent or spell, and says why. Words that are in no tooltip (taken from the
    patch notes) end with a "*", which the page explains in a footnote."""
    try: fixes = now('changes_fixes.json')['fixes']
    except FileNotFoundError: return
    for fx in fixes:
        for u in log['updates']:
            if fx['build'] != u['build'] and fx['build'] not in u.get('merged', []): continue
            if 'add' in fx:
                ch = u['classes'].setdefault(fx['class'], [])
                if not any(e[1] == fx['name'] for e in ch): ch.append(fx['add'])
                continue
            if fx['class'] not in u['classes']: continue
            ch = u['classes'][fx['class']]
            for e in [e for e in ch if e[1] == fx['name']]:
                if fx.get('drop'): ch.remove(e); continue
                if 'kind' in fx: e[0] = fx['kind']
                if 'where' in fx: e[3] = fx['where']   # the line under the name: "Balance talent, reworked" (a comma, never a · divider: owner, 2026-12-12)
                if 'text' in fx: e[4] = fx['text']
                if 'was' in fx: e[5] = fx['was']   # the old text, under "Previous version"
                if 'ranks' in fx: e[6:] = [fx['ranks']] if fx['ranks'] else []   # [[rank, text, was], ...], highest first; null: no rank rows
                if 'append' in fx and fx['append'] not in e[4]:
                    e[4] += ' ' + fx['append']
                    for row in (e[6] if len(e) > 6 else []): row[1] += ' ' + fx['append']
            if not ch: del u['classes'][fx['class']]

def needs_a_look(build):
    """The scan's flags for one update, as the top of the pull request report (Markdown); '' when nothing looks off.
    A flag already handled in changes_fixes.json says so."""
    try: fixed = {(f['build'], f['class'], f['name']) for f in now('changes_fixes.json')['fixes']}
    except FileNotFoundError: fixed = set()
    rows = [f"- **{c.capitalize()}: {name}**: {why}" + (' (already corrected in changes_fixes.json)' if (build, c, name) in fixed else '')
            for c, fl in FLAGS.items() for name, why in fl]
    if not rows: return ''
    return ('### Needs a look\n'
            "These changes look unusual for a balance change: check them in game or on Wowhead before merging. If one is "
            "wrong, it can be corrected in tc/changes_fixes.json (and, for a talent's text, TEXT_FIXES in tc/build.py).\n\n"
            + '\n'.join(rows) + '\n')

def show(u):
    print(f"== {u['date']} build {u['build']}")
    for c, ch in u['classes'].items():
        for k, name, icon, where, text, *was in ch: print(f'{c:8} {k:5} {name} [{where}]: {text}')
    print(sum(len(v) for v in u['classes'].values()), 'changes')

def client_pair(ver):
    """(last client build compared, latest client build), or None when there is nothing new (or wago.tools can't be read)"""
    try: latest = cc.builds()[-1]
    except Exception as e: print('could not read the client builds from wago.tools:', e); return None
    last = ver.get('client')
    if not last: ver['client'] = latest; return None   # first run: start from here
    return (last, latest) if last != latest else None

def client_entries(pair):
    """The client-table entries for one pair of builds, or None when they can't be read (Wowhead's update still goes in)"""
    try: return cc.entries(*pair)
    except Exception as e: print(f'could not compare the client builds {pair[0]} and {pair[1]}:', e); return None

def client_only(log):
    """The client-table entries an update already has (those with a client sentence), to carry into another"""
    return {c: [e for e in ch if cc.MARK in e[4]] for c, ch in log['classes'].items()}

def cbuild(v): return int(v.rsplit('.', 1)[1])   # '1.60.1.70753' -> 70753

def save_version(ver):
    with open('version.json', 'w', encoding='utf-8', newline='\n') as f: json.dump(ver, f, indent=1); f.write('\n')

def main():
    dry, rebuild = '--dry' in sys.argv, '--rebuild' in sys.argv
    live_date = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--date=')), None)   # Wowhead doesn't date the latest build
    # --client=OLD: compare the client tables from build OLD to the latest (with --dry: to check the merge)
    client_from = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--client=')), None)
    ver = now('version.json')
    today = eastern(datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)).strftime('%Y-%m-%d')
    dates = build_dates()
    try:
        v, b = client_build()
        if b in dates or b != ver.get('build'): ver['date'] = dates.get(b, today)
        ver.update(version=v, build=b)
    except Exception as e:
        print('could not read the client build from Blizzard:', e)
    if client_from: ver['client'] = cc.version(client_from)
    pair = None if rebuild else client_pair(ver)
    if not dry: save_version(ver)
    log = now('changes.json')
    live, old = builds()
    lv, lb = live.rsplit('.', 1)
    known = {u['build']: u for u in log['updates']}
    if rebuild:
        # Wowhead keeps only its last few builds, so the starting point is the oldest one it has that an update of ours
        # ends on; the updates up to it are kept as recorded (no longer re-diffable). Every later day with a build is one
        # update (builds released the same day are one update, the day's last build compared with the build before the first)
        ends = {num(u) for u in log['updates'] if wowhead(u)}
        start = next((b for b, _, _ in old if b in ends), None) if log['updates'] else old[0][0]
        if start is None:
            print('no build Wowhead still has ends a recorded update: a rebuild would leave a gap, so nothing is done'); return
        kept = [u for u in log['updates'] if num(u) <= start]
        print(f'starting from build {start}; {len(kept)} older updates kept as recorded')
        live_d = live_date or dates.get(lb) or next((u['date'] for u in log['updates'] if lb == u['build'] or lb in u.get('merged', [])), today)
        targets = [(b, l, dates.get(str(b), d)) for b, l, d in old if b > start] + [(int(lb), live, live_d)]
        if any(u['date'] == targets[0][2] for u in kept):
            print(f'note: build {targets[0][0]} came out the same day as a kept update; it stays an update of its own')
        updates, base, merged = [], start, []
        for i, (build, label, date) in enumerate(targets):
            if i + 1 < len(targets) and targets[i + 1][2] == date: merged.append(str(build)); continue
            u = {'date': date, 'version': label.rsplit('.', 1)[0], 'build': str(build),
                 'classes': update(base, None if i == len(targets) - 1 else build)}
            if str(build) in known: u['classes'] = without_late(u['classes'], log, known[str(build)])
            if merged: u['merged'] = merged
            updates.insert(0, u); base, merged = build, []
            show(u); print(needs_a_look(str(build)) or 'Needs a look: nothing')
        # each update's client-table changes are worked out again (one range for a merged day), and the client-only
        # updates are kept
        olds = {}   # build -> the old updates whose client entries are the fallback when wago.tools can't be read
        updates += [k for k in log['updates'] if k.get('source') == 'hotfix' and k not in kept]
        for k in log['updates']:
            if not k.get('client') or k in kept: continue
            u = next((u for u in updates if k['build'] == u['build'] or k['build'] in u.get('merged', [])), None)
            if u is None:
                if k.get('source') != 'client': continue
                u = dict(k, classes=hotfixes(k['classes'])); updates.append(u)
            c = u.get('client') or k['client']
            u['client'] = [min(c[0], k['client'][0], key=cbuild), max(c[1], k['client'][1], key=cbuild)]
            olds.setdefault(u['build'], []).append(k)
        for u in updates:
            if u['build'] not in olds: continue
            ce = client_entries(u['client'])
            if ce is not None: cc.merge(u['classes'], ce)
            else:
                for k in olds[u['build']]: cc.merge(u['classes'], client_only(k))
        updates += kept
        log['updates'] = updates; by_date(log)
    else:
        mine = known.get(lb) or next((u for u in log['updates'] if lb in u.get('merged', [])), None)
        avail = [b for b, _, _ in old]
        if mine and mine.get('source') != 'client':
            # hotfixes Wowhead has written into the live build since we recorded it
            base = base_of(log, mine, avail)
            found, notes, why = late(base, None, mine, log) if base else ({}, [], {})
            look = report_late(found, notes, why)
            add_late(log, mine, found, today)
            if not dry and look:
                with open('../needs-a-look.md', 'w', encoding='utf-8', newline='\n') as f: f.write(look)
            if not pair and not found: print(f'build {lb} is already recorded')
            # a client build Wowhead has no build for (yet): an update of its own, which Wowhead's joins later
            ce = client_entries(pair) if pair else None
            if ce is not None:
                cv, cb = pair[1].rsplit('.', 1)
                print(f'build {lb} is already recorded; client files {pair[0]} -> {pair[1]}:')
                ver['client'] = pair[1]
                if not dry: save_version(ver)
                u = known.get(cb)
                if u:   # the update for this build is there already (Wowhead's, or --client again): the entries join it
                    u['client'] = [u['client'][0] if u.get('client') else pair[0], pair[1]]
                    cc.merge(u['classes'], ce)
                else:
                    u = {'date': dates.get(cb, today), 'version': cv, 'build': cb, 'source': 'client', 'client': list(pair), 'classes': ce}
                    if ce: add_update(log, u)
                show(u)
        else:
            was = list(log['updates'])
            recorded = [num(u) for u in log['updates'] if wowhead(u)]
            prev_vs = max([b for b in recorded if b in avail] or [max(avail)])   # the newest build we recorded that Wowhead can still compare with
            date = dates.get(lb, today)
            pu = next((x for x in log['updates'] if wowhead(x) and num(x) == prev_vs), None)
            # a second build that came out on the same day joins that day's update: compared from the build before the day's first
            day = pu if pu and pu['date'] == date else None
            look_late = ''
            pb = base_of(log, pu, avail) if pu else None
            if pb and not day:   # hotfixes Wowhead wrote into the previous build after we recorded it (since the last run)
                found, notes, why = late(pb, prev_vs, pu, log)
                look_late = report_late(found, notes, why)
                add_late(log, pu, found, min(today, date))
            if day: prev_vs = pb or min(avail)
            u = {'date': date, 'version': lv, 'build': lb, 'classes': update(prev_vs, None)}
            if day:
                u['classes'] = without_late(u['classes'], log, day)
                u['merged'] = day.get('merged', []) + [day['build']]
                log['updates'] = [x for x in log['updates'] if x is not day]
                if day.get('client'):   # the day's client range is compared again as one (below), or its entries carried over
                    end = pair[1] if pair else day['client'][1]
                    ce = client_entries((day['client'][0], end))
                    cc.merge(u['classes'], client_only(day) if ce is None else ce)
                    u['client'] = [day['client'][0], end]
                    if pair and ce is not None: ver['client'], pair = pair[1], None
            if mine:   # Wowhead now has the build a client-only update was made for: they become one update
                u['date'], u['client'] = mine['date'], mine['client']
                if mine.get('merged'): u['merged'] = u.get('merged', []) + mine['merged']
                cc.merge(u['classes'], client_only(mine))
                carry(u['classes'], {c: [e for e in ch if cc.MARK not in e[4]] for c, ch in hotfixes(mine['classes']).items()})
                log['updates'] = [x for x in log['updates'] if x is not mine]
            if pair:
                ce = client_entries(pair)
                if ce is not None:
                    cc.merge(u['classes'], ce)
                    u['client'] = [u['client'][0] if u.get('client') else pair[0], pair[1]]
                    ver['client'] = pair[1]
            show(u)
            look = needs_a_look(lb); print(look or 'Needs a look: nothing'); look = look_late + look
            if not dry:   # the workflow puts this at the top of the pull request report
                save_version(ver)
                with open('../needs-a-look.md', 'w', encoding='utf-8', newline='\n') as f: f.write(look)
            if u['classes'] or mine: add_update(log, u)
            elif day: log['updates'] = was
    apply_fixes(log)
    if dry: return
    with open('changes.json', 'w', encoding='utf-8', newline='\n') as f: json.dump(log, f, ensure_ascii=False, indent=1); f.write('\n')

if __name__ == '__main__':
    main()
