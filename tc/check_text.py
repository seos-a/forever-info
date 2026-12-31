"""Run by check_build.py: the plain HTML build.py gives crawlers (talents_text, racials_text, spellbook_text, changes_text) must say what the pages show, and
every main page must link to the others in its HTML and still do once its script has run. Opens a page just built in Chrome or Edge, unseen, and compares every talent's tooltip at full rank, all the text
of every race, every spellbook tab with its tooltips, and every update in each class's Class Changes menu, with that HTML. Only spaces, commas and brackets may differ (the page has lines where the HTML has commas)."""
import html, json, os, re, shutil, subprocess, tempfile
JS = '''<script>{const t=s=>document.querySelector(s).textContent, out=document.createElement("pre"); out.id="shown"; advOn=false;
const talents=Object.values(MODEL).map(m=>[m.key,[m.name+" Talents",...m.trees.flatMap(tr=>[tr.name,...(tr.blurb?[tr.blurb]:[]),...tr.talents.map(x=>{
 x.pts=x.max; const d=document.createElement("div"); d.innerHTML=tipHTML(x); x.pts=0; d.querySelectorAll(".hint").forEach(h=>h.remove()); return d.textContent; })])]]);
const races=RACIALS.map(r=>{ showRacials(r.key); const priest=document.querySelector("#racePriest .rt");
 return [document.querySelector(`#raceAlly [data-race="${r.key}"]`)?"Alliance":"Horde", t("#raceHead"),
  t("#raceInfo .ri-k")+[...document.querySelectorAll("#raceInfo .on img")].map(i=>i.alt).sort(), t("#raceTraits"),
  priest?t("#priestHead"):"", priest?t("#racePriest"):""]; });
SB=/*SB*/; CHANGES=/*CHANGES*/;
const spells=SBORD.flatMap(k=>{ const got=[MODEL[k].name+" Spellbook"];
 for(let i=0;i<sbTabCount(k);i++){ showSpellbook(k,i); got.push(t("#sbHead"));
  for(;;){ document.querySelectorAll("#sbGrid .sb-sp").forEach(el=>{ sbTip(el); const d=$("tip").cloneNode(true); d.querySelectorAll(".tn,.tk,.tr").forEach(x=>x.remove());
    got.push(el.querySelector(".sn").textContent+el.querySelector(".ss").textContent+d.textContent); });
   if($("sbNext").disabled) break; $("sbNext").click(); } }
 return got; });
const RealDate=Date; Date=class extends RealDate{ constructor(...a){ a.length?super(...a):super("/*DAY*/T12:00:00"); } };   // the day the build counts the last month from
const changes=SBORD.flatMap(k=>{ chgPick=-1; showChanges(k); const got=[MODEL[k].name+" Changes"], menu=$("chgUpd"), all=menu?[...menu.options].map(o=>o.value):[""];
 if(!$("chgNone").hidden) return [...got,t("#chgNone")];
 for(const v of all){ if(v){ const s=$("chgUpd"); s.value=v; s.dispatchEvent(new Event("change",{bubbles:true})); }
  const line=e=>{ const d=e.cloneNode(true); d.querySelectorAll("select").forEach((s,i)=>s.replaceWith(e.querySelectorAll("select")[i].selectedOptions[0].textContent)); return d.textContent; };
  got.push(line($("chgPrompt")));
  for(const [head,box] of [["chgBuffHead","chgBuffs"],["chgNerfHead","chgNerfs"],["chgOtherHead","chgOther"]]){ const rows=[...$(box).querySelectorAll(".rt")];
   if(rows.length) got.push(t("#"+head),...rows.map(line)); }
  for(const n of ["chgNote","chgNoteClient"]) if(!$(n).hidden) got.push(t("#"+n)); }
 return got; });
Date=RealDate;
out.textContent=JSON.stringify({talents:Object.fromEntries(talents),races,spells,changes,links:[...document.querySelectorAll("a[href]")].map(a=>a.getAttribute("href"))}); document.body.append(out);}</script></body>'''
CLASSES = 'druid hunter mage paladin priest rogue shaman warlock warrior'.split()
PAGES = CLASSES + ['changes', 'spellbook', 'racials', 'legacy']
LINKED = PAGES + ['census', 'raid', 'sims']
def browser():
    for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'):
        if os.path.exists(p): return p
    return next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'))), None)
def shown(page, web):
    """what the page shows, or a word on why that can't be told"""
    exe = browser()
    if not exe: return 'it needs Chrome or Edge'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = os.path.join(d, 'page.html')
        js = JS
        for mark, file in (('/*SB*/', f'{web}/spells.json'), ('/*CHANGES*/', f'{web}/changes.json')):   # the page would load them, but not from a file
            js = js.replace(mark, open(file, encoding='utf-8').read().replace('</', '<\\/'))
        day = max(json.load(open('census_history.json', encoding='utf-8'))['days'])   # build.py's CHG_DAY
        open(f, 'w', encoding='utf-8').write(page.replace('</body>', js.replace('/*DAY*/', day)))
        try:
            dom = subprocess.run([exe, '--headless', '--disable-gpu', '--no-first-run', '--user-data-dir=' + os.path.join(d, 'profile'),
                                  '--host-resolver-rules=MAP * ~NOTFOUND', '--dump-dom', 'file:///' + f.replace('\\', '/').lstrip('/')],
                                 capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired: return 'the browser did not answer'
    m = re.search(r'<pre id="shown">(.*?)</pre>', dom, re.S)
    return json.loads(html.unescape(m.group(1))) if m else 'the page did not list what it shows (did tipHTML, showRacials, showSpellbook, showChanges or their boxes change?)'
text = lambda h: html.unescape(re.sub(r'<[^>]+>', '', h))
bare = lambda x: re.sub(r'[\s,()]', '', x)
def races(sec):
    written, faction = [], ''
    for tag, body in re.findall(r'<(h2|h3|p|dl)>(.*?)</\1>', sec, re.S):
        body = text(body)
        if tag == 'h2': faction = body; continue
        if tag in ('h3', 'p'): body = body.replace(f' ({faction})', '')   # the two Skyborne: the page shows which by its banner
        if tag == 'h3' and 'Priest Racial Spells' not in body: written.append([faction, body, '', '', '', ''])
        elif tag == 'h3': written[-1][4] = body
        elif tag == 'p':
            who, classes = body.split(': ')
            written[-1][2] = who + ','.join(sorted(classes.split(', ')))
        else: written[-1][5 if written[-1][4] else 3] = body
    return sorted(written)
def entries(sec):
    return [text(x).replace(' (top rank)', '', 1) for x in re.findall(r'<h[234]>.*?</h[234]>|<p>.*?</p>|<dt>.*?(?=<dt>|</dl>)', sec, re.S)]
def check(web='../web'):
    """what is wrong, as a list of lines; empty when all agree"""
    page = {n: open(f'{web}/{n}.html', encoding='utf-8').read() for n in ['index'] + PAGES}
    sec = {n: m.group(1) for n, p in page.items() if (m := re.search(r'<section id="page-text">(.*?)</section>', p, re.S))}
    want = PAGES
    if sorted(sec) != sorted(want): return [f'text for crawlers: on {sorted(sec)}, should be on {sorted(want)}']
    missing = lambda hrefs: [x for x in LINKED if '/' + x not in hrefs]
    bad = [f'{n}.html has no link to {", ".join(m)}' for n, p in page.items()
           if (m := missing(re.findall(r'<a\b[^>]*? href="([^"]+)"', re.sub(r'(?s)<script\b.*?</script>|<!--.*?-->', '', p))))]
    got = shown(page['racials'], web)
    if isinstance(got, str): return bad + ['text for crawlers not checked: ' + got]
    if missing(got['links']): bad.append('once the script has run, no link to ' + ', '.join(missing(got['links'])))
    pairs = [('racials', [x for r in sorted(got['races']) for x in r], [x for r in races(sec['racials']) for x in r])]
    pairs += [(k, got['talents'][k], entries(sec[k])) for k in CLASSES + ['legacy']]
    pairs += [('spellbook', got['spells'], entries(sec['spellbook'])), ('changes', got['changes'], entries(sec['changes']))]
    for n, a, b in pairs:
        if len(a) != len(b): bad.append(f'text for crawlers: {n} shows {len(a)} entries, its HTML has {len(b)}')
        bad += [f'text for crawlers: {n} differs from the page (build.py talents_text / racials_text / spellbook_text / changes_text, template2.html tipHTML / traitRow / showRacials / sbTipFor / chgRow):\n'
                f'  page: {x.strip()}\n  HTML: {" ".join(y.split())}' for x, y in zip(a, b) if bare(x) != bare(y)]
    return bad
