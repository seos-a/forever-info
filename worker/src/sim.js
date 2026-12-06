// Shared Raid DPS Sim results (the Raid page's sim box, Copy Link): checks a result the page sends, and draws it as a
// PNG-ready SVG for link previews, in the roster picture's style (roster.js): a row per simmed player, best first, with
// the spec icon, the player's name (or the spec's) in its class colour, a bar in that colour and the DPS, under the
// raid's total and the fight.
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
  if (!n || !SCEN[r.scen] || !FIGHTS.includes(r.secs) || !num(r.raid, 0, 1e7) || !num(r.se, 0, 1e6) || !num(r.fights, 1, 1e5)) return null;
  const slots = roster.slots.map(si => (si < 0 ? "-" : RC_CODE[si])).join("");
  if (typeof r.code !== "string" || r.code !== slots) return null;   // the result is for this roster's slots
  const dps = {}, tank = {};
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
  const samples = Array.isArray(r.samples) ? r.samples.slice(0, 400).filter(s => Array.isArray(s) && num(s[0], 0, 1e7) && num(s[1], 1, 1e5)).map(([v, k]) => [r1(v), k]) : [];
  const res = { code: slots, n, names, scen: r.scen, secs: r.secs, best: !!r.best, kept: !!r.kept,
    ks: Array.isArray(r.ks) ? r.ks.filter(k => KS.has(k)) : [], assign: { curses: picks(a.curses), judges: picks(a.judges), bless },
    dps, tank, ab, got, raid: r1(r.raid), se: Math.round(r.se * 100) / 100, samples, fights: Math.round(r.fights), runs: num(r.runs, 1, 1000) ? Math.round(r.runs) : 1,
    took: num(r.took, 0, 1e8) ? Math.round(r.took) : 0 };
  return { code: encodeRoster(roster), res };
}

const fmt = n => Math.round(n).toLocaleString("en-US");
// "Raid DPS 14,696 · Patchwerk, 3 min · 20 players", for the preview's description
export const describeSim = res => `Raid DPS ${fmt(res.raid)} · ${SCEN[res.scen]}, ${res.secs / 60} min · ${res.n} player${res.n === 1 ? "" : "s"}`;

// the simmed players, best first: [slot, dps, spec]
const rowsOf = res => Object.entries(res.dps).map(([i, v]) => [+i, v, SPECS[RC_CODE.indexOf(res.code[+i])]]).filter(r => r[2]).sort((a, b) => b[1] - a[1]);
export const simIcons = res => [...new Set(rowsOf(res).map(r => r[2].icon))];

const W = 1200, M = 36;
// 1200x630 for up to 10 rows, taller for more (chat apps show a preview about 400 wide, so rows stay readable)
export const simSize = res => [W, Object.keys(res.dps).length <= 10 ? 630 : 900];

const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const EM = 0.48;
const cut = (s, px, size) => { if (s.length * size * EM <= px) return s; const max = Math.floor(px / (size * EM)); return s.slice(0, Math.max(1, max - 1)) + "…"; };
const text = (x, y, size, color, s, anchor = "start") =>
  `<text x="${x}" y="${y}" font-size="${size}" font-family="Roboto Condensed" font-weight="800" fill="${color}" stroke="#000" stroke-width="${2 * Math.max(2, Math.round(size / 14))}" stroke-linejoin="round" paint-order="stroke" text-anchor="${anchor}">${esc(s)}</text>`;
const icon = (x, y, size, href) => `<rect x="${x - 1}" y="${y - 1}" width="${size + 2}" height="${size + 2}" rx="2" fill="#000"/>` +
  (href ? `<image x="${x}" y="${y}" width="${size}" height="${size}" href="${href}" preserveAspectRatio="xMidYMid slice"/>` : `<rect x="${x}" y="${y}" width="${size}" height="${size}" fill="#2a2a2a"/>`);

// icons: { iconName: "data:image/jpeg;base64,..." }
export function simSvg(res, icons = {}) {
  const [, H] = simSize(res), rows = rowsOf(res), top = rows.length ? rows[0][1] : 1;
  const th = 92, rh = (H - th - M - 6) / Math.max(rows.length, 6), gap = Math.max(4, Math.round(rh * 0.16)), bh = rh - gap;
  const isz = Math.round(bh), fs = Math.min(34, Math.round(bh * 0.62)), lw = 330, bx = M + isz + 12 + lw, vw = 110, bmax = W - M - bx - vw;
  let body = text(M, 62, 46, "#ffd100", `Raid DPS ${fmt(res.raid)}`)
    + text(W - M, 60, 30, "#c8c8c8", `${SCEN[res.scen]} · ${res.secs / 60} min · ${res.n} player${res.n === 1 ? "" : "s"}`, "end");
  rows.forEach(([i, v, sp], k) => {
    const y = th + k * rh, w = Math.max(2, (v / top) * bmax), name = res.names[i] || `${sp.name} ${sp.cls}`;
    body += icon(M, y, isz, icons[sp.icon]);
    body += text(M + isz + 12, y + bh / 2 + fs * 0.36, fs, sp.color, cut(name, lw - 10, fs));
    body += `<rect x="${bx}" y="${y}" width="${w.toFixed(1)}" height="${bh}" rx="2" fill="${sp.color}"/>`;
    body += text(bx + w + 10, y + bh / 2 + fs * 0.36, fs, "#ffffff", fmt(v));
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<rect width="${W}" height="${H}" fill="#121212"/>
${body}
</svg>`;
}
