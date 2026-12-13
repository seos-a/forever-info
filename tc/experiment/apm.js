// Actions per Minute by Spec, shown in each tab's ranking box when its DPS / APM switch is on APM (it uses the box's
// target count and fight length buttons). DPS and Tanks read the `apm` dataset (WoWSims runs counting every press, each
// build's best race at 1 target, simmed with that race at 1 to 5 targets; rows without `targets` are 1 target); (The Healing tab shows casts per minute as a measure in its Each Healer Alone box.) Clicking a spec shows what it presses,
// damage-meter style: each ability's school colour (from the ability breakdowns), striped when it works over time.
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const CLASS_OF = { Druid: 'druid', Hunter: 'hunter', Mage: 'mage', Paladin: 'paladin', Priest: 'priest', Rogue: 'rogue', Shaman: 'shaman', Warlock: 'warlock', Warrior: 'warrior', Bear: 'druid' };
// Grouped by class, then spec, as the DPS view's spec menu lists them.
const byClass = (a, b) => (CLASS_OF[a.split(' ').pop()] || '').localeCompare(CLASS_OF[b.split(' ').pop()] || '') || a.localeCompare(b);
// Item procs the sim counts as casts though nobody presses them (older runs; the harness's shape_apm.py now leaves them out).
const PROC = new Set(["Alcor's Sunrazor"]);
const CLASS_COLOR = { druid: '#FF7C0A', hunter: '#AAD372', mage: '#3FC7EB', paladin: '#F48CBA', rogue: '#FFF468', shaman: '#0070DD', warlock: '#8788EE', warrior: '#C69B6D' };
const specColor = (s) => { if (CLASS_OF[s.split(' ').pop()] === 'priest') return '#FFFFFF'; const c = CLASS_COLOR[CLASS_OF[s.split(' ').pop()]]; return c ? `color-mix(in srgb, ${c} 85%, var(--color-fg))` : 'var(--color-fg)'; };
// WoW's combat-log school colours, as the damage breakdowns use them.
const SCHOOL_COLOR = { Physical: '#c79c6e', Holy: '#ffe680', Fire: '#ff8a1f', Nature: '#5fd35f', Frost: '#7fdcff', Shadow: '#9d8cff', Arcane: '#ff8cf2' };
const RACE_NAME = { 'High Order Skyborne': '(A) Skyborne', 'Windshaper Skyborne': '(H) Skyborne', 'Alliance Skyborne': '(A) Skyborne', 'Horde Skyborne': '(H) Skyborne' };
const raceName = (r) => RACE_NAME[r] || r;
const list = (v) => (typeof v === 'string' ? JSON.parse(v) : v || []);
const fightText = (f, lens) => (f === 'all' ? `averaged over ${lens}` : `${f / 60} minute fights`);

// One ranking box per tab (spec: the param of the spec whose breakdown the ranking view has open): its dataset, how it picks each spec's build, the ability breakdowns that give each press
// its school and kind, and the filters it reads (each tab's own: the Healing and Tanks tabs prefix theirs with h and t).
const TANK_TITLE = { tps: 'Threat Per Second', dtps: 'Damage Taken Per Second', tmi: 'Spikes', dps: 'Damage Per Second' };
// pin / race / specTab: the DPS view's build and race picked (from its breadcrumb or the builds table) and its view switch.
const BOXES = [
  { tab: 'dps', id: 'speccmp', mode: 'cmpMode', fight: 'specFight', targets: 'specTargets', view: 'apmView', spec: 'specView', pin: 'specBuild', race: 'specRace', specTab: 'specTab', source: 'apm', role: 'dps', by: 'dps', title: () => 'Damage Per Second', bd: 'breakdown', lens: '1, 2, 3 and 5 minute fights' },
  { tab: 'tanks', id: 't-speccmp', mode: 'tCmpMode', fight: 'tSpecFight', targets: 'tSpecTargets', view: 'tApmView', spec: 'tSpecView', pin: 'tSpecBuild', race: 'tSpecRace', specTab: 'tSpecTab', source: 'apm', role: 'tank', minH: 3 * 40 + 22, by: 'tps', title: (q) => TANK_TITLE[q.tMeasure] || TANK_TITLE.dps, measure: 'tMeasure', measures: ['dps', 'tps', 'dtps', 'tmi'], bd: 'tankBreakdown', lens: '1, 2, 3 and 5 minute fights' },
];

// Each spec at the chosen fight length (All: averaged over the four), on the build that does most damage (tanks: threat),
// or the build picked in the DPS view (pin: "spec|build"). Each keeps its spec's builds, best first, for the build menu.
function specItems(b, rows, fight, pin, targets) {
  const pick = rows.filter((r) => (fight === 'all' || String(r.fight) === fight) && (r.targets || 1) === targets);
  const acc = new Map();
  for (const r of pick) {
    const spec = r.spec;
    if (!spec) continue;
    const k = spec + '|' + (r.build || '');
    if (!acc.has(k)) acc.set(k, { spec, build: r.build, race: r.race, faction: r.faction, n: 0, apm: 0, val: 0, presses: new Map(), type: new Map() });
    const a = acc.get(k);
    a.n++; a.val += b.by ? +r[b.by] : 0;
    for (const [name, v, type] of list(r.presses)) {
      if (PROC.has(name)) continue;
      a.apm += v; a.presses.set(name, (a.presses.get(name) || 0) + v); if (type) a.type.set(name, type);
    }
  }
  const specs = new Map(), all = new Map();
  for (const a of acc.values()) {
    if (!all.has(a.spec)) all.set(a.spec, []);
    all.get(a.spec).push(a);
  }
  for (const [spec, g] of all) {
    g.sort((x, y) => y.val / y.n - x.val / x.n);
    const picked = pin && pin.startsWith(spec + '|') && g.find((a) => spec + '|' + a.build === pin);
    specs.set(spec, Object.assign(picked || g[0], { builds: g.length, buildList: g.map((a) => a.build), best: g[0].build }));
  }
  return [...specs.values()].map((a) => ({ ...a, apm: a.apm / a.n,
    presses: [...a.presses].map(([k, v]) => ({ name: k.replace(/�/g, '–'), raw: k, v: v / a.n, type: a.type.get(k) })).sort((x, y) => y.v - x.v) }))
    .sort((x, y) => y.apm - x.apm);
}

function setup(b) {
  const panel = document.querySelector(`[data-tab-panel="${b.tab}"]`), card = panel && panel.querySelector('#' + b.id);
  if (!card) return;
  const title = b.titleEl = card.querySelector('.lx-cmptitle');
  const seg = card.querySelector('.lx-cmpmode'), box = card.querySelector('.lx-apm'), note = card.querySelector('.lx-apmnote');
  // Show the chosen chart before the page redraws, so the ranking is measured (and drawn) at its real width.
  card.classList.toggle('apm-on', dash.params()[b.mode] === 'apm');
  // The title picks what the box shows: a gold arrow after it opens a menu of the ranking ("Damage Per Second") and
  // Actions Per Minute, in place of a DPS / APM switch among the box's buttons (still there, hidden, and clicked by the
  // menu, so the switch's own handler does the work). A breadcrumb (a spec open) hides the arrow.
  const ttl = document.createElement('div'); ttl.className = 'lx-ttl';
  title.before(ttl); ttl.append(title);
  const dd = document.createElement('button'); dd.type = 'button'; dd.className = 'lx-modedd';
  dd.setAttribute('aria-haspopup', 'menu'); dd.setAttribute('aria-expanded', 'false'); dd.setAttribute('aria-label', 'Show'); dd.title = 'Show';
  ttl.append(dd); seg.hidden = true;
  // The Tanks box's measures (DPS / Threat / Damage taken / Spikes) are in the same menu: their buttons stay, hidden,
  // and are clicked by it, as the DPS / APM switch is.
  const mseg = b.measures && card.querySelector('.lx-measure');
  if (mseg) mseg.style.display = 'none';
  let ddMenu = null;
  const ddClose = () => { if (ddMenu) { ddMenu.remove(); ddMenu = null; dd.setAttribute('aria-expanded', 'false'); } };
  const ddOpen = () => {
    const q = dash.params(), on = q[b.mode] === 'apm';
    ddMenu = document.createElement('div'); ddMenu.className = 'rr-menu lx-modemenu'; ddMenu.setAttribute('role', 'menu');
    const cur = mseg && (TANK_TITLE[q[b.measure]] ? q[b.measure] : b.measures[0]);
    const opts = mseg ? [...b.measures.map((m) => ['rank', TANK_TITLE[m], m]), ['apm', 'Actions Per Minute']] : [['rank', b.title(q)], ['apm', 'Actions Per Minute']];
    for (const [v, name, m] of opts) {
      const it = document.createElement('button'); it.type = 'button'; it.setAttribute('role', 'menuitemradio');
      it.setAttribute('aria-checked', String(v === 'apm' ? on : !on && (!m || m === cur))); it.textContent = name;
      it.addEventListener('click', () => { ddClose(); if (m) mseg.querySelector(`[data-v="${m}"]`).click(); seg.querySelector(`[data-v="${v}"]`).click(); });
      ddMenu.append(it);
    }
    ttl.append(ddMenu); dd.setAttribute('aria-expanded', 'true');
    (ddMenu.querySelector('[aria-checked="true"]') || ddMenu.firstChild).focus({ preventScroll: true });
  };
  const ddToggle = (e) => { e.stopPropagation(); if (ddMenu) ddClose(); else ddOpen(); };
  dd.addEventListener('click', ddToggle);
  // A breadcrumb's first part ("Damage Per Second", "Actions Per Minute") gets the same menu as a small arrow after it, as
  // the build's: picking the other view keeps the spec open (owner, 2026-12-12). Its name still goes back to all specs.
  // Both breadcrumbs are redrawn by their own views (page.html's, drawBreakdown's), so the arrow is put back each time.
  new MutationObserver(() => {
    const crumb = title.querySelector('.rr-crumb');
    if (!crumb || (crumb.nextElementSibling && crumb.nextElementSibling.classList.contains('lx-crumbdd'))) return;
    const a = document.createElement('button'); a.type = 'button'; a.className = 'rr-pick lx-crumbdd';
    a.setAttribute('aria-haspopup', 'menu'); a.setAttribute('aria-label', 'Show'); a.title = 'Show';
    a.addEventListener('click', ddToggle);
    crumb.after(a);
  }).observe(title, { childList: true });
  title.addEventListener('click', (e) => { if (!title.querySelector('.rr-crumb') && !e.target.closest('button')) ddToggle(e); });   // the plain title opens it too; a breadcrumb (a spec open) never does, not even its race name or its › marks
  document.addEventListener('pointerdown', (e) => { if (ddMenu && !ttl.contains(e.target)) ddClose(); });
  document.addEventListener('keydown', (e) => { if (ddMenu && e.key === 'Escape') { ddClose(); dd.focus(); } });
  seg.addEventListener('click', (e) => {
    const t = e.target.closest('button[data-v]');
    if (!t) return;
    card.classList.toggle('apm-on', t.dataset.v === 'apm');
    // A spec open in one view stays open in the other (DPS and Tanks: its ability breakdown and what it presses).
    // Only on a real change of view: the menu clicks this switch after a Tanks measure too, and DPS -> DPS would copy the
    // APM view's empty spec over the open one.
    const q = dash.params(), apm = t.dataset.v === 'apm';
    if (apm === (q[b.mode] === 'apm')) return;
    dash.setParams({ [b.mode]: t.dataset.v, ...(b.spec && (apm ? { [b.view]: q[b.spec] || '' } : { [b.spec]: q[b.view] || '' })) });
  });
  // The APM view's own drag handle: the chart's height (0: its natural height), kept per box.
  const grip = card.querySelector('.lx-apmgrip');
  b.userH = 0;
  const render = () => {
    const q = dash.params(), on = q[b.mode] === 'apm', open = on && !!q[b.view];
    // A spec's press breakdown shows one fight length, as the damage breakdown's Timeline: no All button (All: 3 minutes).
    let fight = String(q[b.fight] || 'all');
    // (the box's one fight-length switch: the Tanks tab's buttons say specFight, not tSpecFight)
    const fseg = card.querySelector('.lx-fight'), fall = fseg && fseg.querySelector('[data-v="all"]');
    if (on && fall) fall.style.display = open ? 'none' : '';
    if (open && fight === 'all') { fight = '180'; if (fseg) fseg.querySelectorAll('button').forEach((e) => e.setAttribute('aria-pressed', String(e.dataset.v === '180'))); }
    let targets = +q[b.targets] || 1;
    seg.querySelectorAll('button').forEach((e) => e.setAttribute('aria-pressed', String(e.dataset.v === (on ? 'apm' : 'rank'))));
    card.classList.toggle('apm-on', on);
    // The box's title names what it shows (the Tanks tab: its chosen measure). While a spec's breakdown is open the
    // dashboard shows it as a breadcrumb ("Damage Per Second › Combat Rogue"), whose first part is this name.
    title.dataset.base = b.title(q);
    const crumb = !on && title.querySelector('.rr-crumb');
    if (crumb) crumb.textContent = title.dataset.base; else title.textContent = on ? 'Actions Per Minute' : title.dataset.base;
    box.replaceChildren();
    note.textContent = ''; note.hidden = false;   // no note over the ranking (owner, 2026-12-12); the breakdown fills it. Kept (empty) as the damage view's, whose empty note line spaces the box from its title alike
    if (!on) return;
    const res = dash.data(b.source);
    if (res.status !== 'ok') { box.textContent = '—'; return; }
    // the Healing tab: the role its ranking box's Raid healer / Tank healer switch picks
    const rows = b.role ? res.data.filter((r) => r.role === b.role) : res.data;
    // The target buttons show (and count) only once the dataset has rows at 2 to 5 targets; until then it is 1 target.
    const multi = rows.some((r) => (r.targets || 1) > 1);
    card.classList.toggle('apm-tgt', multi);
    if (!multi) targets = 1;
    const items = specItems(b, rows, fight, q[b.view] && b.pin && q[b.pin], targets);  // the ranking shows each spec's best build
    if (!items.length) { box.textContent = '—'; return; }
    const view = q[b.view] && items.find((d) => d.spec === q[b.view]);
    if (view) drawBreakdown(b, box, note, view, fight, items.map((d) => d.spec), q, targets);
    else draw(b, box, items);
  };
  dash.onData(render);
  let start = null;
  const svgH = () => { const v = box.querySelector('svg'); return v ? v.getBoundingClientRect().height : 0; };
  grip.addEventListener('pointerdown', (e) => { start = { y: e.clientY, h: svgH() }; grip.setPointerCapture(e.pointerId); grip.classList.add('drag'); e.preventDefault(); });
  grip.addEventListener('pointermove', (e) => { if (!start) return; b.userH = Math.max(120, start.h + e.clientY - start.y); render(); });
  const end = () => { start = null; grip.classList.remove('drag'); };
  grip.addEventListener('pointerup', end);
  grip.addEventListener('pointercancel', end);
  grip.addEventListener('dblclick', () => { b.userH = 0; render(); });
  grip.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    e.preventDefault(); b.userH = Math.max(120, (b.userH || svgH()) + (e.key === 'ArrowDown' ? 40 : -40)); render();
  });
}

function draw(b, box, items) {
  // Drawn as the box's own ranking (page.html's drawSpecCompare): 20 px bars with 4 px gaps (a phone: 22 and 5), spread
  // out when that is shorter than the ranking's minimum (the Tanks tab's three bars) or the box has been dragged taller,
  // the spec alone in its class colour ("Fury"), the value after the bar and then the race's portrait in its faction's
  // frame (the hover names the build and race), and the same scale, ending on a labelled gridline.
  const W = Math.max(280, box.clientWidth), narrow = narrowChart(W);
  let bh = narrow ? 22 : 20, gap = bh > 20 ? 5 : 4;
  const minH = Math.max(b.minH || 0, b.userH || 0);
  if (items.length * (bh + gap) + 22 < minH) { const slot = (minH - 22) / items.length; bh = Math.min(b.userH ? 64 : 40, slot * 0.7); gap = slot - bh; }
  const iz = Math.min(30, Math.max(18, bh)), H = items.length * (bh + gap) + 22;
  const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
  const probe = svg.append('text').attr('class', 'lab rk');
  const textW = (t) => { probe.text(t); return probe.node().getComputedTextLength(); };
  const names = (narrow ? rankNames : specNames)(items.map((d) => d.spec)), nm = (d) => names[items.indexOf(d)];
  const label = (d) => d.apm.toFixed(1), sp = narrow ? 4 : 6, ig = narrow ? 5 : 8;
  probe.attr('class', 'val'); for (const d of items) d.lw = textW(label(d)); probe.attr('class', 'lab rk');
  const ml = iz + ig + Math.max(...items.map((d) => textW(nm(d)))) + (narrow ? 8 : 12);
  probe.remove();
  const x = rankScale(items, (d) => d.apm, ml, W, (d) => ig + d.lw + (narrow || !b.role ? 4 : sp + iz), narrow ? 3 : 5);
  const ticks = x.ticks(narrow ? 3 : 5);
  svg.append('g').selectAll('line').data(ticks).join('line').attr('x1', x).attr('x2', x).attr('y1', 0).attr('y2', H - 18).attr('stroke', 'var(--ui-chart-grid)');
  svg.append('g').selectAll('text').data(ticks).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').text((t) => d3.format(',')(t));
  const g = svg.append('g').selectAll('g').data(items).join('g').attr('transform', (d, i) => `translate(0,${i * (bh + gap) + 2})`);
  g.append('image').attr('href', (d) => (window.SPEC_ICONS || {})[b.role === 'tank' && d.spec === 'Feral Druid' ? 'Feral Bear' : d.spec] || null).attr('x', 0).attr('y', (bh - iz) / 2).attr('width', iz).attr('height', iz);
  window.lxFrame(g, 0, (bh - iz) / 2, iz, window.LX_SILVER);
  g.append('text').attr('class', 'lab rk').attr('x', iz + ig).attr('y', bh / 2 + 4).style('fill', (d) => specColor(d.spec)).text(nm);
  g.append('rect').attr('x', x(0)).attr('height', bh).attr('width', (d) => Math.max(1, x(d.apm) - x(0))).style('fill', (d) => specColor(d.spec));
  const ex = (d) => x(d.apm) + ig;
  g.append('text').attr('class', 'val').attr('x', ex).attr('y', bh / 2 + 4).text(label);
  if (!narrow && b.role) {
    const icons = window.RACE_ICONS || {};
    g.append('image').attr('href', (d) => icons[d.race] || icons[raceName(d.race)] || null).attr('x', (d) => ex(d) + d.lw + sp).attr('y', (bh - iz) / 2).attr('width', iz).attr('height', iz);
    window.lxFrame(g, (d) => ex(d) + d.lw + sp, (bh - iz) / 2, iz, (d) => window.lxFaction(d.faction));
  }
  // Hover a spec's icon, name or bar for its numbers; click it for what it presses.
  const tip = el('div', 'rr-tip'); tip.hidden = true; box.append(tip);
  const line = (k, v) => { const row = el('div', 'row'); row.append(el('span', null, k), el('b', null, v)); return row; };
  g.append('rect').attr('x', 0).attr('y', 0).attr('width', (d) => x(d.apm)).attr('height', bh).attr('fill', 'transparent').style('cursor', 'pointer')
    .on('mousemove', (ev, d) => {
      const head = el('div', 'h', d.spec); head.style.color = specColor(d.spec);
      tip.replaceChildren(head, line('Actions per minute', d.apm.toFixed(1)),
        ...(b.role ? [line('Build', d.builds > 1 ? `${d.build} (best of ${d.builds})` : d.build), line('Race', raceName(d.race))] : []),
        line('Most pressed', d.presses[0] ? d.presses[0].name : '–'));
      tip.hidden = false;
      const [mx, my] = d3.pointer(ev, box);
      tipAt(tip, box, mx, my);   // at the cursor, its bottom-right corner, as every other tooltip
    })
    .on('mouseleave', () => { tip.hidden = true; })
    .on('click', (ev, d) => dash.setParams({ [b.view]: d.spec }));
}

// Each press's school and kind, from the spec's ability breakdowns; a press that does no damage (a buff, a stance, a
// cooldown, a potion) is Utility.
function kinds(b, spec) {
  const out = new Map();
  if (!b.bd) return out;
  const res = dash.data(b.bd);
  if (res.status !== 'ok') return out;
  for (const r of res.data) {
    if (r.spec !== spec) continue;
    for (const [name, pet, , , , , school, kind] of list(r.abilities)) if (!pet && !out.has(name)) out.set(name, { school: school || 'Physical', kind: kind === 'resource' ? 'utility' : kind || 'direct' });
  }
  return out;
}

const KIND_LABEL = { direct: 'Direct', dot: 'Over time', channel: 'Channel', utility: 'Utility (no damage)', heal: 'Heal', hot: 'Heal over time', absorb: 'Absorb' };
// The spec's name opens a menu of the other specs, to switch breakdowns as the DPS view does.
let apmMenu = null;
const closeApmMenu = () => { if (apmMenu) { apmMenu.btn.setAttribute('aria-expanded', 'false'); apmMenu.el.remove(); apmMenu = null; } };
document.addEventListener('pointerdown', (e) => { if (apmMenu && !apmMenu.el.contains(e.target) && e.target !== apmMenu.btn) closeApmMenu(); });
document.addEventListener('keydown', (e) => { if (apmMenu && e.key === 'Escape') { const btn = apmMenu.btn; closeApmMenu(); btn.focus(); } });
// opts (the build menu): { items, pick(s), label(s), title } in place of the specs, with spec the current choice.
function apmPicker(b, spec, specs, opts) {
  const btn = el('button', opts ? 'rr-pick rr-pick2' : 'rr-pick', opts && opts.label ? opts.label(spec) : spec);
  btn.type = 'button'; if (!opts) btn.style.color = specColor(spec); btn.title = opts ? opts.title : 'Choose a spec';
  btn.setAttribute('aria-haspopup', 'menu'); btn.setAttribute('aria-expanded', 'false');
  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    if (apmMenu && apmMenu.btn === btn) { closeApmMenu(); return; }
    closeApmMenu();
    const root = btn.closest('[data-tab-panel]'), list = el('div', 'rr-menu');
    list.setAttribute('role', 'menu');
    for (const s of opts ? opts.items : [...specs].sort(byClass)) {
      const it = el('button', null, opts && opts.label ? opts.label(s) : s);
      it.type = 'button'; it.setAttribute('role', 'menuitemradio'); it.setAttribute('aria-checked', String(s === spec)); it.style.color = opts ? 'var(--color-fg)' : specColor(s);
      it.addEventListener('click', () => { closeApmMenu(); if (opts) opts.pick(s); else dash.setParams({ [b.view]: s }); });
      list.append(it);
    }
    root.append(list);
    // Opened around the spec name, like a dropdown: the current spec sits over the name with the others above and
    // below it (a long list scrolled to put it mid-way), kept on screen. Placed against whatever box the menu is
    // positioned in, as the tab itself isn't one.
    const cur = list.querySelector('[aria-checked="true"]') || list.firstChild, pad = (e) => parseFloat(getComputedStyle(e).paddingLeft) || 0;
    // The current choice is marked by its highlight alone, in the menu's own font.
    cur.style.background = 'color-mix(in srgb, var(--color-fg) 10%, transparent)';
    list.scrollTop = Math.max(0, cur.offsetTop - (list.clientHeight - cur.offsetHeight) / 2);
    const bb = btn.getBoundingClientRect(), lb = list.getBoundingClientRect(), cb = cur.getBoundingClientRect(), ob = list.offsetParent.getBoundingClientRect();
    const x = Math.max(8, Math.min(innerWidth - lb.width - 8, bb.left + pad(btn) - (cb.left - lb.left + pad(cur))));
    // Where the list starts for the current spec to sit over the name. A list that would run off the screen is cut
    // short there rather than moved (and scrolled on to keep the current spec in place), so the name never shifts. With
    // no room above for more than a couple of specs (the name near the top of the window, the current spec near the
    // list's end), it opens as a plain dropdown below the name instead, scrolled to the current spec.
    let y = bb.top + (bb.height - cb.height) / 2 - (cb.top - lb.top), h = lb.height;
    // The top limit: the 2008 frame's top iron (drawn over the page) when it is in view, else the window's top.
    const ofT = document.querySelector('.of-iron.t'), T = Math.max(8, ofT ? ofT.getBoundingClientRect().bottom + 4 : 0);
    // a build or race menu (opts): always a plain dropdown below the name, as the boxes' title menus ("Damage Per Second ▾";
    // owner, 2026-12-12). The spec menu (a long list) still opens over the name, the current spec on it.
    const cut = T - y, below = !!opts || cut > Math.min(cb.height * 2, lb.height / 4)
        // a short list (a spec's builds) cut at all looks broken (a few px on a short window left 2 rows showing): it opens below if it fits there whole
        || cut > 0 && list.children.length <= 8 && bb.bottom + 4 + lb.height <= innerHeight - 8;
    list.style.boxSizing = 'border-box'; // a cut height counts the menu's padding and border
    if (below) {
      for (const k of ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing', 'lineHeight', 'background']) cur.style[k] = '';
      y = bb.bottom + 4;
      list.style.maxHeight = Math.min(lb.height, innerHeight - 8 - y) + 'px';
      list.scrollTop = Math.max(0, cur.offsetTop - (list.clientHeight - cur.offsetHeight) / 2);
    } else {
      if (y < T) { h -= T - y; list.style.maxHeight = h + 'px'; list.scrollTop += T - y; y = T; }
      if (y + h > innerHeight - 8) list.style.maxHeight = (h = innerHeight - 8 - y) + 'px';
    }
    list.style.left = x - ob.left + 'px'; list.style.top = y - ob.top + 'px';
    // The other specs unfold above and below it (a dropdown below the name unfolds downwards).
    const ll = list.getBoundingClientRect(), cl = cur.getBoundingClientRect();
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
      list.animate([{ clipPath: below ? 'inset(0 0 100% 0)' : `inset(${cl.top - ll.top}px 0 ${ll.bottom - cl.bottom}px 0)` }, { clipPath: 'inset(0 0 0 0)' }], { duration: 160, easing: 'cubic-bezier(.2, .8, .2, 1)' });
    btn.setAttribute('aria-expanded', 'true');
    apmMenu = { el: list, btn };
    (list.querySelector('[aria-checked="true"]') || list.firstChild).focus({ preventScroll: true });
  });
  return btn;
}
function drawBreakdown(b, box, note, item, fight, specs, q, targets) {
  const healer = !b.role, cls = healer ? specColor(item.spec) : null, K = kinds(b, item.spec);
  const rows = item.presses.map((p) => {
    if (healer) {
      const t = String(p.type || '');
      return { ...p, school: null, kind: t.includes('hot') ? 'hot' : t.startsWith('channel') ? 'channel' : t === 'absorb' ? 'absorb' : 'heal' };
    }
    const k = K.get(p.raw) || { school: null, kind: 'utility' };
    return { ...p, school: k.school, kind: k.kind === 'auto' || k.kind === 'proc' ? 'direct' : k.kind };
  });
  const total = rows.reduce((t, a) => t + a.v, 0);
  // As the damage breakdown: the build and race in the breadcrumb, the fight length and targets the buttons', the total at
  // the legend's right end; the note only says when the race shown isn't the one picked (owner, 2026-12-12).
  const pinRace = b.race && q[b.race] && b.pin && q[b.pin] === item.spec + '|' + item.build ? q[b.race] : '';
  const cav = pinRace && pinRace !== item.race;
  note.hidden = false;   // empty unless there's a caveat, as the damage breakdown's (its line spaces the box from the title)
  note.replaceChildren(...(cav ? [`Presses were counted only with each build's best race, so this is ${raceName(item.race)}'s, not ${raceName(pinRace)}'s.`] : []));
  // The box's title becomes a breadcrumb, as in the damage breakdown: its name goes back to all specs, then the spec
  // and (DPS and Tanks) the build, each a menu of the others; picking a build here picks it in the DPS view too.
  const back = el('button', 'rr-crumb', 'Actions Per Minute');
  // then the race it was simmed with, in its faction's colour (no menu), as the damage breakdown's
  const race = el('span', null, raceName(item.race));
  race.style.color = item.faction === 'Horde' ? 'color-mix(in srgb, var(--rr-horde) 80%, #fff)' : 'color-mix(in srgb, var(--rr-alliance) 70%, #fff)';
  back.type = 'button'; back.title = 'Back to all specs';
  back.addEventListener('click', () => dash.setParams({ [b.view]: '' }));
  const sep = () => el('span', 'rr-crumbsep', '›');
  b.titleEl.replaceChildren(back, sep(), apmPicker(b, item.spec, specs),
    ...(b.role ? [sep(), item.buildList.length < 2 ? el('span', 'rr-crumbtxt', item.build)   // one build: plain text, as the damage breakdown's
      : apmPicker(b, item.build, null, { items: item.buildList, title: 'Choose a build', pick: (bd) => dash.setParams({ [b.pin]: item.spec + '|' + bd, [b.race]: '' }) }), sep(), race] : []));
  const col = (a) => (healer ? cls : SCHOOL_COLOR[a.school] || 'var(--color-fg-muted)');
  // Legend swatches reuse the damage breakdown's styles: over time as its stripes, utility as its grey, absorbs outlined.
  const sw = (c, kind) => { const e = el('span', 'rr-bdsw'); e.dataset.kind = kind === 'hot' ? 'dot' : kind === 'utility' ? 'resource' : kind === 'absorb' ? 'proc' : kind; e.style.setProperty('--c', c); return e; };
  const key = (s, t) => { const k = el('span', 'rr-bdkey'); k.append(s, t); return k; };
  const schools = healer ? [] : [...new Set(rows.filter((a) => a.school && a.kind !== 'utility').map((a) => a.school))];
  const present = new Set(rows.map((a) => a.kind)), c0 = healer ? cls : SCHOOL_COLOR[schools[0]] || SCHOOL_COLOR.Physical;
  const legend = el('div', 'rr-bdlegend');
  // No divider between the schools and the kinds, and no Direct key: a solid bar is direct (owner, 2026-12-12).
  const tot = el('b', 'lx-bdsum rr-bdtot'); tot.append(el('span', null, 'Total APM:'), ` ${total.toFixed(1)}`);
  legend.append(...schools.map((sc) => key(sw(SCHOOL_COLOR[sc], 'direct'), sc)),
    ...Object.keys(KIND_LABEL).filter((k) => k !== 'direct' && present.has(k)).map((k) => key(sw(c0, k), KIND_LABEL[k])), tot);
  // DPS and Tanks: Setup opens the build's gear, talents and consumables in the damage view.
  if (b.role) {
    // As the damage breakdown's view switch (Abilities / Casts / Timeline / Setup), with the legend on a row of its own
    // under it: a lone unpressed Setup read as greyed out (owner, 2026-12-12).
    const bar = el('div', 'rr-bdbar'), seg = el('div', 'rr-seg'), pr = el('button', null, 'Actions'), su = el('button', null, 'Setup');
    legend.classList.add('rr-bdrow');
    seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Show');
    pr.type = 'button'; pr.setAttribute('aria-pressed', 'true'); pr.title = 'What this build presses, per minute';
    su.type = 'button'; su.setAttribute('aria-pressed', 'false'); su.title = 'The gear, talents, consumables and buffs this build was simmed with';
    su.addEventListener('click', () => {
      b.titleEl.closest('section').classList.remove('apm-on');
      dash.setParams({ [b.mode]: 'rank', [b.spec]: item.spec, [b.specTab]: 'setup', ...(q[b.pin] === item.spec + '|' + item.build ? {} : { [b.pin]: item.spec + '|' + item.build, [b.race]: item.race }) });
    });
    seg.append(pr, su); bar.append(seg, legend); box.append(bar);
  } else box.append(legend);
  // Rows, icons and text sized as the damage breakdown's (page.html): bars 3/4 of a row (22 px at most until dragged), icons
  // 0.9 of a bar, 11 to 14 px text in white (owner, 2026-12-12: the two views looked different).
  const slot = b.userH ? Math.max(16, (b.userH - 22) / rows.length) : 26, bh = Math.min(b.userH ? 56 : 22, slot * 0.75), gap = slot - bh;
  const W = Math.max(280, box.clientWidth), H = rows.length * slot + 22, iz = Math.min(28, Math.max(14, bh * 0.9));
  const fs = Math.round(Math.min(14, Math.max(11, bh * 0.5))) + 'px';
  const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
  const probe = svg.append('text').attr('class', 'lab').style('font-size', fs);
  const textW = (t) => { probe.text(t); return probe.node().getComputedTextLength(); };
  const valText = (a) => (narrowChart(W) ? `${a.v.toFixed(a.v < 1 ? 2 : 1)}` : `${a.v.toFixed(a.v < 1 ? 2 : 1)} / min (${((a.v / total) * 100).toFixed(1)}%)`);   // "9.3 / min (15.0%)" (owner, 2026-12-12; a · before the share until then)
  for (const a of rows) a.vw = textW(valText(a));
  const ml = iz + 8 + Math.max(...rows.map((a) => textW(a.name))) + 14;
  probe.remove();
  // The rankings' scale: it ends on a labelled gridline (10 for a top bar of 9.7), the values still fitting after the bars.
  const x = rankScale(rows, (a) => a.v, ml, W, (a) => 6 + a.vw, 5);
  svg.append('g').selectAll('line').data(x.ticks(5)).join('line').attr('x1', x).attr('x2', x).attr('y1', 0).attr('y2', H - 18).attr('stroke', 'var(--ui-chart-grid)');
  svg.append('g').selectAll('text').data(x.ticks(5)).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').text((t) => t);
  // Stripes for damage and heals over time (diagonal), segments for channels, one pattern per colour shown.
  const defs = svg.append('defs'), uid = Math.random().toString(36).slice(2), colors = [...new Set(rows.map(col))];
  const pid = (c, kind) => `apm-${uid}-${colors.indexOf(c)}-${kind}`;
  for (const c of colors) {
    const d = defs.append('pattern').attr('id', pid(c, 'dot')).attr('patternUnits', 'userSpaceOnUse').attr('width', 8).attr('height', 8).attr('patternTransform', 'rotate(45)');
    d.append('rect').attr('width', 8).attr('height', 8).style('fill', c).attr('fill-opacity', 0.35);
    d.append('rect').attr('width', 4).attr('height', 8).style('fill', c);
    const ch = defs.append('pattern').attr('id', pid(c, 'ch')).attr('patternUnits', 'userSpaceOnUse').attr('width', 24).attr('height', 8);
    ch.append('rect').attr('width', 22).attr('height', 8).style('fill', c);
  }
  const fill = (a) => (a.kind === 'utility' ? 'var(--color-fg-muted)' : a.kind === 'dot' || a.kind === 'hot' ? `url(#${pid(col(a), 'dot')})` : a.kind === 'channel' ? `url(#${pid(col(a), 'ch')})` : col(a));
  const g = svg.append('g').selectAll('g').data(rows).join('g').attr('transform', (a, i) => `translate(0,${i * slot + 2})`);
  const abIcons = g.append('image').attr('href', (a) => (window.ABILITY_ICONS || {})[a.raw] || (window.ABILITY_ICONS || {})[a.name] || null).attr('y', (bh - iz) / 2).attr('width', iz).attr('height', iz);
  g.append('text').attr('class', 'lab').attr('x', iz + 8).attr('y', bh / 2).attr('dominant-baseline', 'central').style('font-size', fs).text((a) => a.name);
  window.abilityLinks(box, abIcons.nodes(), (a) => [a.raw, a.name]);
  g.append('rect').attr('x', x(0)).attr('height', bh).attr('width', (a) => Math.max(1, x(a.v) - x(0)))
    .style('fill', fill).attr('fill-opacity', (a) => (a.kind === 'utility' ? 0.5 : a.kind === 'absorb' ? 0.25 : 0.9))
    .style('stroke', (a) => (a.kind === 'absorb' ? col(a) : 'none')).attr('stroke-width', 1.5);
  g.append('text').attr('x', (a) => x(a.v) + 6).attr('y', bh / 2).attr('dominant-baseline', 'central').style('font-size', fs).style('fill', '#fff').text(valText);
  const tip = el('div', 'rr-tip'); tip.hidden = true; box.append(tip);
  const line = (k, v) => { const row = el('div', 'row'); row.append(el('span', null, k), el('b', null, v)); return row; };
  // Hovering the bar (or its value) shows its numbers; the icon has Wowhead's tooltip of its own.
  g.append('rect').attr('x', x(0)).attr('y', -gap / 2).attr('width', (a) => Math.max(1, x(a.v) - x(0)) + 6 + a.vw).attr('height', slot).attr('fill', 'transparent')
    .on('mousemove', (ev, a) => {
      const secs = fight === 'all' ? null : +fight;
      // The ability's icon and name, its presses, then what kind it is (the school in its colour), as the damage view's.
      const head = el('div', 'h ab'), src = (window.ABILITY_ICONS || {})[a.raw] || (window.ABILITY_ICONS || {})[a.name];
      if (src) { const i = el('img'); i.alt = ''; i.src = src; head.append(i); }
      head.append(a.name);
      const school = a.school && a.kind !== 'utility' ? line('School', a.school) : null;
      if (school) school.lastChild.style.color = col(a);
      tip.replaceChildren(head, line('Presses per minute', a.v.toFixed(2)), line('Share of presses', ((a.v / total) * 100).toFixed(1) + '%'),
        ...(secs ? [line('Per fight', ((a.v * secs) / 60).toFixed(1))] : []), el('div', 'sep'), ...(school ? [school] : []), line('Type', KIND_LABEL[a.kind]));
      tip.hidden = false;
      const [mx, my] = d3.pointer(ev, box);
      tipAt(tip, box, mx, my);   // at the cursor, its bottom-right corner, as every other tooltip
    })
    .on('mouseleave', () => { tip.hidden = true; });
}

BOXES.forEach(setup);
