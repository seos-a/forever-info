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
