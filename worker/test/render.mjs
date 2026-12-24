// Draws sample raid previews to worker/out/*.png (needs node, `npm install`, and src/RobotoCondensed-ExtraBold.ttf).
// Icons come from the live site, as the Worker fetches them.
import { readFile, writeFile, mkdir } from "node:fs/promises";
import { Resvg, initWasm } from "@resvg/resvg-wasm";
import { parseRoster, describe, iconsOf, rosterSvg } from "../src/roster.js";
import { parseShared, describeSim, simIcons, simSvg } from "../src/sim.js";

await initWasm(await readFile(new URL("../node_modules/@resvg/resvg-wasm/index_bg.wasm", import.meta.url)));
const font = await readFile(new URL("../src/RobotoCondensed-ExtraBold.ttf", import.meta.url));
await mkdir(new URL("../out/", import.meta.url), { recursive: true });

const SAMPLES = {
  "ten": "1pg4jae09k",
  "ten-named": "1pg4jae09k~Happy_Gilmore,Real_American,Brad_Hill,,Matthew_Rose,Tanky,,Bubbles,Seos",
  "twenty": "1pg4jae09kbqd5c8f2hr~Bearington",
  "one-group": "b",
  "fifteen": "1pg4jae09kbqd5c~Bearington",
  "long-names": "rpgj4al0ek~Michelangelo_Michelangelo,Real_American,Lost_Lover,Stoop_Kid,Matthew_Rose,Michelangelo_Michelangelo,Fel_Collinz,Lil_Chub,Paindo_French,Gentle_Milk",
  "long-twenty": "1pg4jae09kbqd5c8f2hr~Michelangelo_Michelangelo",
  "forty": "1pg4jae09kbqd5c8f2hr" + "0369cfilor" + "1pg4jae09k",
  "spread": "1----p----g----4----j",
};

for (const [name, q] of Object.entries(SAMPLES)) {
  const roster = parseRoster(q);
  const icons = {};
  for (const ic of iconsOf(roster)) {
    const r = await fetch(`https://foreverinfo.io/images/icons/${ic}.jpg`);
    if (r.ok) icons[ic] = "data:image/jpeg;base64," + Buffer.from(await r.arrayBuffer()).toString("base64");
  }
  const svg = rosterSvg(roster, icons);
  const png = new Resvg(svg, { font: { fontBuffers: [font], loadSystemFonts: false, defaultFontFamily: "Roboto Condensed" } }).render().asPng();
  await writeFile(new URL(`../out/${name}.png`, import.meta.url), png);
  console.log(`${name}: ${describe(roster)} (${png.length} bytes)`);
}

// shared Raid DPS Sim results (sim.js): a 5-player and a 20-player one
const fake = (code, names) => { const r = parseRoster(code), slots = r.slots.map(si => (si < 0 ? "-" : "0123456789abcdefghijklmnopqr"[si])).join(""), dps = {};
  r.slots.forEach((si, i) => { if (si >= 0) dps[i] = 1200 - i * 37; });
  return JSON.stringify({ code, res: { code: slots, n: Object.keys(dps).length, names, scen: "patchwerk", secs: 180, assign: {}, dps, tank: {}, raid: Object.values(dps).reduce((a, b) => a + b, 0), se: 3.5, samples: [[6000, 100, 70], [6010, 100, 72]], fights: 200 } }); };
const SIMS = { "sim-five": fake("5bj3r~Happy_Gilmore", ["Happy Gilmore"]), "sim-ten": fake("036-9ce1d4~Massew,Stoop,,Strott,,Brad,Nakey,Boquisha_Oneil,Bravest_Boy", ["Massew","Stoop","","Strott","","Brad","Nakey","Boquisha Oneil","Bravest Boy"]), "sim-twenty": fake("1pg4jae09kbqd5c8f2hr~Bearington", ["Bearington"]) };
for (const [name, body] of Object.entries(SIMS)) {
  const s = parseShared(body);
  if (!s) throw new Error(`${name}: parseShared refused it`);
  const icons = {};
  for (const ic of simIcons(s.res)) {
    const r = await fetch(`https://foreverinfo.io/images/icons/${ic}.jpg`);
    if (r.ok) icons[ic] = "data:image/jpeg;base64," + Buffer.from(await r.arrayBuffer()).toString("base64");
  }
  const png = new Resvg(simSvg(s.res, icons), { font: { fontBuffers: [font], loadSystemFonts: false, defaultFontFamily: "Roboto Condensed" } }).render().asPng();
  await writeFile(new URL(`../out/${name}.png`, import.meta.url), png);
  console.log(`${name}: ${describeSim(s.res)} (${png.length} bytes)`);
}
