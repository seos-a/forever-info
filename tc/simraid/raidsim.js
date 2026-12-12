// Sim My Raid (the Raid page's button): turns a raid roster into a WoWSims Forever RaidSimRequest and runs it on a pool of
// web workers (worker.js, each with its own copy of the engine, lib.wasm.gz). Each DPS player and tank is its spec's
// build in builds.json (written by sync_raidsim.py: the Sims page's top build per DPS spec, the Tanks tab's tank builds
// with their healing model). Every buff and debuff comes from who is actually in the raid, healers included (they
// aren't simmed): raid-wide buffs from anyone, party buffs from the player's own group, Greater Blessings per class (one
// per Paladin), one Judgement per Paladin and one Curse per Warlock on the boss. Tank n tanks target n.
// members: [{spec: "Fury Warrior" (as builds.json names it, or a healer spec), k: "warrior", group: 0..7, name}]
(function () {
  const PHYS = /Hunter|Rogue|Warrior|Feral|Retribution|Enhancement|Protection/;   // Might first, else Wisdom
  const TARGET = { id: 31146, name: "Raid Target", level: 63, mobType: "MobTypeUnknown", swingSpeed: 2, minBaseDamage: 2601,
    parryHaste: true, canCrush: true, damageSpread: 0.5,
    stats: Array.from({ length: 39 }, (_, i) => ({ 14: 320, 24: 54, 27: 3731, 29: 1428900 })[i] || 0) };   // the UI's default boss, as the Sims page's
  // scenarios: copies of the boss; each target is tanked by the tank of the same number. A target left with no tank of its
  // own is trash: it hits for ADD_DAMAGE of the boss's damage (as the Sims page's Tanks tab's extra targets), on the tanks
  // in turn (tank 1 first); with no tank at all it deals no damage. Until Dec 8, 2026 it dealt none either way.
  const SCENARIOS = { patchwerk: 1, cleave: 2, council: 3, aoe: 5 };
  const ADD_DAMAGE = 0.3;
  const tankOf = (i, nTanks) => !nTanks ? 99 : i < nTanks ? i : (i - nTanks) % nTanks;
  const encounter = (secs, n, nTanks) => ({ duration: secs, executeProportion20: 0.2, executeProportion35: 0.35,
    targets: Array.from({ length: n }, (_, i) => ({ ...TARGET, name: i ? `Add ${i}` : TARGET.name, tankIndex: tankOf(i, nTanks),
      ...(i >= nTanks && nTanks ? { minBaseDamage: TARGET.minBaseDamage * ADD_DAMAGE } : {}) })) });
  // each tank's healing (the Tanks tab's, sized for one boss) grows with the trash it takes, as on the Sims page
  function healTanks(parties, tanks, n) {
    tanks.forEach((t, k) => { const p = parties[Math.floor(t.index / 5)].players[t.index % 5];
      let load = 0; for (let i = 0; i < n; i++) if (tankOf(i, tanks.length) === k) load += i < tanks.length ? 1 : ADD_DAMAGE;
      if (p.healingModel && load > 1) p.healingModel.hps *= load; });
  }

  const CURSES = [["curseOfElements", "Curse of the Elements"], ["curseOfRecklessness", "Curse of Recklessness"]];
  const JUDGES = [["judgementOfTheCrusader", "Crusader"], ["judgementOfWisdom", "Wisdom"], ["judgementOfLight", "Light"]];
  const BLESS = [["greaterBlessingOfMight", "Might"], ["greaterBlessingOfKings", "Kings"], ["greaterBlessingOfWisdom", "Wisdom"]];
  // every way to pick n of list (n at most list.length; one pick of all when n is more): 2 of 3 is 3 picks
  const combos = (list, n) => { const go = (l, k) => k <= 0 ? [[]] : k > l.length ? [] : l.flatMap((x, i) => go(l.slice(i + 1), k - 1).map(c => [x, ...c]));
    return go(list, Math.min(n, list.length)); };
  const count = (members, k, re) => members.filter(m => m.k === k && (!re || re.test(m.spec))).length;

  // the choices Paladins and Warlocks leave open: which Curses (one per Warlock), which Judgements (one per Paladin) and,
  // for each class, which Greater Blessings (one per Paladin). defaultAssign() is the usual pick
  function choices(members) {
    const locks = count(members, "warlock"), pals = count(members, "paladin");
    // a Druid's Faerie Fire is the boss's minor armor reduction, which Recklessness shares in Forever: then one Warlock
    // casts Elements and any others no Curse (their GCDs go to damage), with nothing to try
    const curses = locks && count(members, "druid") ? [["curseOfElements"]] : combos(CURSES.map(c => c[0]), locks);
    // Blessings are tried only with one Paladin (Might or Kings for a physical class, Kings or Wisdom for a caster): two
    // give each class its usual two (Might and Kings, a caster Kings and Wisdom: the full search always agreed), three all three
    // Judgements: with a Ret or Prot Paladin (one that judges in its own rotation), each pick of Crusader and Wisdom (Light
    // only heals: tried only when 3 Paladins judge all three anyway). With no Ret or Prot nothing deals Holy damage, so
    // Crusader adds nothing: judgeOrder's one pick, nothing to try
    const judges = ownPals(members) ? combos(JUDGES.map(c => c[0]).filter(f => pals >= JUDGES.length || f !== "judgementOfLight"), pals) : [judgeOrder(members).slice(0, pals)];
    return { curses, judges, bless: pals === 1 ? combos(BLESS.map(c => c[0]), 1) : [] };
  }
  // the usual Judgements, one per Paladin, in this order: Crusader first with a Ret or Prot Paladin; with none nothing
  // deals Holy damage, so Wisdom, then Light (which only heals), Crusader last
  const ownPals = members => count(members, "paladin", /Retribution|Protection/);
  const judgeOrder = members => ownPals(members)
    ? ["judgementOfTheCrusader", "judgementOfWisdom", "judgementOfLight"] : ["judgementOfWisdom", "judgementOfLight", "judgementOfTheCrusader"];
  // A Ret or Prot Paladin's build judges Crusader itself (Seal of the Crusader before the pull, its other judgements
  // refreshing it), so its Judgement is its own rotation's: Wisdom swaps that seal for Seal of Wisdom. Until Dec 6, 2026
  // the raid's pick was a debuff on top, a second Judgement from one Paladin (a lone Ret "chose" Wisdom and kept its
  // Crusader). Which is better depends on the raid: Wisdom's mana goes to everyone who hits the boss. Measured, a lone
  // Ret (1,000 fights): its own Crusader 4% ahead at 1 min, 1.5% at 3, even at 5; a 20-player raid with one Ret (400
  // fights): even at 1 min, Wisdom 2.7% of the raid's DPS ahead at 3 and 5.5% at 5
  const SEAL = { judgementOfTheCrusader: '{"spellId":20308,"rank":6}', judgementOfWisdom: '{"spellId":20357,"rank":3}' };
  // A Greater Blessing covers a whole class, so each class's usual pick follows the specs of its players who are simmed:
  // Might first when it has at least as many physical players (tanks included) as casters, else Wisdom. Healers aren't
  // simmed, so they count only in a class of healers alone. Until Dec 12, 2026 the class's first player in the roster
  // decided: a Resto Druid listed before a Feral Bear gave the Bear Kings and Wisdom
  const HEALER = /^(Holy|Discipline|Restoration) /;
  function defaultAssign(members) {
    const pals = count(members, "paladin"), bless = {}, vote = {};
    members.forEach(m => { const v = vote[m.k] = vote[m.k] || [0, 0]; if (!HEALER.test(m.spec)) v[PHYS.test(m.spec) ? 0 : 1]++; });
    Object.entries(vote).forEach(([k, [phys, cast]]) => { bless[k] = (phys && phys >= cast
      ? ["greaterBlessingOfMight", "greaterBlessingOfKings", "greaterBlessingOfWisdom"] : ["greaterBlessingOfKings", "greaterBlessingOfWisdom", "greaterBlessingOfMight"]).slice(0, pals); });
    return { curses: CURSES.map(c => c[0]).slice(0, Math.min(count(members, "warlock"), count(members, "druid") ? 1 : 2)), judges: judgeOrder(members).slice(0, pals), bless };
  }
  // the assignment in words, for the results line (Blessings only for the classes in classNames: those with a simmed player)
  function describe(a, classNames) {
    const nm = (list, f) => (list.find(x => x[0] === f) || [, f])[1], out = [];
    if (a.curses.length) out.push(a.curses.map(f => nm(CURSES, f)).join(" + "));
    if (a.judges.length) out.push("Judgement of " + a.judges.map(f => nm(JUDGES, f)).join(" + "));
    const by = {}; Object.entries(a.bless).forEach(([k, fs]) => { if (fs.length && classNames[k]) { const key = BLESS.filter(b => fs.includes(b[0])).map(b => b[1]).join(" + "); (by[key] = by[key] || []).push(classNames[k] || k); } });
    Object.entries(by).forEach(([b, ks]) => out.push(`${b} on ${ks.join(", ")}`));
    return out;
  }

  function buildRequest(members, B, { secs = 180, scenario = "patchwerk", assign } = {}) {
    assign = assign || defaultAssign(members);
    const has = (k, re) => count(members, k, re);
    const raidBuffs = {}, debuffs = {};
    if (has("mage")) raidBuffs.arcaneIntellect = true;
    if (has("priest")) { raidBuffs.powerWordFortitude = true; raidBuffs.prayerOfSpirit = true; }
    if (has("druid")) raidBuffs.markOfTheWild = true;
    if (has("shaman")) { raidBuffs.strengthOfEarthTotem = 1; raidBuffs.graceOfAirTotem = 1; raidBuffs.windfuryTotem = true; }
    if (has("warrior")) raidBuffs.battleShout = 1;
    if (has("hunter", /Marksmanship/)) raidBuffs.trueshotAura = true;
    if (has("druid", /Feral/)) raidBuffs.leaderOfThePack = true;
    if (has("druid", /Balance/)) raidBuffs.moonkinAura = true;
    if (has("warrior")) debuffs.sunderArmor = true; else if (has("rogue")) debuffs.exposeArmor = true;
    if (has("druid")) debuffs.faerieFire = true;
    if (has("hunter")) debuffs.huntersMark = true;
    if (has("druid", /Balance/)) debuffs.insectSwarm = true;
    // Gift of Arthas on every target, as the Sims page assumes for its physical builds: a tank's consumable (the boss
    // catches it by hitting them) that takes no other consumable's place, so every raid is assumed to have it up
    debuffs.giftOfArthas = true;
    assign.curses.forEach(f => { debuffs[f] = true; });
    // the Judgements: Ret and Prot Paladins (in raid order) take Crusader, then Wisdom, in their own rotation; the other
    // Paladins' (Holy: not simmed) are raid debuffs. A Ret or Prot left with Light or none keeps its own Crusader
    const own = members.filter(m => m.k === "paladin" && B[m.spec]), left = [...assign.judges], ownJ = new Map();
    ["judgementOfTheCrusader", "judgementOfWisdom"].forEach(f => { if (left.includes(f) && ownJ.size < own.length) { ownJ.set(own[ownJ.size], f); left.splice(left.indexOf(f), 1); } });
    left.forEach(f => { debuffs[f] = f === "judgementOfTheCrusader" ? "TristateEffectRegular" : true; });
    // each Warlock casts its own Curse (the engine's curseOptions, Elements unless told otherwise; the raid debuff alone
    // doesn't stop it, so a Warlock left on Elements under a Recklessness pick gave the boss both): Warlock n the n-th pick
    const CURSE_OPT = { curseOfElements: "Elements", curseOfRecklessness: "Recklessness" };
    let lockN = 0;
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
        const jf = ownJ.get(m);
        if (jf && jf !== "judgementOfTheCrusader") { const rot = JSON.stringify(p.rotation), was = SEAL.judgementOfTheCrusader;
          if (!rot.includes(was)) throw new Error(`${m.spec}: its build casts no Seal of the Crusader to swap`);
          p.rotation = JSON.parse(rot.split(was).join(SEAL[jf])); }
        if (m.k === "warlock" && p.warlock) { const c = assign.curses[lockN++];
          p.warlock.options = p.warlock.options || {}; p.warlock.options.classOptions = { ...(p.warlock.options.classOptions || {}), curseOptions: CURSE_OPT[c] || "NoCurse" }; }
        p.buffs = {}; (assign.bless[m.k] || []).forEach(f => { p.buffs[f] = f === "greaterBlessingOfKings" ? true : 1; });
        if (b.tank) tanks.push({ type: "Player", index: g * 5 + players.length });
        players.push(p); simmed.push({ group: g, spec: m.spec, k: m.k, name: p.name, tank: !!b.tank }); });
      parties.push({ players, buffs });
    }
    const nTargets = SCENARIOS[scenario] || 1;
    healTanks(parties, tanks, nTargets);
    return { req: { raid: { parties, buffs: raidBuffs, debuffs, tanks }, encounter: encounter(secs, nTargets, tanks.length) }, simmed, assign };
  }

  // ---- the worker pool: started once, each worker loading the engine once; jobs are chunks of iterations ----
  let pool = null;
  // the engine, fetched and compiled once on the page and shared by every worker of every pool (a compiled Module is
  // sent to workers as it is, not copied), so starting the workers, again after a Cancel or a failure too, only
  // instantiates it. null where it can't be (an old browser without DecompressionStream): each worker loads its own
  let engineP = null;
  function engine(base, v) {
    if (!engineP) engineP = (async () => {
      if (typeof DecompressionStream === "undefined") return null;
      const res = await fetch(base + "lib.wasm.gz?v=" + v);
      if (!res.ok) throw new Error("couldn't load the sim engine");
      return WebAssembly.compile(await new Response(res.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
    })();
    engineP.catch(() => { engineP = null; });   // a failed download is tried again by the next sim
    return engineP;
  }
  function getPool(base, onLoad, v = "") {
    if (pool) return pool;
    const n = Math.max(1, Math.min(8, (navigator.hardwareConcurrency || 4) - 1));
    const me = pool = { workers: [], ready: 0, readyP: null, jobs: new Map(), fails: new Map(), next: 1 };
    me.readyP = new Promise((ok, bad) => {
      me.failReady = bad;
      const mod = engine(base, v);
      mod.catch(err => bad(err));
      for (let w = 0; w < n; w++) {
        const wk = new Worker(base + "worker.js?v=" + v);
        mod.then(module => { if (!me.dropped) wk.postMessage({ module }); }, () => {});
        // a worker that dies (an error the engine didn't catch, or the engine itself stopping: worker.js `dead`) takes the
        // pool with it, failing whatever was running, so a run never waits forever and the next sim starts fresh workers
        wk.onerror = e => { e.preventDefault && e.preventDefault(); drop(me, new Error(e.message || "the sim stopped")); };
        wk.onmessage = e => { const d = e.data;
          if (d.ready) { me.ready++; onLoad && onLoad(me.ready / n); if (me.ready === n) ok(); return; }
          if (d.loadError) { bad(new Error(d.loadError)); return; }
          if (d.dead) { drop(me, new Error(d.dead)); return; }
          const job = me.jobs.get(d.job); if (job) job(d); };
        me.workers.push(wk);
      }
    });
    me.readyP.catch(err => drop(me, err));
    return pool;
  }
  // ends a pool: its workers stopped, every run waiting on it failed with `err`, the next sim starting a new one
  function drop(P, err) {
    if (P.dropped) return; P.dropped = true;
    if (pool === P) pool = null;
    P.workers.forEach(w => w.terminate());
    P.failReady(err); P.fails.forEach(bad => bad(err)); P.fails.clear(); P.jobs.clear();
  }
  // runs `iters` iterations split evenly over the workers (one engine call each: a call's setup costs about as much as a
  // few iterations of a big raid), worker w with seed `seed` + w * WORKER_SEEDS (`seed` 1000 by default, the same every run, so two runs differ only by
  // what changed); onProgress(0..1) as the iterations run. Resolves {raidDps, raidSe, players: [{name, dps, ab, tl}], cover, ms}
  // (ab: the player's abilities per fight, worker.js; tl: their DPS in each second of the fight, averaged over the fights
  // that lasted into it, and cover: how many fights did, for the DPS Over Time chart; null from an engine without it)
  // the engine seeds iteration i with the call's seed + i, so workers seeded 1 apart replayed almost the same fights (200
  // fights were about 32 different ones, and the ± from the workers' spread came out about 8x too small, until Dec 6,
  // 2026): each worker's seeds start this far from the next one's, more than any run's iterations
  const WORKER_SEEDS = 1000003;
  async function runRaid(req, { iters = 200, base = "", v = "", seed = 1000, onLoad, onProgress } = {}) {
    const P = getPool(base, onLoad, v); await P.readyP;
    const n = P.workers.length, per = Array.from({ length: n }, (_, w) => Math.floor(iters / n) + (w < iters % n ? 1 : 0)).filter(x => x);
    const t0 = performance.now(), raid = [], sums = new Map(), abs = new Map(), tls = new Map(), prog = per.map(() => 0);
    let cover = [];
    await new Promise((ok, bad) => {
      const id = P.next++, json = JSON.stringify(req);
      let left = per.length;
      P.fails.set(id, bad);
      P.jobs.set(id, d => {
        // a failed chunk fails the run, and the pool goes with it: its other workers would go on simming a run nobody
        // waits for, and the next sim would queue behind them
        if (d.error) { drop(P, new Error(d.error)); return; }
        if (d.prog != null) { prog[d.w] = d.prog; onProgress && onProgress(prog.reduce((a, b) => a + b, 0) / iters); return; }
        prog[d.w] = per[d.w]; onProgress && onProgress(prog.reduce((a, b) => a + b, 0) / iters);
        raid.push([d.raidDps, per[d.w]]); if (d.cover) d.cover.forEach((c, s) => { cover[s] = (cover[s] || 0) + c; }); else cover = null;
        d.players.forEach(p => { if (p.tl) { const t = tls.get(p.name) || []; p.tl.forEach((x, s) => { t[s] = (t[s] || 0) + x; }); tls.set(p.name, t); } sums.set(p.name, (sums.get(p.name) || 0) + p.dps * per[d.w]);
          const m = abs.get(p.name) || new Map(); abs.set(p.name, m);
          (p.ab || []).forEach(([k, pet, ...v]) => { const id = pet + "|" + k, o = m.get(id) || [k, pet, 0, 0, 0, 0, 0, 0, 0, 0]; v.forEach((x, j) => { o[j + 2] += x * per[d.w]; }); m.set(id, o); }); });
        if (--left === 0) { P.jobs.delete(id); P.fails.delete(id); ok(); }
      });
      per.forEach((k, w) => P.workers[w].postMessage({ job: id, w, req: json, iters: k, seed: seed + w * WORKER_SEEDS }));
    });
    // the raid's standard error from the spread between the workers' averages, each over its own iterations
    const mean = raid.reduce((a, [v, k]) => a + v * k, 0) / iters;
    const varMean = raid.length > 1 ? raid.reduce((a, [v, k]) => a + k * (v - mean) ** 2, 0) / (raid.length - 1) / iters : 0;
    const tlOf = name => { if (!cover) return null; const t = tls.get(name) || []; return cover.map((c, s) => c > 0 ? (t[s] || 0) / c : 0); };
    return { raidDps: mean, raidSe: Math.sqrt(varMean), samples: raid, ms: performance.now() - t0, cover,
      players: [...sums].map(([name, s]) => ({ name, dps: s / iters, tl: tlOf(name), ab: [...(abs.get(name) || new Map()).values()].map(([k, pet, ...v]) => [k, pet, ...v.map(x => x / iters)]) })) };
  }

  // finds the best Curses, Judgements and Blessings for this raid: every Curse x Judgement pick (raid-wide) at `scout`
  // iterations with the usual Blessings, then each Blessing pick with the best of those (a class's Blessings change
  // only that class, so each class takes its own best), then the winner at `iters`. onProgress(0..1, stage text)
  async function optimize(members, B, opts, { iters = 200, scout = 100, onProgress } = {}) {
    const ch = choices(members), base = defaultAssign(members), wide = [];
    ch.curses.forEach(c => ch.judges.forEach(j => wide.push({ ...base, curses: c, judges: j })));
    const blessRuns = ch.bless.length > 1 ? 2 : 0, total = (wide.length > 1 ? wide.length : 0) * scout + blessRuns * scout + iters;
    let spent = 0;
    const tried = new Map(), key = a => JSON.stringify([a.curses, a.judges, Object.entries(a.bless).sort()]);   // every pick simmed so far, by its assignment
    const run = async (assign, n, label, seed) => { const r = await runRaid(buildRequest(members, B, { ...opts, assign }).req, { ...opts.run, iters: n, seed,
      onProgress: p => onProgress && onProgress((spent + p * n) / total, label) }); spent += n; tried.set(key(assign), r); return r; };
    let best = base;
    if (wide.length > 1) { let top = -1;
      // named for what has a choice: Curses (a Warlock, not 2), Judgements (one Ret or Prot Paladin) or both
      const what = [ch.curses.length > 1 ? "Curses" : "", ch.judges.length > 1 ? "Judgements" : ""].filter(Boolean).join(" and ");
      for (let i = 0; i < wide.length; i++) { const r = await run(wide[i], scout, `Trying ${what} (${i + 1} of ${wide.length})`); if (r.raidDps > top) { top = r.raidDps; best = wide[i]; } } }
    if (blessRuns) {
      // one Paladin: each class's own two choices in two runs (a class's Blessing changes only that class): its players'
      // DPS with Might (a physical class) or Wisdom (casters only: Might adds nothing to their damage, Wisdom nothing to a
      // Warrior's or Rogue's) against Kings
      const ks = Object.keys(base.bless), simmed = buildRequest(members, B, { ...opts, assign: best }).simmed;
      const phys = k => simmed.some(m => m.k === k && PHYS.test(m.spec));
      const picks = [Object.fromEntries(ks.map(k => [k, [phys(k) ? "greaterBlessingOfMight" : "greaterBlessingOfWisdom"]])),
        Object.fromEntries(ks.map(k => [k, ["greaterBlessingOfKings"]]))];
      const score = {};   // per class: its players' DPS under each run
      for (let i = 0; i < 2; i++) {
        const r = await run({ ...best, bless: picks[i] }, scout, `Trying Blessings (${i + 1} of 2)`);
        const dps = new Map(r.players.map(p => [p.name, p.dps]));
        simmed.forEach(m => { (score[m.k] = score[m.k] || [0, 0])[i] += dps.get(m.name) || 0; });
      }
      best = { ...best, bless: Object.fromEntries(ks.map(k => [k, score[k] ? picks[score[k][1] > score[k][0] ? 1 : 0][k] : best.bless[k]])) };
    }
    // the winner's fights from its try count toward the result: only the rest are simmed, from another seed (1500: no
    // fight in common with the try's 1000 or the 2000, 3000... of Sim Raid's 200 more)
    const had = tried.get(key(best));
    if (had && iters > scout) return { ...merge(had, await run(best, iters - scout, "Simming the best pick", 1500)), assign: best };
    const r = await run(best, iters, "Simming the best pick");
    return { ...r, assign: best };
  }
  // two runRaid results of the same raid as one, over all their fights
  function merge(a, b) {
    const samples = a.samples.concat(b.samples), n = samples.reduce((s, [, k]) => s + k, 0), na = n - b.samples.reduce((s, [, k]) => s + k, 0), nb = n - na;
    const mean = samples.reduce((s, [v, k]) => s + v * k, 0) / n;
    const se = samples.length > 1 ? Math.sqrt(samples.reduce((s, [v, k]) => s + k * (v - mean) ** 2, 0) / (samples.length - 1) / n) : 0;
    const bp = new Map(b.players.map(p => [p.name, p]));
    const players = a.players.map(p => { const q = bp.get(p.name) || { dps: p.dps, ab: [] }, ab = new Map();
      p.ab.forEach(([k, pet, ...v]) => ab.set(pet + "|" + k, [k, pet, ...v.map(x => x * na / n)]));
      q.ab.forEach(([k, pet, ...v]) => { const o = ab.get(pet + "|" + k) || [k, pet, ...v.map(() => 0)]; v.forEach((x, j) => { o[j + 2] += x * nb / n; }); ab.set(pet + "|" + k, o); });
      return { name: p.name, dps: (p.dps * na + q.dps * nb) / n, ab: [...ab.values()], tl: mergeTl(p.tl, a.cover, q.tl, b.cover) }; });
    return { raidDps: mean, raidSe: se, samples, ms: a.ms + b.ms, players, cover: mergeCover(a.cover, b.cover) };
  }
  // two runs' DPS over time (each second's average over the fights that reached it, cover those fights) as one
  const mergeCover = (ca, cb) => ca && cb ? Array.from({ length: Math.max(ca.length, cb.length) }, (_, s) => (ca[s] || 0) + (cb[s] || 0)) : null;
  function mergeTl(ta, ca, tb, cb) {
    if (!ta || !tb || !ca || !cb) return null;
    return mergeCover(ca, cb).map((c, s) => c > 0 ? ((ta[s] || 0) * (ca[s] || 0) + (tb[s] || 0) * (cb[s] || 0)) / c : 0);
  }
  // stops whatever is running: the workers are ended (the next sim starts a fresh pool) and every run waiting on them
  // fails with "cancelled"
  function cancel() { if (pool) drop(pool, new Error("cancelled")); }
  // starts the workers (each loading the engine) and resolves once all are ready; onLoad(0..1) as they come up
  const ready = (base = "", v = "", onLoad) => getPool(base, onLoad, v).readyP;
  window.RaidSim = { buildRequest, runRaid, optimize, mergeTl, mergeCover, choices, defaultAssign, describe, cancel, ready, SCENARIOS };
})();
