// Shared Raid DPS Sim results (the Raid page's sim box, Copy Link): checks a result the page sends, and draws it as a
// PNG-ready SVG for link previews, in the roster picture's style (roster.js) and the sim box's layout (simSvg).
import { RC_CODE, SPECS } from "./specs.js";
import { parseRoster, encodeRoster, playerCount, clean } from "./roster.js";

export const SCEN = { patchwerk: "Patchwerk", cleave: "Cleave", council: "Council", aoe: "AoE" };
const FIGHTS = [60, 120, 180, 300];
const PICKS = new Set(["curseOfElements", "curseOfRecklessness", "judgementOfTheCrusader", "judgementOfWisdom", "judgementOfLight",
  "greaterBlessingOfMight", "greaterBlessingOfKings", "greaterBlessingOfWisdom"]);
const KS = new Set(["druid", "hunter", "mage", "paladin", "priest", "rogue", "shaman", "warlock", "warrior"]);

const num = (v, lo, hi) => typeof v === "number" && Number.isFinite(v) && v >= lo && v <= hi;
const r1 = v => Math.round(v * 10) / 10;
const picks = v => Array.isArray(v) ? v.filter(f => PICKS.has(f)).slice(0, 3) : [];

// the page's POST body, {code, res} (tc/raid.html: rcShareSim), checked and cut down to what the page shows: null if
// it isn't a result for that roster. The roster is stored in link form; the result keeps only numbers, the slots' names at
// sim time and the buff picks
export function parseShared(body) {
  let j; try { j = JSON.parse(body); } catch { return null; }
  if (!j || typeof j.code !== "string" || !j.res || typeof j.res !== "object") return null;
  const roster = parseRoster(j.code), r = j.res, n = playerCount(roster);
  if (!n || typeof r.scen !== "string" || !Object.hasOwn(SCEN, r.scen) || !FIGHTS.includes(r.secs) || !num(r.raid, 0, 1e7) || !num(r.se, 0, 1e6) || !num(r.fights, 1, 1e5)) return null;
  const slots = roster.slots.map(si => (si < 0 ? "-" : RC_CODE[si])).join("");
  if (typeof r.code !== "string" || r.code !== slots) return null;   // the result is for this roster's slots
  const dps = Object.create(null), tank = {};   // dps: no inherited names, so dps[k] tells a simmed slot
  for (const [k, v] of Object.entries(r.dps || {})) { const i = +k; if (Number.isInteger(i) && roster.slots[i] >= 0 && num(v, 0, 1e6)) dps[i] = r1(v); }
  if (!Object.keys(dps).length) return null;
  for (const k of Object.keys(r.tank || {})) if (dps[k] != null) tank[k] = true;
  const names = Array.isArray(r.names) ? r.names.slice(0, 40).map((v, i) => (typeof v === "string" && roster.slots[i] >= 0 ? clean(v) : "")) : [];
  const a = r.assign || {}, bless = {};
  for (const [k, v] of Object.entries(a.bless || {})) if (KS.has(k)) bless[k] = picks(v);
  // each player's abilities per fight ([key, pet, damage, casts, landed hits, crits, periodic damage, landed ticks, crit
  // ticks, hit attempts]: tc/simraid/worker.js) and the buffs they got
  const ab = {}, got = {};
  for (const [k, rows] of Object.entries(r.ab || {})) if (dps[k] != null && Array.isArray(rows))
    ab[k] = rows.slice(0, 80).filter(x => Array.isArray(x) && typeof x[0] === "string" && /^[sio][\w:#-]{1,40}$/.test(x[0]) && typeof x[1] === "string" && x.length === 10 && x.slice(2).every(v => num(v, 0, 1e9)))
      .map(x => [x[0], clean(x[1]).slice(0, 20), ...x.slice(2).map(v => Math.round(v * 100) / 100)]);
  for (const [k, keys] of Object.entries(r.got || {})) if (dps[k] != null && Array.isArray(keys))
    got[k] = keys.slice(0, 60).filter(x => typeof x === "string" && /^[a-zA-Z]{1,40}(=Improved)?$/.test(x));
  // the DPS Over Time chart: each player's DPS in each second of the fight and how many fights lasted into each second
  const secs = r.secs + 2, tl = {};
  const cover = Array.isArray(r.cover) && r.cover.length <= secs && r.cover.every(v => num(v, 0, 1e5)) ? r.cover.map(Math.round) : null;
  if (cover) for (const [k, row] of Object.entries(r.tl || {})) if (dps[k] != null && Array.isArray(row) && row.length <= secs && row.every(v => num(v, 0, 1e7))) tl[k] = row.map(Math.round);
  const samples = Array.isArray(r.samples) ? r.samples.slice(0, 400).filter(s => Array.isArray(s) && num(s[0], 0, 1e7) && num(s[1], 1, 1e5)).map(([v, k, sd]) => num(sd, 0, 1e7) ? [r1(v), k, r1(sd)] : [r1(v), k]) : [];
  // the version of the sim files the page ran (raid.html: RC_SIMV): a result of another version is never added to
  const version = typeof r.v === "string" && /^[0-9a-f]{10}$/.test(r.v) ? { v: r.v } : {};
  const res = { ...version, code: slots, n, names, scen: r.scen, secs: r.secs, ...(r.gear === "bis" ? { gear: "bis" } : {}), best: !!r.best, kept: !!r.kept,
    ks: Array.isArray(r.ks) ? r.ks.filter(k => KS.has(k)) : [], assign: { curses: picks(a.curses), judges: picks(a.judges), bless },
    dps, tank, ab, got, raid: r1(r.raid), se: Math.round(r.se * 100) / 100, samples, fights: Math.round(r.fights), runs: num(r.runs, 1, 1000) ? Math.round(r.runs) : 1,
    took: num(r.took, 0, 1e8) ? Math.round(r.took) : 0, ...(cover && Object.keys(tl).length ? { tl, cover } : {}) };
  return { code: encodeRoster(roster), res };
}

// the raid's 95% margin of error in DPS, or null when it can't be told: as the page works it out (tc/raid.html: rcMargin,
// where the numbers are explained); change both
const T95 = [12.71, 4.3, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23];
export function margin(res) {
  const s = res.samples || [], df = s.length - 1;
  if (s.length && s.every(x => x[2] > 0)) return res.se * 1.96;
  return df < 1 ? null : res.se * (T95[df - 1] || 1.96 + 2.6 / df);
}

const fmt = n => Math.round(n).toLocaleString("en-US");
// raid gear is said, pre-raid gear (the default, and every result before the Gear switch) isn't
const gearNote = res => (res.gear === "bis" ? ", raid gear" : "");
// "Raid DPS 14,696, Patchwerk, 3 min, 20 players", for the preview's description (commas, no · divider: owner, 2026-12-12)
export const describeSim = res => `Raid DPS ${fmt(res.raid)}, ${SCEN[res.scen]}, ${res.secs / 60} min, ${res.n} player${res.n === 1 ? "" : "s"}${gearNote(res)}`;

// the simmed players, best first: [slot, dps, spec]
const rowsOf = res => Object.entries(res.dps).map(([i, v]) => [+i, v, SPECS[RC_CODE.indexOf(res.code[+i])]]).filter(r => r[2]).sort((a, b) => b[1] - a[1]);
export const simIcons = res => [...new Set(rowsOf(res).map(r => r[2].icon))];

const W = 1260, M = 36;
// 2:1 (1260x630) for up to 10 rows, the widest link previews keep whole (X's large card is 2:1); taller for more, so
// rows stay readable in a chat app's preview, about 400 wide
export const simSize = res => [W, Object.keys(res.dps).length <= 10 ? 630 : 900];

const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// Roboto Condensed ExtraBold's advance widths (thousandths of an em) for " " to "~", then "±" and "…" (measured in a
// browser from the same font at weight 800); other characters count as 0.5em
const ADV = [230,263,319,521,508,641,587,158,324,324,459,470,257,391,297,321,508,508,508,508,508,508,508,508,508,508,282,267,447,509,453,454,766,602,565,571,563,489,476,588,612,275,492,555,479,758,610,604,572,604,560,545,549,574,581,747,562,547,532,266,383,266,396,398,335,469,495,459,495,481,330,505,494,257,250,484,257,740,494,496,495,496,338,454,310,494,454,629,455,454,455,296,254,296,550,473,679];
const adv = ch => { const c = ch.charCodeAt(0); return c >= 32 && c < 127 ? ADV[c - 32] : ch === "±" ? ADV[95] : ch === "…" ? ADV[96] : 500; };
const wid = (s, size) => [...s].reduce((a, ch) => a + adv(ch), 0) / 1000 * size;   // a line's width in px
const cut = (s, px, size) => { if (wid(s, size) <= px) return s; const cs = [...s]; while (cs.length > 1 && wid(cs.join("") + "…", size) > px) cs.pop(); return cs.join("") + "…"; };
const STROKE = size => `stroke="#000" stroke-width="${2 * Math.max(2, Math.round(size / 14))}" stroke-linejoin="round" paint-order="stroke"`;
const text = (x, y, size, color, s, anchor = "start") =>
  `<text x="${x}" y="${y}" font-size="${size}" font-family="Roboto Condensed" font-weight="800" fill="${color}" ${STROKE(size)} text-anchor="${anchor}">${esc(s)}</text>`;
// one line in several colours: parts [[text, colour, size?]]
const spans = (x, y, size, parts) =>
  `<text x="${x}" y="${y}" font-size="${size}" font-family="Roboto Condensed" font-weight="800" ${STROKE(size)}>${parts.map(([t, c, sz]) => `<tspan fill="${c}"${sz ? ` font-size="${sz}"` : ""}>${esc(t)}</tspan>`).join("")}</text>`;
const icon = (x, y, size, href) => `<rect x="${x - 1}" y="${y - 1}" width="${size + 2}" height="${size + 2}" rx="2" fill="#000"/>` +
  (href ? `<image x="${x}" y="${y}" width="${size}" height="${size}" href="${href}" preserveAspectRatio="xMidYMid slice"/>` : `<rect x="${x}" y="${y}" width="${size}" height="${size}" fill="#2a2a2a"/>`);
// The page's result, as it looks in the sim box: on the left a row per simmed player, best first (the spec icon, the
// player's name or the spec alone in its class colour, a bar in that colour, the DPS), no gridlines; on the
// right the fight (scenario, length, players) in grey over "Raid DPS: 7,557 (±5)" (no ± when it can't be told: margin).
// icons: { iconName: "data:image/jpeg;base64,..." }
export function simSvg(res, icons = {}) {
  const [, H] = simSize(res), rows = rowsOf(res), top = rows.length ? rows[0][1] : 1;
  const PX = W - M - 400, cr = PX - 24;                       // the right-hand panel, and the chart's right edge
  const y0 = M, y1 = H - M;                                   // the rows
  const rh = (y1 - y0) / Math.max(rows.length, 6), bh = Math.round(rh * 0.78), isz = bh, fs = Math.min(30, Math.round(bh * 0.6));
  const label = ([i, , sp]) => res.names[i] || sp.name;
  const lw = Math.min(250, Math.max(...rows.map(r => wid(label(r), fs)), 60));
  const bx = M + isz + 14 + lw + 14, vw = wid(fmt(top), fs) + 12, ax = cr - vw;   // bars from bx; the axis ends where the top value still fits
  // no axis numbers here, so the top bar runs the whole axis (not to the next round number); no gridlines
  const X = v => bx + (v / top) * (ax - bx);
  let body = "";
  rows.forEach((r, k) => {
    const [, v, sp] = r, y = y0 + k * rh + (rh - bh) / 2, w = Math.max(2, X(v) - bx);
    body += icon(M, y, isz, icons[sp.icon]);
    body += text(M + isz + 14, y + bh / 2 + fs * 0.36, fs, sp.color, cut(label(r), lw, fs));
    body += `<rect x="${bx}" y="${y}" width="${w.toFixed(1)}" height="${bh}" fill="${sp.color}"/>`;
    body += text((bx + w + 10).toFixed(1), y + bh / 2 + fs * 0.36, fs, "#ffffff", fmt(v));
  });
  // the panel: the fight on one line, then the raid's DPS as large as fits
  const pw = W - M - PX, one = `${SCEN[res.scen]}, ${res.secs / 60} min, ${res.n} player${res.n === 1 ? "" : "s"}${gearNote(res)}`;
  // both lines as large as fit the panel's width (2% kept spare), on one line each
  const ifs = Math.min(44, Math.floor(pw * 0.98 / wid(one, 1))), lines = [one];
  const m = margin(res), pm = m == null ? "" : `(±${fmt(m)})`, dps = fmt(res.raid), big = Math.min(80, Math.floor(pw * 0.98 / (wid("Raid DPS: " + dps, 1) + (pm ? wid(" " + pm, 0.6) : 0))));
  const blockH = lines.length * (ifs + 8) + 14 + big, by = (y0 + y1) / 2 - blockH / 2;
  lines.forEach((l, k) => { body += text(PX, by + ifs + k * (ifs + 8), ifs, "#d0d0d0", l); });
  body += spans(PX, by + lines.length * (ifs + 8) + 14 + big * 0.8, big, [["Raid DPS: ", "#ffffff"], [dps, "#ffd100"], ...(pm ? [[" " + pm, "#9a9a9a", Math.round(big * 0.6)]] : [])]);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<rect width="${W}" height="${H}" fill="#121212"/>
${body}
</svg>`;
}
