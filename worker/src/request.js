// Reading what a visitor sends the Worker: the roster in a page's address, and the two share POSTs' bodies.

// the query as the page reads it (tc/raid.html: linkCode): decoded, up to the first "&". What follows is a shared sim's
// id (&sim=...), a picture's version tag (&v=...) or a tracking tag a site added (&fbclid=...)
export function rosterQuery(url) {
  let q; try { q = decodeURIComponent(url.search.slice(1).split("&")[0]).split("&")[0]; } catch { return ""; }
  return q.includes("=") ? "" : q;   // a tracking tag alone (?fbclid=...), no roster
}
export const simIdOf = url => (url.search.match(/[?&]sim=([0-9A-Za-z]{8})(?:&|$)/) || [])[1];

// a roster code in an address: names may hold any letters, percent-encoded as in the page's own links
export const pageQuery = code => encodeURIComponent(code).replace(/%2C/g, ",").replace(/%7E/gi, "~");

// the longest bodies taken, in bytes: a 40-player roster with every name full is under 3,100, a 40-player 5 minute
// 5-target sim result about 100,000
export const MAX_ROSTER = 4000, MAX_SIM = 300000;
// a POST's body as text, or null when it is over max bytes: told by its Content-Length, or as soon as that much has
// arrived, never read whole first
export async function readBody(request, max) {
  if (+request.headers.get("content-length") > max) return null;
  if (!request.body) return "";
  const reader = request.body.getReader(), dec = new TextDecoder();
  let n = 0, s = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return s + dec.decode();
    n += value.byteLength;
    if (n > max) { reader.cancel().catch(() => {}); return null; }
    s += dec.decode(value, { stream: true });
  }
}
