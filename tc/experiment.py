"""Builds the Simulations page (foreverinfo.io/sims): the DPS / Healing / Tanks race sims.

experiment/ is the page's only source: page.html (its markup, styles and the DPS and Tanks tabs' scripts), the scripts it
loads (healing.js, apm.js, logs.js, xzoom.js, matrix_fit.js, the icon files) and data/<id>.json (each dataset's rows, from
the race-sims harness). Edit them there and rebuild. The page was first written as a dashboard (now an archive: don't copy
from it), so RUNTIME below stands in for the parts of that runtime it uses (window.dash: data / calc / onData / params /
setParams / retry) and the CSS gives values to its theme tokens. Called by build.py, which adds the analytics snippet.

Besides the page, build() writes the datasets it loads only when they are needed, next to it in ../web/ (LAZY): sims-bis.json
(the Gear switch's Raid BiS copies), sims-builds.json (the breakdowns, setups and actions per minute), sims-casts.json
(the Timeline and Casts views), sims-healing.json and sims-tanks.json (those tabs). The source datasets keep every field; what the page never reads is left out here (trim)."""
import base64, hashlib, json, os, re
import pagetext

# every filter's starting value (a filter not named here starts on its tab script's own default)
# (the DPS tab's gainSpec / lineSpec / detailSpec are replaced at build time by the top DPS spec: top_spec_params)
PARAMS = {"bestFight": "all", "gear": "pre", "specTab": "abilities", "build": "all", "detailFight": "all", "detailSpec": "Beast Mastery Hunter",
          "faction": "All", "gainFight": "all", "gainTargets": "1", "gainSpec": "Beast Mastery Hunter", "hFaction": "All",
          "lineSpec": "Beast Mastery Hunter", "matrixFight": "all", "matrixTargets": "1", "metric": "pct",
          "tBestFight": "all", "tBuild": "all", "tDetailFight": "all",
          "tDetailSpec": "Protection Warrior", "tFaction": "All", "tGainFight": "all", "tGainTargets": "1", "tGainSpec": "Protection Warrior", "tLineSpec": "Protection Warrior",
          "tMatrixFight": "all", "tMeasure": "dps", "tMetric": "pct", "tab": "dps"}

# The datasets loaded only when a view needs them, by file (../web/sims-<file>.json): opening the page needs none of them.
LAZY = {'builds': ('breakdown', 'tankBreakdown', 'setup', 'tankSetup', 'apm'),
        'casts': ('timeline', 'tankTimeline'),
        'healing': ('healSolo', 'healTeam', 'healRace', 'healSetup'),   # these two are named as their tabs: RUNTIME loads them by it
        'tanks': ('tankRuns', 'tankRunsTargets', 'tankTalents')}

# The sims call the Skyborne races High Order and Windshaper (the setups Alliance and Horde Skyborne); the page names them (A)
# and (H) Skyborne, as the Census page. Done here, in every dataset, so no visitor's browser has to
RACE_NAME = {'High Order Skyborne': '(A) Skyborne', 'Windshaper Skyborne': '(H) Skyborne', 'Alliance Skyborne': '(A) Skyborne', 'Horde Skyborne': '(H) Skyborne'}


def top_spec(rows):
    """The spec at the top of the DPS tab's ranking as the page first opens (both factions, 1 target, all
    fight lengths): each spec's best race on its best build, averaged over the four fight lengths (page.html's specItems)."""
    runs = {}
    for r in rows:
        runs.setdefault((r['spec'], r['build'], r['race']), []).append(r['dps'])
    return max(runs.items(), key=lambda kv: sum(kv[1]) / len(kv[1]))[0][0]


def top_spec_params(data):
    """The DPS tab's Racial Bonus, Race Standings over Time and Sim Results by Build start on the top DPS spec, worked
    out from the data at each build, so the default follows the rankings when the sims are rerun."""
    s = top_spec(data['sims'])
    return {'gainSpec': s, 'lineSpec': s, 'detailSpec': s}


RUNTIME = """
(function(){
const raw = window.__DATA, FILES = window.__FILES, cache = {}, calcs = {}, subs = [], TABS = ['dps', 'healing', 'tanks'];
// The datasets that aren't in the page (experiment.py's LAZY, and the Raid BiS copies), a file each, loaded once when first
// needed: state[file] is 'loading', 'ok' or 'error' (tried again by dash.retry, or by picking Raid BiS again).
// quiet: loaded ahead, in case (below): nothing is drawn again for it, and a failure is forgotten, unless it is asked for meanwhile.
const state = {}, quiet = {};
function load(f, ahead) {
  if (state[f] === 'ok') return;
  if (state[f] === 'loading') { if (!ahead) quiet[f] = false; return; }
  state[f] = 'loading'; quiet[f] = !!ahead;
  const p = fetch(FILES[f].url).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((d) => { Object.assign(raw, d); state[f] = 'ok'; }, (e) => { console.warn(FILES[f].url, e); state[f] = quiet[f] ? '' : 'error'; })
    .then(() => { if (f === 'bis') bisDone(); else if (!quiet[f]) redraw(); });
  if (document.readyState === 'loading') (window.holdFor = window.holdFor || []).push(p);   // the page shows with it (hold, below)
}
const fileOf = (id) => Object.keys(FILES).find((f) => FILES[f].ids.includes(id));
// The Gear switch while Raid BiS's file loads: the last gear picked counts, so Pre-raid picked meanwhile stays.
let bisWant = null;
function gearShow(text) {
  document.querySelectorAll('.lx-gear').forEach((e) => {
    e.classList.toggle('lx-busy', state.bis === 'loading' && !!bisWant);
    let n = e.previousElementSibling;
    if (!n || !n.classList.contains('lx-gearmsg')) { if (!text) return; n = document.createElement('span'); n.className = 'lx-gearmsg'; n.setAttribute('role', 'status'); e.before(n); }
    n.textContent = text;
  });
}
function bisDone() {
  const want = bisWant; bisWant = null;
  gearShow(want && state.bis === 'error' ? 'Raid BiS couldn’t be loaded. Try again.' : '');
  if (want && state.bis === 'ok') dash.setParams(want);
}
const params = Object.assign({}, window.__PARAMS);
let openBis = false;   // the link asks for raid gear
const h = location.hash.slice(1); if (TABS.includes(h)) params.tab = h;   // /sims#healing opens the Healing tab
// /sims?setup=<spec>|<build>&fight=<seconds>&gear=bis (#tanks for a tank; raid gear with &gear=bis) opens that build's Setup view, as the Raid
// sim's View Setup link does; the query is then dropped, so a reload starts on the page's default view as before
{
  const q = new URLSearchParams(location.search), su = (q.get('setup') || '').split('|');
  if (su.length === 2) {
    const t = params.tab === 'tanks' ? (k) => 't' + k[0].toUpperCase() + k.slice(1) : (k) => k, o = { specView: su[0], specBuild: su[0] + '|' + su[1], specTab: 'setup' };
    if (/^(60|120|180|300)$/.test(q.get('fight') || '')) o.specFight = q.get('fight');
    for (const k in o) params[t(k)] = o[k];
    openBis = q.get('gear') === 'bis';
    history.replaceState(null, '', location.pathname + location.hash);
  }
}
// The browser's Back and Forward step through the breakdowns opened (a DPS or tank spec, one of their APM views, or a
// healer; picking another from the breadcrumb's menus counts too): each opened view is a history entry holding these
// parameters, and the page's first entry the view it opened on (none), so Back from the first breakdown returns to all
// specs and only then leaves the page.
const VIEW_KEYS = ['specView', 'specBuild', 'specRace', 'tSpecView', 'tSpecBuild', 'tSpecRace', 'apmView', 'tApmView', 'h10View', 'h20View'];
const STEP_KEYS = ['specView', 'tSpecView', 'apmView', 'tApmView', 'h10View', 'h20View', 'cmpMode', 'tCmpMode'];   // a change to one of these is a step of its own
const snap = () => { const o = {}; for (const k of VIEW_KEYS.concat(STEP_KEYS)) o[k] = params[k] || ''; return o; };
history.replaceState({ sims: snap() }, '', location.href);   // a reload starts on the page's default view, as before
addEventListener('popstate', (e) => {
  const v = e.state && e.state.sims;
  Object.assign(params, v || Object.fromEntries(VIEW_KEYS.map((k) => [k, ''])));
  // the tab the address names (it changes without a step of its own); another # (a box's id) leaves it alone
  const t = location.hash.slice(1); if (!t || TABS.includes(t)) params.tab = t || 'dps';
  redraw();
});
const run = (fn) => { try { fn(); } catch (e) { console.error(e); } };
// the corner stamp names the Healing tab's own sim while that tab is open
let stampDps = null;
const stamp = () => { const el = document.querySelector('.xp-stamp'); if (!el) return; if (stampDps == null) stampDps = el.innerHTML; el.innerHTML = params.tab === 'healing' ? el.dataset.heal : stampDps; };
const redraw = () => { subs.forEach(run); stamp(); };
addEventListener('DOMContentLoaded', stamp);
window.dash = {
  colors: ['#5b9bd5', '#e07b53', '#6dbb6a', '#b07cc6', '#d9b44a', '#4fb3b0', '#c9805b', '#8a8fd6'],
  // nested values reach the page as JSON text
  // The DPS and Tanks tabs' Gear switch (Dec 19, 2026): with Raid BiS picked (params.gear 'bis'), each dataset that has a
  // bis_ copy (the raid BiS sims: only the specs WoWSims has a raid set for) is read from it, and every calc built on them
  // is worked out again. `gear` reads one view whatever is picked (the BiS view's "over pre-raid" figures).
  data(id, gear) {
    const g = gear || params.gear || 'pre', src = g === 'bis' && raw['bis_' + id] ? 'bis_' + id : id, key = g + '|' + id;
    if (cache[key]) return cache[key];
    if (raw[src]) return cache[key] = { status: 'ok', data: raw[src].map((r) => { let o = r; for (const k in r) if (r[k] !== null && typeof r[k] === 'object') { if (o === r) o = { ...r }; o[k] = JSON.stringify(r[k]); } return o; }),
      columns: Object.keys(raw[src][0] || {}), meta: [], refreshing: false };
    const f = fileOf(id);   // not in the page: asking for it loads its file, and the page is drawn again once it is here
    if (f) { if (state[f] !== 'error') load(f); return { status: state[f] === 'error' ? 'error' : 'loading', data: [], meta: [] }; }
    const c = calcs[id]; if (!c) return { status: 'missing', data: [], meta: [] };
    const ins = c.inputs.map((i) => dash.data(i, g)), wait = ins.find((x) => x.status === 'loading' || x.status === 'error');
    if (wait) return { status: wait.status, data: [], meta: [] };
    return cache[key] = { status: 'ok', data: c.fn(...ins.map((x) => x.data)), meta: [] };
  },
  calc(id, o) { calcs[id] = o; },
  retry(id) { load(fileOf(id)); redraw(); },
  onData(fn) { subs.push(fn); run(fn); },
  params() { return params; },
  // Opening a breakdown, or another from its menus, adds a history entry (above); a change within one (its build, race,
  // fight or view switch) updates the current entry, so Back goes to the previous breakdown, not the previous click.
  setParams(p) {
    // Raid BiS's datasets aren't in the page (about 4 MB): the first pick of it loads them, then switches
    if (p.gear) {
      bisWant = p.gear === 'bis' && state.bis !== 'ok' ? p : null;
      if (bisWant) load('bis');
      gearShow('');
      if (bisWant) return;
    }
    const before = snap(); Object.assign(params, p); const after = snap();
    const url = p.tab ? (p.tab === 'dps' ? location.pathname + location.search : '#' + p.tab) : location.href;
    const step = STEP_KEYS.some((k) => before[k] !== after[k]);
    if (step) history.pushState({ sims: after }, '', url); else history.replaceState({ sims: after }, '', url);
    redraw();
  },
};
// The Healing and Tanks tabs' data: at once for a page opened on that tab, else ahead of time once the page is idle (not
// when the device asks to save data), so the tab opens without a wait.
if (FILES[params.tab]) load(params.tab);
if (openBis) dash.setParams({ gear: 'bis' });   // loads its file, then switches
const net = navigator.connection, idle = (fn) => (window.requestIdleCallback ? requestIdleCallback(fn, { timeout: 3000 }) : setTimeout(fn, 300));
if (!net || !(net.saveData || /2g/.test(net.effectiveType || ''))) addEventListener('load', () => setTimeout(() => idle(() => { load('tanks', true); load('healing', true); }), 800));
let w = innerWidth, t; addEventListener('resize', () => { if (innerWidth === w) return; w = innerWidth; clearTimeout(t); t = setTimeout(redraw, 150); });
})();
"""

CSS = """
/* Verdana lookalike for devices without Verdana or Tahoma (Android, ChromeOS, Linux): DejaVu Sans, trimmed to the site's characters (fonts/). Every font list names it after Verdana and Tahoma, so a device that has them never downloads it. */
@font-face{font-family:"DejaVu Sans";src:local("DejaVu Sans"),local("DejaVuSans"),url(/fonts/dejavu-sans-400.woff2) format("woff2");font-weight:400;font-style:normal;font-display:swap}@font-face{font-family:"DejaVu Sans";src:local("DejaVu Sans Bold"),local("DejaVuSans-Bold"),url(/fonts/dejavu-sans-700.woff2) format("woff2");font-weight:700;font-style:normal;font-display:swap}
:root{color-scheme:dark;
  --color-bg:#000000;--color-panel:#0d0d0f;--color-fg:#ffffff;--color-fg-muted:#a39a84;--color-border-line:#b8913f38;
  --font-sans:Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;--font-serif:ui-serif,Georgia,"Times New Roman",serif;
  --ui-border:#6b6f86;--ui-chart-grid:#ffffff14;--ui-chart-axis:#ffffff;--ui-chart-muted:#5f5e5a;--ui-chart-reference:#97958d;--ui-chart-status-critical:#d03b3b;
  --ui-dur-slow:.45s;--ui-font-size-body:.875rem;--ui-font-size-caption:.75rem;--ui-font-size-heading:.9375rem;--ui-font-size-title:1.375rem;
  --ui-font-weight-medium:500;--ui-gap-xs:.375rem;--ui-gap-sm:.5rem;--ui-gap-md:1rem;--ui-gap-lg:1.75rem;
  --ui-pad-xs:.25rem;--ui-pad-sm:.5rem;--ui-pad-md:.75rem;--ui-pad-lg:1rem;--ui-radius:3px;
  --ui-shadow-popover:0 8px 24px #000a;--ui-surface-popover:#0b0c12f5;--ui-text-secondary:#cfc6ae;
  --gold-text:#ffd100;--gold-hi:#ffe14d;--trim:#b8913f;--btn-red:linear-gradient(180deg,#9a1610,#86110b 55%,#740d08);
  --btn-red-hi:linear-gradient(180deg,#b31d15,#9d1810 55%,#88130c);
  --btn-iron:linear-gradient(180deg,#38373a 0%,#2f2f31 45%,#28282a 100%);--btn-iron-hi:linear-gradient(180deg,#444346 0%,#39393b 45%,#313133 100%)}
/* phones and tablets: the buttons in plain colours. An iPhone coming back to the page left some switch buttons' gradients
   undrawn, so they looked black beside the others (owner, 2026-12-26) */
@media (hover:none),(max-width:820px){:root{--btn-red:#86110b;--btn-red-hi:#9d1810;--btn-iron:#2f2f31;--btn-iron-hi:#39393b}}
html{background:var(--color-bg);scrollbar-gutter:stable}   /* as the home page (template2.html): the scrollbar's room always kept, so the page is as wide and the background sits in the same place on every page */
body{margin:0;background:var(--color-bg);color:var(--color-fg);font-family:var(--font-sans);font-size:13px;line-height:1.45;-webkit-text-size-adjust:100%}
#dash-root{max-width:1200px;margin:0 auto;padding:16px 16px 52px;box-sizing:border-box}
@media (max-width:600px){#dash-root{padding:26px 10px 52px}}   /* phones: the top clear of the iPhone's blurred status bar */
/* the red WoW menu button of the main site (template2.html's .xp-link), in the page's bottom right
   corner: "Home" back to the main site */
.xp-quit{position:absolute;right:10px;bottom:8px;z-index:30;width:125px;height:19px;padding:0 0 2px;box-sizing:border-box;   /* the word 1px above the middle, as .xp-link */
  display:flex;align-items:center;justify-content:center;font:700 10px/1 Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;
  color:#ffd100;text-decoration:none;border-radius:2px;background:var(--btn-red);border:1px solid #000;
  /* as the page's switches' picked button (owner, 2026-12-06; a grey iron frame and soft shadowed text until then): the
     switches' gold-brown frame, a faint gold rim inside, gold lettering outlined in black */
  /* since Dec 7, 2026 just the gold frame of .rr-reset (Sim Raid, Copy Link): the inner gold rim, top highlight and drop
     shadow made a double, raised edge (owner) */
  box-shadow:inset 0 0 2px #000a,0 0 0 1px #7a5618,0 0 0 2px #000;
  text-shadow:1px 0 0 #000,-1px 0 0 #000,0 1px 0 #000,0 -1px 0 #000,1px 1px 0 #000,-1px 1px 0 #000,1px -1px 0 #000,-1px -1px 0 #000}
.xp-quit{cursor:var(--cur)!important}   /* the 32px glove, not the page's 2x one (59px): Chrome drops a custom cursor over 32px that wouldn't fit inside the window, so beside the window's bottom / right edge this button showed the arrow and the text cursor (owner, 2026-12-12) */
.xp-quit:hover{color:var(--gold-hi);background:var(--btn-red-hi)}
.xp-quit:active{background:var(--btn-red);padding:2px 0 0}
/* (Raid / Census / Sims buttons stacked above Home removed Dec 7, 2026: the top bar links to them) */
#dash-root{padding-bottom:104px}
@media (max-width:600px){#dash-root{padding-bottom:136px}.xp-quit{right:auto;left:50%;margin-left:-63px;bottom:46px}}   /* phones: centered above the stamp */
/* the WoWSims build the sims ran on, in the page's bottom left corner like the main site's beta version (the WoW login screen) */
body{position:relative;min-height:100vh}
.xp-stamp{position:absolute;left:0;right:0;bottom:8px;z-index:30;font:11px/1.35 Verdana,Tahoma,"DejaVu Sans",sans-serif;color:#ffd100;text-shadow:1px 1px 0 #000,-1px 0 0 #000,0 -1px 0 #000,0 0 3px #000;pointer-events:none;white-space:nowrap;text-align:left;padding-left:10px}
@media (max-width:600px){.xp-stamp{text-align:center;padding-left:0}}   /* phones: centered, under the Home button */
"""

# The main site's look for both pages' boxes and controls, added after each page's own styles (experiment/page.html,
# census.html) so it wins: panels as the main site's sidebar boxes (.sgrp: black edge, thin gold trim, drop shadow), gold
# titles, switches as its red buttons with yellow text (the picked one red, the others iron), fields as its inputs
SKIN = """
.rr-card,.hr-card,.cz-card,.rc-card{background:var(--color-panel);border:1px solid #000;border-radius:3px;
  box-shadow:inset 0 0 0 1px #b8913f66,0 6px 16px #000d,0 0 0 1px #3a2a10}
.rr-cardhead h2,.hr-cardhead h2,.cz-card h2,.cz-root{color:var(--gold-text);font-weight:700;text-shadow:0 1px 0 #000}
.rr .lx-matrix th:first-child button,.hr .lx-matrix th:first-child button{color:var(--gold-text)}   /* the race tables' Race heading in gold, the same size and weight as the spec headings */
.rr-seg,.hr-seg,.cz-seg{border:1px solid #000;border-radius:2px;box-shadow:0 0 0 1px #7a5618,0 0 0 2px #000;gap:0}
/* the unpicked ones as the game's greyed-out buttons (the quest log's Share): flat charcoal, a faint light rim along the
   top, dim grey text; lighter under the pointer */
.rr-seg button,.hr-seg button,.cz-seg button{background:var(--btn-iron);color:#8e8e8e;font-weight:700;
  border-right:1px solid #000;text-shadow:0 1px 0 #000;box-shadow:inset 0 1px 0 #5c5a58,inset 0 -1px 0 #1a1a1a}
.rr-seg button:hover:not(:disabled),.hr-seg button:hover:not(:disabled),.cz-seg button:hover:not(:disabled){color:#d8d8d8;background:var(--btn-iron-hi)}
/* compact: 10px on 14px lines (was 11 on 16, 8px sides) */
.rr-seg button,.hr-seg button,.cz-seg button{font-size:10px;line-height:14px;padding:1px 6px}
/* the picked one: the site's red, with a faint gold rim inside (in place of the black ring, which read as a border) */
.rr-seg button[aria-pressed="true"],.hr-seg button[aria-pressed="true"],.cz-seg button[aria-pressed="true"]{background:var(--btn-red);color:var(--gold-text);
  box-shadow:inset 0 0 0 1px #b8913f59,inset 0 0 2px #000a,inset 0 1px 0 #ff7a5a33;text-shadow:1px 0 0 #000,-1px 0 0 #000,0 1px 0 #000,0 -1px 0 #000,1px 1px 0 #000,-1px 1px 0 #000,1px -1px 0 #000,-1px -1px 0 #000}   /* gold lettering outlined in black on the red */
.rr-seg button[aria-pressed="true"]:hover,.hr-seg button[aria-pressed="true"]:hover,.cz-seg button[aria-pressed="true"]:hover{background:var(--btn-red-hi);color:var(--gold-hi)}
.rr-reset{background:var(--btn-red);color:var(--gold-text);font-weight:700;border:1px solid #000;border-radius:2px;
  box-shadow:inset 0 0 2px #000a,0 0 0 1px #7a5618,0 0 0 2px #000;text-shadow:1px 0 0 #000,-1px 0 0 #000,0 1px 0 #000,0 -1px 0 #000,1px 1px 0 #000,-1px 1px 0 #000,1px -1px 0 #000,-1px -1px 0 #000}
.rr-reset:hover{background:var(--btn-red-hi);color:var(--gold-hi)}
.rr select,.rr input[type="search"],.hr select,.hr input[type="search"],.cz input[type="search"]{background:#0c0d0f;color:#fff;border:1px solid #5b5f68;border-radius:2px;box-shadow:inset 0 1px 3px #000}
.rr-spec:hover,.hr-spec:hover{background:#ffffff0f;border-color:#8a6a2a}.rr-legend button:hover,.hr-legend button:hover{background:#ffffff14;border-color:#ffffff30}.cz-fac button:hover{filter:brightness(1.3)}
.rr-spec[aria-pressed="true"],.hr-spec[aria-pressed="true"]{border-color:#e6b540;box-shadow:inset 0 0 0 1px #e6b540,0 0 8px #ffd10055}
/* icons framed as the home page's class picker (.pk .pi): a black edge, a thin coloured ring, then black again, corners
   only slightly rounded. Spec and class icons ring in silver, race portraits in their faction's colour (Sims: the Top
   Race cards and the race tables; Census: the class and race bars, the race x class table and the combinations list).
   The charts' icons are SVG, framed the same way by lxFrame (experiment.py's head). */
.rr-spec .pic .rr-sicon,.hr-spec .pic .hr-sicon,.cz-row .nm .ic,.cz th img,.cz-list td.nm img,.lg-table td.t img{box-sizing:border-box;border:1px solid #000;border-radius:3px;box-shadow:0 0 0 1px #b8bcc4,0 0 0 2px #000}
.rr-spec .pic .rr-ricon,.hr-spec .pic .hr-ricon,.hr-spec .pic .rr-ricon{outline:0}   /* the cards' older panel-coloured outline covered the faction ring */
.rr-ricon,.hr-ricon,.cz img.race{box-sizing:border-box;border:1px solid #000;border-radius:2px;outline:0;box-shadow:0 0 0 1px #3f7fd9,0 0 0 2px #000}
.rr-ricon[data-fa2="Horde"],.hr-ricon[data-fa2="Horde"],.cz img.race.Horde{box-shadow:0 0 0 1px #d2423b,0 0 0 2px #000}
.rr-ricon[data-fa2="Tie"],.hr-ricon[data-fa2="Tie"]{box-shadow:0 0 0 1px #8a6a2a,0 0 0 2px #000}
.cz td.r img.race,.cz-list td.nm img.race,.lx-matrix td.lx-raceface img{border-radius:2px}
/* the race tables' portraits a size up (1.75em, was 1.5) and centred between the row's lines: top-aligned, with equal
   negative margins that bring them back to the line's height (1.45em), so the row keeps its height at any font size */
.lx-matrix td.lx-raceface img{width:1.75em;height:1.75em;vertical-align:top;margin:-.2em .5em -.1em 1px}
/* the race tables' portraits 22px whatever the table's text size, centred in the row with 4px clear of its lines (their
   faction ring 2px of it; owner, 2026-12-06: 24px pulled 4px into the padding sat unevenly and touched the lines); the
   race x spec grids show them alone */
.lx-matrix td.lx-raceface{padding-top:4px;padding-bottom:4px}
.lx-matrix td.lx-raceface img{width:22px;height:22px;margin:0 .5em 0 1px;vertical-align:middle}
.lx-matrix td.lx-raceonly.lx-raceface img{margin:0}
/* the DPS race x spec grid's headings: each spec's icon, framed as the other icons but ringed in its class colour */
.lx-matrix th img.lx-hicon{display:block;margin:0 auto;width:22px;height:22px;box-sizing:border-box;border:1px solid #000;border-radius:2px;box-shadow:0 0 0 1px var(--sc),0 0 0 2px #000}
/* Census class / race bars: the icon a size up (21px, was 18) in its frame, zoomed in 15% so the icon's own dark edge
   falls outside it (more of the picture shows); the race portrait's frame in its faction's colour. Bars 21px in 25px rows (27px apart, owner
   2026-12-04: on a 925px-tall window the Factions box then ends at the screen's bottom), the frames clear of each other */
.cz-rank{--rowh:25px}.cz-row .bar>i{height:21px}
.cz-row .nm .ic{flex:none;width:21px;height:21px;overflow:hidden;display:block;margin-left:2px}
.cz-row .nm .ic img{display:block;width:100%;height:100%;margin:0;border:0;border-radius:0;box-shadow:none;transform:scale(1.15)}
@media (max-width:600px){.cz-rank{--rowh:22px}.cz-row .bar>i{height:18px}.cz-row .nm .ic{width:18px;height:18px}}   /* phones: a little shorter, so the Races box's last row shows (owner, 2026-12-04) */
.cz-row .nm .ic img.mirror{transform:scale(-1.15,1.15)}
.cz-row .nm .ic:has(> img.race){border-radius:2px;box-shadow:0 0 0 1px #3f7fd9,0 0 0 2px #000}
.cz-row .nm .ic:has(> img.race.Horde){box-shadow:0 0 0 1px #d2423b,0 0 0 2px #000}   /* the tables' portraits had their own rounder corners */
/* the Top Race cards a little roomier (owner, 2026-12-04: the framed portrait on the spec icon's corner looked cluttered):
   larger spec icons, the race portrait set further out on the corner, more space before the names */
.rr-spec,.hr-spec{min-height:3.4rem;padding-top:7px;padding-bottom:7px;padding-left:9px;column-gap:1.4rem}
.rr-spec .pic,.hr-spec .pic{width:2.3rem;height:2.3rem;margin-bottom:8px}
.rr-spec .pic .rr-ricon,.hr-spec .pic .hr-ricon{width:1.75rem;height:1.75rem;right:-15px;bottom:-10px}   /* 1.3rem until 2026-12-24 (owner: tiny) */
.rr-legend button[aria-pressed="true"],.hr-legend button[aria-pressed="true"]{border-color:#b8913f}
/* sizes a step under the page's own: box titles, the race / spec tables (in Tahoma, Verdana's narrower sister, so every
   spec fits a desktop screen) and the Top Race cards */
.rr-cardhead h2,.hr-cardhead h2,.cz .cz-crumbs,.cz h2,.cz #czListCount{font-size:10px}   /* 10px: the longest spec's "Racial Bonus" title (Enhancement Shaman) and its switches share one line in a half-width box */
.rr .lx-matrix,.hr .lx-matrix{font-size:11px;font-family:Tahoma,Verdana,"DejaVu Sans",Geneva,sans-serif}
.cz table{font-family:Tahoma,Verdana,"DejaVu Sans",Geneva,sans-serif}
/* the Healing race table's note lined up with the race portraits above it: the cells' left padding and the portrait's 1px (owner, 2026-12-12) */
#h-matrix .lx-racenote{padding-left:calc(var(--ui-pad-sm) * var(--mz, 1) + 1px)}
/* phones: the race / spec tables a step smaller (iPhones have no Tahoma, so they show the wider Verdana), with tighter
   cells, so more specs fit the screen and the numbers sit under the note's size */
@media (max-width:600px){.rr .lx-matrix,.hr .lx-matrix{font-size:11px}   /* a step up from 9.5px (owner, 2026-12-04: the table scrolls on a phone anyway) */
.rr .lx-matrix td,.hr .lx-matrix td{padding:3px 5px}.rr .lx-matrix th button,.hr .lx-matrix th button{padding:3px 5px}#h-matrix .lx-racenote{padding-left:6px}}   /* the portraits are 1.5em, so they shrink too */
/* phones: the Sim Results by Build table the same (its long headers, "Gain over no racials", may wrap), and the filters
   above the tables a step smaller */
@media (max-width:600px){.rr .lx-detail,.hr .lx-detail,.rr .lg-table,.hr .lg-table{font-size:9.5px;font-family:Tahoma,Verdana,"DejaVu Sans",Geneva,sans-serif}
.rr .lx-detail td,.hr .lx-detail td,.rr .lg-table td,.hr .lg-table td{padding:3px 5px}
.rr .lx-detail th,.hr .lx-detail th,.rr .lg-table th,.hr .lg-table th{vertical-align:bottom}
.rr .lx-detail th button,.hr .lx-detail th button,.rr .lg-table th button,.hr .lg-table th button{white-space:normal;padding:3px 5px;min-width:5.5em}   /* two lines at most */
.rr-card select,.hr-card select,.rr-card input[type=search],.hr-card input[type=search]{font-size:11px;padding:3px 6px}}
.rr-spec .s,.hr-spec .s{font-size:10px}   /* 10.5px until 2026-12-11 (owner: a touch smaller, as the rankings' names) */
.rr-spec .r,.hr-spec .r{font-size:10px}
.rr-spec,.hr-spec{height:auto}   /* min-height and padding: the roomier cards above */
.lx-matrix td:not(:first-child):not(.na){cursor:pointer}
.lx-hlab{background-image:linear-gradient(#ffffff14,#ffffff14)!important}td.lx-hcell{background-image:linear-gradient(#ffffff2e,#ffffff2e)!important;outline:1px solid #ffffffb0;outline-offset:-1px}td.lx-hlab,th.lx-hlab button{color:#fff!important}th.lx-hlab button{text-decoration:underline;text-underline-offset:2px}.lx-hbar{filter:brightness(1.4)}.lx-htxt{filter:brightness(1.4);text-decoration:underline}
.lx-matrix td.lx-mark{outline:2px solid #fff;outline-offset:-2px}
/* Sims vs Logs (lg-table) the same as Sim Results by Build above it; rows 4px above and below the text, 27px (owner, 2026-12-13) */
.rr .lx-detail,.hr .lx-detail,.rr .lg-table,.hr .lg-table{font-size:11px;line-height:1.3}.rr .lx-detail td,.hr .lx-detail td,.rr .lg-table td,.hr .lg-table td{padding-top:4px;padding-bottom:4px}.rr .lx-detail th button,.hr .lx-detail th button,.rr .lg-table th button,.hr .lg-table th button{padding-top:3px;padding-bottom:3px;white-space:nowrap}
.rr select,.rr input[type="search"],.hr select,.hr input[type="search"]{font-size:11px;padding:2px 6px}
/* dropdown menus as the main site's (its class / race pickers): near-black, a bronze edge, gold entries, red under the pointer */
.rr-menu,.hr-menu,.cz-menu{background:#0c0d0f;border:1px solid #8a6a2a;border-radius:3px;box-shadow:0 0 0 1px #000,0 8px 18px #000c;padding:3px;font-size:11px;font-weight:400}
.rr-menu button,.hr-menu button,.cz-menu button{border-radius:2px;color:#ffd100;text-shadow:0 1px 0 #000;font-size:11px}
/* the menus a step smaller: 11px entries, a little less padding, narrower, 16px icons */
.rr-menu,.hr-menu,.cz-menu{min-width:9rem}
.rr-menu button,.hr-menu button,.cz-menu button{padding:2px 6px}
.rr-menu button img,.hr-menu button img,.cz-menu button img{width:16px;height:16px}
.rr-menu button:hover,.rr-menu button:focus-visible,.hr-menu button:hover,.hr-menu button:focus-visible,.cz-menu button:hover,.cz-menu button:focus-visible{
  background:radial-gradient(ellipse 110% 160% at 50% 45%,#b8260f,#6e0e04 60%,#2a0301);outline:none}
.rr-menu button[aria-checked="true"],.hr-menu button[aria-checked="true"],.cz-menu button[aria-checked="true"]{background:#ffffff12}
/* chart text in Tahoma, Verdana's narrower sister (Verdana's width crowds the axis ticks) */
.rr svg text,.hr svg text,.cz svg text{font-family:Tahoma,Verdana,"DejaVu Sans",Geneva,sans-serif}
.rr svg text.lab,.hr svg text.lab{font-family:Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;font-size:11px;font-weight:400;paint-order:stroke;stroke:#000;stroke-width:1.5px;stroke-linejoin:round}   /* names as the main site's class labels: Verdana, outlined in black (the charts measure their labels with this same class) */
.rr svg text.val,.hr svg text.val{font-family:Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;font-size:10px;font-weight:400;fill:#fff;stroke:none;font-variant-numeric:tabular-nums}   /* the value after a bar: 10px regular Verdana, white (owner, 2026-12-04: not bold) (the Census page's shares stay bold, leading an arrow and count), no outline (measured with this class too) */
.rr button:focus-visible,.rr select:focus-visible,.rr input:focus-visible,.hr button:focus-visible,.hr select:focus-visible,.hr input:focus-visible,.cz button:focus-visible{outline-color:var(--gold-hi)}
/* scrollbars inside the boxes (tables, lists, menus) as the game's (its quest log's): a pure black channel in a dark
   brown-grey metal frame, a small flat taupe thumb with rounded corners, and rounded grey metal end buttons, each with a
   gold arrowhead around a red gem, greyed out when there is nothing more to scroll that way */
#dash-root ::-webkit-scrollbar{width:14px;height:14px}
#dash-root ::-webkit-scrollbar-track{background:#000;border:2px solid #3b3529;border-radius:2px;box-shadow:inset 0 0 0 1px #000}
#dash-root ::-webkit-scrollbar-thumb{border:3px solid transparent;border-radius:5px;background:#57544c padding-box;
  box-shadow:inset 0 1px 0 #6b675d,inset 0 -1px 0 #46443e}
#dash-root ::-webkit-scrollbar-thumb:hover{background:#65625a padding-box}
#dash-root ::-webkit-scrollbar-corner{background:#000}
#dash-root ::-webkit-scrollbar-button{display:none}
#dash-root ::-webkit-scrollbar-button:single-button{display:block;width:14px;height:14px;background:center/14px 14px no-repeat}
#dash-root ::-webkit-scrollbar-button:single-button:vertical:decrement{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23fff27a'/%3E%3Cstop offset='.5' stop-color='%23e8b818'/%3E%3Cstop offset='1' stop-color='%238a5a00'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(0 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%233a2600' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%239a1010' stroke='%233a0000' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23ff8a7a'/%3E%3C/g%3E%3C/svg%3E")}
#dash-root .sb-top::-webkit-scrollbar-button:single-button:vertical:decrement{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23d0d0d0'/%3E%3Cstop offset='.5' stop-color='%23858585'/%3E%3Cstop offset='1' stop-color='%23454545'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(0 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%23161616' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%232a2a2a' stroke='%23111111' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23777777'/%3E%3C/g%3E%3C/svg%3E")}
#dash-root ::-webkit-scrollbar-button:single-button:horizontal:increment{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23fff27a'/%3E%3Cstop offset='.5' stop-color='%23e8b818'/%3E%3Cstop offset='1' stop-color='%238a5a00'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(90 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%233a2600' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%239a1010' stroke='%233a0000' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23ff8a7a'/%3E%3C/g%3E%3C/svg%3E")}
#dash-root .sb-right::-webkit-scrollbar-button:single-button:horizontal:increment{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23d0d0d0'/%3E%3Cstop offset='.5' stop-color='%23858585'/%3E%3Cstop offset='1' stop-color='%23454545'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(90 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%23161616' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%232a2a2a' stroke='%23111111' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23777777'/%3E%3C/g%3E%3C/svg%3E")}
#dash-root ::-webkit-scrollbar-button:single-button:vertical:increment{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23fff27a'/%3E%3Cstop offset='.5' stop-color='%23e8b818'/%3E%3Cstop offset='1' stop-color='%238a5a00'/%3E%3C/linearGradient%3E%3C/defs%3E%3Cg transform='translate(0 .9)'%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(180 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%233a2600' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%239a1010' stroke='%233a0000' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23ff8a7a'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")}
#dash-root .sb-bottom::-webkit-scrollbar-button:single-button:vertical:increment{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23d0d0d0'/%3E%3Cstop offset='.5' stop-color='%23858585'/%3E%3Cstop offset='1' stop-color='%23454545'/%3E%3C/linearGradient%3E%3C/defs%3E%3Cg transform='translate(0 .9)'%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(180 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%23161616' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%232a2a2a' stroke='%23111111' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23777777'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")}
#dash-root ::-webkit-scrollbar-button:single-button:horizontal:decrement{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23fff27a'/%3E%3Cstop offset='.5' stop-color='%23e8b818'/%3E%3Cstop offset='1' stop-color='%238a5a00'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(270 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%233a2600' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%239a1010' stroke='%233a0000' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23ff8a7a'/%3E%3C/g%3E%3C/svg%3E")}
#dash-root .sb-left::-webkit-scrollbar-button:single-button:horizontal:decrement{background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cdefs%3E%3ClinearGradient id='f' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%234a494a'/%3E%3Cstop offset='1' stop-color='%232a292a'/%3E%3C/linearGradient%3E%3ClinearGradient id='g' x1='0' y1='0' x2='0' y2='1'%3E%3Cstop offset='0' stop-color='%23d0d0d0'/%3E%3Cstop offset='.5' stop-color='%23858585'/%3E%3Cstop offset='1' stop-color='%23454545'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect x='.5' y='.5' width='13' height='13' rx='3.2' fill='%23000'/%3E%3Crect x='1.4' y='1.4' width='11.2' height='11.2' rx='2.6' fill='url(%23f)' stroke='%236a686a' stroke-width='.7'/%3E%3Cg transform='rotate(270 7 7)'%3E%3Cpath d='M7 2.6 11 9.6 9.2 9.6 7 7.4 4.8 9.6 3 9.6z' fill='url(%23g)' stroke='%23161616' stroke-width='.5' stroke-linejoin='round'/%3E%3Ccircle cx='7' cy='8.4' r='1.35' fill='%232a2a2a' stroke='%23111111' stroke-width='.4'/%3E%3Ccircle cx='6.6' cy='8' r='.4' fill='%23777777'/%3E%3C/g%3E%3C/svg%3E")}
@supports (-moz-appearance:none){#dash-root *{scrollbar-color:#57544c #000}}   /* Firefox only: in Chrome scrollbar-color would switch off the styling above */
/* the ranking boxes' title is their DPS / APM pick: the title, then a gold arrow opening a menu of the two */
.lx-ttl{position:relative;display:flex;align-items:center;gap:6px;min-width:0}
.lx-ttl .lx-cmptitle:not(:has(.rr-crumb)){cursor:pointer}
.lx-ttl .lx-cmptitle:not(:has(.rr-crumb)):hover{color:var(--gold-hi,#ffe14d)}
.lx-modedd{width:18px;height:18px;padding:0;display:grid;place-items:center;border:0;background:none;cursor:pointer;border-radius:2px}
.lx-modedd::before{content:"";border:5px solid transparent;border-top:6px solid #ffd100;border-bottom:0;margin-top:-2px;filter:drop-shadow(0 1px 0 #000)}
.lx-modedd:hover,.lx-modedd[aria-expanded="true"]{background:#ffffff14}
.lx-ttl:has(.rr-crumb) .lx-modedd{display:none}
.lx-crumbdd{margin:0 0 0 .15em;padding:0 .2em;gap:0}   /* the breadcrumb's first part's arrow (the DPS / APM menu): apart from its name, as the build menu's arrow is from its */
.lx-cmpmode{display:none!important}
.rr-note,.hr-note{font:11px/1.45 Tahoma,Verdana,"DejaVu Sans",Geneva,sans-serif}   /* the race x spec tables' footnote at the table's own size */
.rr-note,.hr-note{color:var(--color-fg)}   /* explanatory sentences in white, as the main site writes them; About the Data (white headings over grey text) stays grey */
.rr-note.lx-gainnote,.hr-note.lx-gainnote{color:var(--color-fg-muted)}
.lx-bdsum{color:#fff}.lx-bdcav{margin-left:10px;color:var(--color-fg-muted)}   /* ability breakdown's head line: "Total DPS: x" in white only (owner, 2026-12-07) */
.lx-modemenu{top:100%;left:0;margin-top:4px;min-width:13rem}
/* breadcrumb titles, alike on both pages: every part in the title's bold, the way back in the title's gold, a bronze
   chevron, and each part that opens a menu (a spec, build, race, healer, class) followed by a small gold arrow */
.rr-crumb,.cz-crumb{color:#ffd100;font-weight:700;text-shadow:0 1px 0 #000}
.rr-crumb:hover,.cz-crumb:hover{color:#ffe14d}
/* every breadcrumb's › (Sims, Census, Raid) one size: 18px regular, 5px either side, on a whole pixel so each renders alike (owner, 2026-12-14: 1.4em, 14px, looked soft and a little different in each title) */
.rr-crumbsep,.cz-crumbsep,.rc-crumbs .rr-crumbsep{color:#b8913f;font-size:18px;font-weight:400;line-height:1;margin:0 5px;vertical-align:-2px;position:static;top:auto}
#dash-root .cz-crumbs,#dash-root .cz-crumbs .cz-crumb,#dash-root .cz-crumbs .cz-pick{font-weight:700}
.rr-pick,.hr-pick{gap:.3em}
.rr-pick::after,.hr-pick::after{content:"";flex:none;border:4px solid transparent;border-top:5px solid #ffd100;border-bottom:0;position:relative;top:1px;filter:drop-shadow(0 1px 0 #000)}
/* race names in pure white, as the Census page's (those coloured by faction keep it): the race x spec table, the
   Race Standings legend and the Racial Bonus chart */
.lx-matrix td.lx-raceface,.lx-legend button{color:#fff}
.lx-gains svg text.lab{fill:#fff}
.rr svg text.lab.rk,.hr svg text.lab.rk{stroke-width:1px}   /* the ranking charts' spec names in their class colour, regular weight with a thinner outline (bold read too chunky) */
.rr .lx-speccmp svg text.lab.rk,.rr .lx-apm svg text.lab.rk,.hr svg text.lab.rk{font:600 10px Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;stroke:none}   /* DPS / Healing / Tanks rankings: the spec names as the Top Race cards' (owner, 2026-12-11; 10.5px until later that day), the size of the DPS values after the bars */
.hr svg text.lab.rk{font-size:9.5px}   /* the Healing chart's a step smaller, under its 10px encounter names (owner, 2026-12-11) */
/* phones, alike on Sims (DPS, Healing, Tanks) and Census: a box's switches span the box, two to a row, each half its
   width (a lone one too); a switch with many or long choices (measures, damage levels, encounters) takes the whole
   width. Their buttons share that width, taller and in a larger type so they're easy to tap. */
@media (max-width:600px){
.rr-card .rr-tools,.hr-card .hr-tools,.cz-gsegs{flex:1 1 100%;width:100%;margin-left:0;display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-start}
.rr-card .rr-seg:not([hidden]),.hr-card .hr-seg:not([hidden]),.cz-card .cz-seg:not([hidden]){display:flex;flex:0 0 calc(50% - 4px);box-sizing:border-box;flex-wrap:nowrap;min-width:0}
.rr-card .lx-metric:not([hidden]),.rr-card .lx-measure:not([hidden]),.rr-card .lx-dmetric:not([hidden]),.hr-card .lx-metric:not([hidden]),.hr-card .lx-dmg:not([hidden]),.hr-card .lx-renc:not([hidden]),.cz-card #czMetric{flex-basis:100%}
.rr-card .rr-bdbar .rr-seg:not([hidden]),.hr-card .hr-bdbar .hr-seg:not([hidden]){flex-basis:100%}   /* a breakdown's views (Abilities, Casts...): four names don't fit half the box */
.rr-card .rr-tools :is(.lx-gear,.lx-gearmsg){order:1}.rr-card .rr-tools .lx-gear{margin-inline:auto}.rr-card .rr-tools .lx-measure{order:2}   /* the Gear switch under the targets and fight length (owner, 2026-12-26), centred there (2026-12-31), the Tanks measures last */
.rr-card .rr-tools .lx-measure[data-p="bestMeasure"]{order:-1}   /* but first in Top Race for Each Spec (owner, 2026-12-31) */
:is(.rr-card,.hr-card) .lg-tools{flex:none;width:auto;margin-left:auto}   /* the logs' date stays on the title's row */
.hr-card .hr-tools .lx-dmg{order:-1}   /* the damage levels first, the healer count and fight length sharing the row under them (owner, 2026-12-31) */
.hr-card .hr-tools .lx-rlen{margin-left:auto}   /* Top Race for Each Spec: the fight length, alone in its row, on the right as in the other boxes (owner, 2026-12-31) */
.rr-card .rr-seg button,.hr-card .hr-seg button,.cz-seg button{flex:1 1 auto;min-width:0;font-size:11px;line-height:16px;padding:6px 2px;white-space:nowrap}
.cz-topr .cz-seg button{flex:none;padding:6px 10px}}
/* Sim Results by Build: the build in the title after the spec, in white as the breakdown breadcrumb's build (gold blended into the
   title; spec › build ▾); the talents a small red button as a picked switch (owner, 2026-12-12) */
.lx-dethead .lx-build .rr-pick2,.lx-dethead .lx-build .rr-crumbtxt{color:#fff}
.rr-card a.lx-dtal{display:inline-flex;align-items:center;gap:4px;align-self:center;font-size:10px;line-height:14px;font-weight:700;padding:1px 6px;color:var(--gold-text);text-decoration:none;
  text-shadow:1px 0 0 #000,-1px 0 0 #000,0 1px 0 #000,0 -1px 0 #000,1px 1px 0 #000,-1px 1px 0 #000,1px -1px 0 #000,-1px -1px 0 #000;
  background:var(--btn-red);border:1px solid #000;border-radius:2px;box-shadow:0 0 0 1px #7a5618,0 0 0 2px #000,inset 0 0 0 1px #b8913f59,inset 0 1px 0 #ff7a5a33;margin:0 2px}   /* red, as a picked switch button (owner, 2026-12-12) */
.rr-card a.lx-dtal b{color:inherit;font-weight:700}
.rr-card a.lx-dtal:hover{background:var(--btn-red-hi);color:var(--gold-hi)}
/* on a phone: the titles fill their first line before a second (the browser evened the two out), the targets on the left as in the
   other boxes, the talents beside them on the right, the same width and height (owner, 2026-12-31) */
@media (max-width:600px){.rr-cardhead h2,.hr-cardhead h2{text-wrap:wrap}
.rr-cardhead .rr-filters:has(.lx-dtal){gap:8px;width:100%}
.rr-card a.lx-dtal:not([hidden]){order:1;flex:0 0 calc(50% - 4px);box-sizing:border-box;justify-content:center;margin:0;padding:6px 2px;font-size:11px;line-height:16px;white-space:nowrap}
.rr-card .lx-dmetric{order:-1}   /* the measures first, as in Top Race for Each Spec (owner, 2026-12-31) */
#t-matrix .rr-tools .lx-fight{margin-left:auto}}   /* the Tanks race table has no target buttons: its fight length on the right all the same, as in the other boxes (owner, 2026-12-31) */
/* its column headings in the site's gold (owner, 2026-12-12), the sorted one brighter */
.rr .lx-detail th button,.rr .lx-detail th button:hover,.rr .lg-table th button,.rr .lg-table th button:hover,.hr .lg-table th button,.hr .lg-table th button:hover{color:var(--gold-text)}
.rr .lx-detail th[aria-sort] button,.rr .lg-table th[aria-sort] button,.hr .lg-table th[aria-sort] button{color:var(--gold-hi)}
/* the fold button before a box's title (Sims, Census, Raid): the main site's Talent Info + button (`.tal-step` in
   template2.html) made small, with a + while folded and a − while open (owner, 2026-12-14, from their mockup: the gold
   chevron read as part of the gold › breadcrumbs after it; a +/- badge as the main site's sidebar was tried on 2026-12-12).
   The + / − is that button's own 12px bold Verdana glyph (8px wide, 7 tall, a 2px upright, a 1px crossbar, outlined 1px
   in black as its text-shadow does), drawn pixel for pixel as backgrounds: typed, it was placed apart from the box and
   sat a pixel off whenever the box fell on a half pixel. Since 2026-12-15 (owner's mockup) the − is a pixel narrower,
   7px, and the + is two of those − bars crossed (a 1px upright, 7 tall, outlined as the crossbar), in a 15 x 15 box so
   both centre exactly (3px all round). A 6px drawn +, thicker and outlined, looked small and fat (owner). The 24px
   button stays the click area */
.rr-fold,.hr-fold,.cz-fold,.rc-fold{--fg:#ffd100;opacity:1}
.rr-fold:hover,.hr-fold:hover,.cz-fold:hover,.rc-fold:hover{--fg:#ffe14d;background:none}
.rr-fold::before,.hr-fold::before,.cz-fold::before,.rc-fold::before{content:"";display:block;box-sizing:border-box;width:15px;height:15px;padding:0;border:1px solid #000;border-radius:2px;
  transform:none!important;transition:none;filter:none;box-shadow:inset 0 0 2px #000a;background:linear-gradient(var(--fg),var(--fg)) center/7px 1px no-repeat,linear-gradient(#000,#000) center/9px 1px no-repeat,linear-gradient(#000,#000) center/7px 3px no-repeat,var(--btn-red)}
.rr-fold:hover::before,.hr-fold:hover::before,.cz-fold:hover::before,.rc-fold:hover::before{background:linear-gradient(var(--fg),var(--fg)) center/7px 1px no-repeat,linear-gradient(#000,#000) center/9px 1px no-repeat,linear-gradient(#000,#000) center/7px 3px no-repeat,var(--btn-red-hi)}
.rr-card.collapsed .rr-fold::before,.hr-card.collapsed .hr-fold::before,.cz-card.collapsed .cz-fold::before,.rc-card.collapsed .rc-fold::before{background:linear-gradient(var(--fg),var(--fg)) center/7px 1px no-repeat,linear-gradient(var(--fg),var(--fg)) center/1px 7px no-repeat,linear-gradient(#000,#000) center/9px 1px no-repeat,linear-gradient(#000,#000) center/7px 3px no-repeat,linear-gradient(#000,#000) center/1px 9px no-repeat,linear-gradient(#000,#000) center/3px 7px no-repeat,var(--btn-red)}
.rr-card.collapsed .rr-fold:hover::before,.hr-card.collapsed .hr-fold:hover::before,.cz-card.collapsed .cz-fold:hover::before,.rc-card.collapsed .rc-fold:hover::before{background:linear-gradient(var(--fg),var(--fg)) center/7px 1px no-repeat,linear-gradient(var(--fg),var(--fg)) center/1px 7px no-repeat,linear-gradient(#000,#000) center/9px 1px no-repeat,linear-gradient(#000,#000) center/7px 3px no-repeat,linear-gradient(#000,#000) center/1px 9px no-repeat,linear-gradient(#000,#000) center/3px 7px no-repeat,var(--btn-red-hi)}
"""

# The game greys a scroll arrow once there is nothing more to scroll that way. Chrome doesn't mark those buttons
# (:disabled only means the whole scrollbar is off), so this marks each scrolling box in #dash-root at its ends
# (sb-top / sb-bottom / sb-left / sb-right), which SKIN's arrow rules read. Run on scroll, on resize and when the
# page redraws (a new table or list), a moment later.
# One hover look for both pages (Sims and Census), so whatever the cursor is over shows:
# - a table (the race x spec tables, Sim Results by Build, the census race x class table and combinations list): the value
#   under the cursor lit and framed, nothing else (not its row's name or column heading); a heading or name lights
#   itself.
# - a chart bar (any SVG shape with a hover or click handler, not a chart-wide hit area): the bar brighter, and the
#   labels and icons on its line (the spec name, the value, the race portrait) brighter, the text underlined.
HOVER_JS = """<script>(() => {
  const TABLES = '.lx-matrix, .lx-detail, .lg-table, #czTable, #czList';
  let lit = [];
  const light = (el, c) => { el.classList.add(c); lit.push([el, c]); };
  const clear = () => { for (const [el, c] of lit) el.classList.remove(c); lit = []; };
  const handled = (el) => el.__on && el.__on.some((o) => /^(mouse(move|over|enter)|click)$/.test(o.type));
  document.addEventListener('mouseover', (e) => {
    clear();
    const t = e.target;
    const cell = t.closest && t.closest('td, th');
    const table = cell && cell.closest(TABLES);
    if (table) {
      if (cell.tagName === 'TH') { if (cell.closest('thead')) light(cell, 'lx-hlab'); return; }
      // a value lights itself only; the row's name (its first cell that isn't just a number: the combinations list
      // starts with the rank) lights as a name
      const tr = cell.parentElement, name = [...tr.cells].find((c) => !/^[\d.,%+−\-\s#]*$/.test(c.textContent)) || tr.cells[0];
      light(cell, cell === name ? 'lx-hlab' : 'lx-hcell');
      return;
    }
    let svg = t.ownerSVGElement;
    while (svg && svg.ownerSVGElement) svg = svg.ownerSVGElement;   // the outer drawing (a bar can sit in a nested svg)
    if (!svg) return;
    // a hit area marked data-hl (the Healing tab's encounter names) lights only its own label (data-hl-label)
    const only = t.getAttribute && t.getAttribute('data-hl');
    if (only) { svg.querySelectorAll(`[data-hl-label="${only}"]`).forEach((x) => light(x, 'lx-htxt')); return; }
    if (!/^(rect|path|circle|polygon|line)$/.test(t.tagName) || !handled(t)) return;
    const r = t.getBoundingClientRect(), s = (svg.getBoundingClientRect().height ? svg : svg.parentElement).getBoundingClientRect();
    if (!r.height || (s.height && r.height > s.height * 0.6)) return;   // a chart-wide hit area (the line charts' guide), not a bar
    // a see-through hit area (a row's whole width) isn't lit itself: the drawn bars, labels and icons on its line are
    const seen = (x) => { const f = getComputedStyle(x).fill; return f !== 'none' && f !== 'transparent' && !/^rgba\(.*,\s*0\)$/.test(f); };
    const top = r.top - 1, bot = r.bottom + 1;
    svg.querySelectorAll('text, image, rect, path').forEach((x) => {
      const q = x.getBoundingClientRect(), mid = (q.top + q.bottom) / 2;
      if (!q.height || (s.height && q.height >= s.height * 0.6) || mid < top || mid > bot) return;
      if (x.tagName === 'text') light(x, 'lx-htxt');
      else if (x.tagName === 'image') light(x, 'lx-hbar');
      else if ((x === t || q.top >= top && q.bottom <= bot) && seen(x)) light(x, 'lx-hbar');
    });
  });
  document.addEventListener('mouseleave', clear);
})();</script>"""

# Touch screens, Sims and Census (owner, 2026-12-24: a tapped button's tooltip stayed over the page until the next tap):
# - a tap on a button only does what the button does; holding it (0.45 sec, as on Raid and the talents) shows its tooltip
#   and leaves the button alone. A tap on a greyed-out button, which does nothing, shows it (it says why it is greyed out).
# - a chart's bar or a table's cell shows its tooltip on a tap; a second tap in the same spot, a tap anywhere else, a
#   scroll, or a redraw that takes the bar away closes it.
# A tap sends the page one made-up mousemove, which is what the tooltips listen to, so this stops or sends that event
# before they see it. Census keeps its own second tap (data-tip).
TOUCH_JS = """<script>(() => {
  const TIPS = '.rr-tip, .hr-tip, .cz-tip, #czTip', BTN = 'button:not(:disabled):not([aria-disabled="true"])';
  let timer = 0, last = 0, held = 0, pass = false, x0 = 0, y0 = 0, on = null, open = null;
  const shown = () => [...document.querySelectorAll(TIPS)].some((t) => !t.hidden);
  const close = () => {
    // the bar's own mouseleave, so a chart's guide line goes with its tooltip
    for (let n = on && on.el; n && n !== document.body && !(n.tagName === 'BUTTON'); n = n.parentElement) n.dispatchEvent(new MouseEvent('mouseleave'));
    document.querySelectorAll(TIPS).forEach((t) => { t.hidden = true; }); on = null;
  };
  document.addEventListener('touchstart', (e) => {
    clearTimeout(timer); last = Date.now(); held = 0;
    const t = e.touches[0]; x0 = t.clientX; y0 = t.clientY;
    open = on && shown() ? on : null; close();
    const b = e.touches.length === 1 && e.target.closest && e.target.closest('button');
    if (b) timer = setTimeout(() => {
      held = Date.now(); pass = true;
      e.target.dispatchEvent(new MouseEvent('mousemove', { bubbles: true, clientX: x0, clientY: y0, view: window }));
      pass = false; if (!shown()) held = 0; else on = { el: e.target, x: x0, y: y0 };
    }, 450);
  }, { passive: true, capture: true });
  document.addEventListener('touchmove', (e) => { const t = e.touches[0]; if (Math.hypot(t.clientX - x0, t.clientY - y0) > 10) clearTimeout(timer); }, { passive: true, capture: true });
  for (const ev of ['touchend', 'touchcancel']) document.addEventListener(ev, () => { clearTimeout(timer); last = Date.now(); if (held) held = last; }, { passive: true, capture: true });
  document.addEventListener('mousemove', (e) => {
    if (pass || Date.now() - last > 1200) return;   // a held button's, or a real mouse
    const again = open && !document.getElementById('czTip') && open.el === e.target && Math.hypot(e.clientX - open.x, e.clientY - open.y) < 24;
    open = null;
    if (again || held || e.target.closest && e.target.closest(BTN)) { e.stopImmediatePropagation(); return; }
    on = { el: e.target, x: e.clientX, y: e.clientY };
  }, true);
  document.addEventListener('click', (e) => {
    if (held && Date.now() - held < 700) { held = 0; e.preventDefault(); e.stopImmediatePropagation(); return; }   // the tap that ends a hold
    if (Date.now() - last > 1200) return;
    for (const ms of [0, 150, 500]) setTimeout(() => { if (on && !on.el.isConnected) close(); }, ms);
  }, true);
  document.addEventListener('contextmenu', (e) => { if (Date.now() - last < 1200 && e.target.closest('button')) e.preventDefault(); });
})();</script>
<style>@media (hover: none) { button, button img { -webkit-touch-callout: none; -webkit-user-select: none; user-select: none; } }</style>"""

SCROLL_JS = """<script>(() => {
  const mark = (el) => {
    const v = el.scrollHeight > el.clientHeight + 1, h = el.scrollWidth > el.clientWidth + 1, c = el.classList;
    c.toggle('sb-top', v && el.scrollTop <= 0); c.toggle('sb-bottom', v && el.scrollTop + el.clientHeight >= el.scrollHeight - 1);
    c.toggle('sb-left', h && el.scrollLeft <= 0); c.toggle('sb-right', h && el.scrollLeft + el.clientWidth >= el.scrollWidth - 1);
  };
  // The long tables (Sim Results by Build, All Race/Class Combinations...) end on a row line, so no half-cut row peeks
  // out under the scrollbar's down arrow: their height is the heading plus as many whole rows as their CSS limit holds.
  const fit = (el) => {
    if (el.dataset.cap === undefined) el.dataset.cap = parseFloat(getComputedStyle(el).maxHeight) || 0;
    const cap = +el.dataset.cap, head = el.querySelector('thead'), row = el.querySelector('tbody tr');
    if (!cap || !row) return;
    const hh = head ? head.getBoundingClientRect().height : 0, rh = row.getBoundingClientRect().height;
    if (rh > 0) el.style.maxHeight = Math.round(hh + Math.max(1, Math.floor((cap - hh) / rh)) * rh) + 'px';
    el.classList.toggle('sbv', el.scrollHeight > el.clientHeight + 1);   // a scrollbar showing: the table reaches the box's right edge for it (CSS .tall.sbv)
  };
  const root = document.getElementById('dash-root');
  const all = () => { for (const el of root.querySelectorAll('.rr-scroll.tall, .hr-scroll.tall, .cz-scroll.tall')) fit(el);
    for (const el of root.querySelectorAll('div, table, ul, ol, section, pre')) {
    const s = getComputedStyle(el); if (/auto|scroll/.test(s.overflowX + s.overflowY)) mark(el); } };
  let t = 0; const later = () => { clearTimeout(t); t = setTimeout(all, 150); };
  document.addEventListener('scroll', (e) => { if (e.target instanceof Element && root.contains(e.target)) mark(e.target); }, true);
  addEventListener('resize', later); new MutationObserver(later).observe(root, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'hidden'] });   // a box folded open counts too later();
})();</script>"""

# The WoWSims Forever commit the DPS and tank sims ran on, and its date (shown bottom left). WoWSims has no release
# number for it: its version tags stop at v0.0.140 (September), on another line of history.
SIMS_BUILD, SIMS_DATE = '30d602a', 'Dec 30 2026'
# The Healing tab's sim (ForeverHealing-TC): the game build its data is from and the day that data was updated, shown in
# the same corner while the Healing tab is open.
HEAL_BUILD, HEAL_DATE = '71091 + Dec 15 tuning', 'Dec 25 2026'


# The site's background: one file for every page, images/bg.jpg (build.py writes it from bg.jpg), so a browser that has it from
# one page has it for all. Its content's hash is in the address, so a new picture shows at once; absolute, because the 404 page
# is shown at any depth. Along the top, 540px tall, repeated across.
BGURL = '/images/bg.jpg?v=' + hashlib.sha1(open('bg.jpg', 'rb').read()).hexdigest()[:10]
SITE_BG = f'body{{background:url("{BGURL}") top center/auto 540px repeat-x,var(--color-bg)}}'

# The home page's Hallow's End theme (its pumpkin button, saved as localStorage "theme" = "w") carries over to the Sims and
# Census pages: the same graveyard background, placed as template2.html's body.hallow.has-bg rule places it.
HALLOW_BG = ('html.hallow body{background:linear-gradient(#0000 300px,#000000b8 380px,#000000cc 440px,#000000de 460px,#000 488px) 0 0/100% 540px no-repeat,url("images/hallow-bg2.jpg") center calc(540px - max(100vw,1298px)*.4162)/max(100%,1298px) auto no-repeat,var(--color-bg)}')
HALLOW_JS = '<script>try{if(localStorage.getItem("theme")==="w"&&!matchMedia("(max-width:820px)").matches)document.documentElement.classList.add("hallow")}catch(e){}</script>'


def theme_buttons():
    """The home page's three theme buttons (Alliance, Horde, Hallow's End), bottom left over the version stamp as on the
    main site, for the Sims, Census and Raid pages (owner, 2026-12-21: the theme changed little there but the background,
    so it can be picked there too). The buttons' pictures are template2.html's own; a pick is saved as the main site's
    localStorage "theme" and turns html.hallow (HALLOW_BG) on or off; the pumpkin rings the same bell. Phones (up to
    820px) have no themes and no buttons, as on the main site (owner, 2026-12-26)."""
    import re
    t = open('template2.html', encoding='utf-8').read()
    m = re.search(r'<div class="faction-pick" role="group" aria-label="Theme">.*?</div>', t, re.S)
    css = ('<style>.xp-theme{position:absolute;left:10px;bottom:46px;z-index:30;display:flex;gap:8px;align-items:center}'
           '.xp-theme button{width:30px;height:30px;padding:0;border:2px solid #000;border-radius:4px;overflow:hidden;background:#111;cursor:pointer;'
           'box-shadow:0 0 0 1px #8a6a2a,0 3px 8px #000c;opacity:.55;filter:grayscale(.6)}'
           '.xp-theme button img{width:100%;height:100%;object-fit:cover;display:block}'
           '.xp-theme button:hover{opacity:.9;filter:none}'
           '.xp-theme button[aria-pressed="true"]{opacity:1;filter:none;box-shadow:0 0 0 2px #ffd100,0 0 10px #ffd10099,0 3px 8px #000c}'
           'html.hallow .xp-theme button#thHallow[aria-pressed="true"]{box-shadow:0 0 0 2px #ff9a1f,0 0 12px #ff9a1fbb,0 3px 8px #000c}'
           '@media (max-width:820px){.xp-theme{display:none}}</style>')
    # absolute picture addresses: a shared raid is shown at /raid/<id>
    html = m.group(0).replace('class="faction-pick"', 'class="xp-theme"').replace('src="images/', 'src="/images/')
    assert 'src="/images/icons/' in html and 'zamimg' not in html, html
    js = ('<script>(function(){const b=id=>document.getElementById(id);let bell=null;'
          'const set=(f,click)=>{const hw=f==="w",was=document.documentElement.classList.contains("hallow");'
          'document.documentElement.classList.toggle("hallow",hw);'
          'b("thAlly").setAttribute("aria-pressed",f==="a");b("thHorde").setAttribute("aria-pressed",f==="h");b("thHallow").setAttribute("aria-pressed",hw);'
          'if(hw&&click&&!was){try{bell=bell||new Audio("/sounds/undertaker-bell.mp3");bell.currentTime=0;bell.volume=.15;bell.play().catch(()=>{});}catch(e){}}'
          'if(click)try{localStorage.setItem("theme",f);}catch(e){}};'
          'const phone=matchMedia("(max-width:820px)"),saved=()=>{if(phone.matches)return "h";try{return localStorage.getItem("theme")||"h";}catch(e){return "h";}};'
          'set(saved());phone.addEventListener("change",()=>set(saved()));b("thAlly").onclick=()=>set("a",true);b("thHorde").onclick=()=>set("h",true);b("thHallow").onclick=()=>set("w",true);})();</script>')
    return css + html + js


BUILD_NAMES = {'Fury (Pre-BiS)': 'Fury DW', 'Fury 2H (Pre-BiS)': 'Fury 2H', 'Arms (Pre-BiS)': 'Arms', 'Moonkin Pre-BiS': 'Moonkin',
               'Pre-BiS (Balanced)': 'Balanced', 'Pre-BiS (Offensive)': 'Offensive'}
BUILD_DEFAULT = {'Feral Bear': 'Bear', 'Feral Druid': 'Bear', 'Protection Paladin': 'Protection'}


def trim(data):
    """Leaves out what the page never reads (the source files keep it all), so it loads less."""
    def drop(id, *keys):
        for pre in ('', 'bis_'):
            for r in data.get(pre + id, []):
                for k in keys: r.pop(k, None)
    # Sim Results by Build at 2 to 5 targets reads simsTargets / tankRunsTargets, which hold every race
    for k in ('targets', 'tankTargets', 'bis_targets', 'bis_tankTargets'): data.pop(k, None)
    drop('timeline', 'runs', 'timelineDps', 'setup'); drop('tankTimeline', 'runs', 'timelineDps', 'setup')
    drop('tankRuns', 'death'); drop('tankRunsTargets', 'death'); drop('apm', 'fightOnly')
    data['healRace'] = [r for r in data['healRace'] if r[6] >= 3]   # healing.js RACE_LEVELS: the two hardest damage levels
    data['healTeam'] = [r for r in data['healTeam'] if (r['size'], r['n']) != (20, 2)]   # healing.js HEALER_COUNTS: 3 or 4 in a 20-man
    # alone in a 20-man: only Sims vs Logs reads those rows (logs.js: the healing per second)
    data['healSolo'] = [r if r['size'] != 20 else {k: r[k] for k in ('cls', 'size', 'enc', 'fight', 'level', 'dps', 'eff')} for r in data['healSolo']]
    # Sims vs Logs, 99th percentile: single-target bosses, and the healers' parses of every boss (logs.js)
    for z in data['logs']['zones']:
        z['bosses'] = [{k: {p: v[p] for p in v if p == '99'} if k in ('dps', 'tank', 'heal') else v for k, v in b.items()
                         if b['profile'] == 'single' or k not in ('dps', 'tank')} for b in z['bosses']]


def used_icons(js, names):
    """The embedded ability icons (ability_icons.js, apm_icons.js) less the ones no dataset's ability uses."""
    maps = {}
    for m in re.finditer(r'Object\.entries\((\{.*?\})\)\.map', js): maps.update(json.loads(m.group(1)))
    files = {ic for n, ic in maps.items() if n in names}
    return re.sub(r'(ABILITY_ICON_FILES(?: = |, ))(\{.*?\})(;|\);)', lambda m: m.group(1) + json.dumps({k: v for k, v in json.loads(m.group(2)).items() if k in files}, separators=(',', ':')) + m.group(3), js)


# names the sims give an ability that the game calls something else
ABILITY_ALIAS = {'Deep Wound': 'Deep Wounds', 'Hellfire Effect': 'Hellfire', 'Judgement of the Crusader': 'Seal of the Crusader'}
# no ability behind them: their name shows the row's numbers
NO_TIP = {'Melee', 'Melee (off hand)', 'Mana gained', 'Rage gained', 'Other'}


def ability_tips(uses, talents, spells):
    """window.ABILITY_TIPS: what each ability the page names is, for its tooltip (ability_icons.js). uses: {(name, class,
    whether a pet's)}; talents and spells: build.py's data and spellbook, whose texts the other pages show. In order: the
    hand-traced sources (experiment/ability_tips.json, sync_ability_tips.py) for that class, the class's own spells (top
    rank), its talents (all points in), racials, the sources for any class, then other classes' spells and talents (a
    Paladin's aura on a Druid). -> ({name or name#class or name#pet: {r: rank, f: item it comes from, m: cost / range /
    cast / cooldown lines, t: text}}, names with none)"""
    made = json.load(open('experiment/ability_tips.json', encoding='utf-8'))
    racials = {t[0]: t for r in json.load(open('racials.json', encoding='utf-8')) for t in r['traits'] + r.get('priest', [])}
    def source(key):
        s = made.get(key)
        if not s: return None
        t = {'t': s['text']}
        if s['from'].startswith('Enchant: '): t['r'] = 'Weapon enchant'
        elif s['from'] != key.split('#')[0]: t['f'] = s['from']
        return t
    def spell(cls, name):
        row = next((x for x in spells[cls]['spells'] if x[0] == name), None)
        if not row: return None
        _, _, text, m = row[7][-1] if len(row) > 7 and row[7] else (0, 0, row[5], {})
        return {'r': row[4], 't': text, 'm': [[m.get('c', ''), m.get('r', '')], [m.get('t', ''), m.get('cd', '')]]}
    def talent(cls, name):
        for tr in talents[cls]['trees']:
            for x in tr['t']:
                if x[3] == name:
                    lines = (talents[cls].get('tm', {}).get(name) or [[]])[-1]
                    return {'r': f'Talent, rank {x[2]}' if x[2] > 1 else 'Talent', 't': x[9][-1] if x[9] else x[5], 'm': [[*l, ''][:2] for l in lines]}
    def find(name, cls):
        judge = re.match(r'Judgement of (?!the Crusader)(.+)', name)
        for c in [cls] + [c for c in spells if c != cls and 'spells' in spells[c] and c in talents]:
            t = spell(c, name) or (judge and spell(c, 'Seal of ' + judge.group(1))) or talent(c, name)
            if t:
                if judge or name == 'Seal of the Crusader':   # a Seal's second paragraph is what judging it does
                    t = {'t': t['t'].split('\n\n')[-1]} if '\n\n' in t['t'] else t
                return t
            if c == cls:
                if name in racials: return {'r': 'Racial', 't': racials[name][3], 'm': [[racials[name][2].replace(' · ', ', '), '']]}
                if source(name): return source(name)
    out, none = {}, set()
    for name, cls, pet in sorted(uses):
        base = name.split(' · ')[0]
        if base in NO_TIP: continue
        key = name + ('#pet' if pet else '#' + cls)
        t = source(key) or (source(f'{base}#{cls}') if not pet else None) or find(ABILITY_ALIAS.get(base, base), cls)
        if not t: none.add(name); continue
        t['m'] = [m for m in t.get('m', []) if m[0] or m[1]]
        out[key] = {k: v for k, v in t.items() if v}
    # one copy under the plain name where every class's is the same
    for name in {k.split('#')[0] for k in out}:
        keys = [k for k in out if k.split('#')[0] == name]
        if all(out[k] == out[keys[0]] for k in keys):
            t = out[keys[0]]
            for k in keys: del out[k]
            out[name] = t
    return out, sorted(none)


def build(head_extra='', talents=None, spells=None):
    D = 'experiment/'
    bg = SITE_BG + HALLOW_BG
    page = open(D + 'page.html', encoding='utf-8').read()
    assert page.count(f'WoWSims Forever {SIMS_BUILD} (') == 2, 'About the Data (DPS and Tanks) names another WoWSims version than SIMS_BUILD'
    data = {f[:-5]: json.load(open(D + 'data/' + f, encoding='utf-8')) for f in sorted(os.listdir(D + 'data')) if f.endswith('.json')}
    # Builds named as builds: WoWSims' preset names tag the gear ("Fury (Pre-BiS)"), which says nothing here (the Gear switch
    # says which gear), and its tank presets are "Default" (owner, 2026-12-11; the Raid page's RC_BUILDN too)
    def rename(o):
        if isinstance(o, list):
            for x in o: rename(x)
        elif isinstance(o, dict):
            b = o.get('build')
            if isinstance(b, str):
                o['build'] = BUILD_DEFAULT.get(o.get('spec'), b) if b == 'Default' else BUILD_NAMES.get(b, b)
            for x in o.values():
                if isinstance(x, (list, dict)): rename(x)
    rename(data)
    # The sims call the bear tank "Feral Bear"; the Tanks tab names it Feral Druid (its icon stays the bear's: page.html's
    # TANK_ICON, apm.js). The DPS tab's cat "Feral Druid" is in other datasets, and the APM rows are told apart by role.
    for k, rows in data.items():
        if k.removeprefix('bis_').startswith('tank'):   # (bis_: the Gear switch's Raid BiS copies)
            data[k] = json.loads(json.dumps(rows, ensure_ascii=False).replace('"Feral Bear"', '"Feral Druid"'))
        elif k in ('apm', 'bis_apm'):
            for r in rows:
                if r.get('role') == 'tank' and r.get('spec') == 'Feral Bear':
                    r['spec'] = 'Feral Druid'
    # every ability a breakdown, timeline, press count or healer names (either gear), for used_icons
    names, uses = {s[0] for r in data['healSolo'] for s in r['spells']}, set()
    cls_of = lambda spec: spec.split()[-1].lower()
    uses |= {(s[0], {'disc': 'priest', 'holy': 'priest'}.get(r['cls'], r['cls']), False) for r in data['healSolo'] for s in r['spells']}
    for k, rows in data.items():
        k = k.removeprefix('bis_')
        if k in ('breakdown', 'tankBreakdown'): uses |= {(a[0], cls_of(r['spec']), bool(a[1])) for r in rows for a in r['abilities']}
        elif k == 'apm': uses |= {(a[0], cls_of(r['spec']), False) for r in rows for a in r['presses']}
        elif k in ('timeline', 'tankTimeline'): uses |= {(n, cls_of(r['spec']), False) for r in rows for n in [*r['names'], *(c[0] for c in r['casts'])]}
        if k in ('breakdown', 'tankBreakdown'): names |= {a[0] for r in rows for a in r['abilities']}
        elif k == 'apm': names |= {a[0] for r in rows for a in r['presses']}
        elif k in ('timeline', 'tankTimeline'): names |= {n for r in rows for n in r['names']} | {c[0] for r in rows for f in ('casts', 'pre', 'damage') for c in r.get(f) or []}
    tips, none = ability_tips(uses, talents, spells)
    print('no tooltip for:', none)   # trace it, and add it to sync_ability_tips.py
    trim(data)
    # each build's talents, which Sim Results by Build links to: in the page, the rest of the setups loaded when opened
    for k in ('setup', 'tankSetup', 'bis_setup', 'bis_tankSetup'):
        if k in data: data[k.replace('setup', 'talents').replace('Setup', 'Talents')] = [{f: r[f] for f in ('spec', 'build', 'cls', 'points', 'talents')} for r in data[k]]
    data = json.loads(re.sub('|'.join(RACE_NAME), lambda m: RACE_NAME[m[0]], json.dumps(data, ensure_ascii=False)))
    crawl = pagetext.section(pagetext.sims(data))   # for crawlers
    # the datasets loaded when first needed (dash.data), each file's address carrying its content's hash, so a page never
    # reads an older cached copy
    out = {'bis': {k: data.pop(k) for k in [k for k in data if k.startswith('bis_')]}}
    for f, ids in LAZY.items(): out[f] = {k: data.pop(k) for k in ids}
    files = {}
    os.makedirs('../web', exist_ok=True)
    for f, sets in out.items():
        text = json.dumps(sets, ensure_ascii=False, separators=(',', ':'))
        files[f] = {'url': f'/sims-{f}.json?v={hashlib.sha1(text.encode()).hexdigest()[:10]}', 'ids': list(sets)}
        with open(f'../web/sims-{f}.json', 'w', encoding='utf-8', newline='\n') as h: h.write(text)
    # the page's scripts run once its markup is in place, each in its own scope; a script file loads once
    scripts, seen = [], set()
    def take(m):
        src = re.search(r'src="([^"]+)"', m.group(1))
        if src:
            if src.group(1) not in seen:
                seen.add(src.group(1)); js = open(D + src.group(1), encoding='utf-8').read()
                if src.group(1) == 'ability_icons.js': js += '\nwindow.ABILITY_TIPS = ' + json.dumps(dict(sorted(tips.items())), ensure_ascii=False, separators=(',', ':')) + ';\n'
                scripts.append(used_icons(js, names) if src.group(1) in ('ability_icons.js', 'apm_icons.js') else js)
        else:
            scripts.append(m.group(2))
        return ''
    markup = re.sub(r'<script([^>]*)>(.*?)</script>', take, page, flags=re.S)
    js = ''.join('<script>\n(() => {\n' + s.replace('</script', '<\\/script') + '\n})();\n</script>\n' for s in scripts)
    # as a string for JSON.parse, which browsers read much faster than the same thing as code
    blob = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    for a, b in (('\\', '\\\\'), ("'", "\\'"), ('<', '\\x3c'), ('\u2028', '\\u2028'), ('\u2029', '\\u2029')): blob = blob.replace(a, b)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<script>/* iPhone Safari zooms into a text field under 16px when tapped and never zooms back; maximum-scale stops that (pinch-zoom still works on iOS). Apple devices only: on Android it would block pinch-zoom (as template2.html) */
if(/iP(hone|ad|od)/.test(navigator.userAgent)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1))document.querySelector('meta[name="viewport"]').content="width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover";</script>
<title>Simulations – Forever Info</title>
<link rel="canonical" href="https://foreverinfo.io/sims">
<link rel="icon" type="image/png" sizes="32x32" href="favicon.png">
{HALLOW_JS}<style>{CSS}{bg}{OLDFRAME_HEAD_CSS}</style>
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>
<!-- Wowhead's tooltips on the Character setup's item, enchant and buff links (left as the page draws them) -->
<script>const whTooltips = {{colorLinks: false, iconizeLinks: false, renameLinks: false}};</script>
<script src="https://wow.zamimg.com/js/tooltips.js" async></script>
<!-- On a phone or tablet Wowhead shows a link's tooltip on the first tap and opens it on a second (a long press brings up
     the phone's own link menu), but only for links already on the page when its script loads. The setup and casts
     views are drawn later, so hand it each new link (it skips one it already has; on a computer it does nothing). -->
<script>new MutationObserver(() => {{ clearTimeout(window.whTouchT); window.whTouchT = setTimeout(() => {{ const t = window.WH && WH.Tooltips; if (t && t.attachTouchTooltips) t.attachTouchTooltips(document.body); }}, 150); }}).observe(document.documentElement, {{ childList: true, subtree: true }});</script>
<!-- The charts' icons (SVG images) framed as the home page's class picker and the page's other icons: a black edge on
     the icon, a thin ring (silver for a spec, the faction's colour for a race), then black. x, y, size and colour are
     numbers / strings or functions of the datum. The frame reaches 2px past the icon, so its chart doesn't clip it. -->
<script>window.lxFrame = (g, x, y, s, color) => {{
  const f = (v) => (typeof v === 'function' ? v : () => v), X = f(x), Y = f(y), S = f(s), C = f(color);
  const ring = (o, w, c, rx) => g.append('rect').attr('x', (d) => X(d) - o).attr('y', (d) => Y(d) - o).attr('width', (d) => S(d) + 2 * o).attr('height', (d) => S(d) + 2 * o)
    .attr('rx', rx).attr('fill', 'none').style('stroke', c).attr('stroke-width', w).attr('pointer-events', 'none');
  ring(-0.5, 1, '#000', 1.5); ring(0.5, 1, C, 2); ring(1.5, 1, '#000', 2.5);
  const svg = g.node() && g.node().ownerSVGElement; if (svg) svg.style.overflow = 'visible';
}};
window.LX_SILVER = '#b8bcc4';
window.lxFaction = (f) => (f === 'Horde' ? '#d2423b' : f === 'Tie' ? '#8a6a2a' : '#3f7fd9');</script>
<script>window.__PARAMS = {json.dumps(dict(PARAMS, **top_spec_params(data)))}; window.__FILES = {json.dumps(files)}; window.__DATA = JSON.parse('{blob}');</script>
<script>{RUNTIME}</script>
{pagetext.HEAD}{head_extra}</head>
<body>
<div id="dash-root">
{markup}
{crawl}</div>
<style>{SKIN}{OLDFRAME_CSS}</style>
{oldframe('', OF_PAGES, cur='sims')}
{OLDFRAME_JS}
{SCROLL_JS}
{HOVER_JS}
{TOUCH_JS}
{theme_buttons()}
<div class="xp-stamp" data-heal="ForeverHealing-TC Build {HEAL_BUILD}<br>{HEAL_DATE}">WoWSims Version {SIMS_BUILD}<br>{SIMS_DATE}</div>
<a class="xp-quit" href="/">Home</a>
{js}</body>
</html>
"""


# ---- every page appears all at once (owner, 2026-12-25: their parts came one by one). The scripts that fill a page come
# late in a big file, so its empty boxes showed first, then what's in them, the frame's pictures and the lights. Only the
# background shows until the scripts have run and the pictures are here (and whatever else a page adds to window.holdFor, a
# list of promises). Those are waited for at most 0.6 s, and 3 s after the start whatever is there shows, so a slow line
# gets the page piece by piece rather than nothing. build.py puts it in each finished page.
_HOLD_IMG = [('topnav-bg.gif', ''), ('topnav-topbg.gif', '')] + [(f, '(min-width:761px)') for f in ('page-bg-top.jpg', 'ironframe-bg.jpg',
    'search-left.gif', 'search-bg.gif', 'search-right.gif')] + [('gryph-left.gif', '(min-width:1160px)'), ('gryph-right.gif', '(min-width:1160px)'), ('statue-full.jpg', '(min-width:1480px)')]
_HOLD_HEAD = '<style>.hold body>*{opacity:0!important}</style><script>document.documentElement.classList.add("hold");window.unhold=()=>document.documentElement.classList.remove("hold");setTimeout(unhold,3000)</script>\n'
_HOLD_PICS = ''.join(f'<link rel="preload" as="image" href="/images/oldsite/{f}"' + (f' media="{m}"' if m else '') + '>\n' for f, m in _HOLD_IMG)
_HOLD_END = """<script>addEventListener('DOMContentLoaded', () => {
  const urls = [...document.querySelectorAll('link[rel=preload][as=image]')].filter((l) => !l.media || matchMedia(l.media).matches).map((l) => l.href);
  for (const e of document.querySelectorAll('[style*="url("]')) { const m = e.offsetParent && /url\\(["']?([^"')]+)/.exec(e.style.backgroundImage); if (m) urls.push(m[1]); }
  const pics = [...new Set(urls)].map((u) => { const i = new Image(); i.src = u; return i; });
  for (const i of document.images) if (i.offsetParent && i.loading !== 'lazy') pics.push(i);
  Promise.race([Promise.allSettled([...pics.map((i) => i.decode()), ...(window.holdFor || [])]), new Promise((r) => setTimeout(r, 600))]).then(unhold);
});</script>
"""


def hold(html, frame=True):
    """the finished page, made to appear all at once; frame: it wears the 2008 frame (all but the home page)"""
    vp = '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
    assert html.count(vp) == 1 and html.count('</body>') == 1
    return html.replace(vp, vp + _HOLD_HEAD + (_HOLD_PICS if frame else '')).replace('</body>', _HOLD_END + '</body>')


# ---- the 2008 worldofwarcraft.com frame (owner, 2026-12-06; tried on the Raid page first): its exact images, saved from
# the Wayback Machine's copy of 16 May 2008 in images/oldsite/ (topnav-bg.gif / topnav-topbg.gif / topnav-div.gif: the
# blue global bar, /shared/global/menu/topnav/; page-bg-top.jpg: the leather trim, spikes and studded iron under it, shown
# down to the iron's edge (below that the image carries the Burning Crusade's fel-green band, left out); ironframe-bg.jpg:
# the studded iron strip at the bottom; search-*.gif: the search box's frame; statue-full.jpg: the Burning Crusade statue, whole (the old site's statue-left.jpg, cut off on its right, is kept),
# left of the content). At the top, the blue bar with gold links, the iron under it with the search box on the spikes
# (search this page, or pick another page to open it there in a new tab), the content starting right under the iron; at
# the bottom, the iron strip over the version stamp, the red buttons and the old site's footer links (Online
# Privacy Policy, Legal Documents, Policies: pageinfo.html's pages), the statue standing on the strip left of the content on a window wide enough to keep it clear. Phones: the
# blue bar and its links only.
OLDFRAME_CSS = """
:root{--of-w:1000px;--sat:env(safe-area-inset-top,0px)}   /* the content's width, the top bar's and the search's with it; the old site's page was 981px */
/* iPhone (viewport-fit=cover, 2026-12-12): Safari runs the page up under the status bar and blurs what is there, which
   smeared the blue bar's links. The status bar's strip is black (--sat tall, 0 everywhere else), the bar's own black top
   band running up into it (its 2px light top line left out, so there is no seam), the links below the clock; the strip
   stays black while the page scrolls (html::before), so nothing scrolls blurred under the clock. The page's sides clear
   the notch in landscape */
body{padding-left:env(safe-area-inset-left,0px);padding-right:env(safe-area-inset-right,0px)}
.of-top{position:absolute;left:0;right:0;top:0;z-index:40;box-sizing:content-box;height:25px;padding-top:var(--sat);border-bottom:1px solid #000;
  background:linear-gradient(#000,#000) 0 0/100% var(--sat) no-repeat,url("/images/oldsite/topnav-bg.gif") 50% calc(var(--sat) - min(var(--sat),2px)) repeat-x,linear-gradient(#082a49,#082a49) 0 100%/100% 2px no-repeat,#000}   /* black under the images: iOS 26 Safari paints the status bar in a fixed header's background colour (blue until 2026-12-12), so it is black there and the bar fades from it into blue (owner); the bar's bottom 2px, under the image raised 2px on an iPhone, its last rows' blue */
.of-top::before{content:"";position:absolute;inset:var(--sat) 0 0;background:url("/images/oldsite/topnav-topbg.gif") no-repeat 50% calc(0px - min(var(--sat),2px));pointer-events:none}
html::before{content:"";position:fixed;left:0;right:0;top:0;z-index:100;height:var(--sat);background:#000;pointer-events:none}   /* the status bar's strip stays black as the page scrolls under it */
html:has(#landing:not([hidden]))::before{content:none}   /* the home page: its forest runs up under the clock */
.of-in{position:relative;max-width:var(--of-w);height:100%;margin:0 auto;padding:0 16px;box-sizing:border-box;display:flex;align-items:center;justify-content:flex-end}
.of-links{display:flex;align-items:center}
.of-links a{font:bold 11px Tahoma,Verdana,sans-serif;color:#d0a803;text-decoration:none;padding:2px;margin:0 13px}
.of-links a:hover{color:#fff}
.of-links img{width:5px;height:9px}
.of-iron{position:absolute;left:0;right:0;z-index:39;height:15px;background:#000 url("/images/oldsite/ironframe-bg.jpg") repeat-x 0 0}
.of-iron.t{top:calc(26px + var(--sat));height:58px;background:#000 url("/images/oldsite/page-bg-top.jpg") repeat-x 0 0}   /* the image's top 58px: trim, spikes, studded iron */
/* the gryphons at the iron's two ends (owner, 2026-12-07): the old forums' account-creation frame's gryph-left.gif /
   gryph-right.gif (68x80, Wayback Machine 3 Jul 2006), their feet level with the iron's bottom edge, their heads over the blue bar
   (the iron drawn over it, z-index 40, later in the page); only on a window wide enough to keep them clear of the top search */
.of-iron.t{z-index:40}
.of-iron.t::before,.of-iron.t::after{content:"";position:absolute;bottom:0;width:68px;height:80px;pointer-events:none;display:none}
.of-iron.t::before{left:0;background:url("/images/oldsite/gryph-left.gif")}
.of-iron.t::after{right:0;background:url("/images/oldsite/gryph-right.gif")}
@media (min-width:1160px){.of-iron.t::before,.of-iron.t::after{display:block}}
.of-search{position:absolute;top:calc(29px + var(--sat));right:16px;z-index:41;display:flex;height:34px}   /* on the spikes, as the old site's (3px under the blue bar) */
.of-sw{position:absolute;left:0;right:0;top:0;z-index:41;pointer-events:none}
.of-sw .of-in{display:block;height:0;pointer-events:none}
.of-search{pointer-events:auto}
.of-search .l{width:16px;background:url("/images/oldsite/search-left.gif")}
.of-search .m{display:flex;align-items:center;gap:5px;padding:0 3px 0 2px;background:url("/images/oldsite/search-bg.gif") repeat-x}
.of-search .r{width:8px;background:url("/images/oldsite/search-right.gif")}
.of-search input,.of-search select{box-sizing:border-box;height:19px;margin-top:1px;background:#040d1a;border:1px solid #7f7f7f;color:#ffac04;font:10px Verdana,Tahoma,"DejaVu Sans",sans-serif;border-radius:0}   /* 10px, near the old site's 10px Arial */
.of-search input{width:170px;padding:0 4px}
.of-search input:focus,.of-search select:focus{outline:1px solid #ffac04;outline-offset:-1px}
.of-search select{width:96px;padding:0 2px;cursor:pointer}
.of-search .go{height:20px;margin-top:1px;padding:0 12px;font:700 10px/1 Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;color:#ffd100;border-radius:2px;cursor:pointer;
  background:linear-gradient(180deg,#9a1610,#86110b 55%,#740d08);border:1px solid #000;box-shadow:inset 0 0 2px #000a,0 0 0 1px #7a5618,0 0 0 2px #000;   /* the gold frame of the pages' red buttons (.rr-reset: Sim Raid, Copy Link; owner, 2026-12-07) */
  text-shadow:1px 0 0 #000,-1px 0 0 #000,0 1px 0 #000,0 -1px 0 #000,1px 1px 0 #000,-1px 1px 0 #000,1px -1px 0 #000,-1px -1px 0 #000}
.of-search .go:hover{color:#ffe14d;background:linear-gradient(180deg,#b31d15,#9d1810 55%,#88130c)}
#dash-root{max-width:var(--of-w);padding-top:calc(84px + var(--sat))}   /* the content right under the iron */
.of-iron.b{bottom:88px}
#dash-root{padding-bottom:103px}   /* the last box ends on the iron (88 + its 15px) */
#dash-root>:last-child,#dash-root>:last-child>:last-child{margin-bottom:0}
/* the Sims and Census pages' top row as their title bar: the page's name (.of-title) and its tabs / filters, a box of its own, so the content starts on the iron as the Raid page's */
.rr-top,.cz-top{box-sizing:border-box;width:auto;padding:4px 8px;background:var(--color-panel);border:1px solid #000;border-radius:3px;box-shadow:inset 0 0 0 1px #b8913f66,0 6px 16px #000d,0 0 0 1px #3a2a10}
.of-title{margin:0;font:700 13px/1.2 Verdana,Tahoma,"DejaVu Sans",Geneva,sans-serif;color:#ffd100;text-shadow:0 1px 0 #000,0 0 4px #000;white-space:nowrap;padding-left:4px}   /* the page's name, in the top box */
/* Sims, wider than a phone (owner's mockup, 2026-12-06): no title box; the role tabs and faction crests stand over the iron
   at the first box's top-left corner, as the old site's logo, and the first box starts on the iron; on the iron itself, clear of
   the box's title, in the search box's frame (its three images, mirrored, 48px tall so the 30px icons and the picked one's glow sit well inside, its foot level with the search box's (63px), its top over the blue bar's lower part), its left end on the box's left border as the search
   box's right end is on the right one (owner, 2026-12-06) */
@media (min-width:761px){.rr-top{position:absolute;z-index:41;top:calc(15px + var(--sat));height:48px;left:max(27px,calc(50% - var(--of-w)/2 + 27px));width:auto;margin:0;padding:6px 10px 0;box-sizing:border-box;
    align-items:center;gap:8px;background:url("/images/oldsite/search-bg.gif") 0 0/auto 48px repeat-x;border:0;border-radius:0;box-shadow:none}
  .rr-top::before,.rr-top::after{content:"";position:absolute;top:0;height:48px;transform:scaleX(-1);background-size:100% 100%!important}   /* the search box's caps, mirrored: square end outside, the slant facing the page as the search box's does */
  .rr-top::before{left:-11px;width:11px;background:url("/images/oldsite/search-right.gif")}
  .rr-top::after{right:-23px;width:23px;background:url("/images/oldsite/search-left.gif")}
  .rr-top>.of-title{display:none}
  .rr-top .rr-tabs,.rr-top .rr-fac{gap:8px}.rr-top .rr-fac{margin-left:16px}
  .rr-top .rr-tabs button,.rr-top .rr-fac button{width:30px;height:30px}}
.rr-top .rr-fac button{overflow:hidden}.rr-top .rr-fac button img{transform:scale(1.2)}   /* the crests zoomed past the black edge drawn into their images */
.of-statue{display:none;position:absolute;bottom:103px;left:calc(50% - var(--of-w)/2 + 16px - 276px);width:420px;height:420px;z-index:-1;pointer-events:none;
  background:url("/images/oldsite/statue-full.jpg") 0 0/100% 100%}
/* the whole statue (the owner's image, 2026-12-06; drawn at 2x): the old site's statue-left.jpg was cut off on its right,
   hidden under the content, which showed in the gaps between our boxes. Same size and place as the old one (hood, robe's
   left side and foot where they were), its right side running on behind the boxes (z-index -1, the body isolated so its
   black background stays under it) */
body{isolation:isolate}
@media (min-width:1480px){.of-statue{display:block}}   /* only where it stands clear of the content (--of-w 1000) */
.of-foot{position:absolute;left:50%;bottom:34px;transform:translateX(-50%);z-index:30;text-align:center;white-space:nowrap;font:11px/1.45 Arial,Helvetica,sans-serif;color:#8f8f8f}
.of-foot a{color:#ffb100;font-weight:bold;text-decoration:underline}
.of-foot a:hover{color:#fff}
/* the results dropdown under the search box (Talents / Spellbook picked): one of the site's boxes (SKIN's cards: near
   black, a thin gold trim), icons framed as the site's (black, silver ring, black), names in gold, class in its colour */
.of-res{position:absolute;left:16px;top:31px;width:300px;max-height:330px;overflow-y:auto;padding:3px;box-sizing:border-box;z-index:42;
  background:#0d0d0f;border:1px solid #000;border-radius:3px;box-shadow:inset 0 0 0 1px #b8913f66,0 6px 16px #000d,0 0 0 1px #3a2a10;
  scrollbar-width:thin;scrollbar-color:#6b5426 #0d0d0f}
.of-res[hidden]{display:none}
.of-res .hit{display:flex;align-items:flex-start;gap:6px;width:100%;margin:0;padding:2px 5px;background:none;border:1px solid transparent;border-radius:2px;text-align:left;cursor:pointer;
  font:10px/1.3 Verdana,Tahoma,"DejaVu Sans",sans-serif;color:#fff}
.of-res .hit:hover,.of-res .hit.on{background:#ffffff0f;border-color:#8a6a2a}
.of-res img{width:18px;height:18px;flex:none;margin:2px;box-sizing:border-box;border:1px solid #000;border-radius:3px;box-shadow:0 0 0 1px #b8bcc4,0 0 0 2px #000}
.of-res .n{display:block;font-weight:700;color:#ffd100;text-shadow:0 1px 0 #000}
.of-res .s{display:block;font-size:9px;color:var(--c,#a39a84)}
.of-res .x{display:block;margin-top:1px;font-size:9px;line-height:1.3;color:#a39a84}
.of-res .x b{color:#fff;font-weight:400}
.of-res .none{padding:5px 7px;font:italic 10px Verdana,Tahoma,"DejaVu Sans",sans-serif;color:#a39a84}
.of-res .more{padding:3px 7px 2px;font:9px Verdana,Tahoma,"DejaVu Sans",sans-serif;color:#a39a84;border-top:1px solid #b8913f38;margin-top:2px}
@media (max-width:760px){.of-sw,.of-iron,.of-foot{display:none}}
/* phones (2026-12-12): the blue bar fixed at the top. iOS 26 Safari blurs a band under the status bar, deeper than the
   status bar itself, over whatever scrolls there, which still smeared the bar's links with the black strip above them;
   a fixed bar touching the top is taken as the page's header and gets a hard edge in its own colours instead */
@media (max-width:760px){.of-top{position:fixed}}
@media (max-width:820px){.of-in{justify-content:center}}   /* the links in the bar's middle (owner, 2026-12-26) */
/* Sims on a phone (owner, 2026-12-12): no title box, the role tabs and faction crests on their own over the first box */
@media (max-width:760px){.rr-top{background:none;border:0;box-shadow:none;margin-left:auto;margin-right:auto;justify-content:center;padding:2px 0}
  .rr-top>.of-title{display:none}}
@media (max-width:600px){#dash-root{padding-top:calc(36px + var(--sat));padding-bottom:136px}.of-links a{margin:0 9px}}   /* phones: room for the buttons stacked over the stamp (experiment.CSS) */
"""


# the frame's content width, in each page's head: the pages draw their charts while they load, before OLDFRAME_CSS (after
# the content) applies, and Census fitted its bar labels to the old 1200px until this (they ran past the box's edge)
OLDFRAME_HEAD_CSS = ':root{--of-w:1000px}#dash-root{max-width:var(--of-w)}'


# the top search's page picker on pages with no search of their own (Sims, Census, the 404 and footer pages)
OF_PAGES = [('talents', 'Talents', '/'), ('spellbook', 'Spellbook', '/spellbook'), ('racials', 'Racials', '/racials')]


def oldframe(here, pages, own='', cur=None):
    """The 2008 frame's markup: the top bar (gold links, the search box with its page picker: `pages` is a list of
    (value, label, address), `here` the value of this page; `own`: the id of the page's own search box, which the top
    one drives while `here` is picked; `cur`: this page's address ('raid'; '' for the home page), left out of the gold links; None for a page that isn't one of them), the iron strips, the statue
    and the footer. OLDFRAME_JS runs the search."""
    opts = ''.join(f'<option value="{v}" data-href="{h}"{" selected" if v == here else ""}>{l}</option>' for v, l, h in pages)
    div = '<img src="/images/oldsite/topnav-div.gif" alt="">'
    links = div.join(f'<a href="{h}">{t}</a>' for h, t in (('/', 'ForeverInfo.io'), ('/census', 'Census'), ('/raid', 'Raid'), ('/sims', 'Sims')) if cur is None or h != '/' + cur)
    return ('<div class="of-top"><div class="of-in"><nav class="of-links" aria-label="Site">'
            f'{links}</nav></div></div>'
            '<div class="of-iron t"></div>'
            f'<div class="of-sw"><div class="of-in"><form class="of-search" id="ofSearch" role="search" data-here="{here}" data-own="{own}"><span class="l"></span><span class="m">'
            '<input id="ofQ" type="search" aria-label="Search" spellcheck="false" autocomplete="off">'
            f'<select id="ofWhere" aria-label="Where to search">{opts}</select><button type="submit" class="go">Search</button></span><span class="r"></span>'
            '<div class="of-res" id="ofRes" role="listbox" hidden></div></form></div></div>'
            '<div class="of-iron b"></div><div class="of-statue"></div>'
            '<div class="of-foot"><a href="/privacy">Online Privacy Policy</a> | <a href="/legal">Legal Documents</a> | <a href="/policies">Policies</a>'
            '<br>&copy;2026 Forever Info Entertainment. All rights reserved.</div>')


# The top search's behaviour (oldframe's form#ofSearch). The page's own value (data-here): typing drives the page's own
# search box (data-own), whose highlights clear when another page is picked. Talents / Spellbook: a dropdown of matching
# names from search-index.json (build.py: every talent and spellbook spell, loaded once); a pick (click, arrows + Enter,
# or Search for the first) opens the class page or its spellbook in a new tab and leaves the name in localStorage
# ("ofSearch": {page, q, pick, t}), which template2.html reads to open that talent or spell. Nothing goes in the address:
# the main site reads a #hash as an old link.
OLDFRAME_JS = """<script>(() => {
  const f = document.getElementById("ofSearch"); if (!f) return;
  const q = document.getElementById("ofQ"), w = document.getElementById("ofWhere"), res = document.getElementById("ofRes");
  const own = f.dataset.own && document.getElementById(f.dataset.own);   // data-here can change: the main site sets it per section (ofSetHere)
  const COL = { druid: "#FF7C0A", hunter: "#AAD372", mage: "#3FC7EB", paladin: "#F48CBA", priest: "#FFFFFF", rogue: "#FFF468", shaman: "#3190ee", warlock: "#a1a2ff", warrior: "#d7b285" };
  const CLS = k => k[0].toUpperCase() + k.slice(1);
  const esc = t => String(t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  let idx = null, hits = [], on = -1;
  const here = () => w.value === f.dataset.here;
  const ph = () => { q.placeholder = here() && f.dataset.here === "raid" ? "Search spells" : "Search " + w.selectedOptions[0].textContent.toLowerCase(); };
  const toOwn = v => { if (own && own.value !== v) { own.value = v; own.dispatchEvent(new Event("input")); } };
  const close = () => { res.hidden = true; on = -1; };
  async function load() { if (!idx) { try { const r = await fetch("/search-index.json"); idx = r.ok ? await r.json() : {}; } catch (e) { idx = {}; } } return idx; }
  // every word typed must be somewhere in the name, class, tree or text; the name's matches first (exact, then starting
  // with it, then holding it), then the class / tree's, then the text's, which show the words in their sentence
  const norm = t => t.trim().toLowerCase().split(" ").filter(Boolean).join(" "), words = v => v.split(" ");
  function rank(x, v, ws) {
    const n = x[0].toLowerCase(), ct = (x[1] + " " + x[3]).toLowerCase(), t = (x[4] || "").toLowerCase();
    if (!ws.every(k => n.includes(k) || ct.includes(k) || t.includes(k))) return -1;
    if (n === v) return 0; if (n.startsWith(v)) return 1; if (n.includes(v)) return 2;
    if (ws.every(k => n.includes(k))) return 3; if (ws.every(k => n.includes(k) || ct.includes(k))) return 4; return 5;
  }
  function snip(t, ws) {   // about 90 characters of the text around the first word found, the words in white
    const lo = t.toLowerCase(); let i = Math.min(...ws.map(k => { const j = lo.indexOf(k); return j < 0 ? 1e9 : j; }));
    if (i > 1e8) return ""; let a = Math.max(0, i - 30), b = Math.min(t.length, a + 90);
    if (a > 0) a = t.indexOf(" ", a) + 1 || a;
    const part = t.slice(a, b), pl = part.toLowerCase(); let out = "", p = 0;   // (no regex: this is a Python string)
    for (;;) { let at = -1, len = 0;
      for (const k of ws) { const j = pl.indexOf(k, p); if (j >= 0 && (at < 0 || j < at || (j === at && k.length > len))) { at = j; len = k.length; } }
      if (at < 0) break; out += esc(part.slice(p, at)) + "<b>" + esc(part.slice(at, at + len)) + "</b>"; p = at + len; }
    out += esc(part.slice(p));
    return (a > 0 ? "…" : "") + out.trim() + (b < t.length ? "…" : "");
  }
  const MAX = 30;
  async function show() {
    const v = norm(q.value);
    if (here() || !v) { hits = []; close(); return; }
    const kind = w.value === "talents" || w.value === "racials" ? w.value : "spells", race = kind === "racials";
    const list = (await load())[kind] || [];
    if (norm(q.value) !== v) return;   // typed on while it loaded
    const ws = words(v);
    const all = list.map(x => [rank(x, v, ws), x]).filter(r => r[0] >= 0)
      .sort((a, b) => a[0] - b[0] || a[1][0].localeCompare(b[1][0]) || a[1][1].localeCompare(b[1][1]));
    hits = all.slice(0, MAX).map(r => r[1]); on = -1;
    res.innerHTML = hits.length ? all.slice(0, MAX).map(([r, x], i) => `<button type="button" class="hit" role="option" data-i="${i}" style="--c:${race ? x[5] : COL[x[1]]}"><img src="/images/icons/${esc(x[2])}.jpg" alt="" onerror="this.style.visibility='hidden'"><span><span class="n">${esc(x[0])}</span><span class="s">${race ? esc(x[3]) : CLS(x[1]) + (x[3] ? " (" + esc(x[3]) + ")" : "")}</span>${r >= 5 && x[4] ? `<span class="x">${snip(x[4], ws)}</span>` : ""}</span></button>`).join("")
        + (all.length > MAX ? `<div class="more">${all.length - MAX} more: type more to narrow it down</div>` : "")
      : `<div class="none">No ${kind} found.</div>`;
    res.hidden = false;
  }
  function go(x) {
    const page = w.value, v = x ? x[0] : q.value.trim();
    try { localStorage.setItem("ofSearch", JSON.stringify({ page, q: v, pick: !!x, t: Date.now() })); } catch (e) {}
    const href = !x ? w.selectedOptions[0].dataset.href : page === "talents" ? "/" + x[1] : page === "racials" ? "/racials?" + x[1] : "/spellbook?" + x[1];
    if (window.ofGo) { close(); window.ofGo({ page, q: v, pick: !!x }, href); return; }   // the main site: there, in this tab
    window.open(href, "_blank", "noopener"); close();
  }
  const mark = () => res.querySelectorAll("button.hit").forEach((b, i) => { b.classList.toggle("on", i === on); if (i === on) b.scrollIntoView({ block: "nearest" }); });
  ph();
  // the main site's sections (template2.html): v the picker's value for the section shown ("" on the home page), label
  // for a section the picker doesn't list (Legacy, Class Changes), added at its top while that section is shown
  window.ofSetHere = (v, label) => {
    for (const o of [...w.options]) if (o.dataset.extra && o.value !== v) o.remove();
    if (v && label && ![...w.options].some(o => o.value === v)) { const o = new Option(label, v); o.dataset.extra = "1"; w.prepend(o); }
    f.dataset.here = v || ""; if (v) w.value = v; else if (!w.value) w.selectedIndex = 0;
    if (here() && own) q.value = own.value; ph(); close();
  };
  w.addEventListener("change", () => { ph(); toOwn(here() ? q.value : ""); show(); });
  q.addEventListener("input", () => { if (here()) toOwn(q.value); show(); });
  q.addEventListener("focus", show);
  if (own) own.addEventListener("input", () => { if (here()) q.value = own.value; });
  q.addEventListener("keydown", e => {
    if (res.hidden || !hits.length) { if (e.key === "Escape") close(); return; }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); on = e.key === "ArrowDown" ? (on + 1) % hits.length : on <= 0 ? hits.length - 1 : on - 1; mark(); }
    else if (e.key === "Escape") close(); });
  res.addEventListener("mousedown", e => e.preventDefault());   // keep the box focused
  res.addEventListener("click", e => { const b = e.target.closest("button[data-i]"); if (b) go(hits[+b.dataset.i]); });
  document.addEventListener("click", e => { if (!f.contains(e.target)) close(); });
  f.addEventListener("submit", e => { e.preventDefault(); const v = q.value.trim();
    if (here()) { toOwn(v); const sec = own && own.closest("section"); if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" }); return; }
    if (on >= 0 && hits[on]) go(hits[on]); else if (hits.length) go(hits[0]); else if (v) go(null); });
})();</script>"""
