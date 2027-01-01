import json, re

CLASSES = [
    ("druid", "Druid", "#FF7C0A"),
    ("hunter", "Hunter", "#AAD372"),
    ("mage", "Mage", "#3FC7EB"),
    ("paladin", "Paladin", "#F48CBA"),
    ("priest", "Priest", "#FFFFFF"),
    ("rogue", "Rogue", "#FFF468"),
    ("shaman", "Shaman", "#0070DD"),
    ("warlock", "Warlock", "#8788EE"),
    ("warrior", "Warrior", "#C69B6D"),
]

from textfix import clean_html, tidy_formula

# Wowhead tooltip errors in the per-rank texts, checked in game: (class, talent) -> (pattern, the right text for rank k).
# Each applies only while every rank shows the same wrong number, so it stops by itself once Wowhead's data is fixed.
TEXT_FIXES = {
    # Oct 8 (1.60.1.70291): Wowhead shows "180 additional base Armor per level" at every rank (3 x level 60?);
    # in game it is 1 / 2 / 3 per level
    ('druid', 'Thick Hide'): (r'gain (\d+) additional base Armor per level', lambda k: f'gain {k} additional base Armor per level'),
    # Oct 16 (1.60.1.70425): Wowhead's text has an unworked formula, "(3 /- 3 * 6)" (before: "(3 /- 3 * - 204)", which the
    # site showed as-is); Wowhead's own tooltip and the game say 68 / 136 / 204
    ('paladin', 'Vindication'): (r"Attack Power by \(\d+ /- 3 \* (- ?\d+|\d+)\)", lambda k: f'Attack Power by {68 * k}'),
}

# Slips in Wowhead's (and the game's) wording: (class, talent) -> [(wrong text, right text)], replaced in every rank's text.
# A fix stops by itself once the wrong text is gone.
WORD_FIXES = {
    # Dec 21, 2026: "reduces the Rage cost by of your Shouts and Howls by 5%" (the game's tooltip says the same)
    ('warrior', 'Booming Voice'): [('Rage cost by of your', 'Rage cost of your')],
    # Dec 24, 2026: Wowhead's tooltip leaves the cost at 0; 55% of base mana in the client files (build 71619)
    ('druid', 'Shifting Power'): [('convert 0 Mana into', 'convert 55% of base Mana into')],
    # Dec 31, 2026: Wowhead puts the whole tooltip of the Cat Form half into the text
    ('druid', 'Feral Charge'): [('Requires Bear Form, Dire Bear Form Charge an enemy', 'Bear Form, Dire Bear Form: Charge an enemy'),
        ('Feral Charge (Cat) 8 - 25 yd rangeInstant30 sec cooldownRequires Druid Requires level 1Requires Cat Form Leap behind an enemy.',
         'Cat Form: Leap behind an enemy (8 - 25 yd range, instant, 30 sec cooldown).')],
    # Dec 31, 2026: Wowhead's tooltip leaves the three bonuses at 0. The client files (build 71619) give 10 / 5.83 / 10 per level:
    # 600 / 350 / 600 at level 60; Blizzard's Dec 15 notes say the same of Flash of Light and Holy Shock
    ('paladin', 'Oath of Light'): [('Holy Light on them by up to 0, your Flash of Light by up to 0, and your Holy Shock by up to 0',
                                    'Holy Light on them by up to 600, your Flash of Light by up to 350, and your Holy Shock by up to 600')],
}

# Wrong cost / range / cast time / cooldown rows: (class, talent) -> (Wowhead's wrong row, the right one). Stops by itself as above.
META_FIXES = {
    # Dec 31, 2026: no mana cost since Blizzard's Dec 15 hotfix, nor in the client files; Wowhead still shows one
    ('paladin', 'Oath of Light'): (['8% of base mana', '40 yd range'], ['40 yd range', '']),
}

import os
# the Advanced tooltips' rows (sync_formulas.py), published as adv-tips.json
ADV = open('formulas.json', encoding='utf-8').read() if os.path.exists('formulas.json') else '{}'
TMETA = json.load(open('talent_meta.json', encoding='utf-8')) if os.path.exists('talent_meta.json') else {}

data = {}
problems = []
for key, name, color in CLASSES:
    trees = json.load(open(f'{key}.json', encoding='utf-8'))
    out_trees = []
    for tr in trees:
        names = {t[3] for t in tr['t']}
        talents = []
        for r, c, mx, tname, icon, desc, _, pre, *rest in tr['t']:
            # per-rank texts from sync_talents.py: shown as they are, so every changing number is right at every rank
            texts = [tidy_formula(clean_html(x)).strip() for x in rest[0]] if rest and rest[0] else None
            for wrong, right in WORD_FIXES.get((key, tname), []):
                texts = [x.replace(wrong, right) for x in texts] if texts else texts
            fix = TEXT_FIXES.get((key, tname))
            if fix and texts and len({m.group(1) for x in texts for m in [re.search(fix[0], x)] if m}) == 1 and all(re.search(fix[0], x) for x in texts) and len(texts) > 1:
                texts = [re.sub(fix[0], fix[1](k + 1), x) for k, x in enumerate(texts)]
            if not texts or len(texts) != mx:   # never so far: the talent then shows Wowhead's one text at every rank
                problems.append((key, tr['n'], tname, 'no text per rank')); texts = None
            if pre and pre[0] not in names:
                problems.append((key, tr['n'], tname, pre))
                pre = None
            talents.append([r, c, mx, tname, icon, '' if texts else tidy_formula(clean_html(desc)).strip(), pre, None, None, texts])
        cells = [(t[0], t[1]) for t in tr['t']]
        if len(set(cells)) != len(cells):
            problems.append((key, tr['n'], 'duplicate cell'))
        out_trees.append({'n': tr['n'], 's': tr['s'], 'i': tr['i'], 't': talents})
    data[key] = {'name': name, 'color': color, 'trees': out_trees}
    # cost / range / cast time / cooldown rows per rank for active talents (from talent_meta.py)
    if TMETA:
        tnames = {t[3] for tr in out_trees for t in tr['t']}
        tm = TMETA.get(key, {})
        problems += [(key, n, 'no talent for meta') for n in tm if n not in tnames]
        fixed = lambda n, row: META_FIXES[key, n][1] if (key, n) in META_FIXES and row == META_FIXES[key, n][0] else row
        data[key]['tm'] = {n: [[fixed(n, row) for row in rk[:2]] for rk in r] for n, r in tm.items() if n in tnames}

# Legacy tree (account-wide): gates are points spent in that tree, 16 points total
L = json.load(open('legacy_raw.json', encoding='utf-8'))
LEGACY_ART = {'Professions': 'professions', 'Adventure': 'adventure', 'Resourcefulness': 'resourcefulness'}
ids = {}
for tr in L['trees']:
    for n in tr['nodes']: ids[n[0]] = n[1]
ltrees = []
for tr in L['trees']:
    t = []
    for nid, name, x, y, icon, mx, gate, nyi, texts in tr['nodes']:
        pre = None
        if nid in L['need']:
            src, k = L['need'][nid]; pre = [ids[src], k]
        t.append([(y - 14) // 92, (x - 14) // 92, mx, name, icon, '', pre, None, gate, texts, nyi])
    lt = {'n': tr['name'], 's': 0, 'i': tr['icon'], 'd': tr['blurb'], 't': t}
    if tr['name'] in LEGACY_ART:  # tall art (side by side, phones) and wide art (stacked, 821-1180px): art/legacy_bg.py
        lt['art'] = f"images/backgrounds/legacy-{LEGACY_ART[tr['name']]}.jpg"; lt['aw'] = lt['art'][:-4] + '-wide.jpg'
    ltrees.append(lt)
data['legacy'] = {'name': 'Legacy', 'color': '#f2c14e', 'legacy': True, 'max': 16, 'trees': ltrees}
print('problems:', problems)
import os, base64
# The background is a file of its own, one copy for every page: images/bg.jpg, written from bg.jpg here (its address:
# experiment.BGURL)
import hashlib
_bg=open('bg.jpg','rb').read()
from experiment import BGURL
if not os.path.exists('../images/bg.jpg') or open('../images/bg.jpg','rb').read()!=_bg: open('../images/bg.jpg','wb').write(_bg)
from spellbook import build as _sb
SBK=_sb()
# Raid Composition: raidcomp.json with each spell's class, specs, icon and text worked out (raidcomp.py)
import pagetext, raidcomp
RCD,_rcp=raidcomp.build(data,SBK)
print('raid comp problems:', _rcp)
# Class Changes history and the game version stamp (tc/changelog.py keeps both up to date)
CHG=json.load(open('changes.json', encoding='utf-8')) if os.path.exists('changes.json') else {'updates': []}
VER=json.load(open('version.json', encoding='utf-8')) if os.path.exists('version.json') else {}
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
_T=open('template2.html', encoding='utf-8').read()
# The data the main pages load after they show, or when a section asks (template2.html's PARTS): files of their own, so each
# page is less than half the download. Each address carries its content's hash, so a page never reads another build's.
_dump=lambda o: json.dumps(o, ensure_ascii=False, separators=(',',':'))
assert all(SBK[k].get('spells') for k,_,_ in CLASSES)   # the page takes it that every class has a spellbook
PARTS={}
os.makedirs('../web',exist_ok=True)
for _k,_f,_v in (('spells','spells.json',_dump(SBK)),('changes','changes.json',_dump(CHG)),('tips','adv-tips.json',ADV)):
    assert 'zamimg' not in _v, _f
    open('../web/'+_f,'w',encoding='utf-8',newline='\n').write(_v)
    PARTS[_k]=f'/{_f}?v='+hashlib.sha1(_v.encode()).hexdigest()[:10]
# The class buttons, real links in the HTML itself so search engines and crawlers can follow them; template2.html's pageLink
# makes a plain click open the class without a reload
def _class_link(k,n,c,kind):
    c='#3190ee' if k=='shaman' else c   # as in template2.html's MODEL: Blizzard's blue is too dark here
    pic=f'<img src="images/icons/classicon_{k}.jpg" alt="" onerror="'+('this.style.visibility=\'hidden\'' if kind=='tal' else 'this.remove()')+'">'
    first=f'<span style="position:absolute">{n[:2]}</span>'   # shows only if the icon fails to load
    if kind=='bar': return f'<a class="cls" data-key="{k}" href="/{k}" style="--c:{c};--ci:{c}"><span class="ci" style="position:relative">{first}{pic}</span><span>{n}</span><span class="dot"></span></a>'
    if kind=='pick': return f'<a class="pk" data-key="{k}" href="/{k}" title="{n}" style="--c:{c}"><span class="pi" style="position:relative">{first}{pic}</span><span class="pk-n">{n}</span></a>'
    return f'<a class="rp rp-sq" data-k="{k}" href="/{k}" aria-label="{n}" style="--c:{c}"><span class="rpi">{pic}<span class="rn-ov">{n}</span></span><span class="rp-n">{n}</span></a>'
CLASS_LINKS={f'<!--{h}-->':''.join(_class_link(*c,kind) for c in sorted(CLASSES)) for h,kind in (('CLASSBAR','bar'),('PICK','pick'),('TALCLASSES','tal'))}
web=_T
for _k,_v in (*CLASS_LINKS.items(),('/*DATA*/',blob),('/*BG*/',BGURL),('/*RACIALS*/',open('racials.json', encoding='utf-8').read()),
              ('/*PARTS*/',json.dumps(PARTS)),('/*VERSION*/',json.dumps(VER))):
    assert web.count(_k)==1, _k
    web=web.replace(_k,_v)

# ---- the site's pages, in ../web ----
import re as _re, os as _os, json as _json
def _nocss(html):
    """the page without its style blocks' comments (33 KB on the main page); strings are stepped over"""
    def one(m):
        css=_re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|/\*.*?\*/',lambda k:k.group(0) if k.group(0)[0]!='/' else '',m.group(2),flags=_re.S)
        return m.group(1)+_re.sub(r'[ \t]*\n(?:[ \t]*\n)*','\n',css)+m.group(3)
    return _re.sub(r'(<style>)(.*?)(</style>)',one,html,flags=_re.S)
# the 2008 worldofwarcraft.com frame (experiment.oldframe, as Raid / Sims / Census): its style where template2.html's
# frame block asks for it, its markup first in the body, and its search script before the page's own (which sets its
# picker per section: ofSetHere), its own box the sidebar's #search
import experiment as _xp
assert web.count('/*OFCSS*/')==1
_of=_xp.oldframe('',_xp.OF_PAGES,own='search')
_tip='<div class="tip" id="tip" hidden role="tooltip"></div>\n'
assert web.count(_tip)==1 and web.count('<body>\n')==1
web=(web.replace('/*OFCSS*/',_xp.OLDFRAME_CSS).replace('<body>\n','<body>\n'+_of+'\n',1)
     .replace(_tip,_tip+_xp.OLDFRAME_JS+'\n',1))
GC="""<script>
window.goatcounter={no_onload:true};
(function(){var last=null;
function send(){var g=window.goatcounter; if(!g||!g.count) return;
  var s=decodeURIComponent(location.hash.slice(1)).split(":")[0]
    ||location.pathname.replace(/^\/+|\/+$/g,"").replace(/(^|\/)index\.html$/,"").replace(/\.html$/,"")||"home";
  if(s===last) return; last=s;
  g.count({path:s==="home"?"/":"/"+s,title:s});}   // the page's own address: /rogue, /spellbook... (home is /)
window.gcTrack=send;
var _r=history.replaceState; history.replaceState=function(){var r=_r.apply(this,arguments); setTimeout(send,0); return r;};
var _p=history.pushState; history.pushState=function(){var r=_p.apply(this,arguments); setTimeout(send,0); return r;};   // phones: the tab bar moves between pages with pushState
window.addEventListener("hashchange",send); window.addEventListener("popstate",function(){setTimeout(send,0);});
var t=document.createElement("script"); t.async=true; t.src="https://gc.zgo.at/count.js";
t.setAttribute("data-goatcounter","https://seos-a.goatcounter.com/count"); t.onload=send;
document.head.appendChild(t);})();
</script>
"""
# The Christmas season's snow and lights (christmas.js, Dec 15 to Jan 2), on every page. The snow: behind the boxes, over the background; on phones,
# where the boxes fill the screen, faintly in front of them, under the blue bar. The lights: inside the frame's two iron bars,
# over the gryphons, dipping under the search box and the role tabs. Neither takes a click.
XMAS=('<style>.of-iron .xmas{position:absolute;left:0;z-index:1;pointer-events:none;image-rendering:pixelated}.of-statue canvas{display:block;image-rendering:pixelated}#snow{position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:-1;pointer-events:none;image-rendering:pixelated}'
      '@media(max-width:820px){#snow{z-index:38;opacity:.5}}</style>\n<script>\n'+open('christmas.js',encoding='utf-8').read()+'</script>\n')
GC+=XMAS
# real icon files and link-preview tags: search engines and link cards (Discord, Google chat...) can't use the inline icon
SITE='https://foreverinfo.io/'
ICONV=6   # largest icon listed first: Safari (Favourites, search suggestions) takes the first; browser tabs take the 32px (the only transparent one, the rest sit on black); bump when the icons change: browsers (Safari especially) keep old icons until the address changes
HEAD=f"""<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png?v={ICONV}">
<link rel="icon" type="image/png" sizes="96x96" href="favicon-96.png?v={ICONV}">
<link rel="icon" type="image/png" sizes="48x48" href="favicon-48.png?v={ICONV}">
<link rel="icon" type="image/png" sizes="32x32" href="favicon.png?v={ICONV}">
<link rel="apple-touch-icon" href="apple-touch-icon.png?v={ICONV}">
<meta name="apple-mobile-web-app-title" content="Forever Info">
<link rel="manifest" href="site.webmanifest?v={ICONV}">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"WebSite","name":"Forever Info","url":"{SITE}"}}</script>
<link rel="preload" as="image" href="{BGURL}">
<link rel="canonical" href="{SITE}">
<meta property="og:site_name" content="Forever Info">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}">
<meta property="og:title" content="WoW Forever Data – Census, Raid Composition, Sims, Class Changes &amp; More">
<meta property="og:description" content="Up-to-date census, sims, and class data for WoW Forever without the bloat.">
<meta property="og:image" content="{SITE}images/og.png?v=4">   <!-- bump ?v= when og.png changes: link previews cache the picture by its address -->
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="The Forever Info logo, with the site's murloc in sunglasses peeking up from below">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1a0d04">
"""
web=web.replace('</head>',HEAD+GC+'</head>',1)
assert 'zamimg' not in web, _re.findall(r'.{40}zamimg.{40}',web)[:3]
# The home screen's icons built into the page, so they show with it: the page's script draws the class icons only once
# the whole page has loaded, and fetching them then made them pop in a moment after everything else. The class icons
# (IMG, also the sidebar's), the Quick Info buttons' and the phones' Talents tab.
# About 45 KB; the Hallow's End versions (data-hw) still load when picked.
INLINE_ICONS=['classicon_'+k for k,_,_ in CLASSES]+['ability_marksmanship']
INLINE_STATIC=['inv_misc_screwdriver_02','inv_misc_book_09','race_human_male','inv_misc_coin_01']
def _uri(n): return 'data:image/jpeg;base64,'+base64.b64encode(open(f'../images/icons/{n}.jpg','rb').read()).decode()
_img='const IMG = n => `images/icons/${n}.jpg`;'
assert web.count(_img)==1
web=web.replace(_img,'const INL_ICON = '+_json.dumps({n:_uri(n) for n in INLINE_ICONS},separators=(',',':'))+';\nconst IMG = n => INL_ICON[n] || `images/icons/${n}.jpg`;')
for n in INLINE_STATIC:
    assert f'src="images/icons/{n}.jpg"' in web, n
    web=web.replace(f'src="images/icons/{n}.jpg"',f'src="{_uri(n)}"')
# ---- 404 page (GitHub Pages shows ../404.html for any address that doesn't exist), styled like the
# Burning Crusade-era WoW site's: a parchment panel with a red title bar. It borrows the page's own textures. ----
_vars='\n'.join(l for l in _T.split('\n')[:60] if _re.match(r'\s*--(tex-weather|tex-paper|tex-fibre|tex-speck|tex-stain|parch-bg):',l))
# both in the 2008 frame (experiment.oldframe) with the site's background along the top; its search offers Talents and Spellbook
def _framed(t):
    import experiment as _xp
    return (t.replace('/*OFCSS*/',_xp.OLDFRAME_CSS).replace('/*OFRAME*/',_xp.oldframe('',_xp.OF_PAGES))
            .replace('/*OFJS*/',_xp.OLDFRAME_JS).replace('/*BG*/',BGURL).replace('</head>',XMAS+'</head>',1))
P404=_framed(open('page404.html',encoding='utf-8').read()).replace('/*VARS*/',_vars).replace('/*PAGES*/','|'.join(k for k,_,_ in CLASSES)+'|legacy|racials|spellbook|changes|raid|sims|census|privacy|legal|policies').replace('.png">',f'.png?v={ICONV}">')
open('../404.html','w',encoding='utf-8',newline='\n').write(_xp.hold(_nocss(P404)))
# ---- the footer's pages (the Raid page's old-site footer: experiment.oldframe): Online Privacy Policy, Legal Documents
# and Policies, in the 404 page's frame (pageinfo.html), their text in pages/<name>.html (a TITLE and DESC comment first) ----
_PI=_framed(open('pageinfo.html',encoding='utf-8').read()).replace('/*VARS*/',_vars).replace('.png">',f'.png?v={ICONV}">')
for _slug in ('privacy','legal','policies'):
    _src=open(f'pages/{_slug}.html',encoding='utf-8').read()
    _ttl=_re.search(r'<!--TITLE (.*?)-->',_src).group(1); _dsc=_re.search(r'<!--DESC (.*?)-->',_src).group(1)
    _body=_re.sub(r'<!--(TITLE|DESC) .*?-->\n','',_src).rstrip('\n')
    open(f'../{_slug}.html','w',encoding='utf-8',newline='\n').write(_xp.hold(_nocss(_PI.replace('/*TITLE*/',_ttl).replace('/*DESC*/',_dsc).replace('/*SLUG*/',_slug).replace('/*BODY*/',_body))))
web=_nocss(web)
_os.makedirs('../web',exist_ok=True)
# ---- one page per section, so each has its own address: GitHub Pages serves rogue.html for foreverinfo.io/rogue.
# They are the same page as index.html (it opens the section from the address) with their own title and link-preview
# tags, so a link pasted in Discord shows "Rogue Talents" rather than the home page. Copy them with index.html. ----
TITLE0='WoW Forever Data – Census, Raid Composition, Sims, Class Changes &amp; More'
DESC0='content="Up-to-date census, sims, and class data for WoW Forever without the bloat."'
PAGES=[(k, f'{n} Talents', f'WoW Forever {n} talent calculator: plan a build, see every rank of every talent and share the build as a link.') for k,n,_ in CLASSES]
PAGES+=[('legacy','Legacy Talents','The WoW Forever Legacy talents: the account-wide tree, with every rank.'),
        ('racials','Racials','Every WoW Forever race\'s racial traits and Priest racial spells.'),
        ('spellbook','Spellbook','The WoW Forever spellbook for every class, with every rank and the level it is learned.'),
        ('changes','Class Changes','Patch-by-patch WoW Forever class changes: buffs, nerfs and other talent and spell changes per class.')]
# ---- plain HTML for whatever reads a page without running its script (AI crawlers, mostly): a class page's or Legacy's
# talents, every race, every class's spellbook and its changes of the last month, in the words the page shows (template2.html's
# tipHTML at full rank; traitRow and showRacials; sbEntries and sbTipFor; showChanges and chgRow), from the same data; check_text.py fails when they differ.
# Visitors never see it: the script in the head hides it before anything is drawn, and the one right after it removes it
# before the page's own script starts. docs/frame.md, "Text for crawlers" ----
_esc=pagetext.esc
_entry=pagetext.entry
def talents_text(k):
    c=data[k]; out=f'<h2>{_esc(c["name"])} Talents</h2>\n'
    for tr in c['trees']:
        out+=f'<h3>{_esc(tr["n"])}</h3>\n'+(f'<p>{_esc(tr["d"])}</p>\n' if tr.get('d') else '')+'<dl>\n'   # a Legacy tree's line
        for r,_,mx,name,_,desc,pre,_,gate,texts,*nyi in sorted(tr['t'],key=lambda t:t[:2]):
            if not c.get('legacy'): gate=r*5
            nyi=any(nyi)
            meta=c.get('tm',{}).get(name)
            out+=_entry(name,[f'Rank {mx}/{mx} (top rank)',
                *(', '.join(x for x in row if x) for row in (meta[min(mx,len(meta))-1] if meta else [])),
                'Not yet implemented' if nyi else '',
                (f'Requires {gate} Legacy Points spent in {tr["n"]}' if c.get('legacy') else f'Requires {gate} points in {tr["n"]} Talents') if gate and not nyi else '',
                f'Requires {pre[1]} {"rank" if pre[1]==1 else "ranks"} in {pre[0]}' if pre and not nyi else '',
                texts[-1] if texts else desc])
        out+='</dl>\n'
    return out
def racials_text():
    def entry(x):
        name,_,meta,desc,only=(list(x)+[''])[:5]
        cast=cd=rng=lv=passive=''
        for p in _re.split(r'\s*·\s*',meta or ''):
            if p=='Passive': passive=p
            elif 'cooldown' in p: cd=p
            elif _re.match(r'\d[\d\s-]*yd$',p): rng=p+' range'
            elif _re.match(r'learned at \d+',p): lv='Learned at level '+_re.search(r'\d+',p).group(0)
            elif p: cast=p
        return _entry(name+(f' ({only} only)' if only else ''),[', '.join(p for p in (passive,rng,cast,cd) if p),desc,lv])
    races=json.load(open('racials.json',encoding='utf-8'))
    assert {r['faction'] for r in races}=={'Alliance','Horde'}
    names=[r['name'] for r in races]; out=''
    for f in ('Alliance','Horde'):
        out+=f'<h2>{f}</h2>\n'
        for r in races:
            if r['faction']!=f: continue
            n=_esc(r['name'])+(f' ({f})' if names.count(r['name'])>1 else '')   # the two Skyborne
            out+=f'<h3>{n} Racial Traits</h3>\n<p>{n} classes: {", ".join(r["classes"])}</p>\n<dl>\n'+''.join(map(entry,r['traits']))+'</dl>\n'
            if r['priest']: out+=f'<h3>{n} Priest Racial Spells</h3>\n<dl>\n'+''.join(map(entry,r['priest']))+'</dl>\n'
    return out
_byname=pagetext.byname
def spellbook_text():
    out=''
    for k,_,_ in CLASSES:
        c,sb=data[k],SBK[k]; tabs=[('General',[(n,sub,None,[lv] if lv else [],d) for n,_,sub,d,lv in sb['general']])]
        for i,tab in enumerate([tr['n'] for tr in c['trees']]+[t[0] for t in sb.get('tabs',[])]):
            rows=[(s[0],s[4],s[7][-1][3] if s[7] else (list(s)+[None])[8],s[3],s[5]) for s in sb['spells'] if s[2]==i and s[0] not in SBK['priestRacial']]
            have={x[0] for x in rows}
            for _,_,mx,name,_,desc,_,_,_,texts,*_ in (sorted(c['trees'][i]['t'],key=lambda t:t[:2]) if i<len(c['trees']) else []):   # active talents
                meta=c.get('tm',{}).get(name)
                if meta and name not in have: rows.append((name,'Talent',meta[min(mx,len(meta))-1],[],texts[-1] if texts else desc))
            tabs.append((tab,rows))
        out+=f'<h2>{_esc(c["name"])} Spellbook</h2>\n'
        for tab,rows in tabs:
            out+=f'<h3>{_esc(tab)}</h3>\n<dl>\n'
            for name,sub,rt,lv,desc in sorted(rows,key=lambda x:_byname(x[0])):
                meta=[(rt.get('c'),rt.get('r')),(rt.get('t'),rt.get('cd'))] if isinstance(rt,dict) else rt or []
                out+=_entry(name,[sub,*(', '.join(x for x in row if x) for row in meta),desc,
                    f'Ranks learned at level {", ".join(map(str,lv))}' if len(lv)>1 else f'Learned at level {lv[0]}' if lv else ''])
            out+='</dl>\n'
    return out
# The page's menu counts a month back from the visitor's date; here from the newest census refresh (daily), so that a rebuild of
# the same sources gives the same page
import datetime, calendar
CHG_DAY=max(json.load(open('census_history.json',encoding='utf-8'))['days'])
def _month_before(day):
    d=datetime.date.fromisoformat(day); y,m=(d.year,d.month-1) if d.month>1 else (d.year-1,12)
    return datetime.date(y,m,min(d.day,calendar.monthrange(y,m)[1])).isoformat()
def changes_text():
    plain=lambda t: _re.sub(r'\{[*~+-]|[*~]?\}','',t)
    def also(ranks,kind):
        o=sorted(x[0] for x in ranks[1:])
        if not o: return ''
        run=len(o)>2 and o==list(range(o[0],o[-1]+1))
        said=str(o[0]) if len(o)==1 else f'{o[0]}–{o[-1]}' if run else ', '.join(map(str,o[:-1]))+f' and {o[-1]}'
        return f'{"Ranks" if len(o)>1 else "Rank"} {said} {"were" if len(o)>1 else "was"} {dict(buff="buffed",nerf="nerfed").get(kind,"changed")} too.'
    out=''; since=_month_before(CHG_DAY)
    for k,_,_ in CLASSES:
        n=_esc(data[k]['name']); ups=[u for u in CHG['updates'] if u['date']>=since and u['classes'].get(k)]
        out+=f'<h2>{n} Changes</h2>\n'
        if not ups: out+=f'<p>No {n} talents or spells changed in the last month.</p>\n'
        for u in ups:
            d=datetime.date.fromisoformat(u['date']); all_=u['classes'][k]
            out+=f'<h3>{n} changes from the {d:%B} {d.day}, {d.year} update</h3>\n'
            for kind,head in (('buff',f'{n} Buffs'),('nerf',f'{n} Nerfs'),('other',f'Other {n} Changes')):
                rows=[e for e in all_ if e[0]==kind]
                if not rows: continue
                out+=f'<h4>{head}</h4>\n<dl>\n'
                for e in rows:
                    _,name,_,where,text,was,ranks=(e+[None,None])[:7]; note=also(ranks,kind) if ranks else ''
                    out+=_entry(name,[where+(f', Rank {ranks[0][0]}' if ranks else ''),plain(text)+(('\n' if '\n' in text else ' ')+note if note else ''),
                        'Previous version\n'+plain(was) if was else ''])
                out+='</dl>\n'
            if any('*' in plain(e[4]) for e in all_): out+=f'<p>{CHG_NOTES[0]}</p>\n'
            if any('†' in e[4] for e in all_): out+=f'<p>{CHG_NOTES[1]}</p>\n'
    return out
CHG_NOTES=[_re.search(rf'id="{i}" hidden>([^<]*)</p>',_T).group(1) for i in ('chgNote','chgNoteClient')]
def with_text(pg,body):
    at='<div class="build-stamp home-stamp"></div>\n'
    assert pg.count(at)==1 and pg.count('</head>')==1
    return pg.replace(at,at+pagetext.section(body)).replace('</head>',pagetext.HEAD+'</head>')
open('../web/index.html', 'w', encoding='utf-8', newline='\n').write(_xp.hold(web,frame=False))
for k,t,d in PAGES:
    pg=_xp.hold(web)
    for old,new in ((f'<title>{TITLE0}</title>',f'<title>{t} – Forever Info</title>'),
                    (f'<meta property="og:title" content="{TITLE0}">',f'<meta property="og:title" content="{t} – Forever Info">'),
                    (f'<link rel="canonical" href="{SITE}">',f'<link rel="canonical" href="{SITE}{k}">'),
                    (f'<meta property="og:url" content="{SITE}">',f'<meta property="og:url" content="{SITE}{k}">'),
                    (f'<meta property="og:description" {DESC0}>',f'<meta property="og:description" content="{d}">')):
        assert pg.count(old)==1, old
        pg=pg.replace(old,new)
    pg=_re.sub(r'<meta name="description" content="[^"]*">',f'<meta name="description" content="{d}">',pg,count=1)
    if k in ('spellbook','changes'):   # its data starts loading with the page
        pg=pg.replace('<link rel="preload"',f'<link rel="preload" as="fetch" crossorigin href="{PARTS["spells" if k=="spellbook" else k]}">\n<link rel="preload"',1)
    if k=='racials': pg=with_text(pg,racials_text())
    elif k=='spellbook': pg=with_text(pg,spellbook_text())
    elif k=='changes': pg=with_text(pg,changes_text())
    else: pg=with_text(pg,talents_text(k))   # the classes and Legacy
    open(f'../web/{k}.html','w',encoding='utf-8',newline='\n').write(pg)
# ---- the Simulations page (foreverinfo.io/sims): the race sims dashboard, standalone (experiment.py) ----
import experiment
# its own link-preview tags (Discord shows nothing without them), the main pages' picture
SIMS_OG=f"""
<meta name="description" content="WoW Forever race and spec simulations: DPS, healing and tanking for every race, with each racial's bonus.">
<meta property="og:site_name" content="Forever Info">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}sims">
<meta property="og:title" content="Simulations – Forever Info">
<meta property="og:description" content="WoW Forever race and spec simulations: DPS, healing and tanking for every race, with each racial's bonus.">
<meta property="og:image" content="{SITE}images/og.png?v=4">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="The Forever Info logo, with the site's murloc in sunglasses peeking up from below">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1a0d04">"""
assert 'images/og.png?v=4' in HEAD   # keep the picture's ?v= in step with the main pages'
# the main page's WoW gauntlet cursor (template2.html's :root --cur and html,body,* rules), for the Sims and Census pages
_cm=_re.search(r'\n(:root\{--cur:[^\n]*\nhtml,body,\*\{cursor:[^\n]*)\n',_T)
assert _cm, 'gauntlet cursor rules not found in template2.html'
CURSOR=f'<style>{_cm.group(1)}</style>\n'
BGPRE=f'<link rel="preload" as="image" href="{BGURL}">\n'   # Raid, Sims and Census wait for the background too before they show (experiment.hold)
open('../web/sims.html','w',encoding='utf-8',newline='\n').write(_xp.hold(experiment.build(GC+CURSOR,data,SBK).replace('favicon.png">',f'favicon.png?v={ICONV}">'+SIMS_OG+'\n'+BGPRE,1)))
# ---- the Population Census page (foreverinfo.io/census): race and class counts from Raider.IO (census.py) ----
import census
CENSUS_DESC='Who plays what in WoW Forever: characters by race and class, per region and ruleset, from Raider.IO\'s census.'
CENSUS_OG=SIMS_OG.replace(f'{SITE}sims',f'{SITE}census').replace('Simulations – Forever Info','Population Census – Forever Info')\
    .replace('WoW Forever race and spec simulations: DPS, healing and tanking for every race, with each racial\'s bonus.',CENSUS_DESC)
assert CENSUS_OG.count(CENSUS_DESC)==2 and f'{SITE}census' in CENSUS_OG
open('../web/census.html','w',encoding='utf-8',newline='\n').write(_xp.hold(census.build(GC+CURSOR).replace('favicon.png">',f'favicon.png?v={ICONV}">'+CENSUS_OG+'\n'+BGPRE,1)))
# the Over Time graph's points, loaded by the page once it shows (census.history())
open('../web/census-history.json','w',encoding='utf-8',newline='\n').write(json.dumps(census.history(),separators=(',',':')))
# the 2008 frame's top search (experiment.oldframe): every talent and every spellbook spell, [name, class, icon, tree,
# text], for its results dropdown when Talents or Spellbook is picked (matched by name, class, tree or text); loaded the
# first time it's needed. The text is the top rank's, without markup.
def _plain(t): return _re.sub(r'\s+',' ',_re.sub(r'<!--.*?-->|<[^>]+>','',t or '')).strip()
_SIX={'talents':[[t[3],k,t[4],tr['n'],_plain(t[9][-1] if len(t)>9 and t[9] else t[5])] for k,_,_ in CLASSES for tr in data[k]['trees'] for t in tr['t']],'spells':[]}
for k,_,_ in CLASSES:
    _seen=set()
    for sp in SBK[k]['spells']:
        if sp[0] in _seen or sp[0] in SBK['priestRacial']: continue   # the Priest racial spells are under Racials, as on the site
        _seen.add(sp[0]); _SIX['spells'].append([sp[0],k,sp[1],data[k]['trees'][sp[2]]['n'] if sp[2]<len(data[k]['trees']) else '',_plain(sp[5])])
# the racial traits and Priest racial spells: [name, race key, icon, race (as the Racials page names it), text, colour]
_SIX['racials']=[]
for _r in json.load(open('racials.json',encoding='utf-8')):
    _rn=('(A) ' if _r['key']=='skyborne-a' else '(H) ' if _r['key']=='skyborne-h' else '')+_r['name']
    _rc='#5b9bf0' if _r['faction']=='Alliance' else '#e05a4f'
    for _t in _r['traits']: _SIX['racials'].append([_t[0],_r['key'],_t[1],_rn,_plain(_t[3]),_rc])
    for _t in _r.get('priest',[]): _SIX['racials'].append([_t[0],_r['key'],_t[1],_rn+' Priest',_plain(_t[3]),_rc])
open('../web/search-index.json','w',encoding='utf-8',newline='\n').write(json.dumps(_SIX,ensure_ascii=False,separators=(',',':')))
# ---- the Raid Composition page (foreverinfo.io/raid): its own page, framed like Sims and Census (raidcomp.page, tc/raid.html).
# The Cloudflare Worker (worker/) points its link-preview picture at the roster in the link. ----
RAID_DESC='Plan a WoW Forever raid: 8 groups of 5 specs, with the buffs, debuffs, dispels, cooldowns and crowd control they bring.'
RAID_OG=SIMS_OG.replace(f'{SITE}sims',f'{SITE}raid').replace('Simulations – Forever Info','Raid Composition – Forever Info')\
    .replace('WoW Forever race and spec simulations: DPS, healing and tanking for every race, with each racial\'s bonus.',RAID_DESC)
assert RAID_OG.count(RAID_DESC)==2 and f'{SITE}raid' in RAID_OG
# bottom left, as the main page's: the game version and the day it appeared (version.json)
_mon=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
_vy,_vm,_vd=VER['date'].split('-') if VER.get('date') else ('','','')
RAID_STAMP=f"Version {VER.get('version','')}"+(f" ({VER['build']})" if VER.get('build') else '')+(f"<br>{_mon[int(_vm)-1]} {int(_vd)} {_vy}" if _vy else '')
# The Raid DPS Sim's files' version, in their addresses (?v=), so a browser or Cloudflare (which caches them 4 hours) never
# mixes an old engine or script with a new page
# (line endings evened out: a Windows checkout has CRLF, the data sync's Linux one LF, and the version must be the same on both)
SIMV=hashlib.sha1(b''.join(open(f,'rb').read().replace(b'\r\n',b'\n') for f in ('simraid/raidsim.js','simraid/worker.js','simraid/wasm_exec.js','simraid/builds.json','simraid/builds-bis.json','simraid/names.json'))+open('../simraid/lib.wasm.gz','rb').read()).hexdigest()[:10]
open('../web/raid.html','w',encoding='utf-8',newline='\n').write(_xp.hold(raidcomp.page(data,RCD,GC+CURSOR,RAID_STAMP).replace('favicon.png">',f'favicon.png?v={ICONV}">'+RAID_OG+'\n'+BGPRE,1).replace('/*SIMV*/',SIMV).replace('/*NOSET*/',_json.dumps(sorted(set(_json.load(open('simraid/builds.json',encoding='utf-8')))-set(_json.load(open('simraid/builds-bis.json',encoding='utf-8'))))))))
# The Raid DPS Sim's files (simraid/: the worker, the request builder, Go's loader and the builds; sync_raidsim.py writes the
# last two and the engine, ../simraid/lib.wasm.gz, which is published from the repo root as it is)
import shutil
os.makedirs('../web/simraid',exist_ok=True)
for f in ('worker.js','raidsim.js','wasm_exec.js','builds.json','builds-bis.json','names.json'):
    shutil.copyfile('simraid/'+f,'../web/simraid/'+f)
# its old address, /experiment, sends visitors on to /sims (keeping ?... and #healing)
open('../web/experiment.html','w',encoding='utf-8',newline='\n').write('<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex">'
    '<title>Simulations – Forever Info</title><link rel="canonical" href="https://foreverinfo.io/sims">'
    '<script>location.replace("sims"+location.search+location.hash)</script>'
    '<meta http-equiv="refresh" content="0;url=sims"><a href="sims">Simulations</a>\n')
A=_json.load(open('assets.json', encoding='utf-8'))
models=sorted(set(_re.findall(r'images/models/(\d+)\.png',web)))
# every icon the data uses (so a new talent, spell or tab from a beta sync gets its icon), plus the hand list in assets.json
used={tr['i'] for c in data.values() for tr in c['trees']} | {t[4] for c in data.values() for tr in c['trees'] for t in tr['t']}
used|={s[1] for k,v in SBK.items() if isinstance(v,dict) and 'spells' in v for s in v['spells']+v['general']+v.get('tabs',[])}
RAC=_json.load(open('racials.json', encoding='utf-8'))
used|={r['icon'] for r in RAC}|{t[1] for r in RAC for t in r['traits']}|{p[1] for r in RAC for p in r.get('priest',[])}
used|={e[2] for u in CHG['updates'] for ch in u['classes'].values() for e in ch}   # Class Changes icons
used|={e['i'] for e in RCD['spells']}   # Raid Composition icons
used|=set(_re.findall(r'images/icons/([a-z0-9_]+)\.jpg',web))   # icons named directly in the page (Quick Info buttons...)
used|=set(INLINE_ICONS+INLINE_STATIC)   # and the ones built into it
used|={v[1] for v in _json.load(open('simraid/names.json', encoding='utf-8')).values()}   # the raid sim's ability breakdowns
icons=list(A['icons'])+sorted(i for i in used if i and i not in set(A['icons']))
lines=[f"https://wow.zamimg.com/images/wow/icons/large/{i}.jpg|images/icons/{i}.jpg" for i in icons]
lines+=[f"https://wow.zamimg.com/images/wow/talents/backgrounds/classicplus/{s}.jpg|images/backgrounds/{s}.jpg" for s in A['specs']]
lines+=[f"https://wow.zamimg.com/modelviewer/classic/webthumbs/npc/{int(m)&255}/{m}.png|images/models/{m}.png" for m in models]
open('../web/image-list.txt', 'w', encoding='utf-8', newline='\n').write("\n".join(lines)+"\n")
print('web', len(lines))
