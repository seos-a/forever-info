// Cloudflare Worker in front of foreverinfo.io/raid* (every other address goes straight to GitHub Pages).
//  - /raid?<code> (or /raid.html?<code>): the page from GitHub Pages, with its link-preview tags pointing at a picture
//    of that roster, so a shared raid link shows the raid instead of the site logo
//  - /raid-preview.png?<code>: that picture, drawn here and kept in Cloudflare's cache
//  - POST /raid-share (body: a raid code): stores the roster in KV under a short id and answers {"url": ".../raid/<id>"},
//    for the page's Copy Link; the same roster always gets the same id
//  - /raid/<id>: sends the visitor (or a chat app) on to /raid?<code>
//  - POST /raid-sim-share (body: {code, res}, a Raid DPS Sim result, sim.js): stores it in KV under an 8-character id and
//    answers {"url": ".../raid/<id>"}; /raid/<id> then goes on to /raid?<code>&sim=<id>, whose page gets the result
//    (window.__RCSIM, shown without simming again) and preview tags pointing at /raid-sim.png?<id>, a chart of it
// If anything goes wrong the visitor still gets the normal page.
import { Resvg, initWasm } from "@resvg/resvg-wasm";
import resvgWasm from "@resvg/resvg-wasm/index_bg.wasm";
import fontData from "./RobotoCondensed-ExtraBold.ttf";   // made by fetch-font.sh
import { parseRoster, encodeRoster, playerCount, describe, iconsOf, rosterSvg, previewSize } from "./roster.js";
import { rosterQuery, simIdOf, pageQuery, readBody, MAX_ROSTER, MAX_SIM } from "./request.js";
import { parseShared, describeSim, simIcons, simSvg, simSize } from "./sim.js";

const PREVIEW_VERSION = "10";   // bump when the picture's design changes, so chat apps fetch the new one

let wasmReady;
const ready = () => (wasmReady ||= initWasm(resvgWasm));

const b64 = buf => { let s = ""; const a = new Uint8Array(buf); for (let i = 0; i < a.length; i += 0x8000) s += String.fromCharCode(...a.subarray(i, i + 0x8000)); return btoa(s); };

// {name: data URI}; an icon that can't be fetched is left out (drawn as a grey square), its failure not cached
async function loadIcons(names, env) {
  const icons = {};
  await Promise.all(names.map(async name => {
    try {
      const r = await fetch(`${env.ORIGIN}/images/icons/${name}.jpg`, { cf: { cacheTtlByStatus: { "200-299": 604800, "400-599": 0 }, cacheEverything: true } });
      if (r.ok) icons[name] = "data:image/jpeg;base64," + b64(await r.arrayBuffer());
    } catch (e) { console.error(e); }
  }));
  return icons;
}

// draws a picture (svg(icons) given the icons it needs) to a PNG, kept in Cloudflare's cache under `path` (one address per
// picture, whatever else the link carried); one with an icon missing isn't kept, so the next visit draws it again
async function png(path, ctx, env, iconNames, svg) {
  const cache = caches.default, key = new Request(`https://foreverinfo.io${path}&v=${PREVIEW_VERSION}`);
  const hit = await cache.match(key);
  if (hit) return hit;
  const icons = await loadIcons(iconNames, env);
  await ready();
  const out = new Resvg(svg(icons), {
    font: { fontBuffers: [new Uint8Array(fontData)], loadSystemFonts: false, defaultFontFamily: "Roboto Condensed" },
  }).render().asPng();
  const whole = iconNames.every(n => icons[n]);
  const res = new Response(out, { headers: { "content-type": "image/png", "cache-control": whole ? "public, max-age=604800" : "no-store" } });
  if (whole) ctx.waitUntil(cache.put(key, res.clone()));
  return res;
}

function previewPng(url, env, ctx) {
  const roster = parseRoster(rosterQuery(url));
  return png(`/raid-preview.png?${pageQuery(encodeRoster(roster))}`, ctx, env, iconsOf(roster), icons => rosterSvg(roster, icons));
}

// a shared sim's stored {code, res, at}, or null
const SIM_ID = /^[0-9A-Za-z]{8}$/;
async function getSim(id, env) {
  if (!env.RAID_LINKS || !SIM_ID.test(id || "")) return null;
  try { return JSON.parse(await env.RAID_LINKS.get("sim:" + id)); } catch { return null; }
}

async function simPng(url, env, ctx) {
  const id = url.search.slice(1).split("&")[0], s = await getSim(id, env);
  if (!s) return new Response("not found", { status: 404 });
  return png(`/raid-sim.png?${id}`, ctx, env, simIcons(s.res), icons => simSvg(s.res, icons));
}

// point the page's preview tags at this roster's picture
function withPreview(page, roster) {
  const q = pageQuery(encodeRoster(roster));
  const img = `https://foreverinfo.io/raid-preview.png?${q}&v=${PREVIEW_VERSION}`;
  const desc = describe(roster);
  const set = v => ({ element(el) { el.setAttribute("content", v); } });
  return new HTMLRewriter()
    .on('meta[property="og:image"]', set(img))
    .on('meta[property="og:image:width"]', set(String(previewSize(roster)[0])))
    .on('meta[property="og:image:height"]', set(String(previewSize(roster)[1])))
    .on('meta[property="og:image:alt"]', set(`Raid roster: ${desc}`))
    .on('meta[property="og:description"]', set(`${desc}. Plan a WoW Forever raid on Forever Info.`))
    .on('meta[property="og:url"]', set(`https://foreverinfo.io/raid?${q}`))
    .on('meta[name="twitter:image"]', set(img))
    .transform(page);
}

// a shared sim's page: its preview tags point at the sim's chart, and the result goes into the page (window.__RCSIM)
function withSim(page, id, s) {
  const img = `https://foreverinfo.io/raid-sim.png?${id}&v=${PREVIEW_VERSION}`, [w, h] = simSize(s.res), desc = describeSim(s.res);
  const set = v => ({ element(el) { el.setAttribute("content", v); } });
  const data = JSON.stringify({ id, at: s.at, res: s.res }).replace(/</g, "\\u003c");
  return new HTMLRewriter()
    .on('meta[property="og:image"]', set(img))
    .on('meta[property="og:image:width"]', set(String(w)))
    .on('meta[property="og:image:height"]', set(String(h)))
    .on('meta[property="og:image:alt"]', set(`Raid DPS Sim: ${desc}`))
    .on('meta[property="og:description"]', set(`${desc}. Sim a WoW Forever raid on Forever Info.`))
    .on('meta[property="og:url"]', set(`https://foreverinfo.io/raid?${pageQuery(s.code)}&sim=${id}`))
    .on('meta[name="twitter:image"]', set(img))
    .on("head", { element(el) { el.append(`<script>window.__RCSIM=${data};</script>`, { html: true }); } })
    .transform(page);
}

// a short id: n letters and digits from the text's SHA-256, so sharing the same raid (or result) twice gives the same link
const B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
async function shortId(code, n = 7) {
  const h = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(code)));
  let id = ""; for (let i = 0; i < n; i++) id += B62[h[i] % 62];
  return id;
}

async function shareSim(request, env) {
  if (!env.RAID_LINKS) return Response.json({ error: "sharing isn't set up" }, { status: 503 });
  const body = await readBody(request, MAX_SIM);   // up to 40 players' ability breakdowns
  if (body == null) return Response.json({ error: "too large" }, { status: 413 });
  const s = parseShared(body);
  if (!s) return Response.json({ error: "not a sim result" }, { status: 400 });
  const text = JSON.stringify(s), id = await shortId(text, 8);
  if (!(await env.RAID_LINKS.get("sim:" + id))) await env.RAID_LINKS.put("sim:" + id, JSON.stringify({ ...s, at: new Date().toISOString().slice(0, 10) }));
  return Response.json({ url: `https://foreverinfo.io/raid/${id}`, id }, { headers: { "cache-control": "no-store" } });
}

async function share(request, env) {
  if (!env.RAID_LINKS) return Response.json({ error: "short links aren't set up" }, { status: 503 });   // the page then copies the long link
  const body = await readBody(request, MAX_ROSTER);
  if (body == null) return Response.json({ error: "too large" }, { status: 413 });
  const roster = parseRoster(body.trim());
  if (!playerCount(roster)) return Response.json({ error: "empty raid" }, { status: 400 });
  const code = encodeRoster(roster), id = await shortId(code);
  if ((await env.RAID_LINKS.get(id)) !== code) await env.RAID_LINKS.put(id, code);
  return Response.json({ url: `https://foreverinfo.io/raid/${id}` }, { headers: { "cache-control": "no-store" } });
}

async function openShort(id, env) {
  if (id.length === 8) {   // a shared sim
    const s = await getSim(id, env);
    return Response.redirect(s ? `https://foreverinfo.io/raid?${pageQuery(s.code)}&sim=${id}` : "https://foreverinfo.io/raid", 302);
  }
  const code = env.RAID_LINKS && /^[0-9A-Za-z]{7}$/.test(id) ? await env.RAID_LINKS.get(id) : null;
  // names may hold any letters: percent-encode them for the address, as the page's own links do
  return Response.redirect(code ? `https://foreverinfo.io/raid?${pageQuery(code)}` : "https://foreverinfo.io/raid", 302);
}

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const origin = new URL(url.pathname + url.search, env.ORIGIN);
    try {
      if (url.pathname === "/raid-preview.png") return await previewPng(url, env, ctx);
      if (url.pathname === "/raid-sim.png") return await simPng(url, env, ctx);
      if (url.pathname === "/raid-share" && request.method === "POST") return await share(request, env);
      if (url.pathname === "/raid-sim-share" && request.method === "POST") return await shareSim(request, env);
      const short = url.pathname.match(/^\/raid\/([0-9A-Za-z]{7,8})\/?$/);
      if (short) return await openShort(short[1], env);
      if (url.pathname === "/raid" || url.pathname === "/raid.html") {
        const roster = parseRoster(rosterQuery(url));
        const page = await fetch(origin, request);
        if (!page.ok || !playerCount(roster) || !(page.headers.get("content-type") || "").includes("text/html")) return page;
        const simId = simIdOf(url), sim = simId && await getSim(simId, env);
        if (sim && encodeRoster(roster) === sim.code) return withSim(page, simId, sim);
        return withPreview(page, roster);
      }
    } catch (e) {
      console.error(e);
      // a share that failed (KV down, or its daily writes used up): its body has been read, so it can't be passed on
      if (request.method === "POST") return Response.json({ error: "couldn't store it" }, { status: 503 });
    }
    return fetch(origin, request);
  },
};
