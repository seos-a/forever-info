"""Text clean-ups shared by build.py and changelog.py."""
import re

def clean_html(desc):
    """Wowhead occasionally leaves HTML in a description (Weaponmaster): a double <br /> starts a new line, and so
    does a single one that starts a list line ("2 points: 12 sec", as in finishing moves); any other single one is
    just a line wrap. Tags such as <span> are dropped."""
    desc = re.sub(r'\s*(<br\s*/?>\s*){2,}', '\n', desc)
    desc = re.sub(r'\s*<br\s*/?>\s*(?=\d+ points?\s*:)', '\n', desc)
    desc = re.sub(r'\s*<br\s*/?>\s*', ' ', desc)
    desc = re.sub(r'(\d+ points?)\s+:', r'\1:', desc)   # "1 point  : 9 sec" (padded to line up in game) -> "1 point: 9 sec"
    desc = re.sub(r'<[^>]+>', '', desc)
    return re.sub(r'[ \t]{2,}', ' ', desc)

def tidy_formula(desc):
    """Wowhead sometimes leaves a damage/healing formula in a talent's text. Write it the way the site always has:
    "[32 / Ferocity: 48 + (Ranged Attack Power * (0.05))]" -> "32 (plus 5% of your Ranged Attack Power)" (the
    "/ Talent: n" parts are the value with other talents taken), "[(172 + (Healing * 0.429)) * (1 * 1)]" ->
    "172 (plus about 43% of your bonus healing)"."""
    desc = re.sub(r'\[(\d+(?:\.\d+)?)(?: / [^\]/:]+: \d+(?:\.\d+)?)+', lambda m: '[' + m.group(1), desc)
    def pct(x):
        v = float(x) * 100
        return (f'about {round(v)}' if abs(v - round(v)) > 0.05 else f'{round(v)}') + '%'
    desc = re.sub(r'\[\(?(\d+(?:\.\d+)?) \+ \(Healing \* \(?([\d.]+)\)?\)\)?(?: \* \(1 \* 1\))?\]',
                  lambda m: f'{m.group(1)} (plus {pct(m.group(2))} of your bonus healing)', desc)
    desc = re.sub(r'\[\(?(\d+(?:\.\d+)?) \+ \(((?:Ranged )?Attack Power|Spell Power|[A-Z][a-z]+ spell power) \* \(?([\d.]+)\)?\)\)?(?: \* \(1 \* 1\))?\]',
                  lambda m: f'{m.group(1)} (plus {pct(m.group(3))} of your {m.group(2)})', desc)
    # a talent reference with only the talented value: "Only [Quick Getaway: 2] target" (Sap) -> "Only 1 target (2 with
    # Quick Getaway)"
    desc = re.sub(r'\[Quick Getaway: (\d+)\] targets?', r'1 target (\1 with Quick Getaway)', desc)
    # a chance per hit from weapon speed (Maelstrom Weapon): "((Mainhand weapon min base speed * 7 / 60) * 100)% chance
    # (based on weapon speed)" -> "chance (based on weapon speed: about 7 times a minute)"
    desc = re.sub(r'\(\(Mainhand weapon min base speed \* (\d+(?:\.\d+)?) / 60\) \* 100\)% chance \(based on weapon speed\)',
                  r'chance (based on weapon speed: about \1 times a minute)', desc)
    desc = tidy_linear(desc)
    # a plain product left over (Divine Aegis: "Shields up to (20 * 60) damage", 20 times the character's level)
    return re.sub(r'(?<=up to )\((\d+(?:\.\d+)?) \* (\d+(?:\.\d+)?)\)', lambda m: _num(float(m.group(1)) * float(m.group(2))), desc)


# Any other formula left in a tooltip (Dec 22, 2026): a [...] or (...) group of numbers and a stat, worked out as "a
# number plus a share of the stat". Revenge's "[20.3077 + (0.2 * Attack Power)] to [23.6923 + (0.2 * Attack Power)]" ->
# "20 to 24 (plus 20% of your Attack Power)"; Seal of Righteousness's "[(1007 / 87 + (0.0765 * Spell Power))]" -> "12
# (plus 7.65% of your Spell Power)"; Ice Barrier's "[537 + (Frost spell power * 0.1) * (1)]"; Death Mark's cap,
# "[((156 + 1225 + 5 * 0.04 * Attack Power) * ($mcrit / 100 + 1)) * 1.5]" -> "2072 (plus 30% of your Attack Power)"
# (its text already says the cap grows with critical strike chance, so $mcrit, the melee crit chance, is dropped).
STATS = r'Ranged Attack Power|Attack Power|Spell Power|[A-Z][a-z]+ spell power|Healing'

class _Lin:
    """a + sum(coef * stat), optionally times (1 + crit chance), for working out a tooltip formula"""
    def __init__(s, a=0.0, k=None, crit=0.0, critmul=False):
        s.a, s.k, s.crit, s.critmul = float(a), dict(k or {}), crit, critmul
    @staticmethod
    def of(x): return x if isinstance(x, _Lin) else _Lin(x)
    def __add__(s, o):
        o = _Lin.of(o); k = dict(s.k)
        for n, v in o.k.items(): k[n] = k.get(n, 0) + v
        return _Lin(s.a + o.a, k, s.crit + o.crit, s.critmul or o.critmul)
    __radd__ = __add__
    def __neg__(s): return _Lin(-s.a, {n: -v for n, v in s.k.items()}, -s.crit, s.critmul)
    def __sub__(s, o): return s + (-_Lin.of(o))
    def __rsub__(s, o): return _Lin.of(o) + (-s)
    def scale(s, f): return _Lin(s.a * f, {n: v * f for n, v in s.k.items()}, s.crit * f, s.critmul)
    def __mul__(s, o):
        o = _Lin.of(o)
        for x, y in ((s, o), (o, s)):
            if not y.k and not y.crit: return x.scale(y.a)
            if not y.k and y.crit and not x.crit: return x.scale(y.a).flag()   # times (1 + crit chance)
        raise ValueError('not linear')
    __rmul__ = __mul__
    def flag(s): s.critmul = True; return s
    def __truediv__(s, o):
        o = _Lin.of(o)
        if o.k or o.crit: raise ValueError('not linear')
        return s.scale(1 / o.a)
    def __rtruediv__(s, o): return _Lin.of(o) / s

def _num(v):
    return str(int(round(v))) if abs(v - round(v)) < .05 or abs(v) > 20 else f'{v:.1f}'

def _pct(v):
    v *= 100
    return f'{round(v, 2):g}%'

def _stat(n): return 'bonus healing' if n == 'Healing' else n

def _work_out(inner):
    """the group's text as "a (plus c% of your stat)", or None when it isn't a plain formula"""
    if not re.search(STATS + r'|\$mcrit', inner): return None
    if re.sub(STATS + r'|\$mcrit|[\d.\s+\-*/()]', '', inner): return None
    names = {}
    def sym(m):
        names.setdefault(m.group(0), f'_s{len(names)}'); return names[m.group(0)]
    expr = re.sub(STATS, sym, inner).replace('$mcrit', '_crit')
    env = {v: _Lin(0, {k: 1}) for k, v in names.items()}
    env['_crit'] = _Lin(0, None, crit=1)
    try: r = _Lin.of(eval(expr, {'__builtins__': {}}, env))
    except Exception: return None
    if r.crit: return None
    k = {n: v for n, v in r.k.items() if abs(v) > 1e-9}
    if not k: return _num(r.a)
    return _num(r.a) + ' (plus ' + ' and '.join(f'{_pct(v)} of your {_stat(n)}' for n, v in k.items()) + ')'

def tidy_linear(desc):
    out, i = [], 0
    while i < len(desc):
        ch = desc[i]
        if ch in '[(':
            close, depth, j = {'[': ']', '(': ')'}[ch], 0, i
            while j < len(desc):
                if desc[j] in '[(': depth += 1
                elif desc[j] in '])': depth -= 1
                if depth == 0: break
                j += 1
            if j < len(desc) and desc[j] == close:
                w = _work_out(desc[i + 1:j])
                if w is not None:
                    out.append(w); i = j + 1; continue
        out.append(ch); i += 1
    desc = ''.join(out)
    # "20 (plus 20% of your Attack Power) to 24 (plus 20% of your Attack Power)" -> "20 to 24 (plus 20% of your Attack Power)"
    def merge(m):
        a, p, st, b, q, st2 = m.groups()
        if st != st2: return m.group(0)
        return f'{a} to {b} (plus {p if p == q else p + " to " + q} of your {st})'
    return re.sub(r'(\d+(?:\.\d+)?) \(plus ([\d.]+%) of your ([^)]+?)\) to (\d+(?:\.\d+)?) \(plus ([\d.]+%) of your ([^)]+?)\)', merge, desc)
