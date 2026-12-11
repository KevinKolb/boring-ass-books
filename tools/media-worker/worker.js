// Boring Ass Books media gate (Cloudflare Worker, bound to the private R2 bucket "bab-media").
//
//   GET  /sample/<slug>.mp3              public   the free 5-minute sample          (R2 key samples/<slug>.mp3)
//   GET  /audio/<slug>/<NNN>.mp3?t=CODE  code     the full chapter; CODE is the book's bedtime code (printed in the book) or its /get/<token>/ code  (R2 key audio/<slug>/<NNN>.mp3)
//                                                 add &dl=1 to download it instead of streaming
//   GET  /unlock?c=CODE                  public   which book a code opens: {"slug":"frankenstein"} or 404
//   PUT  /put/<r2 key>                   farm     upload; needs  Authorization: Bearer <UPLOAD_SECRET>
//
// Settings on the Worker (Settings > Variables and Secrets):
//   Binding  MEDIA          R2 bucket  bab-media
//   Secret   UPLOAD_SECRET  long random text; the farm computers use it to upload
//   Secret   TOKENS         optional, JSON like {"dracula":["EXTRACODE"]}: extra codes on top of the ones read from the repo (see below)
// Uploads over 100 MB are refused by Cloudflare's free plan; one chapter is at most about 40 minutes (30 MB).

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'GET, HEAD, PUT, OPTIONS',
  'access-control-allow-headers': 'authorization, content-type, range',
  'access-control-expose-headers': 'content-length, content-range, accept-ranges',
};

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...CORS, 'content-type': 'application/json' } });

// Codes come from this repo, so a new book never needs a Cloudflare edit:
//   tools/bedtime_codes.json  {"frankenstein": "CLERVAL", ...}        (printed in the Bedtime Edition)
//   tools/stripe_tokens.json  {"frankenstein": "<get-page token>", ...} (eBook buyers)
// They are read from GitHub and kept for 5 minutes. The optional TOKENS secret still adds extra codes.
const CODES_BASE = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/tools/';
const norm = (t) => String(t || '').trim().toUpperCase();
let cache = { at: 0, map: null };

async function fetchJson(url) {
  try {
    const r = await fetch(url, { cf: { cacheTtl: 300, cacheEverything: true } });
    return r.ok ? await r.json() : {};
  } catch (e) { return {}; }
}

async function tokens(env) {
  if (cache.map && Date.now() - cache.at < 300000) return cache.map;
  const base = env.CODES_BASE || CODES_BASE;
  const [codes, buyers] = await Promise.all([fetchJson(base + 'bedtime_codes.json'), fetchJson(base + 'stripe_tokens.json')]);
  let extra = {};
  try { extra = JSON.parse(env.TOKENS || '{}'); } catch (e) {}
  const map = {};
  const add = (slug, v) => { for (const t of [].concat(v || [])) if (norm(t)) (map[slug] = map[slug] || new Set()).add(norm(t)); };
  for (const src of [codes, buyers, extra]) for (const [slug, v] of Object.entries(src || {})) add(slug, v);
  if (Object.keys(map).length) cache = { at: Date.now(), map };  // keep the last good list if GitHub is unreachable
  return cache.map || map;
}

async function allowed(env, slug, token) {
  const set = (await tokens(env))[slug];
  return !!norm(token) && !!set && set.has(norm(token));
}

async function bookFor(env, code) {
  if (!norm(code)) return null;
  for (const [slug, set] of Object.entries(await tokens(env))) if (set.has(norm(code))) return slug;
  return null;
}

// Free for now (2026-12-04): anyone can stream full chapters without a code. Downloads (?dl=1) still need one. Set false to require codes again.
const FREE_STREAMING = true;
// No code for downloads either, for now (Kevin, 2026-12-11: "remove the bedtime code for now"). Set false to require a code for ?dl=1 again.
const FREE_DOWNLOADS = true;

async function serve(env, req, key, cache, download) {
  const head = await env.MEDIA.head(key);
  if (!head) return json({ error: 'not found' }, 404);
  const size = head.size;
  const h = new Headers(CORS);
  h.set('content-type', 'audio/mpeg');
  h.set('accept-ranges', 'bytes');
  h.set('cache-control', cache);
  h.set('etag', head.httpEtag);
  if (download) h.set('content-disposition', `attachment; filename="${key.split('/').slice(1).join('-')}"`);

  // Only answer with a partial response when the browser actually sent a Range header.
  const m = (req.headers.get('range') || '').match(/^bytes=(\d*)-(\d*)$/);
  if (m && (m[1] !== '' || m[2] !== '')) {
    let start, end;
    if (m[1] === '') { start = Math.max(0, size - parseInt(m[2], 10)); end = size - 1; }
    else { start = parseInt(m[1], 10); end = m[2] === '' ? size - 1 : Math.min(parseInt(m[2], 10), size - 1); }
    if (start >= size || start > end) {
      h.set('content-range', `bytes */${size}`);
      return new Response(null, { status: 416, headers: h });
    }
    h.set('content-range', `bytes ${start}-${end}/${size}`);
    h.set('content-length', String(end - start + 1));
    if (req.method === 'HEAD') return new Response(null, { status: 206, headers: h });
    const obj = await env.MEDIA.get(key, { range: { offset: start, length: end - start + 1 } });
    return new Response(obj.body, { status: 206, headers: h });
  }

  h.set('content-length', String(size));
  if (req.method === 'HEAD') return new Response(null, { status: 200, headers: h });
  const obj = await env.MEDIA.get(key);
  return new Response(obj.body, { status: 200, headers: h });
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const path = decodeURIComponent(url.pathname);
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });

    if (req.method === 'PUT' && path.startsWith('/put/')) {
      if (!env.UPLOAD_SECRET || req.headers.get('authorization') !== `Bearer ${env.UPLOAD_SECRET}`) return json({ error: 'forbidden' }, 403);
      const key = path.slice(5);
      if (!/^audio\/[a-z0-9-]+\/[0-9]{3}\.mp3$|^samples\/[a-z0-9-]+\.mp3$/.test(key)) return json({ error: 'bad key' }, 400);
      await env.MEDIA.put(key, req.body, { httpMetadata: { contentType: 'audio/mpeg' } });
      return json({ ok: true, key });
    }

    if (req.method !== 'GET' && req.method !== 'HEAD') return json({ error: 'method not allowed' }, 405);

    if (path === '/unlock') {
      const slug = await bookFor(env, url.searchParams.get('c'));
      return slug ? json({ slug }) : json({ error: 'no book for that code' }, 404);
    }

    let m = path.match(/^\/sample\/([a-z0-9-]+)\.mp3$/);
    if (m) return serve(env, req, `samples/${m[1]}.mp3`, 'public, max-age=3600', false);

    m = path.match(/^\/audio\/([a-z0-9-]+)\/([0-9]{3})\.mp3$/);
    if (m) {
      const dl = url.searchParams.get('dl') === '1';
      if ((dl ? !FREE_DOWNLOADS : !FREE_STREAMING) && !(await allowed(env, m[1], url.searchParams.get('t')))) return json({ error: 'The full audiobook needs the code from your book.' }, 403);
      return serve(env, req, `audio/${m[1]}/${m[2]}.mp3`, 'private, no-store', dl);
    }

    return json({ error: 'not found' }, 404);
  },
};
