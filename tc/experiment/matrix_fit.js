// The race-by-spec tables' size: each table's cell spacing is as big as its box's width allows without a sideways
// scrollbar (1.2 times at most, so the narrow Tanks and Healing tables don't get huge, down to half), and where even
// half spacing is too wide (the DPS table's 21 specs on a 1200px page) its text steps down too, half a pixel at a time
// to 9px at the least. It follows the window as it changes and the table as it is redrawn. The spacing is a CSS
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
    // the biggest text first, then the widest spacing that fits at that size
    for (let f = base; f >= Math.min(base, 9) - 1e-9; f -= 0.5) {
      table.style.fontSize = f === base ? '' : f + 'px';
      for (let v = 1.2; v >= 0.5 - 1e-9; v -= 0.05) {
        card.style.setProperty('--mz', v.toFixed(2));
        if (fits()) return;
      }
    }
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

// Hovering a value: the cell framed, its row and column a shade lighter, and its race and spec heading lit, so it is
// plain which race and spec a number belongs to. Hovering a spec heading or a race name lights its column or row.
document.querySelectorAll('.lx-matrix').forEach((table) => {
  const clear = () => table.querySelectorAll('.lx-hcell, .lx-hline, .lx-hlab').forEach((c) => c.classList.remove('lx-hcell', 'lx-hline', 'lx-hlab'));
  // a spec heading lights its column, a race name its row, a value both (and itself)
  const row = (tr) => { tr.cells[0].classList.add('lx-hlab'); for (const c of tr.cells) if (c.cellIndex > 0) c.classList.add('lx-hline'); };
  const col = (i) => {
    const th = table.tHead.rows[0] && table.tHead.rows[0].cells[i];
    if (th) th.classList.add('lx-hlab');
    for (const r of table.tBodies[0].rows) if (r.cells[i]) r.cells[i].classList.add('lx-hline');
  };
  table.addEventListener('mouseover', (e) => {
    const cell = e.target.closest('td, th');
    clear();
    if (!cell || !table.contains(cell)) return;
    const i = cell.cellIndex;
    if (cell.tagName === 'TH') { if (i > 0) col(i); return; }
    row(cell.parentElement);
    if (i > 0) { col(i); cell.classList.add('lx-hcell'); }
  });
  table.addEventListener('mouseleave', clear);
});
