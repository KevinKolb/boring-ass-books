// Boring Ass Books media gate (Cloudflare Worker, bound to the private R2 bucket "bab-media").
//
//   GET  /sample/<slug>.mp3              public   the free 5-minute sample          (R2 key samples/<slug>.mp3)
//   GET  /audio/<slug>/<NNN>.mp3         public   the full chapter, streamed in the site player (owner's call, 2026-12-03)  (R2 key audio/<slug>/<NNN>.mp3)
//   GET  /audio/<slug>/<NNN>.mp3?dl=1&t=TOKEN  buyers  the same chapter as a download; TOKEN is the book's /get/<token>/ code
//   PUT  /put/<r2 key>                   farm     upload; needs  Authorization: Bearer <UPLOAD_SECRET>
//
// Settings on the Worker (Settings > Variables and Secrets):
//   Binding  MEDIA          R2 bucket  bab-media
//   Secret   UPLOAD_SECRET  long random text; the farm computers use it to upload
//   Secret   TOKENS         JSON like {"dracula":["tokenA"],"moby-dick":["tokenB"]}  (who may play which book's full audio)
// Uploads over 100 MB are refused by Cloudflare's free plan; one chapter is at most about 40 minutes (30 MB).

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'GET, HEAD, PUT, OPTIONS',
  'access-control-allow-headers': 'authorization, content-type, range',
  'access-control-expose-headers': 'content-length, content-range, accept-ranges',
};

const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { ...CORS, 'content-type': 'application/json' } });

function allowed(env, slug, token) {
  try {
    const map = JSON.parse(env.TOKENS || '{}');
    return !!token && Array.isArray(map[slug]) && map[slug].includes(token);
  } catch (e) { return false; }
}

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

    let m = path.match(/^\/sample\/([a-z0-9-]+)\.mp3$/);
    if (m) return serve(env, req, `samples/${m[1]}.mp3`, 'public, max-age=3600', false);

    m = path.match(/^\/audio\/([a-z0-9-]+)\/([0-9]{3})\.mp3$/);
    if (m) {
      const dl = url.searchParams.get('dl') === '1';
      if (dl && !allowed(env, m[1], url.searchParams.get('t'))) return json({ error: 'Downloads are for people who bought the audiobook.' }, 403);
      return serve(env, req, `audio/${m[1]}/${m[2]}.mp3`, dl ? 'private, no-store' : 'public, max-age=3600', dl);
    }

    return json({ error: 'not found' }, 404);
  },
};
