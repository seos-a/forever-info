"""Fetch cast time / cooldown / cost / range for every talent from Wowhead (WoW Forever)
and write talent_meta.json, which build.py merges into the talent tooltips.

Run from inside tc/:  py talent_meta.py
Output: {class: {talent name: [rows for rank 1, rows for rank 2, ...]}}
where rows are [left, right] pairs, e.g. [["Instant", "5 min cooldown"]].
Passive talents get no entry.
"""
import json, re, time, urllib.request

BASE = 'https://nether.wowhead.com/forever'
CLASSES = ['druid', 'hunter', 'mage', 'paladin', 'priest', 'rogue', 'shaman', 'warlock', 'warrior']

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    for attempt in range(4):
        try:
            return urllib.request.urlopen(req, timeout=30).read().decode('utf-8')
        except Exception:
            if attempt == 3: raise
            time.sleep(2 * (attempt + 1))

def talent_feed():
    # the data URL carries version parameters, so read it off the talent calculator page
    page = get('https://www.wowhead.com/forever/talent-calc/rogue')
    url = re.search(r'https://nether\.wowhead\.com/forever/data/talents-classic\?[^"\']+', page).group(0)
    js = get(url.replace('&amp;', '&'))
    return json.JSONDecoder().raw_decode(js[js.index(',{') + 1:])[0]

# a header line standing alone: a cost, a range, a cast time or a cooldown
ROW = r'^(?:\d[\d.,]*%? (?:Mana|Rage|Energy|Focus|Health|of base (?:mana|health))\b.*|.*\b(?:yd range|Melee Range|sec cast|cooldown)|Unlimited range|Instant|Channeled.*)$'

def strip(html):
    html = re.sub(r'<!--.*?-->', '', html)
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', html)).strip()

def rows(spell_id):
    """The left/right header rows of a spell tooltip (cost/range, cast time/cooldown)."""
    return header_rows(json.loads(get(f'{BASE}/tooltip/spell/{spell_id}'))['tooltip'])

def header_rows(tip):
    """Two cells side by side are a small table; a cost, range, cast time or cooldown alone on its line is bare text
    ("25 Energy", then the table "Instant | 2 min cooldown"). Only the lines above "Requires <class>" count: what follows
    is the description, which can hold another spell's whole tooltip (Feral Charge's Cat Form half)."""
    head = tip.split('wowhead-tooltip-requirements')[0].rsplit('<', 1)[0]
    head = re.sub(r'<!--.*?-->', '', head, flags=re.S)
    head = re.sub(r'<a class="whtt-name".*?</a>|<b class="q0">.*?</b>|<div class="q0">.*?</div>', '', head, flags=re.S)
    out = []
    for part in re.split(r'(<table width="100%">.*?</table>)', head, flags=re.S):
        if part.startswith('<table width="100%">'):
            cells = [strip(c) for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', part, re.S)] + ['', '']
            if cells[0] or cells[1]: out.append(cells[:2])
        else:
            for line in re.split(r'<br\s*/?>|</?(?:div|td|th|tr|table)\b[^>]*>', part):
                if re.search(ROW, strip(line)): out.append([strip(line), ''])
    # as in sync_spells.header_of: a range of 100 yd with no cost is the client's stand-in on what is never cast at a target by hand
    if not any(re.match(r'\d[\d.,]*%? (?!yd)[A-Zo]', c) for r in out for c in r): out = [r for r in out if r != ['100 yd range', '']]
    out = [[re.sub(r'^Channeled \(.*\)$', 'Channeled', c) for c in r] for r in out]
    return out if any(re.search(r'\d', c) for r in out for c in r) else []   # "Instant" alone: as good as a passive

def main():
    feed = talent_feed()
    tree_class = {}
    for tid, tr in feed['trees'].items():
        cls = next((c for c in CLASSES if tr['description'].lower().startswith(c)), None)
        if cls: tree_class[tid] = cls
    meta = {c: {} for c in CLASSES}
    n = 0
    for tid, talents in feed['talents'].items():
        cls = tree_class.get(tid)
        if not cls: continue
        for t in talents.values():
            ranks = t['ranks']
            first = rows(ranks[0]); n += 1
            if not first: continue  # passive
            per_rank, cache = [], {ranks[0]: first}
            for sid in ranks:
                if sid not in cache: cache[sid] = rows(sid); n += 1
                per_rank.append(cache[sid])
            meta[cls][t['name']] = per_rank
            print(cls, t['name'], per_rank[-1])
    json.dump(meta, open('talent_meta.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, sort_keys=True)
    print('tooltips fetched:', n, 'active talents:', sum(len(v) for v in meta.values()))

if __name__ == '__main__':
    main()
