// The race-by-spec tables' size: each table's cell spacing is as big as its box's width allows without a sideways
// scrollbar (1.2 times at most, so the narrow Tanks and Healing tables don't get huge, down to half), and where even
// half spacing is too wide (the DPS table's 20 specs on a 1200px page) its text steps down too, half a pixel at a time
// to 8.5px at the least (not on a phone). It follows the window as it changes and the table as it is redrawn. The spacing is a CSS
// variable (--mz) on the table's box, the text size the table's own font-size, so both stay through the redraws.
document.querySelectorAll('.lx-matrix').forEach((table) => {
  const card = table.closest('section'), wrap = table.parentElement;
  // the table at its natural width (it is otherwise stretched to fill the box) fits the box
  const fits = () => {
    const prev = table.style.width;
    table.style.width = 'max-content';
    const ok = table.offsetWidth <= wrap.clientWidth - 2;
    table.style.width = prev;
    return ok;
  };
  const apply = () => {
    if (!wrap.clientWidth || !table.tBodies[0] || !table.tBodies[0].rows.length) return; // its tab is hidden, or no data yet
    table.style.fontSize = '';
    const base = parseFloat(getComputedStyle(table).fontSize) || 11;
    // the biggest text that fits at the tightest spacing, then the widest spacing that fits at that size. Each try lays
    // the whole table out again, so both are found by halving: trying every step froze the page at each redraw
    const sizes = [], set = (f, k) => {
      table.style.fontSize = f === base ? '' : f + 'px';
      card.style.setProperty('--mz', (1.2 - 0.05 * k).toFixed(2));   // k: 0 (1.2) to 14 (0.5)
    };
    const least = matchMedia('(max-width: 760px)').matches ? base : Math.min(base, 8.5);   // a phone: the other tables' size, never smaller; the table scrolls (owner, 2026-12-31)
    for (let f = base; f >= least - 1e-9; f -= 0.5) sizes.push(f);
    // the first of steps 0 to last that fits; the last one when none does
    const first = (last, put) => {
      let lo = 0, hi = last;
      while (lo < hi) { const mid = (lo + hi) >> 1; put(mid); if (fits()) hi = mid; else lo = mid + 1; }
      return lo;
    };
    const f = sizes[first(sizes.length - 1, (i) => set(sizes[i], 14))];
    set(f, first(14, (k) => set(f, k)));
  };
  let lastW = -1;
  new ResizeObserver(() => { if (wrap.clientWidth !== lastW) { lastW = wrap.clientWidth; apply(); } }).observe(wrap);
  // a redraw (another target count, fight length or measure; a sort) can change the columns
  new MutationObserver(apply).observe(table, { childList: true, subtree: true, characterData: true });
});

// A cell clicked is marked (a white frame) and stays marked through every redraw: another sort, measure, target count or
// fight length, so the eye can follow where it moves. It is found again by its race (the row's first cell) and spec (its
// column's heading); clicking it again clears the mark.
document.querySelectorAll('.lx-matrix').forEach((table) => {
  let mark = null;   // [race, spec]
  const raceOf = (tr) => tr.cells[0].textContent.replace(/▸/g, '').trim();
  const specOf = (i) => { const th = table.tHead.rows[0] && table.tHead.rows[0].cells[i]; return th ? th.textContent.replace(/[▲▼]/g, '').trim() : ''; };
  const show = () => {
    table.querySelectorAll('td.lx-mark').forEach((td) => td.classList.remove('lx-mark'));
    if (!mark) return;
    const head = table.tHead.rows[0]; if (!head) return;
    const col = [...head.cells].findIndex((th, i) => i > 0 && specOf(i) === mark[1]);
    const tr = [...table.tBodies[0].rows].find((r) => raceOf(r) === mark[0]);
    if (col > 0 && tr && tr.cells[col]) tr.cells[col].classList.add('lx-mark');
  };
  table.tBodies[0].addEventListener('click', (e) => {
    const td = e.target.closest('td');
    if (!td || td.cellIndex === 0 || td.classList.contains('na')) return;
    const key = [raceOf(td.parentElement), specOf(td.cellIndex)];
    mark = mark && mark[0] === key[0] && mark[1] === key[1] ? null : key;
    show();
  });
  new MutationObserver(show).observe(table, { childList: true, subtree: true, characterData: true });
});

