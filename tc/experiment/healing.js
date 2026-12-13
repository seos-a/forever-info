const ROOT = document.querySelector('[data-tab-panel="healing"]');

// The sims call the Skyborne races High Order and Windshaper (the setups Alliance and Horde Skyborne); the page names them (A) and (H) Skyborne, as the Census page.
const RACE_NAME = { 'High Order Skyborne': '(A) Skyborne', 'Windshaper Skyborne': '(H) Skyborne', 'Alliance Skyborne': '(A) Skyborne', 'Horde Skyborne': '(H) Skyborne' };
const RACE_RE = new RegExp(Object.keys(RACE_NAME).join('|'), 'g'), renamed = new WeakMap();
// every string and key in a row, nested ones too (the Setup view's character sheets are keyed by race)
const renameAny = (v) => (typeof v === 'string' ? v.replace(RACE_RE, (m) => RACE_NAME[m]) : Array.isArray(v) ? v.map(renameAny)
  : v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [renameAny(k), renameAny(x)])) : v);
const renameRow = renameAny;
function rrData(res) {
  if (!res || !Array.isArray(res.data)) return res;
  if (!renamed.has(res.data)) renamed.set(res.data, res.data.map(renameRow));
  return { ...res, data: renamed.get(res.data) };
}
function rrIcons() {
  const icons = window.RACE_ICONS || {};
  for (const [from, to] of Object.entries(RACE_NAME)) if (!icons[to] && icons[from]) icons[to] = icons[from];
  return icons;
}
// Shrinks each card's race name until it fits on its one line.
function fitNames(box) {
  for (const n of box.querySelectorAll('.r')) {
    n.style.fontSize = '';
    if (!n.clientWidth) continue;
    for (let f = 13; n.scrollWidth > n.clientWidth && f > 9; ) n.style.fontSize = --f + 'px';
  }
}
// The healers, by key (owner, 2026-12-03: Holy and Discipline Priest are two healers, both always shown, in every role).
// Rows from before that split say "priest": Holy on the raid, Discipline on the tanks.
const HEALER_NAME = { holy: 'Holy Priest', disc: 'Discipline Priest', paladin: 'Holy Paladin', druid: 'Restoration Druid', shaman: 'Restoration Shaman' };
const roleOf = (r) => r.role || 'raid';
const healerOf = (cls, role) => (cls === 'priest' ? (role === 'tank' ? 'Discipline Priest' : 'Holy Priest') : HEALER_NAME[cls]);
const ROLE_TEXT = { raid: 'Raid healer', tank: 'Tank healer' };
// Calculations: every figure on the page comes from these.
// healSolo: each healer alone (no racials), with its spells. healTeamAgg: each healer averaged over every team of 2, 3 or 4
// healers it is in. healRace: each healer alone with each race, for the race boxes.
dash.calc('healSoloStats', {
  inputs: ['healSolo'],
  title: 'Each healer alone, per raid size, encounter, damage and fight length',
  description: 'Each healer with no racials healing a 10- or 20-player raid alone, in four encounters (Tank damage only, Raid-wide rot, Raid hits, Tank, rot and raid hits) at four levels of incoming damage and 1, 2, 3 and 5 minute fights, 40 runs each: healing per second, overhealing, time idle, mana left, casts per minute, each spell’s healing, and the raid’s deaths, wipes, first death and lowest health.',
  fn: (runs) => runs.map((r) => {
    const fight = +r.fight, eff = +r.eff;
    return {
      key: [r.cls, r.size, r.enc, fight, r.level].join('|'), cls: r.cls, size: +r.size, n: 1, enc: r.enc, fight, level: +r.level, dps: +r.dps, hps: Math.round(eff / fight), share: 100,
      overPct: eff + +r.over ? Math.round((+r.over / (eff + +r.over)) * 1000) / 10 : null, idle: Math.round((+r.idle / fight) * 1000) / 10,   // the sim gives idle time in seconds
      apm: Math.round((+r.casts / (fight / 60)) * 10) / 10, manaEnd: +r.manaEnd, maxMana: +r.maxMana, oom: +r.oom, oomRuns: +r.oomRuns, wipes: +r.wipes || 0,
      deaths: +r.deaths, deathRuns: +r.deathRuns, firstDeath: r.firstDeath == null ? null : +r.firstDeath, minHp: Math.round(+r.minHp * 1000) / 10, runs: +r.runs,
      spells: typeof r.spells === 'string' ? JSON.parse(r.spells) : r.spells || [],
    };
  }),
});
dash.calc('healTeamStats', {
  inputs: ['healTeam'],
  title: 'Each healer in every team of 2, 3 or 4 healers',
  description: 'Every team of healers (repeats allowed): 2 in a 10-man, 2, 3 or 4 in a 20-man, no racials, the raid damage the same whatever the number of healers, 40 runs each. Each healer averaged over the teams it is in: share of the team’s healing, healing per second, overhealing, time idle and mana left, and the raid deaths, wipes and lowest health of those teams.',
  fn: (runs) => runs.map((r) => ({ key: [r.cls, r.size, r.n, r.enc, r.fight, r.level].join('|'), cls: r.cls, size: +r.size, n: +r.n, enc: r.enc, fight: +r.fight, level: +r.level, dps: +r.dps, teams: +r.teams,
    hps: Math.round(+r.eff / +r.fight), share: +r.share, overPct: +r.overPct, idle: Math.round((+r.idle / +r.fight) * 1000) / 10, manaEnd: +r.manaEnd, deaths: +r.deaths, wipes: +r.wipes, minHp: Math.round(+r.minHp * 1000) / 10, tank: +r.tank })),
});
// What each race adds, from each healer alone with each race (healRaceCells, below): its healing over the same healer with no
// racials, in the fights where healing is the limit (Heavy and Extreme damage), both raid sizes, for the encounter and
// fight length picked in Best Race for Each Healer (raceGains).
const RACE_LEVELS = [3, 4];   // the race runs' two hardest levels: 1,000 and 1,300 damage per second (700 and 900 on the tanks)

// Each healer alone with each race, one row per raid size, encounter, fight length and damage level, for one healer's race boxes.
dash.calc('healRaceCells', {
  inputs: ['healRace'],
  title: 'Each healer alone with each race, per fight',
  description: 'Each healer alone with each of its races and with no racials, per raid size, encounter, fight length and damage level: its effective healing and the raid deaths, averaged over 40 same-seed runs.',
  fn: (raw) => raw.map((x) => ({ cls: x[0], race: renameAny(x[1]), faction: x[2], size: +x[3], enc: x[4], fight: +x[5], level: +x[6], eff: +x[7], deaths: +x[8] })),
});

// ---- Page ----
const $ = (s) => ROOT.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const fx = (v, d) => (v == null || Number.isNaN(+v) ? '' : (+v).toFixed(d));
const sign = (v, d) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d);
const num = (v) => (v == null ? '' : d3.format(',')(v));
const FIGHT = { all: 'all fight lengths', 60: '1 minute fights', 120: '2 minute fights', 180: '3 minute fights', 300: '5 minute fights' };
const SCOPE = { All: 'all races', Alliance: 'Alliance races', Horde: 'Horde races' };
const CLASS_ORDER = ['holy', 'disc', 'paladin', 'druid', 'shaman'];
const healersFor = (role) => CLASS_ORDER.map((c) => healerOf(c, role));   // the race table's columns
// WoW class colours; Priest in pure class white (unmixed, so it isn't tinted by the page's cream text colour).
const HEALER_COLOR = { 'Holy Priest': '#FFFFFF', 'Discipline Priest': '#FFFFFF', 'Holy Paladin': '#F48CBA', 'Restoration Druid': '#FF7C0A', 'Restoration Shaman': '#0070DD' };
const healerColor = (h) => (HEALER_COLOR[h] === '#FFFFFF' ? '#FFFFFF' : HEALER_COLOR[h] ? `color-mix(in srgb, ${HEALER_COLOR[h]} 85%, var(--color-fg))` : 'var(--color-fg)');
const healerSpan = (h) => { const e = el('span', null, h); e.style.color = healerColor(h); return e; };
const SHORT = { 'Holy Priest': 'Holy', 'Discipline Priest': 'Disc', 'Holy Paladin': 'Paladin', 'Restoration Druid': 'Druid', 'Restoration Shaman': 'Shaman' };
const specIcon = (spec) => {
  const img = el('img', 'hr-sicon');
  const src = (window.SPEC_ICONS || {})[spec];
  if (src) img.src = src;
  img.alt = ''; img.dataset.specIcon = spec; // race_icons.js fills it in if it loads later
  return img;
};
const raceIcon = (race, faction) => {
  const src = rrIcons()[race], img = el('img', 'hr-ricon');
  if (src) img.src = src;
  img.alt = ''; img.dataset.fa2 = faction; img.dataset.raceIcon = race; // race_icons.js fills it in if it loads later
  return img;
};
const ENC = [
  { id: 'tank', label: 'Tank damage only', short: 'Tank', about: 'Both tanks hit every 2 seconds. Nobody else takes damage.' },
  { id: 'rot', label: 'Raid-wide rot', short: 'Rot', about: 'Light tank damage, and the whole raid loses health steadily.' },
  { id: 'hits', label: 'Raid hits', short: 'Hits', about: 'Light tank damage, and a big raid-wide hit every 20 seconds.' },
  { id: 'mixed', label: 'Tank, rot and raid hits', short: 'Mixed', about: 'Half the damage on the main tank, the rest as raid rot and hits. In a team, one spec takes the tanks (Paladin first, then Shaman, Priest, Druid).' },
];
const LEVEL = { 1: 'Light', 2: 'Normal', 3: 'Heavy', 4: 'Extreme' };
const SHOW = {
  hps: { title: 'Healing Per Second', name: 'Healing per second', fmt: (v) => num(Math.round(v)), about: '' },   // overhealing left out: About the Data says so (owner, 2026-12-06)
  share: { title: 'Share of Healing', name: 'Share of healing', fmt: (v) => fx(v, 1) + '%', about: 'Each healer’s share of its team’s healing. Dashed line: an even split.', team: true },
  overPct: { title: 'Overhealing', name: 'Overhealing', fmt: (v) => fx(v, 1) + '%', about: 'Healing wasted on full health.', low: true },
  idle: { title: 'Time Idle', name: 'Time idle', fmt: (v) => fx(v, 0) + '%', about: 'Share of the fight spent not casting.', low: true },
  manaEnd: { title: 'Mana Left', name: 'Mana left', fmt: num, about: 'Mana left at the end of the fight.' },
  apm: { title: 'Casts Per Minute', name: 'Casts per minute', fmt: (v) => fx(v, 1), about: 'Spells cast per minute.', solo: true },
  deaths: { title: 'Raid Deaths', name: 'Raid deaths', fmt: (v) => fx(v, v >= 10 ? 0 : 1), about: 'Raid members lost per fight. Once both tanks die, the boss turns on the raid.', low: true },
  minHp: { title: 'Lowest Health', name: 'Lowest health', fmt: (v) => fx(v, 0) + '%', about: 'Lowest health anyone reached (0% if someone died).' },
};
const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
const deathsText = (v) => (v >= 0.05 ? fx(v, v >= 10 ? 0 : 1) + (fx(v, 1) === '1.0' ? ' death' : ' deaths') : 'no deaths');
const tipLine = (k, v) => { const row = el('div', 'row'); row.append(el('span', null, k), el('b', null, v)); return row; };
const accent = () => dash.colors[0];

// Filters: the raid size the box shows (20-man first), and each size its own (b10 / b20): healers, damage level, fight length,
// measure, and the healer whose breakdown is open. 10-man: 1 or 2 healers; 20-man: teams of 3 or 4 (owner, 2026-12-03).
const HEALER_COUNTS = { 10: [1, 2], 20: [3, 4] };
// The race table's measures, as the DPS and Tanks tabs' race tables (owner, 2026-12-12): each race against the healer's best
// race in the same fight, its gain over the same healer with no racials, or its healing per second behind that best race.
const RMETRIC = {
  pct: { field: 'pct', high: true, cell: (v) => fx(v, 2) + '%', note: 'Share of the best race’s healing for each healer, fight by fight.' },
  gain: { field: 'gain', high: true, cell: (v) => sign(v, 2) + '%', note: 'Extra healing over the same healer with no racials.' },
  gap: { field: 'gap', high: false, cell: (v) => fx(v, 1), note: 'Healing per second behind the best race for each healer, fight by fight. 0 is the best race.' },
};
const P = () => {
  const q = dash.params(), box = (s) => ({ n: q[`h${s}N`] ?? String(HEALER_COUNTS[s][0]), dmg: q[`h${s}Dmg`] ?? '3', len: q[`h${s}Len`] ?? '180', show: q[`h${s}Show`] ?? 'hps', view: q[`h${s}View`] ?? '' });
  return { faction: q.hFaction ?? 'All', specTab: q.hSpecTab ?? 'abilities', size: q.hSize === '10' ? 10 : 20, b10: box(10), b20: box(20),
    raceCls: CLASS_ORDER.includes(q.hRaceCls) ? q.hRaceCls : 'holy', rEnc: q.hREnc ?? 'all', rLen: q.hRLen ?? 'all', rMetric: RMETRIC[q.hRMetric] ? q.hRMetric : 'gain' };
};
// This page's filters carry an h prefix so they don't clash with the other tabs'.
const setP = (o) => dash.setParams(Object.fromEntries(Object.entries(o).map(([k, v]) => ['h' + k[0].toUpperCase() + k.slice(1), v])));
for (const sec of ROOT.querySelectorAll('.lx-raidbox')) {
  const on = (sel, key) => sec.querySelector(sel).addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (b) setP({ [sec.dataset.size + key]: b.dataset.v }); });
  on('.lx-nh', 'N'); on('.lx-dmg', 'Dmg'); on('.lx-len', 'Len');
}
for (const [sel, key] of [['.lx-renc', 'rEnc'], ['.lx-rlen', 'rLen'], ['.lx-metric', 'rMetric']])
  $(sel).addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (b) setP({ [key]: b.dataset.v }); });

// A box title's menu (the raid boxes' measure, the race boxes' healer): the name followed by a gold arrow (.hr-pick),
// opening a list of the choices under it, as the DPS tab's Damage Per Second / Actions Per Minute title.
let tMenu = null;
const closeTMenu = () => { if (tMenu) { tMenu.btn.setAttribute('aria-expanded', 'false'); tMenu.el.remove(); tMenu = null; } };
document.addEventListener('pointerdown', (e) => { if (tMenu && !tMenu.el.contains(e.target) && !tMenu.btn.contains(e.target)) closeTMenu(); });
document.addEventListener('keydown', (e) => {
  if (!tMenu) return;
  if (e.key === 'Escape') { const b = tMenu.btn; closeTMenu(); b.focus(); }
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault();
    const items = [...tMenu.el.querySelectorAll('button')], i = items.indexOf(document.activeElement);
    items[(i + (e.key === 'ArrowDown' ? 1 : items.length - 1)) % items.length].focus();
  }
});
// items: [value, label, colour, spec icon]
function titlePicker(text, color, items, current, pick) {   // no tooltip: the gold arrow says it opens a menu
  const b = el('button', 'hr-pick', text);
  b.type = 'button'; b.style.color = color || 'inherit';
  b.setAttribute('aria-haspopup', 'menu'); b.setAttribute('aria-expanded', 'false');
  b.addEventListener('click', (e) => {
    e.stopPropagation();
    if (tMenu && tMenu.btn === b) { closeTMenu(); return; }
    closeTMenu();
    const head = b.closest('.hr-cardhead'), list = el('div', 'hr-menu lx-titlemenu');
    list.setAttribute('role', 'menu');
    for (const [v, name, c, icon] of items) {
      const m = el('button', null, name);
      m.type = 'button'; m.setAttribute('role', 'menuitemradio'); m.setAttribute('aria-checked', String(v === current));
      if (c) m.style.color = c;
      if (icon) { m.style.display = 'flex'; m.style.alignItems = 'center'; m.style.gap = '6px'; m.prepend(specIcon(icon)); }
      m.addEventListener('click', () => { closeTMenu(); pick(v); });
      list.append(m);
    }
    head.append(list);
    // under the name itself, not under the whole head (on a phone the switches wrap below the title)
    const bb = b.getBoundingClientRect(), hb = head.getBoundingClientRect();
    list.style.left = Math.max(0, bb.left - hb.left) + 'px'; list.style.top = bb.bottom - hb.top + 'px';
    b.setAttribute('aria-expanded', 'true'); tMenu = { el: list, btn: b };
    (list.querySelector('[aria-checked="true"]') || list.firstChild).focus({ preventScroll: true });
  });
  return b;
}
// Picking a healer (a Best Race card, a Race Table header, the healer menu) shows its races in the boxes below.
const pickHealer = (cls, scroll = true) => { setP({ raceCls: cls }); if (scroll) $('#h-healer').scrollIntoView({ behavior: 'smooth', block: 'start' }); };
ROOT.querySelector('[data-tab-panel="healing"] .lx-faction, .lx-faction')?.addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (b) setP({ faction: b.dataset.v }); });

// One box: every encounter as a group of bars, one per healer, for the healers, damage, length and measure picked.
function drawRaidBox(sec, f, solo, team) {
  const size = +sec.dataset.size, counts = HEALER_COUNTS[size], n = counts.includes(+f.n) ? +f.n : counts[0], level = Math.min(4, Math.max(1, +f.dmg || 3)), fight = [60, 120, 180, 300].includes(+f.len) ? +f.len : 180;
  let key = SHOW[f.show] ? f.show : 'hps';
  if (n === 1 && SHOW[key].team) key = 'hps';
  if (n > 1 && SHOW[key].solo) key = 'hps';
  const m = SHOW[key];
  // the healer count buttons for this raid size
  const nh = sec.querySelector('.lx-nh');
  if (nh.dataset.size !== String(size)) {
    nh.dataset.size = size;
    nh.replaceChildren(...counts.map((c, i) => { const b = el('button', null, i ? String(c) : `${c} healer${c > 1 ? 's' : ''}`); b.type = 'button'; b.dataset.v = c; return b; }));
  }
  for (const [cls, v] of [['.lx-nh', String(n)], ['.lx-dmg', String(level)], ['.lx-len', String(fight)]]) sec.querySelectorAll(cls + ' button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
  const src = n === 1 ? solo.filter((r) => r.size === size) : team.filter((r) => r.size === size && r.n === n);
  const pick = src.filter((r) => r.level === level && r.fight === fight);
  const groups = ENC.map((e) => {
    const items = CLASS_ORDER.map((c) => pick.find((r) => r.cls === c && r.enc === e.id)).filter(Boolean);
    const role = e.id === 'tank' ? 'tank' : 'raid';
    return { ...e, items: items.map((r) => ({ ...r, name: HEALER_NAME[r.cls], value: r[key], role })).sort((a, b) => (m.low ? a.value - b.value : b.value - a.value)) };
  }).filter((g) => g.items.length);
  const dpsOf = (enc) => { const r = pick.find((x) => x.enc === enc); return r ? r.dps : null; }, tankDps = dpsOf('tank'), raidDps = dpsOf('rot');
  const note = sec.querySelector('.lx-boxnote'), chart = sec.querySelector('.lx-boxchart'), h2 = sec.querySelector('.lx-boxtitle');
  // The title names the raid size and the measure, each opening a menu of the others (measures: those that fit one healer or a team).
  h2.dataset.base = `${size}-Man Raid – ${m.title}`;
  const shows = Object.entries(SHOW).filter(([, o]) => !(n === 1 && o.team) && !(n > 1 && o.solo)).map(([k, o]) => [k, o.title]);
  h2.replaceChildren(titlePicker(`${size}-Man Raid`, null, [['20', '20-Man Raid'], ['10', '10-Man Raid']], String(size), (v) => setP({ size: v })), ' – ',
    titlePicker(m.title, null, shows, key, (v) => setP({ [size + 'Show']: v })));
  // how teams are averaged and that racials are left out: About the Data (Healer Teams)
  // (the deaths shown with a team's results: About the Data, Healer Teams)
  note.textContent = groups.length ? m.about : 'No runs for this choice yet.';
  note.hidden = !note.textContent;
  // each damage level's numbers in its button's tooltip (data-about, the page's tooltip)
  for (const b of sec.querySelectorAll('.lx-dmg button')) {
    const at = src.filter((r) => r.level === +b.dataset.v && r.fight === fight), d = (enc) => { const r = at.find((x) => x.enc === enc); return r ? num(r.dps) : '–'; };
    b.dataset.about = `${d('rot')} damage per second on the raid, ${d('tank')} with tank damage only.`;
  }
  drawGroups(chart, groups, m, { n, size, fight, line: key === 'share' ? 100 / n : null, onPick: true });
  // the breakdown: the healer's spells in the encounter whose bar was clicked (kept in the view as cls:enc)
  const [vc, ve] = String(f.view || '').split(':');
  const vr = vc && pick.find((r) => r.cls === vc && r.enc === (ve || 'mixed'));   // a team: its Setup only (no per-spell data)
  if (vr) {
    const role = vr.enc === 'tank' ? 'tank' : 'raid', e = ENC.find((x) => x.id === vr.enc);
    const opts = [['Role', role === 'tank' ? 'Tank healer, both tanks' : 'Raid healer, tanks included'], ['Encounter', e.label], ['Raid', `${size} players: 2 tanks, ${size === 10 ? 3 : 6} melee, ${n === 1 ? `${size === 10 ? 4 : 11} ranged, this healer alone` : `the rest ranged, teams of ${n} healers`}`],
      ['Incoming damage', `${num(vr.dps)} per second (${LEVEL[level]})`]];
    // the healer's name in the breadcrumb opens a menu of the other healers in this encounter, as the DPS tab's spec menu
    const others = CLASS_ORDER.filter((c) => pick.some((r) => r.cls === c && r.enc === vr.enc)).map((c) => [c, HEALER_NAME[c], healerColor(HEALER_NAME[c]), HEALER_NAME[c]]);
    const ctx = { box: chart, note, h2, close: () => setP({ [size + 'View']: '' }), healers: others, pickHealer: (c) => setP({ [size + 'View']: c + ':' + vr.enc }) };
    drawHealBreakdown({ specTab: P().specTab, role, specFight: String(fight) }, { cls: vr.cls, label: HEALER_NAME[vr.cls], race: 'No racials', crumb: `${e.label}, ${LEVEL[level]}, ${fight / 60} min`, options: opts, ctx, team: n > 1 },
      [{ cls: vr.cls, race: 'No racials', fight, spells: vr.spells }], note.offsetHeight + chart.offsetHeight);
  }
}

// Groups of bars, one group per encounter: its name (and how the raid fared, for a team) on the left, a bar per healer.
function drawGroups(box, groups, m, { n, size, fight, line, onPick }) {
  box.replaceChildren();
  if (!groups.length) return;
  const bh = 17, gap = 4, ggap = 12, iz = 17,   // a little shorter than before (owner, 2026-12-04: more of the page below in view), then 1px back with larger icons (owner, same day)
  W = Math.max(280, box.clientWidth), narrow = W < 560, head = narrow ? 18 : 0;
  const gH = (g) => head + g.items.length * (bh + gap) - gap;
  const H = groups.reduce((a, g) => a + gH(g) + gap + ggap, 0) + 18 - ggap;
  const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
  const probe = svg.append('text').attr('class', 'lab'), textW = (t) => { probe.text(t); return probe.node().getComputedTextLength(); };
  const items = groups.flatMap((g) => g.items);
  const fate = (d) => (d.deaths >= 0.05 ? deathsText(d.deaths) : '');   // in a team: the team's deaths, said in the note
  const lab = (d) => (d.value == null ? '–' : m.fmt(d.value)), labW = new Map(items.map((d) => [d, textW(lab(d) + (fate(d) && m.name !== 'Raid deaths' ? ' (' + fate(d) + ')' : ''))]));
  probe.attr('class', 'lab rk'); const nameW = Math.max(...items.map((d) => textW(narrow ? SHORT[d.name] : specNames([d.name])[0])));
  probe.style('font-weight', 600).style('font-size', '10px');   // the encounter names a step under the spec names
  const gl = narrow ? 0 : Math.max(...groups.map((g) => textW(g.label))) + 14;
  probe.remove();
  const ml = gl + iz + 6 + nameW + 10;
  // As the DPS tab's: the scale ends on a labelled gridline (the longest bar inside it), as far right as every bar's
  // label still fits after its bar; the top bars' labels may run past the last gridline.
  const nt = narrow ? 3 : 5, top = Math.max(1, line || 0, ...items.map((d) => d.value ?? 0)), D = d3.scaleLinear().domain([0, top]).nice(nt).domain()[1];
  // The last gridline's number stays clear of the box's right edge (owner, 2026-12-04: "1,000" sat against it).
  const R = Math.max(ml + 40, Math.min(W - 30, ...items.filter((d) => d.value > 0).map((d) => ml + ((W - 10 - labW.get(d) - ml) * D) / d.value)));
  const x = d3.scaleLinear([0, D], [ml, R]);
  // Gridlines run within each encounter's bars only, stopping short of the gold dividers between encounters, so the
  // box reads as stacked groups rather than one grid (owner, 2026-12-03).
  const spans = [];
  for (let gy = 2, i = 0; i < groups.length; i++) { const top = gy + head; spans.push([top - gap / 2, i === groups.length - 1 ? H - 16 : gy + gH(groups[i]) + gap / 2]); gy += gH(groups[i]) + gap + ggap; }
  svg.append('g').selectAll('line').data(spans.flatMap(([a, b]) => x.ticks(nt).map((t) => [t, a, b]))).join('line')
    .attr('x1', (d) => x(d[0])).attr('x2', (d) => x(d[0])).attr('y1', (d) => d[1]).attr('y2', (d) => d[2]).attr('stroke', 'var(--ui-chart-grid)');
  svg.append('g').selectAll('text').data(x.ticks(nt)).join('text').attr('x', x).attr('y', H - 2).attr('text-anchor', 'middle').text((t) => m.fmt(t));
  const tip = el('div', 'hr-tip'); tip.hidden = true; box.append(tip);
  const place = (ev) => { tip.hidden = false; const [mx, my] = d3.pointer(ev, box); tipAt(tip, box, mx, my); };
  let y = 2;
  const flat = [];
  for (const g of groups) {
    const gh = gH(g), top = y + head;
    if (y > 2) svg.append('line').attr('x1', 0).attr('x2', W).attr('y1', y - ggap / 2 - gap / 2).attr('y2', y - ggap / 2 - gap / 2).attr('stroke', 'var(--trim, #b8913f)').attr('stroke-opacity', 0.55);
    // hovering the encounter's name lights that name only (data-hl: the page's hover highlight), not the bars beside it
    const t = svg.append('text').attr('class', 'lab').attr('data-hl-label', g.id).style('font-weight', 600).style('font-size', '10px').attr('x', 0).attr('y', narrow ? y + 11 : y + gh / 2 + 4).text(g.label);
    svg.append('rect').attr('data-hl', g.id).attr('x', 0).attr('y', y - gap / 2).attr('width', narrow ? W : gl).attr('height', (narrow ? head : gh) + gap).attr('fill', 'transparent')
      .on('mousemove', (ev) => { tip.replaceChildren(el('div', 'h', g.label), el('div', 'about', g.about)); place(ev); }).on('mouseleave', () => { tip.hidden = true; });
    g.items.forEach((d, i) => flat.push({ ...d, enc: g, y: top + i * (bh + gap) }));
    y += gh + gap + ggap;
  }
  const row = svg.append('g').selectAll('g').data(flat).join('g').attr('transform', (d) => `translate(0,${d.y})`);
  row.append('image').attr('href', (d) => (window.SPEC_ICONS || {})[d.name] || null).attr('x', gl).attr('y', (bh - iz) / 2).attr('width', iz).attr('height', iz);
  window.lxFrame(row, gl, (bh - iz) / 2, iz, window.LX_SILVER);
  row.append('text').attr('class', 'lab rk').attr('x', gl + iz + 6).attr('y', bh / 2 + 4).style('fill', (d) => healerColor(d.name)).text((d) => (narrow ? SHORT[d.name] : specNames([d.name])[0]));
  row.append('rect').attr('x', x(0)).attr('height', bh).attr('width', (d) => (d.value == null ? 0 : Math.max(1, x(d.value) - x(0)))).style('fill', (d) => healerColor(d.name));
  const val = row.append('text').attr('class', 'val').attr('x', (d) => x(d.value ?? 0) + 6).attr('y', bh / 2 + 4);
  val.append('tspan').text(lab);
  val.append('tspan').style('fill', 'var(--ui-chart-status-critical)').text((d) => (fate(d) && m.name !== 'Raid deaths' ? ' (' + fate(d) + ')' : ''));
  if (line) svg.append('line').attr('x1', x(line)).attr('x2', x(line)).attr('y1', 0).attr('y2', H - 16).attr('stroke', 'var(--color-fg-muted)').attr('stroke-dasharray', '4 3');
  row.append('rect').attr('x', gl).attr('y', -gap / 2).attr('width', W - gl).attr('height', bh + gap).attr('fill', 'transparent').style('cursor', onPick ? 'pointer' : null)
    .on('mousemove', (ev, d) => { tip.replaceChildren(...rowTip(d, n, size, fight)); place(ev); })
    .on('mouseleave', () => { tip.hidden = true; })
    .on('click', (ev, d) => { if (onPick) setP({ [size + 'View']: d.cls + ':' + d.enc.id }); });
}
const rowTip = (d, n, size, fight) => {
  const head = [Object.assign(el('div', 'h', d.name), { style: `color: ${healerColor(d.name)}` }),
    el('div', 'about', n === 1 ? `Alone, ${size} players, ${num(d.dps)} damage per second` : `Average of its ${d.teams} teams of ${n}${d.tank ? ` (on the tanks in ${d.tank})` : ''}`)];
  if (n === 1) return [...head, tipLine('Healing per second', num(d.hps)), tipLine('Overhealing', d.overPct == null ? '–' : fx(d.overPct, 1) + '%'), tipLine('Time idle', fx(d.idle, 0) + '%'), tipLine('Casts per minute', fx(d.apm, 1)),
    tipLine('Mana left', `${num(d.manaEnd)} of ${num(d.maxMana)}`), tipLine('Out of mana', d.oomRuns ? `in ${d.oomRuns} of ${d.runs} fights, at ${mmss(d.oom)} on average` : 'never'),
    tipLine('Raid deaths', `${fx(d.deaths, 2)} per fight${d.deathRuns ? `, in ${d.deathRuns} of ${d.runs} fights` : ''}`), ...(d.wipes ? [tipLine('Wipes', `${d.wipes} of ${d.runs} fights`)] : []),
    ...(d.firstDeath != null ? [tipLine('First death', 'at ' + mmss(d.firstDeath) + ' (median)')] : []), tipLine('Lowest health', fx(d.minHp, 0) + '%')];
  return [...head, tipLine('Share of healing', fx(d.share, 1) + '%'), tipLine('Healing per second', num(d.hps)), tipLine('Overhealing', fx(d.overPct, 1) + '%'), tipLine('Time idle', fx(d.idle, 0) + '%'),
    tipLine('Mana left', num(Math.round(d.manaEnd))), tipLine('Raid deaths (teams with it)', fx(d.deaths, 2) + ' per fight'), ...(d.wipes ? [tipLine('Wipes', fx(d.wipes, 0) + '% of fights')] : []), tipLine('Lowest health', fx(d.minHp, 0) + '%')];
};

// Races, simply: each healer's best race (and the runner-up) by the extra healing it gives where healing is the limit, then
// every race by healer. The crests at the top pick Alliance or Horde races.
const CARD_NAME = { 'Discipline Priest': 'Disc Priest', 'Restoration Druid': 'Resto Druid', 'Restoration Shaman': 'Resto Shaman' };
const facColor = (f) => (f === 'Alliance' ? 'color-mix(in srgb, var(--hr-alliance) 70%, #fff)' : f === 'Horde' ? 'var(--hr-down)' : null);
const encGains = (r) => { const o = r.byEnc || {}; return ENC.filter((e) => o[e.id] != null).map((e) => tipLine(e.label, sign(o[e.id], 2) + '%')); };
function drawRaces(p, rows) {
  const f = raceFilter(p);
  const scope = rows.filter((r) => p.faction === 'All' || r.faction === p.faction);
  $('.lx-cards').replaceChildren(...CLASS_ORDER.map((cls) => {
    const name = HEALER_NAME[cls], list = scope.filter((r) => r.cls === cls).sort((a, b) => b.gain - a.gain), r = list[0], r2 = list[1];
    const b = el('button', 'hr-spec lx-pickable'), sn = el('span', 's', CARD_NAME[name] || name), pic = el('span', 'pic'); sn.style.color = healerColor(name); sn.title = name;
    b.type = 'button'; b.setAttribute('aria-pressed', String(cls === p.raceCls));
    b.addEventListener('click', () => pickHealer(cls, false));   // the boxes below follow; the page stays where it is
    b.append(pic, sn);
    if (!r) { pic.append(specIcon(name)); b.append(el('span', 'l', 'No race of this faction')); return b; }
    pic.append(specIcon(name), raceIcon(r.race, r.faction));
    const best = el('span', 'r', r.race); if (facColor(r.faction)) best.style.color = facColor(r.faction);
    b.append(best);   // the healer and its best race only, as the DPS tab's cards (its numbers on hover)
    const tip = el('div', 'hr-tip'); tip.hidden = true;
    b.addEventListener('mousemove', (ev) => { tip.replaceChildren(el('div', 'h', `${name}: ${r.race}`), el('div', 'about', 'Extra healing over no racials'), tipLine('Overall', sign(r.gain, 2) + '%'), ...(f.enc === 'all' ? encGains(r) : []), tipLine('Raid deaths saved', fx(r.saved, 2) + ' per fight')); tip.hidden = false; const bx = $('.lx-cards').getBoundingClientRect(); tipAt(tip, $('.lx-cards'), ev.clientX - bx.left, ev.clientY - bx.top); });
    b.addEventListener('mouseleave', () => { tip.hidden = true; });
    b.append(tip);
    return b;
  }));
  // every card as wide as the longest healer or race name needs, beside the icon, as the DPS tab's cards
  const box = $('.lx-cards'), c0 = box.querySelector('.hr-spec');
  box.style.removeProperty('--card-w');
  const need = Math.max(0, ...[...box.querySelectorAll('.hr-spec .s, .hr-spec .r')].map((e) => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().width; }));
  if (c0 && need) {
    const cs = getComputedStyle(c0), px = (v) => parseFloat(v) || 0;
    box.style.setProperty('--card-w', Math.ceil(need + c0.querySelector('.pic').offsetWidth + px(cs.columnGap) + px(cs.paddingLeft) + px(cs.paddingRight) + px(cs.borderLeftWidth) * 2 + 4) + 'px');
  }
  fitNames(box);
  for (const b of ROOT.querySelectorAll('.lx-renc button')) { const e = ENC.find((x) => x.id === b.dataset.v); b.title = e ? `${e.label}: ${e.about}` : 'Every encounter'; }
  drawRaceTable(scope, f, p.rMetric);
}
// The race table, as the DPS tab's: click a healer to sort the races by it (again for the other way), the Race header to
// sort by name, or a race to order the healers by its results (again for class order; the rows stay where they are).
let tSort = { field: null, dir: 'desc', races: null }, colRace = null;
function drawRaceTable(scope, f, metric) {
  const tbl = $('.lx-racetable'), narrow = tbl.parentElement.clientWidth < 560;
  const m = RMETRIC[metric] || RMETRIC.gain, v = (r) => r[m.field], up = m.high ? 1 : -1;   // up: higher is better
  ROOT.querySelectorAll('.lx-metric button').forEach((b) => { b.setAttribute('aria-pressed', String(b.dataset.v === metric)); if (RMETRIC[b.dataset.v]) b.dataset.about = RMETRIC[b.dataset.v].note; });
  const bestOf = (list) => (m.high ? Math.max(...list) : Math.min(...list));
  const best = Object.fromEntries(CLASS_ORDER.map((c) => [c, bestOf(scope.filter((r) => r.cls === c).map(v))]));
  const all = scope.map(v), hi = Math.max(0.01, ...scope.map((r) => r.gain)), lo = Math.min(...all), top0 = Math.max(...all);
  const gainOf = (race, c) => { const r = scope.find((x) => x.race === race && x.cls === c); return r ? up * v(r) : null; };   // sorting value: larger is better
  const top = (race) => Math.max(...scope.filter((r) => r.race === race).map((r) => up * v(r)));
  let races = [...new Set(scope.map((r) => r.race))].sort((a, b) => top(b) - top(a));   // by default: each race's best result
  if (tSort.field === 'race') races.sort((a, b) => (tSort.dir === 'asc' ? a.localeCompare(b) : b.localeCompare(a)));
  else if (tSort.field) races.sort((a, b) => { const x = gainOf(a, tSort.field), y = gainOf(b, tSort.field); return (x == null) - (y == null) || (tSort.dir === 'asc' ? x - y : y - x); });
  else if (tSort.races) { const at = (r) => tSort.races.indexOf(r) + 1 || 99; races.sort((a, b) => at(a) - at(b)); }
  if (colRace && !races.includes(colRace)) colRace = null;
  const cols = colRace ? [...CLASS_ORDER].sort((a, b) => { const x = gainOf(colRace, a), y = gainOf(colRace, b); return (x == null) - (y == null) || y - x; }) : CLASS_ORDER;
  const head = (field, label, color, title) => {
    const th = el('th', field === 'race' ? 't' : ''), b = el('button', null, label);
    if (tSort.field === field) th.setAttribute('aria-sort', tSort.dir === 'asc' ? 'ascending' : 'descending');
    b.type = 'button'; if (color) b.style.color = color; if (title) b.title = title;
    b.addEventListener('click', () => { colRace = null; tSort = { field, dir: tSort.field === field ? (tSort.dir === 'asc' ? 'desc' : 'asc') : field === 'race' ? 'asc' : 'desc', races: null }; redraw(); });
    th.append(b); return th;
  };
  const hr = el('tr');
  hr.append(head('race', 'Race', null, 'Sort by race'), ...cols.map((c) => head(c, narrow ? SHORT[HEALER_NAME[c]] : HEALER_NAME[c], healerColor(HEALER_NAME[c]), `Sort the races by ${HEALER_NAME[c]}, best first`)));
  tbl.tHead.replaceChildren(hr);
  tbl.tBodies[0].replaceChildren(...races.map((race) => {
    const tr = el('tr'), any = scope.find((r) => r.race === race), td0 = el('td', 't lx-pickrace', race), ic = raceIcon(race, any.faction);
    if (ic.src) { td0.classList.add('lx-raceface'); td0.prepend(ic); }
    td0.dataset.fa = any.faction; td0.dataset.race = race; td0.tabIndex = 0; td0.setAttribute('role', 'button');
    td0.classList.toggle('picked', race === colRace);
    Object.assign(td0.dataset, { name: race, tipfa: any.faction, about: race === colRace ? 'Click to put the specs back in class order' : `Click to order the specs by ${race}’s results, best first` });   // the site's tooltip, not the browser's
    tr.append(td0);
    for (const c of cols) {
      const r = scope.find((x) => x.race === race && x.cls === c);
      if (!r) { const td = el('td', 'na', ''); Object.assign(td.dataset, { name: race, tipfa: any.faction, about: `A ${HEALER_NAME[c]} can't be ${race}` }); tr.append(td); continue; }
      const td = el('td', v(r) === best[c] ? 'top best' : '', m.cell(v(r)));
      // gain: gold by how much, red below no racials; % of best and HPS behind best: gold by how near the best
      const near = top0 === lo ? 1 : m.high ? (v(r) - lo) / (top0 - lo) : (top0 - v(r)) / (top0 - lo);
      td.style.background = metric === 'gain' ? `color-mix(in srgb, ${r.gain < 0 ? 'var(--ui-chart-status-critical)' : 'var(--trim)'} ${r.gain < 0 ? 22 : Math.round(10 + (Math.max(0, r.gain) / hi) * 30)}%, transparent)`
        : `color-mix(in srgb, var(--trim) ${Math.round(10 + near * 30)}%, transparent)`;
      const o = r.byEnc || {};
      Object.assign(td.dataset, { name: `${race} ${HEALER_NAME[c]}`, tipfa: any.faction, about: `${fx(r.pct, 2)}% of the best race, ${fx(r.gap, 1)} HPS behind it.\n${sign(r.gain, 2)}% healing over no racials, ${fx(r.saved, 2)} raid deaths saved per fight.
` + ENC.filter((e) => o[e.id] != null).map((e) => `${e.short} ${sign(o[e.id], 2)}%`).join(', ') });
      tr.append(td);
    }
    return tr;
  }));
  // Picking a race keeps the rows where they are (their order saved), so only the columns move.
  const body = tbl.tBodies[0];
  const pick = (td) => { tSort = { field: null, dir: 'desc', races: [...body.querySelectorAll('td.lx-pickrace')].map((t) => t.dataset.race) }; colRace = colRace === td.dataset.race ? null : td.dataset.race; redraw(); };
  body.onclick = (e) => { const td = e.target.closest('td.lx-pickrace'); if (td) pick(td); };
  body.onkeydown = (e) => { const td = e.target.closest('td.lx-pickrace'); if (td && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); pick(td); } };
  $('.lx-racenote').textContent = `${m.note} Differences under 0.5% are too small to trust.`;
}

// One healer's races: each race's extra effective healing over no racials (a Human's base stats), at Heavy and Extreme
// damage, both raid sizes, for the encounter and fight length picked; then the same at each fight length, as lines.
// The encounter and fight length picked in Best Race for Each Healer (both raid sizes are always averaged: picking one
// changes no healer's ranking, owner 2026-12-03).
const raceFilter = (p) => ({ enc: ['all', ...ENC.map((e) => e.id)].includes(p.rEnc) ? p.rEnc : 'all', len: ['all', '60', '120', '180', '300'].includes(String(p.rLen)) ? String(p.rLen) : 'all' });
const filterText = (f) => { const e = ENC.find((x) => x.id === f.enc); return `${e ? e.label.toLowerCase() : 'every encounter'}, both raid sizes, ${f.len === 'all' ? 'every fight length' : `${+f.len / 60} min fights`}`; };
// Every healer's races for the cards and the race table, with each encounter's gain for their tooltips.
function raceRows(cells, f, faction = 'All') {
  return CLASS_ORDER.flatMap((cls) => {
    const per = ENC.filter((e) => f.enc === 'all' || e.id === f.enc).map((e) => [e.id, raceGains(cells, cls, { ...f, enc: e.id }, 'All')]);
    return raceGains(cells, cls, f, faction).map((r) => ({ ...r, cls, byEnc: Object.fromEntries(per.map(([id, l]) => [id, (l.find((x) => x.race === r.race) || {}).gain]).filter(([, v]) => v != null)) }));
  });
}
const meanOf = (v) => (v.length ? v.reduce((x, y) => x + y, 0) / v.length : 0);
function raceGains(cells, cls, f, faction) {
  const keep = (r) => r.cls === cls && RACE_LEVELS.includes(r.level) && (f.enc === 'all' || r.enc === f.enc) && (f.len === 'all' || r.fight === +f.len);
  const rows = cells.filter(keep), none = new Map(), acc = new Map(), cell = (r) => [r.size, r.enc, r.fight, r.level].join('|');
  for (const r of rows) if (r.race === 'No racials') none.set(cell(r), r);
  // each fight's best race (of the faction picked), for % of best and HPS behind best
  const top = new Map();
  for (const r of rows) if (r.race !== 'No racials' && (faction === 'All' || r.faction === faction) && !(top.get(cell(r)) >= r.eff)) top.set(cell(r), r.eff);
  for (const r of rows) {
    if (r.race === 'No racials' || (faction !== 'All' && r.faction !== faction)) continue;
    const b = none.get(cell(r));
    if (!b || !b.eff) continue;
    const a = acc.get(r.race) || acc.set(r.race, { race: r.race, faction: r.faction, g: [], d: [], hps: [], hps0: [], p: [], gap: [] }).get(r.race), be = top.get(cell(r));
    a.g.push((r.eff / b.eff - 1) * 100); a.d.push(b.deaths - r.deaths); a.hps.push(r.eff / r.fight); a.hps0.push(b.eff / b.fight); a.p.push((r.eff / be) * 100); a.gap.push((be - r.eff) / r.fight);
  }
  return [...acc.values()].map((a) => ({ race: a.race, faction: a.faction, gain: meanOf(a.g), saved: meanOf(a.d), hps: meanOf(a.hps), hps0: meanOf(a.hps0), pct: meanOf(a.p), gap: meanOf(a.gap), n: a.g.length }))
    .sort((x, y) => y.gain - x.gain);
}
const FIGHTS = [60, 120, 180, 300];
function drawHealer(p, cells) {
  const cls = p.raceCls, name = HEALER_NAME[cls];
  const f = raceFilter(p);
  for (const [sel, v] of [['.lx-renc', f.enc], ['.lx-rlen', f.len]]) ROOT.querySelectorAll(sel + ' button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === v)));
  const enc = ENC.find((e) => e.id === f.enc);
  const encText = enc ? enc.label.toLowerCase() : 'every encounter';
  // the healer is picked in Best Race for Each Healer (owner, 2026-12-03: no menu here)
  const short = name.replace(/ (Druid|Hunter|Mage|Paladin|Priest|Rogue|Shaman|Warlock|Warrior)$/, '');   // the spec alone in the titles ("Holy"); the colour says which class
  const who0 = el('span', null, short); who0.style.color = healerColor(name);
  $('.lx-gainhead').replaceChildren('Racial Bonus – ', who0);
  const who = el('span', null, short); who.style.color = healerColor(name);
  $('.lx-lenhead').replaceChildren('Race Standings over Time – ', who);
  const list = raceGains(cells, cls, f, p.faction);
  $('.lx-gainabout').textContent = 'Healing each race adds over the same spec with no racials (Human base stats), stat differences included.';
  // the bars
  const box = $('.lx-gains');
  box.replaceChildren();
  if (!list.length) { box.append(el('p', 'hr-note', 'No race of this faction.')); }
  let gainsH = 0;
  if (list.length) {
    // as the DPS tab's: a fixed height, room for 10 races, the bars filling it however many races there are
    const gap = 6, boxH = 10 * (26 + gap) + 20, bh = Math.max(14, (boxH - 20) / list.length - gap), iz = Math.min(34, bh), W = Math.max(280, box.clientWidth), H = list.length * (bh + gap) + 20;
    gainsH = H;
    const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
    const probe = svg.append('text').attr('class', 'lab'), textW = (t) => { probe.text(t); return probe.node().getComputedTextLength(); };
    const savedText = (d) => (Math.abs(d.saved) >= 0.05 ? ` (${d.saved > 0 ? fx(d.saved, d.saved >= 10 ? 0 : 1) + ' saved' : fx(-d.saved, 1) + ' more deaths'})` : '');
    const ml = iz + 8 + Math.max(...list.map((d) => textW(d.race))) + 12, mr = Math.max(...list.map((d) => textW(sign(d.gain, 2) + '%' + savedText(d)))) + 12;
    probe.remove();
    const lo = Math.min(0, ...list.map((d) => d.gain)), hi = Math.max(0.1, ...list.map((d) => d.gain));
    const nt = W - ml - mr < 260 ? 2 : 4, x = d3.scaleLinear([lo, hi], [ml, W - mr]).nice(nt);
    svg.append('g').selectAll('line').data(x.ticks(nt)).join('line').attr('x1', x).attr('x2', x).attr('y1', 0).attr('y2', H - 18).attr('stroke', 'var(--ui-chart-grid)');
    // on a phone, every other (or third) label, counted from 0%, so none run into each other
    const ticks = x.ticks(nt), step = ticks.length > 1 ? ticks[1] - ticks[0] : 1, k = ticks.length > 1 ? Math.ceil(48 / (x(ticks[1]) - x(ticks[0]))) : 1;
    const labels = ticks.filter((t) => Math.round(t / step) % k === 0);
    svg.append('g').selectAll('text').data(labels).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').text((t) => sign(t, 1) + '%');
    svg.append('line').attr('x1', x(0)).attr('x2', x(0)).attr('y1', 0).attr('y2', H - 18).attr('stroke', 'var(--color-fg-muted)');
    const tone = (d, i) => (i === 0 && d.gain > 0 ? 'var(--hr-gold)' : d.gain > 0 ? 'var(--hr-up)' : d.gain < 0 ? 'var(--hr-down)' : 'var(--color-fg-muted)');
    const g = svg.append('g').selectAll('g').data(list).join('g').attr('transform', (d, i) => `translate(0,${i * (bh + gap) + 2})`);
    g.append('image').attr('href', (d) => rrIcons()[d.race] || null).attr('x', 0).attr('y', (bh - iz) / 2).attr('width', iz).attr('height', iz);
    window.lxFrame(g, 0, (bh - iz) / 2, iz, (d) => window.lxFaction(d.faction));
    g.append('text').attr('class', 'lab').attr('x', iz + 8).attr('y', bh / 2 + 4).text((d) => d.race);   // white, as the DPS tab's (the frame shows the faction)
    g.append('rect').attr('x', (d) => x(Math.min(0, d.gain))).attr('height', bh).attr('width', (d) => Math.max(1, Math.abs(x(d.gain) - x(0)))).style('fill', tone);
    const val = g.append('text').attr('class', 'val').attr('x', (d) => x(Math.max(0, d.gain)) + 6).attr('y', bh / 2 + 4);
    val.append('tspan').text((d) => sign(d.gain, 2) + '%');
    val.append('tspan').style('fill', 'var(--color-fg-muted)').text(savedText);
    const tip = el('div', 'hr-tip'); tip.hidden = true; box.append(tip);
    g.append('rect').attr('x', 0).attr('y', -gap / 2).attr('width', W).attr('height', bh + gap).attr('fill', 'transparent')
      .on('mousemove', (ev, d) => {
        tip.replaceChildren(Object.assign(el('div', 'h', `${name}: ${d.race}`), { style: `color: ${facColor(d.faction)}` }), tipLine('Extra healing', sign(d.gain, 2) + '%'),
          tipLine('Healing per second', `${num(Math.round(d.hps))} (no racials ${num(Math.round(d.hps0))})`), tipLine('Raid deaths saved', fx(d.saved, 2) + ' per fight'), tipLine('Results averaged', `${d.n} (40 fights each)`));
        tip.hidden = false; const [mx, my] = d3.pointer(ev, box); tipAt(tip, box, mx, my);
      })
      .on('mouseleave', () => { tip.hidden = true; });
  }
  drawGainLines(p, cells, cls, f, list, gainsH, encText);
}
// Race Standings over Time, as the DPS tab's: each race's healing as a share of the top race's (100%) at each fight length,
// every race starting level at 0 min (the dashed lead-in to its first point is not sim data).
function drawGainLines(p, cells, cls, f, order, gainsH, encText) {
  const box = $('.lx-lines'), legend = $('.lx-legend');
  box.replaceChildren(); legend.replaceChildren();
  $('.lx-linesabout').textContent = 'How close each race comes to the top race (100%) at each fight length.';
  if (!order.length) return;
  const per = FIGHTS.map((fight) => raceGains(cells, cls, { ...f, len: String(fight) }, p.faction));
  const color = new Map(order.map((r, i) => [r.race, i < 8 ? dash.colors[i] : 'var(--ui-chart-muted)']));
  const series = order.map((o) => ({ race: o.race, faction: o.faction, pts: FIGHTS.map((fight, i) => {
    const r = per[i].find((x) => x.race === o.race), top = Math.max(...per[i].map((x) => x.gain));
    return r ? { fight, pct: ((100 + r.gain) / (100 + top)) * 100 } : null;
  }).filter(Boolean) }));
  let hl = null;
  for (const s of series) {
    const b = el('button'); b.type = 'button';
    const sw = el('span', 'hr-sw'); sw.style.background = color.get(s.race);
    b.append(sw, el('span', null, s.race));
    for (const [ev, v] of [['mouseenter', s.race], ['focus', s.race], ['mouseleave', null], ['blur', null]]) b.addEventListener(ev, () => { hl = v; apply(); });
    legend.append(b);
  }
  // As tall as the bars' box beside it when the two share a row (the cards end level); else from the width.
  const side = getComputedStyle($('#h-healer')).flexDirection === 'row', card = box.closest('section'), gainCard = $('#h-gains');
  box.style.minHeight = '0'; box.style.height = '0px';
  const W = Math.max(280, box.clientWidth), H = side ? Math.max(180, Math.floor(gainCard.getBoundingClientRect().height - card.getBoundingClientRect().height)) : Math.round(Math.min(340, Math.max(220, W * 0.45)));
  box.style.height = '';
  const top = 8, bottom = H - 24;
  const lo = Math.min(...series.flatMap((s) => s.pts.map((d) => d.pct)));
  const yLo = Math.floor((lo - 0.25) * 2) / 2, y = d3.scaleLinear([yLo, 100 + (100 - yLo) * 0.08], [bottom, top]);
  const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
  const probe = svg.append('text').text('100.0%'), ml = probe.node().getComputedTextLength() + 10; probe.remove();
  const x = d3.scaleLinear([0, 300], [ml + 12, W - 16]);
  const ticks = y.ticks(5), fmt = d3.format('.' + Math.min(3, d3.precisionFixed(ticks[1] - ticks[0] || 1)) + 'f');
  svg.append('g').selectAll('line').data(ticks).join('line').attr('x1', ml).attr('x2', W).attr('y1', y).attr('y2', y).attr('stroke', 'var(--ui-chart-grid)');
  svg.append('g').selectAll('text').data(ticks).join('text').attr('x', ml - 6).attr('y', (t) => y(t) + 4).attr('text-anchor', 'end').text((t) => fmt(t) + '%');
  svg.append('g').selectAll('text').data([0, ...FIGHTS, 240].sort((a, b) => a - b)).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').text((t) => `${t / 60} min`);
  const guide = svg.append('line').attr('y1', top).attr('y2', bottom).attr('stroke', 'var(--color-fg-muted)').attr('stroke-dasharray', '3 3').style('display', 'none');
  const line = d3.line().x((d) => x(d.fight)).y((d) => y(d.pct));
  const leads = svg.append('g').selectAll('path').data(series).join('path').attr('d', (s) => (s.pts.length ? d3.line()([[x(0), y(100)], [x(s.pts[0].fight), y(s.pts[0].pct)]]) : null))
    .attr('fill', 'none').attr('stroke', (s) => color.get(s.race)).attr('stroke-width', 1.5).attr('stroke-dasharray', '3 4');
  const lines = svg.append('g').selectAll('path').data(series).join('path').attr('d', (s) => line(s.pts)).attr('fill', 'none').attr('stroke', (s) => color.get(s.race)).attr('stroke-width', 2);
  const dots = svg.append('g').selectAll('g').data(series).join('g').attr('fill', (s) => color.get(s.race));
  dots.selectAll('circle').data((s) => s.pts).join('circle').attr('cx', (d) => x(d.fight)).attr('cy', (d) => y(d.pct)).attr('r', 3);
  function apply() {
    const op = (s) => (!hl || s.race === hl ? 1 : 0.15);
    lines.attr('stroke-opacity', op).attr('stroke-width', (s) => (s.race === hl ? 3 : 2)); leads.attr('stroke-opacity', op); dots.attr('fill-opacity', op);
    legend.querySelectorAll('button').forEach((b, i) => b.setAttribute('aria-pressed', String(series[i].race === hl)));
  }
  apply();
  const tip = el('div', 'hr-tip'); tip.hidden = true; box.append(tip);
  svg.append('rect').attr('x', ml).attr('y', 0).attr('width', W - ml).attr('height', H).attr('fill', 'transparent')
    .on('mousemove', (ev) => {
      const [mx, my] = d3.pointer(ev, box), fight = FIGHTS.reduce((a, b) => (Math.abs(x(b) - mx) < Math.abs(x(a) - mx) ? b : a));
      guide.attr('x1', x(fight)).attr('x2', x(fight)).style('display', null);
      const rows = series.map((s) => ({ s, d: s.pts.find((d) => d.fight === fight) })).filter((r) => r.d).sort((a, b) => b.d.pct - a.d.pct);
      tip.replaceChildren(el('div', 'h', `${fight / 60} minute fights`), ...rows.map(({ s, d }) => { const r = tipLine(s.race, fx(d.pct, 2) + '%'); r.firstChild.style.color = color.get(s.race); return r; }));
      tip.hidden = false; tipAt(tip, box, mx, my);
    })
    .on('mouseleave', () => { tip.hidden = true; guide.style('display', 'none'); });
}

function draw() {
  if (ROOT.hidden) return;
  closeTMenu();
  const p = P();
  ROOT.querySelectorAll('.lx-faction button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === p.faction)));
  const solo = rrData(dash.data('healSoloStats')), team = rrData(dash.data('healTeamStats')), cells = dash.data('healRaceCells');
  const ok = (x) => x.status === 'ok' && x.data.length > 0;
  for (const sec of ROOT.querySelectorAll('.lx-raidbox')) {
    sec.hidden = !ok(solo);
    sec.dataset.size = p.size;
    if (ok(solo)) drawRaidBox(sec, p['b' + p.size], solo.data, ok(team) ? team.data : []);
  }
  $('#h-best').hidden = $('#h-matrix').hidden = $('#h-healer').hidden = !ok(cells);
  // the race rows for the faction picked: each fight's best race among its races, as the DPS tab's
  if (ok(cells)) { drawRaces(p, raceRows(cells.data, raceFilter(p), p.faction)); drawHealer(p, cells.data); }
}

// Spell breakdown: clicking a healer in the ranking turns the box into where that healer's healing comes from.
// Rows come from the `spells` dataset: each race's average per spell over its 40 runs at each fight length.
// Bars: the direct part solid, the heal-over-time part striped, absorbs outlined, and overhealing a faint tail.
const HEAL_SCHOOL = { priest: ['Holy', '#ffe680'], holy: ['Holy', '#ffe680'], disc: ['Holy', '#ffe680'], druid: ['Nature', '#5fd35f'], shaman: ['Nature', '#5fd35f'], paladin: ['Holy', '#ffe680'] };

// Setup: what a healer was simmed with in the role shown, from the `healSetup` dataset (as the DPS tab's Setup view):
// gear and enchants, talents (linked to the talent calculator), the character sheet at the race shown, settings,
// consumables and buffs. Gear, enchants, consumables and buffs link to Wowhead, whose tooltips show on hover.
const QUALITY = { 0: '#9d9d9d', 1: '#ffffff', 2: '#1eff00', 3: '#3d9bff', 4: '#b866ff', 5: '#ff8000' };
const suJson = (v) => (typeof v === 'string' ? JSON.parse(v) : v || []);
const suIcon = (name) => { const i = el('img'); i.alt = ''; i.loading = 'lazy'; if (name) i.src = 'images/icons/' + name + '.jpg'; return i; };
const suLink = (cls, text, url) => { const a = el('a', cls, text); if (url) { a.href = url; a.target = '_blank'; a.rel = 'noopener'; } return a; };
const SETTING_TIPS = {
  Role: 'Raid healer: heals the raid and steps in on a tank only once it drops below half health. Tank healer: heals both tanks first.',
  'Priority list': "The healing sim's list of which spell to cast on whom.",
  'Raid health': 'Raised so that the healers are never short of something to heal, which shows what each can put out.',
  'Between heals': 'The raid Paladin melees between heals and keeps Judgement of Wisdom on the boss (mana back to the healers).',
  'Racial cooldowns': 'Racial abilities with a cooldown (Berserking, Eureka!...) are used whenever they are ready.',
};
function drawHealSetup(p, view, minH) {
  const box = view.ctx.box, S = rrData(dash.data('healSetup'));
  const s = S.status === 'ok' && S.data.find((r) => r.cls === view.cls && r.role === p.role);
  view.ctx.note.textContent = s ? '' : `No setup for ${view.label} here.`;
  if (!s) return;
  const wrap = el('div', 'su');
  wrap.style.minHeight = Math.max(0, minH - 8) + 'px';
  const pts = [...suJson(s.points), 0, 0].slice(0, 3), head = el('div', 'su-head'), cal = el('a', null, pts.join('/'));
  cal.href = `/${s.cls}?${s.talents}`; cal.target = '_blank'; cal.rel = 'noopener'; cal.title = 'Open these talents in the talent calculator';
  head.append(cal, ` - ${view.race}`);
  if (view.options) head.append(el('div', 'su-note', 'The same in every run on this page.'));
  wrap.append(head);
  const section = (title, ...kids) => { const sec = el('div'); sec.append(...kids); wrap.append(sec); return sec; };
  const gear = el('div', 'su-gear');
  gear.append(...suJson(s.gear).map((g) => {
    const row = el('div', 'su-item'), name = suLink('su-name', g.name, g.url), ico = suLink('su-ico', null, g.url);
    name.style.color = QUALITY[g.q] || QUALITY[1];
    ico.append(suIcon(g.icon));
    row.append(ico, el('div', 'su-slot', g.slot), name);
    if (g.enchant) { const e = el('div', 'su-ench'); e.append(g.eurl ? suLink(null, g.enchant, g.eurl) : g.enchant); row.append(e); }
    return row;
  }));
  const bonus = suJson(s.setBonuses);
  // the gear's source is in About the Data; active set bonuses in the game's green
  section('Gear', gear, ...bonus.map((b) => Object.assign(el('div', 'su-note su-setbonus', 'Set bonus: ' + b), { style: 'color: #1eff00' })));
  // The character sheet at the race shown, fully buffed; hover a stat for where it comes from.
  const sheet = suJson(s.stats)[view.race] || suJson(s.stats)['No racials'];
  const tip = el('div', 'hr-tip su-tip'); tip.hidden = true;
  let statSec = null;
  if (sheet) {
    const grid = el('div', 'su-stats'), groups = new Map();
    for (const [grp, k, v, parts] of sheet) {
      if (!groups.has(grp)) { const g = el('div', 'su-statgrp'); g.append(el('div', 'su-statgh', grp)); groups.set(grp, g); grid.append(g); }
      const row = el('div', 'su-stat'); row.append(el('span', null, k), el('b', null, v));
      if (parts && parts.length) {
        row.classList.add('su-hasbd');
        row.addEventListener('mousemove', (ev) => {
          tip.replaceChildren(el('div', 'h', `${k}: ${v}`), ...parts.map(([a, b]) => tipLine(a, String(b))));
          tip.hidden = false;
          const bx = box.getBoundingClientRect();
          tipAt(tip, box, ev.clientX - bx.left, ev.clientY - bx.top);
        });
        row.addEventListener('mouseleave', () => { tip.hidden = true; });
      }
      groups.get(grp).append(row);
    }
    statSec = section('Stats', grid);
  }
  const chips = (rows) => {
    const c = el('div', 'su-chips');
    for (const r of rows) { const chip = r.url ? suLink('su-chip', null, r.url) : el('span', 'su-chip'); chip.append(suIcon(r.icon), r.name); c.append(chip); }
    return c;
  };
  const cons = suJson(s.consumables), when = [['pull', 'Before the pull'], ['fight', 'During the fight']].filter(([u]) => cons.some((c) => (c.use || 'pull') === u));
  const conSec = section('Consumables', ...when.map(([u, label]) => { const d = el('div', 'su-congrp'); d.append(el('div', 'su-statgh', label), chips(cons.filter((c) => (c.use || 'pull') === u))); return d; }));
  const buffSec = section('Buffs', chips(suJson(s.buffs)));
  const opts = el('div', 'su-opts');
  for (const [k, v] of view.options || suJson(s.options)) { const o = el('div', 'su-stat su-opt'); o.append(el('span', null, k), el('b', null, v)); if (SETTING_TIPS[k]) o.title = SETTING_TIPS[k]; opts.append(o); }
  const setSec = section('Settings', opts);
  // under the gear, side by side: stats and settings | consumables | buffs
  const cols = el('div', 'su-cols'), c1 = el('div', 'su-col'), c2 = el('div', 'su-col'), c3 = el('div', 'su-col');
  if (statSec) statSec.replaceWith(cols); else conSec.before(cols);
  c1.append(...(statSec ? [statSec] : []), setSec); c2.append(conSec); c3.append(buffSec); cols.append(c1, c2, c3);
  box.append(wrap, tip);
}

// A healer ability's variant in brackets, "Holy Light (Infusion)": the sims name it "Holy Light · Infusion" (the name the
// icons and links are keyed by), and the site shows no · dividers (owner, 2026-12-12).
const abName = (n) => String(n).replace(/\s*·\s*(.+)$/, ' ($1)');
function drawHealBreakdown(p, view, data, fitH) {
  const box = view.ctx.box, [school, c] = HEAL_SCHOOL[view.cls] || ['Holy', '#ffe680'];
  box.replaceChildren();
  const bar = el('div', 'hr-bdbar');
  // The card's title becomes a breadcrumb, as on the DPS and Tanks tabs: "Healing Per Second" goes back to all healers,
  // the healer's name opens the healer menu (to switch to another healer's breakdown), then the race it was simmed with.
  const h2 = view.ctx.h2, back = el('button', 'rr-crumb hr-back', h2.dataset.base ||= h2.textContent);
  back.type = 'button'; back.title = 'Back to all specs';
  back.addEventListener('click', view.ctx.close);
  const sep = () => el('span', 'rr-crumbsep', '›'), race = el('span', null, view.crumb || view.race);
  race.style.color = view.crumb ? 'var(--color-fg-muted)' : view.faction === 'Alliance' ? 'color-mix(in srgb, var(--hr-alliance) 70%, #fff)' : 'color-mix(in srgb, var(--hr-horde) 80%, #fff)';
  const who = view.ctx.healers && view.ctx.healers.length > 1 ? titlePicker(view.label, healerColor(view.label), view.ctx.healers, view.cls, view.ctx.pickHealer) : el('span', null, view.label);
  who.style.color = healerColor(view.label);
  h2.replaceChildren(back, sep(), who, sep(), race);
  // Abilities (the healing meter) or the setup it was simmed with, as the DPS and Tanks tabs' breakdowns.
  const tabs = el('div', 'hr-seg');
  tabs.setAttribute('role', 'group'); tabs.setAttribute('aria-label', 'Show');
  // A team's healer: Setup only, as the team runs save no per-spell numbers (Abilities greyed, its tooltip says why).
  const tab = view.team || p.specTab === 'setup' ? 'setup' : 'abilities';
  for (const [v, text] of [['abilities', 'Abilities'], ['setup', 'Setup']]) {
    const b = el('button', null, text);
    b.type = 'button'; b.setAttribute('aria-pressed', String(tab === v));
    if (view.team && v === 'abilities') {
      b.setAttribute('aria-disabled', 'true'); b.classList.add('lx-off');
      b.title = 'Only from the one-healer runs: team runs save each spec’s total healing, not each spell’s. Switch to 10-Man, 1 healer, to see it.';
    } else b.addEventListener('click', () => setP({ specTab: v }));
    tabs.append(b);
  }
  tabs.style.marginLeft = 'auto';
  bar.append(tabs);
  const legend = el('div', 'hr-bdlegend');
  box.append(bar, legend);
  if (tab === 'setup') { legend.remove(); drawHealSetup(p, view, fitH - bar.offsetHeight); return; }
  const rows = data.filter((r) => r.cls === view.cls && r.race === view.race && (p.specFight === 'all' || String(r.fight) === String(p.specFight)));
  if (!rows.length) { view.ctx.note.textContent = `No spell breakdown for ${view.label} (${view.race}) here.`; return; }
  // Average each spell over the fight lengths shown (one row per length); values are per second.
  const acc = new Map();
  for (const r of rows) {
    // The spell list can arrive as JSON text rather than a list.
    for (const [name, icon, hps, over, casts, crits, hits, hot, type] of typeof r.spells === 'string' ? JSON.parse(r.spells) : r.spells) {
      if (!acc.has(name)) acc.set(name, { name, icon, type, hps: 0, over: 0, casts: 0, crits: 0, hits: 0, hot: 0 });
      const a = acc.get(name), k = 1 / rows.length;
      a.hps += hps * k; a.over += over * k; a.casts += casts * k; a.crits += crits * k; a.hits += hits * k; a.hot += hot * k;
    }
  }
  const list = [...acc.values()].filter((a) => a.hps + a.over > 0.05).sort((a, b) => b.hps - a.hps);
  const total = list.reduce((s2, a) => s2 + a.hps, 0), totalOver = list.reduce((s2, a) => s2 + a.over, 0);
  const fightText = p.specFight === 'all' ? 'averaged over 1, 2, 3 and 5 minute fights' : `${p.specFight / 60} minute fights`;
  view.ctx.note.textContent = '';
  const sw = (kind) => { const e = el('span', 'hr-bdsw'); e.dataset.kind = kind; e.style.setProperty('--c', c); return e; };
  const key2 = (e, text) => { const k = el('span', 'hr-bdkey'); k.append(e, text); return k; };
  const isAbsorb = (a) => a.type === 'absorb', isChannel = (a) => String(a.type).startsWith('channel');
  legend.replaceChildren(key2(sw('direct'), school), key2(sw('direct'), 'Direct'), ...(list.some((a) => a.hot > 0) ? [key2(sw('hot'), 'Over time (HoT)')] : []),
    ...(list.some(isChannel) ? [key2(sw('channel'), 'Channel')] : []), ...(list.some(isAbsorb) ? [key2(sw('absorb'), 'Absorb')] : []), key2(sw('over'), 'Overhealing'));
  // As tall as the ranking it replaces, like the DPS tab's breakdown.
  const W = Math.max(280, box.clientWidth), outer = (e) => e.offsetHeight + parseFloat(getComputedStyle(e).marginBottom || 0), barH = outer(bar) + outer(legend);
  const slot = Math.max(16, (fitH - view.ctx.note.offsetHeight - barH - 22) / list.length), bh = Math.min(34, slot * 0.78), gap = slot - bh, H = list.length * slot + 22;
  const svg = d3.select(box).append('svg').attr('width', '100%').attr('viewBox', `0 0 ${W} ${H}`);
  const probe = svg.append('text').attr('class', 'lab'), textW = (t) => { probe.text(t); return probe.node().getComputedTextLength(); };
  const valText = (a) => `${num(Math.round(a.hps))} HPS (${fx((a.hps / total) * 100, 1)}%)`;
  const iz = Math.min(20, Math.max(14, bh)), ml = iz + 6 + Math.max(...list.map((a) => textW(abName(a.name)))) + 14, mr = Math.max(...list.map((a) => textW(valText(a)))) + 12;
  probe.remove();
  const x = d3.scaleLinear([0, Math.max(...list.map((a) => a.hps + a.over))], [ml, W - mr]);
  svg.append('g').selectAll('line').data(x.ticks(5)).join('line').attr('x1', x).attr('x2', x).attr('y1', 0).attr('y2', H - 18).attr('stroke', 'var(--ui-chart-grid)');
  svg.append('g').selectAll('text').data(x.ticks(5)).join('text').attr('x', x).attr('y', H - 4).attr('text-anchor', 'middle').text((t) => d3.format(',')(t));
  const pid = 'hr-hot-' + Math.random().toString(36).slice(2), pat = svg.append('defs').append('pattern').attr('id', pid).attr('patternUnits', 'userSpaceOnUse').attr('width', 8).attr('height', 8).attr('patternTransform', 'rotate(45)');
  pat.append('rect').attr('width', 8).attr('height', 8).style('fill', c).attr('fill-opacity', 0.35);
  pat.append('rect').attr('width', 4).attr('height', 8).style('fill', c);
  const chPat = svg.select('defs').append('pattern').attr('id', pid + '-ch').attr('patternUnits', 'userSpaceOnUse').attr('width', 24).attr('height', 8);
  chPat.append('rect').attr('width', 22).attr('height', 8).style('fill', c);
  const g = svg.append('g').selectAll('g').data(list).join('g').attr('transform', (a, i) => `translate(0,${i * (bh + gap) + 2})`);
  // The icon from the ability icons, else the spell's own icon file (the healing sim names one for every spell).
  g.append('image').attr('href', (a) => (window.ABILITY_ICONS || {})[a.name] || (a.icon ? `images/icons/${a.icon}.jpg` : null)).attr('x', 0).attr('y', (bh - iz) / 2).attr('width', iz).attr('height', iz);
  g.append('text').attr('class', 'lab').attr('x', iz + 6).attr('y', bh / 2 + 4).text((a) => abName(a.name));
  const direct = (a) => Math.max(0, a.hps - a.hot);
  g.append('rect').attr('x', x(0)).attr('height', bh).attr('width', (a) => Math.max(0, x(direct(a)) - x(0))).style('fill', (a) => (isChannel(a) ? `url(#${pid}-ch)` : c)).attr('fill-opacity', (a) => (isAbsorb(a) ? 0.25 : 0.9)).style('stroke', (a) => (isAbsorb(a) ? c : 'none')).attr('stroke-width', 1.5);
  g.append('rect').attr('x', (a) => x(direct(a))).attr('height', bh).attr('width', (a) => Math.max(0, x(a.hps) - x(direct(a)))).style('fill', `url(#${pid})`);
  g.append('rect').attr('x', (a) => x(a.hps)).attr('height', bh).attr('width', (a) => Math.max(0, x(a.hps + a.over) - x(a.hps))).style('fill', c).attr('fill-opacity', 0.18);
  g.append('text').attr('x', (a) => x(a.hps + a.over) + 6).attr('y', bh / 2 + 4).style('fill', '#fff').text(valText);
  const tip = el('div', 'hr-tip'); tip.hidden = true; box.append(tip);
  g.append('rect').attr('x', 0).attr('y', -gap / 2).attr('width', W).attr('height', bh + gap).attr('fill', 'transparent')
    .on('mousemove', (ev, a) => {
      const secs = p.specFight === 'all' ? null : +p.specFight;
      tip.replaceChildren(el('div', 'h', abName(a.name)), tipLine('Effective healing per second', num(Math.round(a.hps))), tipLine('Share', fx((a.hps / total) * 100, 1) + '%'),
        ...(a.hot > 0 && a.hot < a.hps - 0.5 ? [tipLine('From the heal over time', fx((a.hot / a.hps) * 100, 0) + '%')] : []),
        tipLine('Overhealing', a.hps + a.over > 0 ? fx((a.over / (a.hps + a.over)) * 100, 1) + '%' : '–'),
        ...(a.casts >= 0.05 ? [tipLine('Casts per fight', fx(a.casts, 1))] : []),
        ...(secs && a.casts >= 0.5 ? [tipLine('Effective healing per cast', num(Math.round((a.hps * secs) / a.casts)))] : []),
        ...(a.hits > 0 && !isAbsorb(a) ? [tipLine('Crit rate', fx((a.crits / a.hits) * 100, 1) + '%')] : []));
      tip.hidden = false;
      const [mx, my] = d3.pointer(ev, box), tw = tip.offsetWidth;
      tipAt(tip, box, mx, my);
    })
    .on('mouseleave', () => { tip.hidden = true; });
}

// A redraw empties and refills every box, and measuring the charts meanwhile lays out a much shorter page,
// which pulls the scroll position up. Hold the page's height and scroll position while it redraws.
const scrollerOf = (node) => {
  for (let n = node.parentElement; n; n = n.parentElement) {
    const o = getComputedStyle(n).overflowY;
    if ((o === 'auto' || o === 'scroll') && n.scrollHeight > n.clientHeight) return n;
  }
  return document.scrollingElement || document.documentElement;
};
function redraw() {
  const root = ROOT, sc = scrollerOf(root), top = sc.scrollTop;
  root.style.minHeight = root.offsetHeight + 'px';
  try { draw(); } finally { root.style.minHeight = ''; if (sc.scrollTop !== top) sc.scrollTop = top; }
}
dash.onData(redraw);


// Collapsible cards: the arrow before the title of the builds table and the notes folds the card down to its header.
let drawQueued = false;
const queueDraw = () => { if (!drawQueued) { drawQueued = true; requestAnimationFrame(() => { drawQueued = false; redraw(); }); } };
for (const card of ROOT.querySelectorAll('.hr-card')) {
  const h2 = card.querySelector('h2'), label = h2 ? h2.textContent : card.dataset.label, title = el('div', 'hr-title'), fold = el('button', 'hr-fold');
  fold.type = 'button';
  fold.setAttribute('aria-expanded', 'true');
  fold.setAttribute('aria-label', 'Collapse ' + label);
  fold.addEventListener('click', () => {
    const open = card.classList.toggle('collapsed') === false;
    fold.setAttribute('aria-expanded', String(open));
    fold.setAttribute('aria-label', (open ? 'Collapse ' : 'Expand ') + label);
    if (open) queueDraw();
  });
  // Only the cards that start folded (data-collapsed) or are marked data-fold can fold; the others always stay open, with no arrow.
  const foldable = card.hasAttribute('data-collapsed') || card.hasAttribute('data-fold');   // data-fold: foldable, open at first
  if (h2) { h2.replaceWith(title); title.append(fold, h2); } else if (foldable) { title.append(fold); card.querySelector('.hr-cardhead').prepend(title); }
  if (!foldable) fold.remove();
  // Cards marked data-collapsed start folded (the fights table and the notes).
  if (card.hasAttribute('data-collapsed')) { card.classList.add('collapsed'); fold.setAttribute('aria-expanded', 'false'); fold.setAttribute('aria-label', 'Expand ' + label); }
}
const named = document.getElementById(location.hash.slice(1));
if (named) setTimeout(() => named.scrollIntoView(), 0);
