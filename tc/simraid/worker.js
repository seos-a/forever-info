// Sim My Raid's worker: WoWSims Forever's raid sim (lib.wasm.gz next to this file, built by sync_raidsim.py) off the
// page's thread. It posts {ready} once the engine is loaded. Each message {job, req (a RaidSimRequest as protojson
// text), w (the worker's number, echoed back), iters, seed} runs that many iterations, posting {job, w, prog: iterations
// done} as it goes, and answers {job, w, raidDps, players: [{name, dps}]} or {job, w, error}.
const V = self.location.search;   // "?v=<the sim files' version>", passed on to the engine's files
importScripts("wasm_exec.js" + V);
const ready = (async () => {
  const go = new Go();
  const res = await fetch("lib.wasm.gz" + V);
  if (!res.ok) throw new Error("couldn't load the sim engine");
  const bytes = await new Response(res.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, go.importObject);
  const up = new Promise(ok => { self.wasmready = ok; });   // the engine's main() calls wasmready() once its functions are set
  go.run(instance);
  await up;
})();
ready.then(() => postMessage({ ready: true }), err => postMessage({ loadError: err.message }));
onmessage = async (e) => {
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
  r.raidMetrics.parties.forEach(p => (p.players || []).forEach(pl => { if (pl.name) players.push({ name: pl.name, dps: pl.dps.avg }); }));
  postMessage({ job, w, raidDps: r.raidMetrics.dps.avg, players });
};
