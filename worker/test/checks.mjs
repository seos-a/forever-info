// Checks what the Worker makes of links and shared results (`npm test`, before the pictures are drawn). No packages, no
// network: it stops with an error at the first wrong answer.
import { rosterQuery, simIdOf, pageQuery, readBody, MAX_ROSTER, MAX_SIM } from "../src/request.js";
import { parseRoster, encodeRoster } from "../src/roster.js";
import { parseShared, margin, simSvg, describeSim } from "../src/sim.js";
import { RC_CODE } from "../src/specs.js";

let n = 0;
const is = (what, got, want) => { n++; const g = JSON.stringify(got), w = JSON.stringify(want); if (g !== w) throw new Error(`${what}: got ${g}, expected ${w}`); };

// links: the roster survives a tracking tag, and a tag alone is no roster
const read = q => encodeRoster(parseRoster(rosterQuery(new URL("https://foreverinfo.io/raid" + q))));
is("plain link", read("?036-9ce"), "036-9ce");
is("tracking tag", read("?036-9ce&fbclid=IwAR0x"), "036-9ce");
is("names and tag", read("?036~Bob,,Ann_Lee&utm_source=x&b=%E0%A4"), "036~Bob,,Ann_Lee");
is("sim id and tag", read("?036&sim=AbCdEf12&fbclid=x"), "036");
is("tag alone", read("?fbclid=IwAR0x"), "");
is("malformed", read("?%E0%A4%A"), "");
is("sim id", simIdOf(new URL("https://foreverinfo.io/raid?036&sim=AbCdEf12&fbclid=x")), "AbCdEf12");
is("no sim id", simIdOf(new URL("https://foreverinfo.io/raid?036&sim=AbCd")), undefined);
is("two words a name", read("?0~S%C3%A9os_the_Bold"), "0~Séos_the");
is("encoded names", pageQuery("0~Séos_the,Ann"), "0~S%C3%A9os_the,Ann");

// bodies: read up to the limit, refused over it whether or not the size is announced
const post = (body, headers = {}) => new Request("https://foreverinfo.io/raid-share", { method: "POST", body, headers });
const chunks = (count, size) => { const it = { method: "POST", duplex: "half", body: new ReadableStream({ pull(c) { if (count-- > 0) { sent++; c.enqueue(new Uint8Array(size).fill(48)); } else c.close(); } }) }; return new Request("https://foreverinfo.io/raid-share", it); };
let sent = 0;
is("body", await readBody(post("036~Séos"), MAX_ROSTER), "036~Séos");
is("empty body", await readBody(post(""), MAX_ROSTER), "");
is("at the limit", (await readBody(post("0".repeat(MAX_ROSTER)), MAX_ROSTER)).length, MAX_ROSTER);
is("over the limit", await readBody(post("0".repeat(MAX_ROSTER + 1)), MAX_ROSTER), null);
is("announced too large", await readBody({ headers: new Headers({ "content-length": "300001" }), get body() { throw new Error("read"); } }, MAX_SIM), null);
let streams = true; try { chunks(0, 1); } catch { streams = false; }   // a browser over plain http can't stream a request
if (streams) { sent = 0; is("streamed too large", await readBody(chunks(1000, 1000), MAX_ROSTER), null); is("stopped reading early", sent < 20, true); }
const full = "r".repeat(40) + "~" + Array(40).fill("아".repeat(12) + "_" + "아".repeat(12)).join(",");   // the longest roster
is("the longest roster fits", encodeRoster(parseRoster(await readBody(post(full), MAX_ROSTER))), full);

// shared sims
const share = (x = {}) => { const code = "5bj3r", r = parseRoster(code); return parseShared(JSON.stringify({ code, res: { code: r.slots.map(si => (si < 0 ? "-" : RC_CODE[si])).join(""), n: 5, names: [], scen: "patchwerk", secs: 180,
  assign: {}, dps: { 0: 1100, 1: 1000, 2: 900, 3: 800, 4: 700 }, tank: {}, raid: 4500, se: 3, fights: 200, ...x } })); };
is("scenario", describeSim(share().res), "Raid DPS 4,500, Patchwerk, 3 min, 5 players");
for (const scen of ["constructor", "__proto__", "nope", ["patchwerk"], null]) is(`scenario ${scen}`, share({ scen }), null);
is("inherited slot names", Object.keys(share({ ab: { constructor: [] }, tank: { toString: 1 } }).res.ab), []);
is("version kept", share({ v: "0123456789" }).res.v, "0123456789");
is("raid gear kept", share({ gear: "bis" }).res.gear, "bis");
is("other gear dropped", "gear" in share({ gear: "x" }).res, false);
is("raid gear said", describeSim(share({ gear: "bis" }).res), "Raid DPS 4,500, Patchwerk, 3 min, 5 players, raid gear");
is("odd version dropped", share({ v: "<script>" }).res.v, undefined);
is("no version", "v" in share().res, false);
const eight = Array.from({ length: 8 }, () => [4500, 25]);
is("spreads kept", share({ samples: [[4500.04, 25, 70.06], [4500, 25]] }).res.samples, [[4500, 25, 70.1], [4500, 25]]);
is("margin, every fight's spread", margin({ se: 5, samples: [[4500, 200, 70]] }), 5 * 1.96);
is("margin, 8 averages (an older result)", margin({ se: 5, samples: eight }), 5 * 2.36);
is("margin, one average", margin({ se: 0, samples: [[4500, 200]] }), null);
is("margin, no samples", margin({ se: 5 }), null);
is("the picture's margin", /\(±10\)/.test(simSvg(share({ se: 5, samples: eight.map(s => [...s, 70]) }).res)), true);
is("no margin, no ±", /±/.test(simSvg(share({ se: 0, samples: [[4500, 200]] }).res)), false);
console.log(`checks: all ${n} right`);
