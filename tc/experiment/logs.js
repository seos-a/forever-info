// Sims vs Logs (owner, 2026-12-13): under Sim Results by Build (DPS, Tanks) and the Race Table (Healing), each spec's rank in
// the sims beside its rank in Warcraft Logs Forever's parses (data/logs.json, from sync_logs.py), and how far it moved.
// Logs come from raid gear and real fights, the sims from pre-raid gear on a dummy, so the box compares shares of the best
// spec, never raw numbers: on each boss its best spec is 100%, the others a share of it; a spec's figure is its average
// over its bosses, each boss weighted by its parses (so a boss with a handful of kills can't swing it). Single-target
// bosses only, against the 1-target sims (owner, 2026-12-13: "if we can't ensure something is accurate or logical, I
// don't want to do it"). Until then Cleave / AoE / All bosses buttons matched add bosses to a blend of the 1- and
// 2-target sims by the boss's damage ratio (1.4: the 1-target sim plus 40% of the spec's gain at 2), but that ratio
// can't tell switching to an add (no extra damage) from cleaving it, and the typical spec gains only about 13% from a
// second target all fight while Bandalar's adds took 42% extra: the blend was a guess. The sims are a single-target
// fight; so are these bosses (sync_logs.py's 'single': at most 12% of the damage off the boss).
// Healers: HPS against the healing sim's solo HPS at the raid's size, every encounter and damage level averaged.
(() => {
  const L = (window.__DATA || {}).logs, D = window.__DATA || {};
  if (!L || !L.zones) return;
  const FEW = 300;   // fewer parses than this over the bosses picked: the spec's rank is shown, greyed
  const CLASS_COLOR = { druid: '#FF7C0A', hunter: '#AAD372', mage: '#3FC7EB', paladin: '#F48CBA', priest: '#FFFFFF', rogue: '#FFF468', shaman: '#0070DD', warlock: '#8788EE', warrior: '#C69B6D' };
  const color = (s) => { const c = CLASS_COLOR[s.split(' ').pop().toLowerCase()]; return !c ? 'var(--color-fg)' : c === '#FFFFFF' ? c : `color-mix(in srgb, ${c} 85%, var(--color-fg))`; };
  const HEALER = { disc: 'Discipline Priest', druid: 'Restoration Druid', holy: 'Holy Priest', paladin: 'Holy Paladin', shaman: 'Restoration Shaman' };
  const ICON = { tank: { 'Feral Druid': 'Feral Bear' } };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
  const fx = (v, d = 0) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  const date = new Date(L.date + 'T12:00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });

  // The sims' value per spec at a fight length and target count (healers: raid size): its build's average over races,
  // the build being the spec's best at one target at that fight length, kept at every target count as on the Sims page's
  // DPS chart (owner, 2026-12-13).
  const simCache = new Map();
  function sims(role, fight, t, size) {
    const k = [role, fight, t, size].join('|');
    if (simCache.has(k)) return simCache.get(k);
    const one = t === 1 ? null : builds(role, fight, 1, size), at = builds(role, fight, t, size), best = new Map();
    for (const [spec, bs] of at) {
      const pick = one && one.get(spec) ? [...one.get(spec)].reduce((a, b) => (b[1] > a[1] ? b : a))[0] : null;
      best.set(spec, pick != null && bs.has(pick) ? bs.get(pick) : Math.max(...bs.values()));
    }
    simCache.set(k, best);
    return best;
  }
  // spec -> build -> its average over races
  function builds(role, fight, t, size) {
    const acc = new Map(), add = (spec, build, v) => { const key = spec + '|' + build; if (!acc.has(key)) acc.set(key, { spec, v: [] }); acc.get(key).v.push(v); };
    if (role === 'dps') {
      for (const r of t === 1 ? D.sims || [] : D.simsTargets || []) if (r.fight === fight && (t === 1 || r.targets === t)) add(r.spec, r.build, r.dps);
    } else if (role === 'tank') {
      for (const r of t === 1 ? D.tankRuns || [] : D.tankRunsTargets || []) if (r.measure === 'dps' && r.fight === fight && (t === 1 || r.targets === t)) add(r.spec, r.build, r.value);
    } else {
      for (const r of D.healSolo || []) if (r.fight === fight && r.size === size && HEALER[r.cls]) add(HEALER[r.cls], '', r.eff / r.fight);
    }
    const out = new Map();
    for (const [key, { spec, v }] of acc) { if (!out.has(spec)) out.set(spec, new Map()); out.get(spec).set(key.slice(spec.length + 1), mean(v)); }
    return out;
  }

  // The sims at a boss's kill length (its top parses' median, from Warcraft Logs' Rankings: logs.json `kill`), each spec's
  // value on the straight line between the sim lengths either side (60 / 120 / 180 / 300 s), held at the ends (owner,
  // 2026-12-13: a fight length button let a 1 minute sim stand against kills of 2 to 5 minutes).
  const LENGTHS = [60, 120, 180, 300];
  const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.round(t % 60)).padStart(2, '0')}`;
  function simsAtLength(role, t, size) {
    const c = Math.min(300, Math.max(60, t)), hi = LENGTHS.find((x) => x >= c), lo = [...LENGTHS].reverse().find((x) => x <= c);
    const a = sims(role, lo, 1, size);
    if (lo === hi) return a;
    const b = sims(role, hi, 1, size), f = (c - lo) / (hi - lo), out = new Map();
    for (const [sp, v] of a) if (b.has(sp)) out.set(sp, v + f * (b.get(sp) - v));
    return out;
  }
  const wmean = (xs, ws) => xs.reduce((t, x, i) => t + x * ws[i], 0) / ws.reduce((t, w) => t + w, 0);

  function rowsFor(role, st) {
    const zone = L.zones.find((z) => z.id === st.zone) || L.zones[0];
    const bosses = zone.bosses.filter((b) => b.profile === 'single');
    const key = role === 'heal' ? 'heal' : role === 'tank' ? 'tank' : 'dps';
    const by = new Map();
    for (const b of bosses) {
      const t = b[key][st.pct] || {}, specs = Object.keys(t);
      if (!specs.length) continue;
      const kill = b.kill || 180, sim = simsAtLength(role, kill, zone.size), w = specs.reduce((x, s) => x + t[s][1], 0);   // the boss's weight: its parses
      const topLog = Math.max(...specs.map((s) => t[s][0]));
      const topSim = Math.max(...specs.filter((s) => sim.has(s)).map((s) => sim.get(s)));
      for (const s of specs) {
        if (!sim.has(s)) continue;   // a spec the sims don't run (none today)
        if (!by.has(s)) by.set(s, { spec: s, parses: 0, bosses: [] });
        const r = by.get(s), lv = t[s][0], sv = sim.get(s);
        r.parses += t[s][1];
        r.bosses.push({ name: b.name, w, lv, lp: lv / topLog * 100, n: t[s][1], sv, sp: sv / topSim * 100, kill });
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
    td.textContent = d > 0 ? '+' + d : d < 0 ? '-' + -d : '0';   // a hyphen: the true minus (U+2212) and then an en dash looked too long beside the digits (owner, 2026-12-13 / 14)
    if (!d) { td.style.color = 'var(--color-fg-muted)'; return; }
    const a = Math.min(Math.abs(d) / 8, 1);
    td.style.background = `rgba(${d > 0 ? '46, 160, 67' : '214, 52, 52'}, ${(0.18 + a * 0.62).toFixed(2)})`;
    td.style.color = '#fff';
  };

  function setup(card) {
    const role = card.dataset.logs, pre = card.classList.contains('hr-card') ? 'hr' : 'rr';
    const unit = role === 'heal' ? 'HPS' : 'DPS';
    const st = { zone: L.zones[0].id, pct: '99', sort: { field: 'logPct', dir: 'desc' } };
    const tools = card.querySelector('.lg-tools'), note = card.querySelector('.lg-note'), tbl = card.querySelector('.lg-table');
    const seg = (label, opts, get, set) => {
      const g = el('div', pre + '-seg'); g.setAttribute('role', 'group'); g.setAttribute('aria-label', label);
      for (const [v, text, about] of opts) { const b = el('button', null, text); b.type = 'button'; b.dataset.v = v; if (about) b.title = about; g.append(b); }
      g.addEventListener('click', (e) => { const b = e.target.closest('button[data-v]'); if (b) { set(b.dataset.v); draw(); } });
      g.sync = () => g.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === String(get()))));
      tools.append(g);
      return g;
    };
    // The title is a breadcrumb, "Sims vs Logs › 20-man ▾", its last part a menu of the raids (owner, 2026-12-13: the
    // Hyjal Summit / Barrow Deeps switch until then). 99th percentile only (owner, same day: the sims are a perfect
    // player, so the logs' best players are the fair match; a 95th switch was one option too many).
    const h2 = card.querySelector('h2'), zoneName = (z) => `${z.size}-man`;
    const pick = el('button', pre + '-pick rr-pick2');
    pick.type = 'button'; pick.setAttribute('aria-haspopup', 'menu'); pick.setAttribute('aria-expanded', 'false');
    h2.append(el('span', 'rr-crumbsep', '›'), pick);
    let menu = null;
    const closeMenu = () => { if (menu) { menu.remove(); menu = null; pick.setAttribute('aria-expanded', 'false'); } };
    pick.addEventListener('click', (e) => {
      e.stopPropagation();
      if (menu) return closeMenu();
      menu = el('div', pre + '-menu'); menu.setAttribute('role', 'menu');
      for (const z of L.zones) {
        const item = el('button', null, `${zoneName(z)} (${z.name})`);
        item.type = 'button'; item.setAttribute('role', 'menuitemradio'); item.setAttribute('aria-checked', String(z.id === st.zone));
        if (z.id === st.zone) item.style.background = 'color-mix(in srgb, var(--color-fg) 10%, transparent)';
        item.addEventListener('click', () => { closeMenu(); st.zone = z.id; draw(); pick.focus(); });
        menu.append(item);
      }
      card.closest('[data-tab-panel]').append(menu);
      const bb = pick.getBoundingClientRect(), ob = menu.offsetParent.getBoundingClientRect();
      menu.style.left = bb.left - ob.left + 'px'; menu.style.top = bb.bottom + 4 - ob.top + 'px';
      pick.setAttribute('aria-expanded', 'true');
      menu.querySelector('[aria-checked="true"]').focus({ preventScroll: true });
    });
    document.addEventListener('pointerdown', (e) => { if (menu && !menu.contains(e.target) && !pick.contains(e.target)) closeMenu(); });
    document.addEventListener('keydown', (e) => { if (menu && e.key === 'Escape') { closeMenu(); pick.focus(); } });
    const segs = [];   // no switches: the raid is the title's menu, each boss's fight length its measured kill length
    const cols = [
      { field: 'spec', label: 'Spec' },
      { field: 'simVal', label: 'Sim ' + unit, num: true },
      { field: 'simPct', label: 'Sim % of Best', num: true },
      { field: 'simRank', label: 'Sim Rank', num: true, asc: true },
      { field: 'logVal', label: 'Logs ' + unit, num: true },
      { field: 'logPct', label: 'Logs % of Best', num: true },
      { field: 'logRank', label: 'Logs Rank', num: true, asc: true },
      { field: 'parses', label: 'Parses', num: true, title: `Warcraft Logs Forever parses on these bosses, the two weeks to ${date}` },
      { field: 'move', label: '+/-', num: true, title: 'Places the spec moves from its sim rank to its rank in the logs: + higher in the logs, - lower' },
    ];
    function draw() {
      segs.forEach((g) => g.sync());
      const { zone, bosses, rows } = rowsFor(role, st);
      pick.textContent = zoneName(zone); pick.title = zone.name;
      // the note kept to its point (owner, 2026-12-13); hover the boss count for the bosses
      if (!bosses.length) note.textContent = 'Warcraft Logs has no statistics for these bosses yet.';
      else {
        const b = el('span', 'lg-bosses', `${bosses.length} single-target ${bosses.length === 1 ? 'boss' : 'bosses'}`);
        b.dataset.name = `${zone.name}, single-target bosses`; b.dataset.about = bosses.map((x) => `${x.name}: ${mmss(x.kill || 180)} kills${(x.kill || 180) > 300 ? ', simmed at 5:00 (the longest sim)' : ''}`).join('\n');
        note.replaceChildren('99th percentile parses on ', b, ` vs ${role === 'heal' ? 'healing' : 'Patchwerk-style'} sims of comparable fight length. The last column shows how many places each ${role === 'heal' ? 'healer' : 'spec'} ranks higher (+) or lower (-) in the logs than in its sims.`);
      }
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
            if (c.field === 'simPct' || c.field === 'simVal') { td.dataset.name = `${r.spec}, sims`; td.dataset.about = r.bosses.map((b) => `${b.name}, ${mmss(Math.min(300, b.kill))} fight${b.kill > 300 ? ' (the longest sim)' : ''}: ${fx(b.sv)} ${unit} (${fx(b.sp, 1)}%)`).join('\n'); }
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
