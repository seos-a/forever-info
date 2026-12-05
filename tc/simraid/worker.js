// Sim My Raid's worker: WoWSims Forever's raid sim (lib.wasm.gz next to this file, built by sync_raidsim.py) off the
// page's thread. Message in: {req: a RaidSimRequest as protojson, chunks, iters, seed}: the sim runs `chunks` times at
// `iters` iterations each, a new seed each time, posting {progress} after each, then {done, players, raidChunks}.
importScripts("wasm_exec.js");
const ready = (async () => {
  const go = new Go();
  const res = await fetch("lib.wasm.gz");
  if (!res.ok) throw new Error("couldn't load the sim engine");
  const bytes = await new Response(res.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const { instance } = await WebAssembly.instantiate(bytes, go.importObject);
  const up = new Promise(ok => { self.wasmready = ok; });   // the engine's main() calls wasmready() once its functions are set
  go.run(instance);
  await up;
})();
onmessage = async (e) => {
  try { await ready; } catch (err) { postMessage({ error: err.message }); return; }
  const { req, chunks, iters } = e.data, seed0 = e.data.seed || 1000, sums = [], raidChunks = [];
  for (let c = 0; c < chunks; c++) {
    req.simOptions = { iterations: iters, randomSeed: String(seed0 + c) };
    let r;
    try { r = JSON.parse(self.raidSimJson(JSON.stringify(req)) || "null"); } catch (err) { postMessage({ error: String(err.message || err) }); return; }
    if (!r) { postMessage({ error: "the sim returned nothing" }); return; }
    if (r.error && r.error.message) { postMessage({ error: r.error.message.split("\n")[0] }); return; }
    raidChunks.push(r.raidMetrics.dps.avg);
    let k = 0;
    r.raidMetrics.parties.forEach((p, pi) => (p.players || []).forEach(pl => {
      if (!pl.name) return;   // an empty slot's placeholder
      sums[k] = sums[k] || { party: pi, name: pl.name, dps: 0 };
      sums[k].dps += pl.dps.avg; k++;
    }));
    postMessage({ progress: (c + 1) / chunks });
  }
  postMessage({ done: true, raidChunks, players: sums.map(s => ({ ...s, dps: s.dps / chunks })) });
};
