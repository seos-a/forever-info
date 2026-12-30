"""Tooltips for the Sims page's abilities that aren't in the site's own spellbook, talents or racials (experiment.py's
ability_tips): item procs, weapon enchants, consumables, pet abilities and poisons -> experiment/ability_tips.json.

Run from inside tc/ after a sims rerun:  py sync_ability_tips.py        (needs internet)
A name experiment.py lists as having no tooltip ("no tooltip for: ...", printed by the build) goes in SOURCES by hand: what
the sim's own code says makes it (the item, set, enchant or spell). Keys: the ability's name as the Sims page shows it, with
"#<class>" when it means something else for that class (a Warrior's "Shadow Bolt" is Deathbringer's) and "#pet" for a
pet's. Values: (Wowhead page, the start of the tooltip line to show, or None for a spell's text)."""
import html, json, re, sys
from concurrent.futures import ThreadPoolExecutor
import talent_meta as tm

SOURCES = {
    # items' and sets' own effects
    'Flame Lash': ('item/22321', 'Equip: Melee'), 'Lightning': ('item/15056', '(2) Set'), 'Lightning Strike': ('item/19289', 'Equip'),
    'Ancient Power': ('item/260205', 'Equip: Chance'), 'Flurry Axe': ('item/871', 'Chance on hit'), 'Hand of Justice': ('item/11815', 'Equip: 1%'),
    'Fury of Forgewright': ('item/11684', 'Equip: Attacks'), 'Shield Spike': ('item/276742', 'Equip: Deals'),
    'Sigmoid Revenge': ('item/272437', 'Use'), 'Adaptive Combat Assistant': ('item/272437', 'Use'),
    'Force Reactive Disk': ('item/18168', 'Equip: When'), 'Prism of Duality': ('item/278304', 'Equip: Chance'),
    'Rotcleaver': ('item/278217', 'Chance on hit'), 'Rumination': ('item/278218', 'Equip: Misses'), 'Skyshatter': ('item/278461', 'Chance on hit'),
    'Soulrip': ('item/278229', 'Equip: Chance'), 'Split': ('item/280207', 'Chance on hit'), 'Storm Shot': ('item/278219', 'Chance on hit'),
    'Bulwark of Lost Seasons': ('item/278216', 'Equip: Deals'), 'Seed of Eternity': ('item/278208', 'Use'),
    'Bramble Root': ('item/278506', 'Equip: When struck'), 'Blazing Star': ('item/278506', 'Equip: When struck'),
    "Eskhandar's Rake": ('item/18202', 'Chance on hit'), "Warrior's Resolve": ('spell/450587', None),
    'Shadow Bolt#rogue': ('item/17068', 'Chance on hit'), 'Shadow Bolt#warrior': ('item/17068', 'Chance on hit'), 'Shadow Bolt#hunter': ('item/17068', 'Chance on hit'),
    'Shadow Bolt#shaman': ('item/3824', 'Use'), 'Shadow Bolt#paladin': ('item/3824', 'Use'),
    'Frostbolt#shaman': ('item/3829', 'Use'), 'Frostbolt#paladin': ('item/3829', 'Use'),
    'Lightning Bolt#warrior': ('item/272591', 'Equip: When'), 'Firebolt#hunter': ('item/1728', 'Chance on hit'),
    # enchants
    'Fiery Weapon': ('spell/13898', None), 'Recovery': ('spell/1248760', None), 'Thorium Shield Spike': ('item/12645', 'Use'),
    # used by hand
    "Blackhand's Breadth": ('item/13965', 'Use'), 'Eye of the Beast': ('item/13968', 'Use'), "Headmaster's Charge": ('item/13937', 'Use'),
    'Arena Grand Master': ('item/19024', 'Use'), "Defender's Grip Stabilizer": ('item/272440', 'Use'), 'Weakness Analyzer': ('item/272438', 'Use'),
    'Robe of the Archmage': ('item/14152', 'Use'), 'Manual Crowd Pummeler': ('item/9449', 'Use'), 'Holy Hand Grenade of Alterac': ('item/284868', 'Use'),
    'Scroll of Greater Cryoblast': ('item/277499', 'Use'),
    'Goblin Sapper Charge': ('item/10646', 'Use'), 'SAF-T Clever Dynamite': ('item/260814', 'Use'), 'Ez-Thro Dynamite II': ('item/18588', 'Use'),
    'EZ-Thro Dark Bomb': ('item/260817', 'Use'), 'Demonic Rune': ('item/12662', 'Use'), 'Thistle Tea': ('item/7676', 'Use'),
    'Mana Citrine': ('item/8007', 'Use'), 'Mana Jade': ('item/5513', 'Use'), 'Mana Ruby': ('item/8008', 'Use'), 'Major Mana Potion': ('item/13444', 'Use'),
    'Mighty Rage Potion': ('item/13442', 'Use'), 'Greater Stoneshield Potion': ('item/13455', 'Use'),
    'Major Frenzy Potion': ('spell/1251940', None), 'Major Spellblasting Potion': ('spell/1251932', None), 'Gift of Arthas': ('spell/11374', None),
    # poisons and pets
    'Deadly Poison IV': ('spell/11354', None), 'Instant Poison VI': ('spell/11337', None),
    'Bite#pet': ('spell/17261', None), 'Claw#pet': ('spell/3009', None), 'Savage Rend#pet': ('spell/1265069', None),
    'Firebolt#pet': ('spell/11763', None), 'Lash of Pain#pet': ('spell/11780', None),
}

# what the tooltip says it comes from, where the page's own name doesn't say it
NAMES = {'Lightning': 'Stormshroud Armor set', "Warrior's Resolve": 'Battlegear of Heroism and Valor sets'}


def lines(tip):
    """a Wowhead tooltip's text, a line per row or cell"""
    t = re.sub(r'<!--.*?-->', '', tip, flags=re.S)
    t = re.sub(r'<(?:br|/?div|/?tr|/?td|/?th|/?table|/?p)\b[^>]*>', '\n', t)
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ')
    return [re.sub(r'\s+', ' ', x).strip() for x in t.split('\n') if x.strip()]


def fetch(kv):
    key, (page, start) = kv
    d = json.loads(tm.get(f'{tm.BASE}/tooltip/{page}'))
    L = lines(d['tooltip'])
    if start is None: text = max(L, key=len)   # a spell's: its description is its longest line
    else: text = next((x for x in L if x.startswith(start)), None)
    if text:
        text = re.sub(r'^\((\d)\) Set :', r'(\1) Set:', text.replace(' .', '.'))
        text = re.sub(r'\[[^\[\]]* / ([^\[\]/]+)\]', r'\1', text)   # "[Unholy Power: 55 / 50]": without that talent
        if text[-1] not in '.)': text += '.'
    return key, {'from': NAMES.get(key, re.sub(r'^Enchant [^-]*- ', 'Enchant: ', d['name'])), 'text': text, 'page': page}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    with ThreadPoolExecutor(6) as ex: res = dict(ex.map(fetch, SOURCES.items()))
    bad = [k for k, v in res.items() if not v['text']]
    if bad: sys.exit(f'no such line in the tooltip: {bad}')   # nothing written
    with open('experiment/ability_tips.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(res, f, ensure_ascii=False, indent=1); f.write('\n')
    print(len(res), 'tooltips')
    for k, v in res.items(): print(f"{k} | {v['from']} | {v['text']}")
