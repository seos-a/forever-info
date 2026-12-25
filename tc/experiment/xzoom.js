// Helpers the tabs' scripts share: pinch zoom, clips, spec names that fit, and a view's loading / failed state.

// A view whose dataset isn't here yet (dash.data loads it when first asked): "Loading…", or, when it couldn't be loaded,
// that and a button to try again. h: the height the box keeps meanwhile, so the page doesn't jump.
window.lxWait = (box, res, id, h) => {
  const w = document.createElement('div'), failed = res.status === 'error';
  w.className = 'lx-wait'; w.setAttribute('role', 'status'); w.style.minHeight = Math.max(60, h || 0) + 'px';
  w.append(failed ? 'This couldn’t be loaded.' : 'Loading…');
  if (failed) { const b = document.createElement('button'); b.type = 'button'; b.className = 'rr-reset'; b.textContent = 'Try again'; b.addEventListener('click', () => dash.retry(id)); w.append(b); }
  box.append(w);
};
// A whole tab whose data isn't here yet (Healing, Tanks: a file each): the message above in place of its boxes. True while
// it waits; res: the dataset that isn't here, or nothing once all are.
window.lxTabWait = (root, res, id) => {
  const old = root.querySelector(':scope > .lx-tabwait'); if (old) old.remove();
  root.classList.toggle('lx-notyet', !!res);
  if (res) { const box = document.createElement('div'); box.className = 'lx-tabwait'; root.append(box); lxWait(box, res, id, 300); }
  return !!res;
};
// Touch: two fingers pinch to zoom (and move along) a scrolling timeline that redraws itself, so the listeners go on
// the touched elements, which keep getting the fingers' events after a redraw takes them out of the page.
// begin(clientX) when the second finger lands, move(scale since then, clientX) as they move; clientX is their midpoint.
window.pinchZoom = (node, { begin, move }) => {
  let d0 = 0, raf = 0, last = null, on = [];
  const dist = (t) => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY) || 1, mid = (t) => (t[0].clientX + t[1].clientX) / 2;
  const onMove = (e) => {
    if (!d0 || e.touches.length !== 2) return;
    if (e.cancelable) e.preventDefault();
    last = [dist(e.touches) / d0, mid(e.touches)];
    if (!raf) raf = requestAnimationFrame(() => { raf = 0; if (d0) move(...last); });
  };
  const stop = (e) => {
    if (e && e.touches.length >= 2) return;
    d0 = 0;
    for (const t of on) { t.removeEventListener('touchmove', onMove); t.removeEventListener('touchend', stop); t.removeEventListener('touchcancel', stop); }
    on = [];
  };
  node.addEventListener('touchstart', (e) => {
    if (e.touches.length !== 2) return;
    stop(); d0 = dist(e.touches); begin(mid(e.touches));
    on = [...new Set([...e.touches].map((t) => t.target))];
    for (const t of on) { t.addEventListener('touchmove', onMove, { passive: false }); t.addEventListener('touchend', stop); t.addEventListener('touchcancel', stop); }
  }, { passive: true });
};
// A clip path for the plot area, so zoomed bars and boxes don't run over the race names.
window.xZoomClip = (svg, left, right, height) => {
  const id = 'xz-' + Math.random().toString(36).slice(2);
  svg.append('defs').append('clipPath').attr('id', id).append('rect').attr('x', left).attr('y', -4).attr('width', right - left).attr('height', height + 8);
  return `url(#${id})`;
};
// On a narrow screen (a phone), charts shorten spec names so their bars keep room: "Prot Warrior", "Resto Druid".
window.shortSpec = (n) => n.replace(/^Protection /, 'Prot ').replace(/^Restoration /, 'Resto ').replace(/^Beast Mastery /, 'BM ')
  .replace(/^Marksmanship /, 'MM ').replace(/^Enhancement /, 'Enh ').replace(/^Assassination /, 'Assa ').replace(/^Survival /, 'Surv ').replace(/^Demonology /, 'Demo ')
  .replace(/^Destruction /, 'Destro ').replace(/^Affliction /, 'Affli ').replace(/^Elemental /, 'Ele ').replace(/^Retribution /, 'Ret ').replace(/^Subtlety /, 'Sub ');
window.narrowChart = (W) => W < 560;
// A card title "Racial Bonus – Demonology": the spec shortened ("Demo") when the full title would take two lines
// beside the card's switches (owner, 2026-12-07); `span` is the coloured spec name, `spec` its full name.
window.fitSpecHead = (h, label, span, spec) => {
  if (!h) return;
  h.replaceChildren(label, span);
  const lh = parseFloat(getComputedStyle(h).lineHeight) || 20;
  if (h.offsetHeight > lh * 1.5) { span.textContent = shortSpec(spec).replace(/ (Druid|Hunter|Mage|Paladin|Priest|Rogue|Shaman|Warlock|Warrior)$/, ''); return true; }
  return false;
};
// Cards side by side (Racial Bonus, Race Standings over Time): when one title is shortened, the others are too, so the
// two never read "MM" and "Marksmanship" (owner, 2026-12-13). Each item is fitSpecHead's arguments.
window.fitSpecHeads = (items) => {
  if (items.map((a) => fitSpecHead(...a)).some(Boolean)) for (const [h, , span, spec] of items) if (h) span.textContent = shortSpec(spec).replace(/ (Druid|Hunter|Mage|Paladin|Priest|Rogue|Shaman|Warlock|Warrior)$/, '');
};
// A touch screen has no hover, so the charts' notes say "tap" and leave out what hovering shows.
window.touchScreen = () => matchMedia('(hover: none)').matches;
// A ranking chart's spec names on a phone: the spec alone ("Survival", "Fury") when no two rows would then read the
// same, since the icon and class colour already say the class; else shortSpec's "Prot Warrior".
const CLASS_WORD = / (Warrior|Paladin|Hunter|Rogue|Priest|Shaman|Mage|Warlock|Druid)$/;
window.rankNames = (names) => {
  const short = names.map(shortSpec), bare = short.map((n) => n.replace(CLASS_WORD, ''));
  return new Set(bare).size === bare.length ? bare : short;
};
// The same on wider screens, unshortened ("Beast Mastery"), even where two read the same (the Tanks tab's two
// Protections, the Healing tab's two Holys): the icon and class colour tell them apart (owner, 2026-12-11).
window.specNames = (names) => names.map((n) => n.replace(CLASS_WORD, ''));
// A ranking chart's scale: it ends on a labelled gridline (the longest bar inside it) and is as wide as it can be while
// each bar's value and portrait (tail(d) px after the bar) still fit, so the top bars' values may pass the last line.
// The last gridline stays far enough in for its label ("1,500", centred on it) to fit too.
window.rankScale = (items, hi, ml, W, tail, ticks) => {
  const end = d3.scaleLinear().domain([0, Math.max(...items.map(hi))]).nice(ticks).domain()[1] || 1;
  const k = Math.min((W - 4 - ml - 3.5 * String(d3.format(',')(end)).length) / end, ...items.map((d) => (hi(d) > 0 ? (W - 2 - ml - tail(d)) / hi(d) : Infinity)));
  return d3.scaleLinear([0, end], [ml, ml + end * k]);
};
