// Warcraft Logs Forever's spec statistics, for the Sims page's "Sims vs Logs" boxes (sync_logs.py reads what this saves).
// Paste into the browser console on https://forever.warcraftlogs.com/zone/statistics/3002 (any of its pages, once past
// its "I am a human" check). It reads the tables the site's own Statistics pages load, boss by boss (about 230
// requests, two to three minutes), then downloads wcl-forever.json. Then: py sync_logs.py, and rebuild.
// Per boss: each spec's DPS (DPS specs and tanks) or HPS (healers) at the 95th and 99th percentile over the last two
// weeks, with its parse count, and the DPS specs' median damage and median damage to the boss itself, whose ratio says
// how much of a fight's damage goes to adds (sync_logs.py sorts the bosses into single target, cleave and AoE by it), and
// the median kill length of the boss's top 300 damage parses (its Rankings page, 3 pages of 100),
// which the page sims each boss at.
(async () => {
  // zone id: [name, raid size, {boss id: name}] (the boss filter on the zone's Statistics page lists them, its links ?boss=<id>)
  const ZONES = {
    3002: ['Hyjal Summit', 20, { 3337: 'Bandalar, Summit Guardian', 3338: 'Old Gloomlurker', 3339: 'Time-Lost Battalion', 3340: 'Sylvestris Dusksong',
      3341: 'Anara Chillwind', 3342: 'Elder Minderel', 3343: 'Tracker Stillwind', 3344: 'Ancient of Decay', 3345: 'Gharalis the Abyssal',
      3346: 'Kathris the Haunted', 3347: 'Council of Thorns', 3348: 'Nythus the Dreambound', 3349: 'The Wild King' }],
    3003: ['Barrow Deeps', 10, { 3483: 'Well of Sorrow', 3484: 'Amethrax', 3485: 'Ravus and Darlissa', 3486: 'Elder Tangleclaw',
      3487: "Del'lynar Songwood", 3489: 'Khalith the Dreadspinner', 3490: 'Sonya Darkhollow', 3491: 'Chillhowl' }],
  };
  const url = (z, size, metric, boss, pct, cls) =>
    `/zone/statistics/table/${z}/${metric}/${boss}/3/${size}/1/${pct}/1/14/0/${cls}/Any/All/0/amount/single/0/-1/?keystone=15&dpstype=rdps`;
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  let done = 0;
  // one table: {"Spec Class": [value, parses]}
  const get = async (u) => {
    for (let i = 0; i < 3; i++) {
      const r = await fetch(u);
      if (r.ok) {
        const h = await r.text(), d = new DOMParser().parseFromString(h, 'text/html'), o = {};
        for (const tr of d.querySelectorAll('table tbody tr')) {
          const c = [...tr.querySelectorAll('td')].map((t) => t.textContent.trim().replace(/,/g, ''));
          if (c.length >= 5 && c[1]) o[c[1] + ' ' + c[0]] = [+c[2], +c[4]];
        }
        if (++done % 25 === 0) console.log(`Warcraft Logs: ${done} tables read`);
        return o;
      }
      await sleep(2000 * (i + 1));
    }
    throw new Error('Could not load ' + u);
  };
  // [median kill length in seconds, parses read]: the duration column of the Rankings tables (each cell carries its length
  // in milliseconds, hidden, before the m:ss shown)
  const kill = async (z, size, boss) => {
    const s = [];
    for (const page of [1, 2, 3]) {
      const r = await fetch(`/zone/rankings/table/${z}/dps/${boss}/3/${size}/1/Any/Any/0/0/0/0/0/?search=&page=${page}&affixes=0&faction=0&dpstype=rdps&restricted=0&includeProgressMap=true&externalBuffs=0`);
      if (r.ok) for (const m of (await r.text()).matchAll(/players-table-duration[\s\S]*?display:none">(\d+)\$/g)) s.push(+m[1] / 1000);
      await sleep(120);
    }
    s.sort((a, b) => a - b);
    const n = s.length;
    return n ? [Math.round(n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2), n] : null;
  };
  const out = { date: new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }), sample: 14, zones: [] };
  for (const [z, [name, size, bosses]] of Object.entries(ZONES)) {
    const zone = { id: +z, name, size, bosses: [] };
    for (const [id, bname] of Object.entries(bosses)) {
      const b = { id: +id, name: bname };
      for (const pct of [95, 99]) {
        for (const [key, metric, cls] of [['dps', 'dps', 'DPS'], ['tank', 'dps', 'Tanks'], ['heal', 'hps', 'Healers']]) {
          (b[key] ||= {})[pct] = await get(url(z, size, metric, id, pct, cls));
          await sleep(120);
        }
      }
      b.med = await get(url(z, size, 'dps', id, 50, 'DPS'));
      b.medBoss = await get(url(z, size, 'bossdps', id, 50, 'DPS'));
      b.kill = await kill(z, size, id);
      zone.bosses.push(b);
    }
    out.zones.push(zone);
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out)], { type: 'application/json' }));
  a.download = 'wcl-forever.json';
  a.click();
  console.log(`Warcraft Logs: done, ${done} tables; saved wcl-forever.json`);
})();
