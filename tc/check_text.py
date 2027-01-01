"""Run by check_build.py: the plain HTML build.py gives crawlers (talents_text, racials_text, spellbook_text, changes_text) must say what the pages show, and
every main page must link to the others in its HTML and still do once its script has run. Opens a page just built in Chrome or Edge, unseen, and compares every talent's tooltip at full rank, all the text
of every race, every spellbook tab with its tooltips, and every update in each class's Class Changes menu, with that HTML. The Census, Raid and Sims pages (pagetext.py)
are opened the same way: the census as it opens, every spec and spell of the raid page, the three Sims tabs with their tooltips and tables (the Sims page needs the internet: its chart library, d3). Only spaces, commas and brackets may differ (the page has lines where the HTML has commas)."""
import concurrent.futures, html, json, os, re, shutil, subprocess, tempfile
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
# The Census, Raid and Sims pages (pagetext.py): what each shows as a list of lines, in the text's order
CENSUS = """<script>{const $$=(s,e=document)=>[...e.querySelectorAll(s)], t=s=>document.querySelector(s).textContent, got=[document.title.split(" – ")[0],t("#czTotal")];
for(const [head,box] of [["#czClassHead","#czClass"],["#czRaceHead","#czRace"]]) got.push(t(head),...$$(box+" .cz-row").map(r=>{ const mv=r.querySelector(".mv");
 return r.querySelector(".nm").textContent+r.querySelector(".p").textContent+(mv?mv.getAttribute("aria-label"):"")+r.querySelector(".c").textContent+"characters"; }));
got.push(t("#czBalHead"),...$$("#czBal .cz-ballab > span").map(s=>{ const [a,b]=$$("b",s).map(x=>x.textContent), n=s.querySelector("em").textContent; return (/%/.test(a)?b+a:a+b)+n+"characters"; }));
got.push(t("#czListCard h2"),...$$("#czList tr").map(r=>r.textContent),$$("#czNotesCard p b").pop().textContent,t("#czLevels"));
const out=document.createElement("pre"); out.id="shown"; out.textContent=JSON.stringify(got); document.body.append(out);}</script></body>"""
RAID_AT = 'const tip = $("rcTip");'   # the page's tooltip functions are private to its script: the copy opened here hands them out
RAID_OUT = 'window.T = {RC_SP, RAIDCOMP, CLS, RC_CLS, rcSpecsOf, rcSort, rcSpecTip, rcCatTip, rcSpellTip};'
RAID = """<script>{const {RC_SP,RAIDCOMP,CLS,RC_CLS,rcSpecsOf,rcSort,rcSpecTip,rcCatTip,rcSpellTip}=window.T;
const div=h=>{ const d=document.createElement("div"); d.innerHTML=h; return d; }, all=(d,s)=>[...d.querySelectorAll(s)].map(x=>x.textContent);
const got=[document.title.split(" – ")[0],"Specs",...RC_CLS.flatMap(rcSpecsOf).map(i=>div(rcSpecTip(i)).textContent)];
const spell=(i,name,text)=>name+CLS[RC_SP[i].c].name+all(div(rcSpellTip(i)),".k").join("")+text;
for(const g of ["Buffs","Debuffs","Other"]){ got.push(g);
 RAIDCOMP.cats.forEach((c,ci)=>{ if(c.g!==g) return; const d=div(rcCatTip(ci)), names=all(d,".row > span[style]"), eff=all(d,".eff");
  got.push(all(d,".h")[0],...c.s.map((i,k)=>spell(i,names[k],eff[k])),...all(d,".note")); }); }
for(const s of RAIDCOMP.secs) got.push(s.n,...rcSort(s.s.map(i=>[i])).map(([i])=>{ const d=div(rcSpellTip(i)); return spell(i,all(d,".h")[0],all(d,".d")[0]); }));
got.push(document.querySelector("#rcNotesCard h2").textContent,...all(document,"#rcNotes p"));
const out=document.createElement("pre"); out.id="shown"; out.textContent=JSON.stringify(got); document.body.append(out);}</script></body>"""
SIMS_HEAD = '<script>{const files={healing:/*HEALING*/,tanks:/*TANKS*/}; window.fetch=async u=>{ const f=Object.keys(files).find(k=>String(u).includes("sims-"+k)); if(!f) throw new Error("not needed"); return {ok:true,json:async()=>files[f]}; };}</script>'
SIMS = """<script>(async()=>{ const got=[], $$=(s,e)=>[...e.querySelectorAll(s)], wait=(ms=60)=>new Promise(r=>setTimeout(r,ms)), txt=(s,e)=>e.querySelector(s).textContent;
const click=async b=>{ b.click(); await wait(); }, on=(s,e)=>txt(s+' [aria-pressed="true"]',e);
const tab=async n=>{ await click(document.getElementById("tab-"+n)); await wait(500); got.push(txt("#rrTitle",document)); return document.querySelector(`[data-tab-panel="${n}"]`); };
const tips=e=>$$('.lx-speccmp svg rect[fill="transparent"]',e).map(r=>{ r.dispatchEvent(new MouseEvent("mousemove",{bubbles:true})); return txt(".lx-speccmp .rr-tip",e); });
const best=e=>[$$("h2",e).find(h=>/^Top Race/.test(h.textContent)).textContent,...$$(".lx-cards > button",e).map(b=>(b.dataset.spec||b.querySelector(".s").title)+txt(".r",b))];
const races=async e=>{ for(const v of ["pct","gain"]){ const b=e.querySelector(`.lx-metric [data-v="${v}"]`); await click(b); got.push(b.textContent,
 ...$$(".lx-matrix tr",e).map(r=>$$("th,td",r).map(c=>{ const b=c.querySelector("button"); return b&&b.getAttribute("aria-label")||c.getAttribute("aria-label")||c.textContent; }).join(""))); } };
const view=e=>got.push(on(".lx-gear",e)+on(".lx-targets",e)+on('.lx-fight[data-p="specFight"]',e).toLowerCase()+" fight lengths");
const logs=async e=>{ const s=e.querySelector("[data-logs]"), pick=s.querySelector("h2 button"); got.push(s.querySelector("h2").firstChild.textContent,txt(".lg-tools",s));
 for(let i=0,n=1;i<n;i++){ await click(pick); const items=$$('[role="menuitemradio"]',e); n=items.length; await click(items[i]);
  got.push(pick.textContent,txt(".lg-note",s),...$$(".lg-table tr",s).map(r=>r.textContent),...$$("tr.lg-few td.t",s).map(d=>"* "+d.dataset.name+d.dataset.about)); } };
let e=await tab("dps"); got.push(txt(".lx-cmptitle",e)); view(e); got.push(...tips(e),...best(e)); await races(e); await logs(e);
e=await tab("healing"); const box=e.querySelector(".lx-raidbox");
for(const size of ["20","10"]){ if(box.dataset.size!==size){ await click(box.querySelector(".lx-boxtitle button")); await click($$('[role="menuitemradio"]',e).find(b=>b.textContent.startsWith(size))); }
 got.push(box.querySelector(".lx-boxtitle").textContent,[".lx-nh",".lx-dmg",".lx-len"].map(s=>on(s,box)).join("").replace(/ min$/,"")+" min");
 let enc=""; for(const g of $$(".lx-boxchart svg g > g",box)){ const d=g.__data__; if(!d||!d.enc) continue; if(d.enc.label!==enc) got.push(enc=d.enc.label); got.push(d.name+txt(".val",g)); } }
got.push(...best(e)); await races(e); await logs(e);
e=await tab("tanks");
for(const v of ["dps","tps","dtps","tmi"]){ for(const g of $$(".lx-measure",e)) await click(g.querySelector(`[data-v="${v}"]`));
 got.push(on('.lx-measure[data-p="measure"]',e)); view(e); if(txt(".lx-specnote",e)) got.push(txt(".lx-specnote",e)); got.push(...tips(e),...best(e)); await races(e); }
await logs(e);
return got; })().catch(x=>"the script stopped: "+x).then(got=>{ const out=document.createElement("pre"); out.id="shown"; out.textContent=JSON.stringify(got); document.body.append(out); });</script></body>"""
CLASSES = 'druid hunter mage paladin priest rogue shaman warlock warrior'.split()
PAGES = CLASSES + ['changes', 'spellbook', 'racials', 'legacy']
OWN = ['census', 'raid', 'sims']
LINKED = PAGES + OWN
def browser():
    for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'):
        if os.path.exists(p): return p
    return next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'))), None)
def with_js(n, page, web):
    """the page with a script that lists what it shows"""
    read = lambda f: open(f'{web}/{f}.json', encoding='utf-8').read().replace('</', '<\\/')   # the page would load them, but not from a file
    if n == 'census': return page.replace('</body>', CENSUS)
    if n == 'raid': return page.replace(RAID_AT, RAID_OUT + RAID_AT).replace('</body>', RAID)
    if n == 'sims': return page.replace('<head>', '<head>' + SIMS_HEAD.replace('/*HEALING*/', read('sims-healing')).replace('/*TANKS*/', read('sims-tanks')), 1).replace('</body>', SIMS)
    day = max(json.load(open('census_history.json', encoding='utf-8'))['days'])   # build.py's CHG_DAY
    return page.replace('</body>', JS.replace('/*SB*/', read('spells')).replace('/*CHANGES*/', read('changes')).replace('/*DAY*/', day))
def shown(n, page, web):
    """what the page shows, or a word on why that can't be told"""
    exe = browser()
    if not exe: return 'it needs Chrome or Edge'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = os.path.join(d, 'page.html')
        open(f, 'w', encoding='utf-8').write(with_js(n, page, web))
        try:
            dom = subprocess.run([exe, '--headless', '--disable-gpu', '--no-first-run', '--user-data-dir=' + os.path.join(d, 'profile'),
                                  '--window-size=1400,1000', '--virtual-time-budget=60000',
                                  '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE cdnjs.cloudflare.com', '--dump-dom',   # the Sims page draws with d3, from there
                                  'file:///' + f.replace('\\', '/').lstrip('/')],
                                 capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired: return 'the browser did not answer'
    m = re.search(r'<pre id="shown">(.*?)</pre>', dom, re.S)
    return json.loads(html.unescape(m.group(1))) if m else f'{n}.html did not list what it shows (did what this file reads there change: tipHTML, showRacials, rcSpellTip, a box...?)'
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
    return [text(x).replace(' (top rank)', '', 1) for x in re.findall(r'<h[234]>.*?</h[234]>|<p>.*?(?=</p>)|<tr>.*?</tr>|<dt>.*?(?=<dt>|</dl>)', sec, re.S)]
def check(web='../web'):
    """what is wrong, as a list of lines; empty when all agree"""
    page = {n: open(f'{web}/{n}.html', encoding='utf-8').read() for n in ['index'] + LINKED}
    sec = {n: m.group(1) for n, p in page.items() if (m := re.search(r'<section id="page-text">(.*?)</section>', p, re.S))}
    want = LINKED
    if sorted(sec) != sorted(want): return [f'text for crawlers: on {sorted(sec)}, should be on {sorted(want)}']
    missing = lambda hrefs: [x for x in LINKED if '/' + x not in hrefs]
    bad = [f'{n}.html has no link to {", ".join(m)}' for n, p in page.items() if n not in OWN
           if (m := missing(re.findall(r'<a\b[^>]*? href="([^"]+)"', re.sub(r'(?s)<script\b.*?</script>|<!--.*?-->', '', p))))]
    with concurrent.futures.ThreadPoolExecutor() as pool: seen = dict(zip(['racials'] + OWN, pool.map(lambda n: shown(n, page[n], web), ['racials'] + OWN)))
    failed = [f'text for crawlers not checked: {n}: {x}' for n, x in seen.items() if isinstance(x, str)]
    if failed: return bad + failed
    got = seen['racials']
    if missing(got['links']): bad.append('once the script has run, no link to ' + ', '.join(missing(got['links'])))
    pairs = [('racials', [x for r in sorted(got['races']) for x in r], [x for r in races(sec['racials']) for x in r])]
    pairs += [(k, got['talents'][k], entries(sec[k])) for k in CLASSES + ['legacy']]
    pairs += [('spellbook', got['spells'], entries(sec['spellbook'])), ('changes', got['changes'], entries(sec['changes']))]
    pairs += [(n, [x.replace(':', '') for x in seen[n]], [x.replace(':', '') for x in entries(sec[n])]) for n in OWN]
    for n, a, b in pairs:
        if len(a) != len(b): bad.append(f'text for crawlers: {n} shows {len(a)} entries, its HTML has {len(b)}')
        bad += [f'text for crawlers: {n} differs from the page (pagetext.py; build.py talents_text / racials_text / spellbook_text / changes_text, template2.html tipHTML / traitRow / showRacials / sbTipFor / chgRow):\n'
                f'  page: {x.strip()}\n  HTML: {" ".join(y.split())}' for x, y in zip(a, b) if bare(x) != bare(y)]
    return bad
