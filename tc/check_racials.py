"""Run by check_build.py: the racials text build.py puts in racials.html for crawlers (racials_text) must say what the page
shows. Opens the page just built in Chrome or Edge, unseen, picks every race and compares all its text with the plain HTML.
Only spaces, commas and brackets may differ (the page has lines where the HTML has commas)."""
import html, json, os, re, shutil, subprocess, tempfile
JS = '''<script>{const t=s=>document.querySelector(s).textContent, out=document.createElement("pre"); out.id="shown";
out.textContent=JSON.stringify(RACIALS.map(r=>{ showRacials(r.key); const priest=document.querySelector("#racePriest .rt");
 return [document.querySelector(`#raceAlly [data-race="${r.key}"]`)?"Alliance":"Horde", t("#raceHead"),
  t("#raceInfo .ri-k")+[...document.querySelectorAll("#raceInfo .on img")].map(i=>i.alt).sort(), t("#raceTraits"),
  priest?t("#priestHead"):"", priest?t("#racePriest"):""]; })); document.body.append(out);}</script></body>'''
def browser():
    for p in (r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'):
        if os.path.exists(p): return p
    return next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'))), None)
def check(path='../web/racials.html'):
    """what is wrong, as a list of lines; empty when the two agree"""
    exe = browser()
    if not exe: return ['racials text not checked: it needs Chrome or Edge']
    page = open(path, encoding='utf-8').read()
    text = lambda h: html.unescape(re.sub(r'<[^>]+>', '', h))
    written, faction = [], ''
    sec = re.search(r'<section id="racials-text">(.*?)</section>', page, re.S)
    if not sec: return ['racials.html has no racials text']
    for tag, body in re.findall(r'<(h2|h3|p|dl)>(.*?)</\1>', sec.group(1), re.S):
        if tag == 'h2': faction = text(body)
        elif tag == 'h3' and 'Priest Racial Spells' not in body: written.append([faction, text(body), '', '', '', ''])
        elif tag == 'h3': written[-1][4] = text(body)
        elif tag == 'p':
            who, classes = text(body).split(': ')
            written[-1][2] = who + ','.join(sorted(classes.split(', ')))
        else: written[-1][5 if written[-1][4] else 3] = text(body)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        f = os.path.join(d, 'racials.html')
        open(f, 'w', encoding='utf-8').write(page.replace('</body>', JS))
        try:
            dom = subprocess.run([exe, '--headless', '--disable-gpu', '--no-first-run', '--user-data-dir=' + os.path.join(d, 'profile'),
                                  '--host-resolver-rules=MAP * ~NOTFOUND', '--dump-dom', 'file:///' + f.replace('\\', '/').lstrip('/')],
                                 capture_output=True, timeout=60).stdout.decode('utf-8', 'replace')
        except subprocess.TimeoutExpired: return ['racials text not checked: the browser did not answer']
    m = re.search(r'<pre id="shown">(.*?)</pre>', dom, re.S)
    if not m: return ['racials text not checked: the page did not list its races (did showRacials or its boxes change?)']
    bare = lambda race: [re.sub(r'[\s,()]', '', x) for x in race]
    shown, written = sorted(map(bare, json.loads(html.unescape(m.group(1))))), sorted(map(bare, written))
    if len(shown) != len(written): return [f'racials text: the page shows {len(shown)} races, the HTML has {len(written)}']
    return [f'racials text differs from the page (build.py racials_text, template2.html traitRow / showRacials), {s[0]} {s[1]}:\n'
            f'  page: {a}\n  HTML: {b}' for s, w in zip(shown, written) for a, b in zip(s, w) if a != b]
