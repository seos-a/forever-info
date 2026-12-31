"""Run by check_build.py: the plain HTML build.py gives crawlers (talents_text, racials_text) must say what the pages show, and
every main page must link to the others in its HTML and still do once its script has run. Opens a page just built in Chrome or Edge, unseen, and compares every talent's tooltip at full rank, and all
the text of every race, with that HTML. Only spaces, commas and brackets may differ (the page has lines where the HTML has commas)."""
import html, json, os, re, shutil, subprocess, tempfile
JS = '''<script>{const t=s=>document.querySelector(s).textContent, out=document.createElement("pre"); out.id="shown"; advOn=false;
const talents=Object.values(MODEL).filter(m=>!m.legacy).map(m=>[m.key,[m.name+" Talents",...m.trees.flatMap(tr=>[tr.name,...tr.talents.map(x=>{
 x.pts=x.max; const d=document.createElement("div"); d.innerHTML=tipHTML(x); x.pts=0; d.querySelectorAll(".hint").forEach(h=>h.remove()); return d.textContent; })])]]);
const races=RACIALS.map(r=>{ showRacials(r.key); const priest=document.querySelector("#racePriest .rt");
 return [document.querySelector(`#raceAlly [data-race="${r.key}"]`)?"Alliance":"Horde", t("#raceHead"),
  t("#raceInfo .ri-k")+[...document.querySelectorAll("#raceInfo .on img")].map(i=>i.alt).sort(), t("#raceTraits"),
  priest?t("#priestHead"):"", priest?t("#racePriest"):""]; });
out.textContent=JSON.stringify({talents:Object.fromEntries(talents),races,links:[...document.querySelectorAll("a[href]")].map(a=>a.getAttribute("href"))}); document.body.append(out);}</script></body>'''
CLASSES = 'druid hunter mage paladin priest rogue shaman warlock warrior'.split()
PAGES = CLASSES + ['changes', 'spellbook', 'racials', 'legacy']
LINKED = PAGES + ['census', 'raid', 'sims']
def browser():
    for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'):
        if os.path.exists(p): return p
    return next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'))), None)
def shown(page):
    """what the page shows, or a word on why that can't be told"""
    exe = browser()
    if not exe: return 'it needs Chrome or Edge'
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = os.path.join(d, 'page.html')
        open(f, 'w', encoding='utf-8').write(page.replace('</body>', JS))
        try:
            dom = subprocess.run([exe, '--headless', '--disable-gpu', '--no-first-run', '--user-data-dir=' + os.path.join(d, 'profile'),
                                  '--host-resolver-rules=MAP * ~NOTFOUND', '--dump-dom', 'file:///' + f.replace('\\', '/').lstrip('/')],
                                 capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired: return 'the browser did not answer'
    m = re.search(r'<pre id="shown">(.*?)</pre>', dom, re.S)
    return json.loads(html.unescape(m.group(1))) if m else 'the page did not list its talents and races (did tipHTML, showRacials or its boxes change?)'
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
def talents(sec):
    return [text(x).replace(' (top rank)', '', 1) for x in re.findall(r'<h[23]>.*?</h[23]>|<dt>.*?(?=<dt>|</dl>)', sec, re.S)]
def check(web='../web'):
    """what is wrong, as a list of lines; empty when all agree"""
    page = {n: open(f'{web}/{n}.html', encoding='utf-8').read() for n in ['index'] + PAGES}
    sec = {n: m.group(1) for n, p in page.items() if (m := re.search(r'<section id="page-text">(.*?)</section>', p, re.S))}
    want = ['racials'] + CLASSES
    if sorted(sec) != sorted(want): return [f'text for crawlers: on {sorted(sec)}, should be on {sorted(want)}']
    missing = lambda hrefs: [x for x in LINKED if '/' + x not in hrefs]
    bad = [f'{n}.html has no link to {", ".join(m)}' for n, p in page.items()
           if (m := missing(re.findall(r'<a\b[^>]*? href="([^"]+)"', re.sub(r'(?s)<script\b.*?</script>|<!--.*?-->', '', p))))]
    got = shown(page['racials'])
    if isinstance(got, str): return bad + ['text for crawlers not checked: ' + got]
    if missing(got['links']): bad.append('once the script has run, no link to ' + ', '.join(missing(got['links'])))
    pairs = [('racials', [x for r in sorted(got['races']) for x in r], [x for r in races(sec['racials']) for x in r])]
    pairs += [(k, got['talents'][k], talents(sec[k])) for k in CLASSES]
    for n, a, b in pairs:
        if len(a) != len(b): bad.append(f'text for crawlers: {n} shows {len(a)} entries, its HTML has {len(b)}')
        bad += [f'text for crawlers: {n} differs from the page (build.py talents_text / racials_text, template2.html tipHTML / traitRow / showRacials):\n'
                f'  page: {x.strip()}\n  HTML: {" ".join(y.split())}' for x, y in zip(a, b) if bare(x) != bare(y)]
    return bad
