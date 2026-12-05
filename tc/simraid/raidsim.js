// Sim My Raid (the Raid page's button): turns a raid roster into one WoWSims Forever RaidSimRequest and runs it on web
// workers (worker.js, each with its own copy of the engine, ../../simraid/lib.wasm.gz). Each DPS player and tank is its
// spec's build in builds.json (written by sync_raidsim.py: the Sims page's top build per DPS spec, the Tanks tab's
// tank builds with their healing model). Every buff and debuff comes from who is actually in the raid, healers
// included (they aren't simmed): raid-wide buffs from anyone, party buffs from the player's own group, one Blessing per
// Paladin on each player, one Judgement per Paladin and one Curse per Warlock on the boss. The first tank tanks the boss.
// members: [{spec: "Fury Warrior" (as builds.json names it, or a healer spec), k: "warrior", group: 0..7, name}]
(function () {
  const PHYS = /Hunter|Rogue|Warrior|Feral|Retribution|Enhancement|Protection/;   // Might over Wisdom
  const TARGET = { id: 31146, name: "Raid Target", level: 63, mobType: "MobTypeUnknown", swingSpeed: 2, minBaseDamage: 2601,
    parryHaste: true, canCrush: true, damageSpread: 0.5,
    stats: Array.from({ length: 39 }, (_, i) => ({ 14: 320, 24: 54, 27: 3731, 29: 1428900 })[i] || 0) };   // the UI's default boss, as the Sims page's
  const encounter = secs => ({ duration: secs, executeProportion20: 0.2, executeProportion35: 0.35, targets: [TARGET] });

  function buildRequest(members, B, secs = 180) {
    const has = (k, re) => members.filter(m => m.k === k && (!re || re.test(m.spec))).length;
    const raidBuffs = {}, debuffs = {}, brings = [];   // brings: what the raid gets, for the results' note
    const add = (o, f, v, label) => { o[f] = v; if (label) brings.push(label); };
    if (has("mage")) add(raidBuffs, "arcaneIntellect", true, "Arcane Brilliance");
    if (has("priest")) { add(raidBuffs, "powerWordFortitude", true, "Fortitude"); add(raidBuffs, "prayerOfSpirit", true, "Spirit"); }
    if (has("druid")) add(raidBuffs, "markOfTheWild", true, "Gift of the Wild");
    if (has("shaman")) { add(raidBuffs, "strengthOfEarthTotem", 1, "Strength of Earth"); add(raidBuffs, "graceOfAirTotem", 1, "Grace of Air"); add(raidBuffs, "windfuryTotem", true, "Windfury"); }
    if (has("warrior")) add(raidBuffs, "battleShout", 1, "Battle Shout");
    if (has("hunter", /Marksmanship/)) add(raidBuffs, "trueshotAura", true, "Trueshot Aura");
    if (has("druid", /Feral/)) add(raidBuffs, "leaderOfThePack", true, "Leader of the Pack");
    if (has("druid", /Balance/)) add(raidBuffs, "moonkinAura", true, "Moonkin Aura");
    if (has("warrior")) add(debuffs, "sunderArmor", true, "Sunder Armor"); else if (has("rogue")) add(debuffs, "exposeArmor", true, "Expose Armor");
    if (has("druid")) add(debuffs, "faerieFire", true, "Faerie Fire");
    if (has("hunter")) add(debuffs, "huntersMark", true, "Hunter's Mark");
    if (has("druid", /Balance/)) add(debuffs, "insectSwarm", true, "Insect Swarm");
    [["curseOfElements", "Curse of the Elements"], ["curseOfRecklessness", "Curse of Recklessness"]].slice(0, has("warlock")).forEach(([f, l]) => add(debuffs, f, true, l));
    const pals = has("paladin");
    [["judgementOfTheCrusader", "TristateEffectRegular", "Judgement of the Crusader"], ["judgementOfWisdom", true, "Judgement of Wisdom"], ["judgementOfLight", true, "Judgement of Light"]]
      .slice(0, pals).forEach(([f, v, l]) => add(debuffs, f, v, l));
    if (pals) brings.push(pals > 1 ? "Kings and Might or Wisdom on everyone" : "Might or Kings on everyone");
    const simmed = [], parties = [], tanks = [];
    for (let g = 0; g < 8; g++) {
      const mine = members.filter(m => m.group === g), inG = (k, re) => mine.some(m => m.k === k && (!re || re.test(m.spec)));
      const buffs = {};
      if (inG("warlock")) buffs.bloodPact = true;
      if (inG("shaman")) buffs.manaSpringTotem = "TristateEffectRegular";
      if (inG("shaman", /Restoration/)) buffs.manaTideTotems = 1;
      if (inG("priest", /Shadow/)) buffs.darkInspiration = 5;
      const players = [];
      mine.forEach(m => { const b = B[m.spec]; if (!b) return;   // a healer: in the raid for its buffs, not simmed
        const p = structuredClone(b.player); p.name = m.name || m.spec;
        const order = PHYS.test(m.spec) ? ["greaterBlessingOfMight", "greaterBlessingOfKings"] : ["greaterBlessingOfKings", "greaterBlessingOfWisdom"];
        p.buffs = {}; order.slice(0, pals).forEach(f => { p.buffs[f] = f === "greaterBlessingOfKings" ? true : 1; });
        if (b.tank) tanks.push({ type: "Player", index: g * 5 + players.length });
        players.push(p); simmed.push({ group: g, spec: m.spec, name: p.name, tank: !!b.tank }); });
      parties.push({ players, buffs });
    }
    return { req: { raid: { parties, buffs: raidBuffs, debuffs, tanks }, encounter: encounter(secs) }, simmed, brings };
  }

  // runs `iters` iterations in chunks spread over `workers` workers; onProgress(0..1). Resolves {raidDps, raidSe,
  // players: [{party, name, dps}], ms}. raidSe: the raid DPS's standard error, from the spread between chunks
  function runRaid(req, { iters = 200, workers = Math.max(1, Math.min(8, (navigator.hardwareConcurrency || 4) - 1)), chunk = 25, base = "", onProgress } = {}) {
    const chunks = Math.ceil(iters / chunk), per = Array.from({ length: Math.min(workers, chunks) }, (_, w) => Math.floor(chunks / workers) + (w < chunks % workers ? 1 : 0)).filter(n => n);
    const t0 = performance.now(), prog = per.map(() => 0), results = [];
    return new Promise((ok, bad) => {
      const ws = per.map((n, w) => { const wk = new Worker(base + "worker.js");
        wk.onerror = e => { ws.forEach(x => x.terminate()); bad(new Error(e.message || "the sim couldn't start")); };
        wk.onmessage = e => { const d = e.data;
          if (d.error) { ws.forEach(x => x.terminate()); bad(new Error(d.error)); return; }
          if (d.progress != null) { prog[w] = d.progress * n; onProgress && onProgress(prog.reduce((a, b) => a + b, 0) / chunks); }
          if (d.done) { results[w] = { n, d }; wk.terminate();
            if (results.filter(Boolean).length === per.length) {   // average the workers, weighted by their chunks
              const players = results[0].d.players.map((p, i) => ({ ...p, dps: results.reduce((a, r) => a + r.d.players[i].dps * r.n, 0) / chunks }));
              const all = results.flatMap(r => r.d.raidChunks), mean = all.reduce((a, b) => a + b, 0) / all.length;
              const sd = Math.sqrt(all.reduce((a, b) => a + (b - mean) ** 2, 0) / Math.max(1, all.length - 1));
              ok({ raidDps: mean, raidSe: sd / Math.sqrt(all.length), players, ms: performance.now() - t0 }); } } };
        wk.postMessage({ req, chunks: n, iters: chunk, seed: 1000 + w * 1000 });
        return wk; });
    });
  }
  window.RaidSim = { buildRequest, runRaid };
})();
