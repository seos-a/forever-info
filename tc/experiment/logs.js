// Sims vs Logs (owner, 2026-12-13): under Sim Results by Build (DPS, Tanks) and the Race Table (Healing), each spec's rank in
// the sims beside its rank in Warcraft Logs Forever's parses (data/logs.json, from sync_logs.py), and how far it moved.
// Logs come from raid gear and real fights, the sims from pre-raid gear on a dummy, so the box compares shares of the best
// spec, never raw numbers: on each boss its best spec is 100%, the others a share of it; a spec's figure is its average
// over the bosses picked, each boss weighted by its parses (so a boss with a handful of kills can't swing it). The sims
// are matched to each boss's effective target count (sync_logs.py: its damage over its damage to the boss, 1.4 for a boss
// whose adds take about a third), blended between the whole numbers either side (1.4: the 1-target sim plus 40% of the
// spec's gain at 2 targets), at the fight length picked. A whole extra target all fight (owner's report, Dec 13:
// Assassination "+6" while it sims 2nd on one target) over-rewarded the cleave specs on bosses whose adds are a sideshow.
// The boss buttons (single target, cleave, AoE: sync_logs.py's sort) only pick the bosses; Single target first.
// Healers: HPS against the healing sim's solo HPS at the raid's size, every encounter and damage level averaged.
(() => {
  const L = (window.__DATA || {}).logs, D = window.__DATA || {};
  if (!L || !L.zones) return;
  const PROFILE = { single: 'Single target', cleave: 'Cleave', aoe: 'AoE', all: 'Whole raid' };
  const PROFILE_ABOUT = { single: 'Bosses whose damage nearly all goes to the boss: the fairest test of the sims',
    cleave: 'Bosses with adds or several bosses at once (up to half again as much damage on them as on the boss)',
    aoe: 'Bosses with many adds (over half again as much damage on them as on the boss)',
    all: 'Every boss with statistics, weighted by its parses' };
  const tgt = (b) => b.targets || Math.min(5, Math.max(1, b.ratio || 1));   // the boss's effective target count
  const FEW = 300;   // fewer parses than this over the bosses picked: the spec's rank is shown, greyed
  const CLASS_COLOR = { druid: '#FF7C0A', hunter: '#AAD372', mage: '#3FC7EB', paladin: '#F48CBA', priest: '#FFFFFF', rogue: '#FFF468', shaman: '#0070DD', warlock: '#8788EE', warrior: '#C69B6D' };
  const color = (s) => { const c = CLASS_COLOR[s.split(' ').pop().toLowerCase()]; return !c ? 'var(--color-fg)' : c === '#FFFFFF' ? c : `color-mix(in srgb, ${c} 85%, var(--color-fg))`; };
  const HEALER = { disc: 'Discipline Priest', druid: 'Restoration Druid', holy: 'Holy Priest', paladin: 'Holy Paladin', shaman: 'Restoration Shaman' };
  const ICON = { tank: { 'Feral Druid': 'Feral Bear' } };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const fx = (v, d = 0) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  const short = (n) => n.split(',')[0].split(' the ')[0].replace(/^The /, '');   // "Bandalar", "Gharalis", "Wild King": the note's boss list
  const date = new Date(L.date + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

  // The sims' value per spec at a fight length and target count (healers: raid size), their best build's average over races.
  const simCache = new Map();
  function sims(role, fight, t, size) {
    const k = [role, fight, t, size].join('|');
    if (simCache.has(k)) return simCache.get(k);
    const acc = new Map(), add = (spec, build, v) => { const key = spec + '|' + build; if (!acc.has(key)) acc.set(key, { spec, v: [] }); acc.get(key).v.push(v); };
    if (role === 'dps') {
      for (const r of t === 1 ? D.sims || [] : D.simsTargets || []) if (r.fight === fight && (t === 1 || r.targets === t)) add(r.spec, r.build, r.dps);
    } else if (role === 'tank') {
      for (const r of t === 1 ? D.tankRuns || [] : D.tankRunsTargets || []) if (r.measure === 'dps' && r.fight === fight && (t === 1 || r.targets === t)) add(r.spec, r.build, r.value);
    } else {
      for (const r of D.healSolo || []) if (r.fight === fight && r.size === size && HEALER[r.cls]) add(HEALER[r.cls], '', r.eff / r.fight);
    }
    const best = new Map();
    for (const { spec, v } of acc.values()) best.set(spec, Math.max(best.get(spec) || 0, mean(v)));
    simCache.set(k, best);
    return best;
  }

  // the sims at an effective target count: blended between the whole numbers either side
  function simsAt(role, fight, e, size) {
    if (role === 'heal') return sims(role, fight, 1, size);
    const lo = Math.floor(e), hi = Math.ceil(e), a = sims(role, fight, lo, size);
    if (lo === hi) return a;
    const b = sims(role, fight, hi, size), f = e - lo, out = new Map();
    for (const [s, v] of a) if (b.has(s)) out.set(s, v + f * (b.get(s) - v));
    return out;
  }
  const wmean = (xs, ws) => xs.reduce((t, x, i) => t + x * ws[i], 0) / ws.reduce((t, w) => t + w, 0);

  function rowsFor(role, st) {
    const zone = L.zones.find((z) => z.id === st.zone) || L.zones[0];
    const bosses = zone.bosses.filter((b) => st.profile === 'all' || b.profile === st.profile);
    const key = role === 'heal' ? 'heal' : role === 'tank' ? 'tank' : 'dps';
    const by = new Map();
    for (const b of bosses) {
      const t = b[key][st.pct] || {}, specs = Object.keys(t);
      if (!specs.length) continue;
      const e = tgt(b), sim = simsAt(role, st.fight, e, zone.size), w = specs.reduce((x, s) => x + t[s][1], 0);   // the boss's weight: its parses
      const topLog = Math.max(...specs.map((s) => t[s][0]));
      const topSim = Math.max(...specs.filter((s) => sim.has(s)).map((s) => sim.get(s)));
      for (const s of specs) {
        if (!sim.has(s)) continue;   // a spec the sims don't run (none today)
        if (!by.has(s)) by.set(s, { spec: s, parses: 0, bosses: [] });
        const r = by.get(s), lv = t[s][0], sv = sim.get(s);
        r.parses += t[s][1];
        r.bosses.push({ name: b.name, w, lv, lp: lv / topLog * 100, n: t[s][1], sv, sp: sv / topSim * 100, targets: e });
      }
    }
    const rows = [...by.values()].map((r) => {
      const ws = r.bosses.map((b) => b.w), m = (f) => wmean(r.bosses.map((b) => b[f]), ws);
      return { ...r, key: r.spec, logPct: m('lp'), simPct: m('sp'), logVal: m('lv'), simVal: m('sv') };
    });
    const rank = (f, out) => rows.slice().sort((a, b) => b[f] - a[f]).forEach((r, i) => { r[out] = i + 1; });
    rank('logPct', 'logRank'); rank('simPct', 'simRank');
    for (const r of rows) r.move = r.simRank - r.logRank;
    return { zone, bosses: bosses.filter((b) => Object.keys(b[key][st.pct] || {}).length), rows };
  }

  // the +/- cell: green where the spec ranks higher in the logs than in the sims, red where lower, stronger the further
  const moveCell = (td, d) => {
    td.textContent = d > 0 ? '+' + d : d < 0 ? '−' + -d : '0';
    if (!d) { td.style.color = 'var(--color-fg-muted)'; return; }
    const a = Math.min(Math.abs(d) / 8, 1);
    td.style.background = `rgba(${d > 0 ? '46, 160, 67' : '214, 52, 52'}, ${(0.18 + a * 0.62).toFixed(2)})`;
    td.style.color = '#fff';
    td.style.fontWeight = '600';
  };

  function setup(card) {
    const role = card.dataset.logs, pre = card.classList.contains('hr-card') ? 'hr' : 'rr';
    const unit = role === 'heal' ? 'HPS' : 'DPS';
    const st = { zone: L.zones[0].id, profile: 'single', pct: '95', fight: 180, sort: { field: 'logPct', dir: 'desc' } };
    const tools = card.querySelector('.lg-tools'), note = card.querySelector('.lg-note'), tbl = card.querySelector('.lg-table');
    const seg = (label, opts, get, set) => {
      const g = el('div', pre + '-seg'); g.setAttribute('role', 'group'); g.setAttribute('aria-label', label);
      for (const [v, text, about] of opts) { const b = el('button', null, text); b.type = 'button'; b.dataset.v = v; if (about) b.title = about; g.append(b); }
      g.addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (b) { set(b.dataset.v); draw(); } });
      g.sync = () => g.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === String(get()))));
      tools.append(g);
      return g;
    };
    const segs = [
      seg('Raid', L.zones.map((z) => [z.id, z.name, `${z.name} (${z.size}-player)`]), () => st.zone, (v) => { st.zone = +v; }),
      seg('Bosses', Object.entries(PROFILE).map(([v, t]) => [v, t, PROFILE_ABOUT[v]]), () => st.profile, (v) => { st.profile = v; }),
      seg('Percentile', [['95', '95th', 'Each spec’s 95th percentile parse: better than 95% of its players'], ['99', '99th', 'Each spec’s 99th percentile parse: its best players']], () => st.pct, (v) => { st.pct = v; }),
      seg('Fight length', [[60, '1 min'], [120, '2'], [180, '3'], [300, '5']].map(([v, t]) => [v, t, `Sims of ${v / 60} minute fights`]), () => st.fight, (v) => { st.fight = +v; }),
    ];
    const cols = [
      { field: 'spec', label: 'Spec' },
      { field: 'simVal', label: 'Sim ' + unit, num: true },
      { field: 'simPct', label: 'Sim % of best', num: true },
      { field: 'simRank', label: 'Sim rank', num: true, asc: true },
      { field: 'logVal', label: 'Logs ' + unit, num: true },
      { field: 'logPct', label: 'Logs % of best', num: true },
      { field: 'logRank', label: 'Logs rank', num: true, asc: true },
      { field: 'parses', label: 'Parses', num: true },
      { field: 'move', label: '+/− vs Sims', num: true, title: 'Places the spec moves from its sim rank to its rank in the logs: + higher in the logs, − lower' },
    ];
    function draw() {
      segs.forEach((g) => g.sync());
      const { zone, bosses, rows } = rowsFor(role, st);
      const tg = bosses.map(tgt), lo = Math.min(...tg), hi = Math.max(...tg), n2 = (v) => fx(v, v % 1 ? 1 : 0);
      const vs = role === 'heal' ? `the healing sim alone at ${zone.size}-player, every encounter averaged`
        : hi === 1 ? 'the sims at 1 target' : `the sims at each boss’s share of damage on adds (${lo === hi ? n2(lo) : n2(lo) + ' to ' + n2(hi)} targets: 1.4 is the 1-target sim plus 40% of the spec’s gain at 2)`;
      note.textContent = bosses.length
        ? `Warcraft Logs, ${zone.name}, the two weeks to ${date}: each spec’s ${st.pct}th percentile on ${bosses.length === 1 ? '1 boss' : bosses.length + ' bosses'} (${bosses.map((b) => short(b.name)).join(', ')}), against ${vs}, ${st.fight / 60} minute fights. % of best: each boss’s best spec is 100%, averaged over the bosses by their parses. Logs are raid gear and real fights, so their numbers run lower than the sims’; compare the ranks.`
        : `Warcraft Logs has no statistics for these bosses yet.`;
      const s = st.sort, m = s.dir === 'asc' ? 1 : -1;
      const sorted = rows.slice().sort((a, b) => (s.field === 'spec' ? a.spec.localeCompare(b.spec) : a[s.field] - b[s.field]) * m);
      const tr = el('tr');
      for (const c of cols) {
        const th = el('th', c.num ? '' : 't'), b = el('button', null, c.label);
        if (s.field === c.field) th.setAttribute('aria-sort', s.dir === 'asc' ? 'ascending' : 'descending');
        b.type = 'button'; if (c.title) b.title = c.title;
        b.addEventListener('click', () => { if (s.field === c.field) s.dir = s.dir === 'asc' ? 'desc' : 'asc'; else { s.field = c.field; s.dir = c.num && !c.asc ? 'desc' : 'asc'; } draw(); });
        th.append(b); tr.append(th);
      }
      tbl.tHead.replaceChildren(tr);
      tbl.tBodies[0].replaceChildren(...sorted.map((r) => {
        const row = el('tr'), few = r.parses < FEW;
        if (few) row.classList.add('lg-few');
        for (const c of cols) {
          const td = el('td', c.num ? '' : 't');
          if (c.field === 'spec') {
            const img = el('img', pre + '-sicon'), ic = (ICON[role] || {})[r.spec] || r.spec, src = (window.SPEC_ICONS || {})[ic];
            if (src) img.src = src;
            img.alt = ''; img.dataset.specIcon = ic;
            const n = el('span', null, r.spec + (few ? ' *' : '')); n.style.color = color(r.spec);
            td.append(img, n);
            if (few) { td.dataset.name = r.spec; td.dataset.about = `Only ${fx(r.parses)} parses on these bosses: its rank can move a lot.`; }
          } else if (c.field === 'move') moveCell(td, r.move);
          else {
            td.textContent = c.field.endsWith('Pct') ? fx(r[c.field], 1) + '%' : c.field.endsWith('Val') || c.field === 'parses' ? fx(r[c.field]) : r[c.field];
            if (c.field === 'logPct' || c.field === 'logVal') { td.dataset.name = `${r.spec}, logs`; td.dataset.about = r.bosses.map((b) => `${b.name}: ${fx(b.lv)} ${unit} (${fx(b.lp, 1)}%), ${fx(b.n)} parses`).join('\n'); }
            if (c.field === 'simPct' || c.field === 'simVal') { td.dataset.name = `${r.spec}, sims`; td.dataset.about = role === 'heal' ? `${fx(r.simVal)} HPS, ${fx(r.simPct, 1)}% of the best healer` : r.bosses.map((b) => `${b.name}, ${fx(b.targets, b.targets % 1 ? 2 : 0)} ${b.targets === 1 ? 'target' : 'targets'}: ${fx(b.sv)} ${unit} (${fx(b.sp, 1)}%)`).join('\n'); }
          }
          if (c.field === 'logRank' && r.logRank === 1 || c.field === 'simRank' && r.simRank === 1) td.classList.add('best', 'top');
          row.append(td);
        }
        return row;
      }));
    }
    card.lgDraw = draw;
    draw();
  }
  document.querySelectorAll('section[data-logs]').forEach(setup);
})();
