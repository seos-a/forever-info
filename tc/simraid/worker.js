// Sim My Raid's worker: WoWSims Forever's raid sim (lib.wasm.gz next to this file, built by sync_raidsim.py) off the
// page's thread. Its first message is {module}: the engine, compiled once by the page (raidsim.js: engine) and shared by
// every worker, or null to fetch and compile it here. It posts {ready} once the engine is running. Each message after
// {job, req (a RaidSimRequest as protojson
// text), w (the worker's number, echoed back), iters, seed} runs that many iterations, posting {job, w, prog: iterations
// done} as it goes, and answers {job, w, raidDps, raidSd (the standard
// deviation between its fights), players: [{name, dps, ab}]} or {job, w, error}. ab is the player's
// abilities (and its pets'), per fight: [key, pet, damage, casts, landed hits, crits, periodic damage, landed ticks, crit
// ticks, hit attempts] (counted as WoWSims' own results page counts them: sim_result.ts), keyed as names.json
// (sync_raidsim.py: GO_NAMES) keys them. tl is the player's damage in each second of the fight (its pets' too), summed
// over this call's fights, and the answer's cover how much of each second they lasted, summed (the DPS Over Time chart:
// sync_raidsim.py's GO_TIMELINE, handed over in the result's logs).
const V = self.location.search;   // "?v=<the sim files' version>", passed on to the engine's files
importScripts("wasm_exec.js" + V);
let ready = null;
async function start(module) {
  const go = new Go();
  let instance;
  if (module) instance = await WebAssembly.instantiate(module, go.importObject);   // a Module gives the Instance itself
  else {
    const res = await fetch("lib.wasm.gz" + V);
    if (!res.ok) throw new Error("couldn't load the sim engine");
    const bytes = await new Response(res.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
    ({ instance } = await WebAssembly.instantiate(bytes, go.importObject));
  }
  const up = new Promise(ok => { self.wasmready = ok; });   // the engine's main() calls wasmready() once its functions are set
  // the engine's main() never returns: if it stops (a crash in the engine, out of memory) every call after would fail
  // or never answer, so the page is told and starts fresh workers (raidsim.js: drop)
  go.run(instance).then(() => postMessage({ dead: "the sim engine stopped" }));
  await up;
}
onmessage = async (e) => {
  if (!ready) { ready = start(e.data.module); ready.then(() => postMessage({ ready: true }), err => postMessage({ loadError: err.message })); return; }
  const { job, w, iters, seed } = e.data;
  try { await ready; } catch (err) { postMessage({ job, w, error: err.message }); return; }
  const req = JSON.parse(e.data.req);
  req.simOptions = { iterations: iters, randomSeed: String(seed) };
  let r;
  let last = 0;   // the engine's progress, passed on at most every 100 ms
  const prog = done => { const t = performance.now(); if (t - last > 100) { last = t; postMessage({ job, w, prog: done }); } };
  try { r = JSON.parse((self.raidSimJsonProgress ? await self.raidSimJsonProgress(JSON.stringify(req), prog) : self.raidSimJson(JSON.stringify(req))) || "null"); } catch (err) { postMessage({ job, w, error: String(err.message || err) }); return; }
  if (!r) { postMessage({ job, w, error: "the sim returned nothing" }); return; }
  if (r.error && r.error.message) { postMessage({ job, w, error: r.error.message.split("\n")[0] }); return; }
  const players = [];
  let tl = null; try { tl = r.logs ? JSON.parse(r.logs) : null; } catch (err) {}   // an older engine has none
  r.raidMetrics.parties.forEach((p, pi) => (p.players || []).forEach((pl, j) => { if (pl.name) players.push({ name: pl.name, dps: pl.dps.avg, ab: abilities(pl, iters),
    tl: tl && tl.dmg ? tl.dmg[pi * 5 + j] || [] : null }); }));
  postMessage({ job, w, raidDps: r.raidMetrics.dps.avg, raidSd: r.raidMetrics.dps.stdev, players, cover: tl && tl.cover || null });
};

// s<spell>, i<item>, o<OtherAction name>:<tag>, with #<tag> on a tagged spell or item
function actKey(id) {
  const tag = id.tag ? "#" + id.tag : "";
  if (id.spellId != null) return "s" + id.spellId + tag;
  if (id.itemId != null) return "i" + id.itemId + tag;
  if (id.otherId != null) return "o" + id.otherId + ":" + (id.tag || 0);
  return "?";
}
function abilities(u, iters, pet = "", out = []) {
  (u.actions || []).forEach(a => {
    if (a.id.itemId != null && a.id.tag === 1) return;   // a consumable's damage to its own user (sapper charges, Demonic Rune)
    let dmg = 0, casts = 0, hits = 0, crits = 0, tick = 0, ticks = 0, critTicks = 0, tries = 0;
    (a.targets || []).forEach(t => { const lh = t.hits + t.crits + t.blocks + t.blockedCrits + t.glances + t.crushes, lt = t.ticks + t.critTicks;
      dmg += t.damage; casts += t.casts; hits += lh; crits += t.crits; tick += t.tickDamage; ticks += lt; critTicks += t.critTicks;
      tries += lh == 0 && lt > 0 ? t.casts : t.misses + t.dodges + t.parries + lh; });
    if (dmg > 0 || casts > 0) out.push([actKey(a.id), pet, ...[dmg, casts, hits, crits, tick, ticks, critTicks, tries].map(v => v / iters)]);
  });
  (u.pets || []).forEach(p => abilities(p, iters, p.name.replace(/ \d+$/, ""), out));   // "Hawk 1", "Hawk 2": one Hawk
  return out;
}
