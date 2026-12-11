// Boring Ass Books media gate (Cloudflare Worker, bound to the private R2 bucket "bab-media").
//
//   GET  /sample/<slug>.mp3              public   the free 5-minute sample          (R2 key samples/<slug>.mp3)
//   GET  /audio/<slug>/<NNN>.mp3?t=CODE  code     the full chapter; CODE is the book's bedtime code (printed in the book) or its /get/<token>/ code  (R2 key audio/<slug>/<NNN>.mp3)
//                                                 add &dl=1 to download it instead of streaming
//   GET  /unlock?c=CODE                  public   which book a code opens: {"slug":"frankenstein"} or 404
//   GET  /alexa/<slug>/<NNN>.mp3         public   the chapter with the book's background sound mixed in, for Alexa (R2 key alexa/<slug>/<NNN>.mp3,
//                                                 made by tools/make_alexa_audio.py; Alexa plays one stream at a time, so the sound is baked in)
//   POST /alexa                          Alexa    the "Boring Books" Alexa skill's endpoint (see the Alexa section at the end of this file)
//   PUT  /put/<r2 key>                   farm     upload; needs  Authorization: Bearer <UPLOAD_SECRET>
//
// Settings on the Worker (Settings > Variables and Secrets):
//   Binding  MEDIA          R2 bucket  bab-media
//   Secret   UPLOAD_SECRET  long random text; the farm computers use it to upload
//   Secret   TOKENS         optional, JSON like {"dracula":["EXTRACODE"]}: extra codes on top of the ones read from the repo (see below)
//   Variable ALEXA_SKILL_ID optional, the skill's ID (amzn1.ask.skill....): when set, requests from any other skill are refused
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
      if (!/^(audio|alexa)\/[a-z0-9-]+\/[0-9]{3}\.mp3$|^samples\/[a-z0-9-]+\.mp3$/.test(key)) return json({ error: 'bad key' }, 400);
      await env.MEDIA.put(key, req.body, { httpMetadata: { contentType: 'audio/mpeg' } });
      return json({ ok: true, key });
    }

    if (req.method === 'POST' && path === '/alexa') return alexa(req, env);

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

    m = path.match(/^\/alexa\/([a-z0-9-]+)\/([0-9]{3})\.mp3$/);
    if (m) return serve(env, req, `alexa/${m[1]}/${m[2]}.mp3`, 'public, max-age=86400', false);

    return json({ error: 'not found' }, 404);
  },
};

// ───────────────────────────── Alexa skill "Boring Books" ─────────────────────────────
// Endpoint for the custom skill (Alexa developer console > Endpoint > HTTPS: https://media.boringassbooks.com/alexa,
// "My development endpoint has a certificate from a trusted certificate authority").
// Plays a book chapter by chapter with the AudioPlayer interface, using the alexa/ copies that have the book's
// background sound mixed in, or the plain narration for chapters that don't have one yet. Each listener's place
// in each book is kept in the bucket under alexa-users/<hash of their Alexa user id>.json.
// The book list is read from the site (index.html BOOKS + audio-state/index.json), so new books need no edit here.
// Interaction model and setup steps: tools/alexa/.

const SITE = 'https://boringassbooks.com';
const MEDIA_URL = 'https://media.boringassbooks.com';
const RAW = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/';

// ── Request check (Amazon requires it: Host a Custom Skill as a Web Service > Verify the request) ──
// The signing certificate chain must end at one of these roots (SHA-256 of the public key, base64).
const ALEXA_ROOTS = new Set([
  '++MBgDH5WGvL9Bcn5Be30cRcL0f5O+NyoXuWtQdX1aI=', // Amazon Root CA 1
  'f0KW/FtqTjs108NpYj42SrGvOB2PpxIVM8nWxjPqJGE=', // Amazon Root CA 2
  'NqvDJlas/GRcYbcWE8S/IceH9cq77kg0jVhZeAPXq8k=', // Amazon Root CA 3
  '9+ze1cZgR9KO1kZrVDxA4HQ6voHRCSVNz4RdTCx4U8U=', // Amazon Root CA 4
  'KwccWaCgrnaw6tsrrSO61FgLacNgG2MMLq8GE6+oP5I=', // Starfield Services Root Certificate Authority - G2
]);
const certCache = new Map(); // chain URL -> { key: CryptoKey, until: ms }

function der(buf, pos = 0) {
  // One DER element at pos: { tag, start (of contents), end, next, raw (whole element) }
  const tag = buf[pos];
  let len = buf[pos + 1], p = pos + 2;
  if (len & 0x80) { const n = len & 0x7f; len = 0; for (let i = 0; i < n; i++) len = len * 256 + buf[p++]; }
  return { tag, start: p, end: p + len, next: p + len, raw: buf.subarray(pos, p + len) };
}
function children(buf, el) {
  const out = []; for (let p = el.start; p < el.end;) { const c = der(buf, p); out.push(c); p = c.next; } return out;
}
function derTime(buf, el) {
  const s = new TextDecoder().decode(buf.subarray(el.start, el.end));
  const m = el.tag === 0x17 ? s.match(/^(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)Z$/) : s.match(/^(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)(\d\d)Z$/);
  if (!m) return NaN;
  let y = +m[1]; if (el.tag === 0x17) y += y < 50 ? 2000 : 1900;
  return Date.UTC(y, +m[2] - 1, +m[3], +m[4], +m[5], +m[6]);
}
const oidHex = (buf, el) => [...buf.subarray(el.start, el.end)].map((b) => b.toString(16).padStart(2, '0')).join('');
const SIG_HASH = { '2a864886f70d01010b': 'SHA-256', '2a864886f70d01010c': 'SHA-384', '2a864886f70d01010d': 'SHA-512' };

function parseCert(buf) {
  const cert = der(buf, 0);
  const [tbs, alg, sig] = children(buf, cert);
  let f = children(buf, tbs);
  if (f[0].tag === 0xa0) f = f.slice(1);              // explicit version
  const [, , issuer, validity, subject, spki, ...rest] = f;
  const [nb, na] = children(buf, validity);
  const names = [];
  const ext = rest.find((e) => e.tag === 0xa3);
  if (ext) for (const e of children(buf, children(buf, ext)[0])) {
    const parts = children(buf, e);
    if (oidHex(buf, parts[0]) !== '551d11') continue;  // subjectAltName
    const octets = parts[parts.length - 1];
    for (const g of children(buf, der(buf, octets.start))) if (g.tag === 0x82) names.push(new TextDecoder().decode(buf.subarray(g.start, g.end)));
  }
  return {
    tbs: tbs.raw, hash: SIG_HASH[oidHex(buf, children(buf, alg)[0])],
    sig: buf.subarray(sig.start + 1, sig.end),         // BIT STRING: skip the unused-bits byte
    issuer: issuer.raw, subject: subject.raw, spki: spki.raw,
    notBefore: derTime(buf, nb), notAfter: derTime(buf, na), names,
  };
}
const b64 = (s) => Uint8Array.from(atob(s.replace(/\s+/g, '')), (c) => c.charCodeAt(0));
const sameBytes = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
const rsaKey = (spki, hash) => crypto.subtle.importKey('spki', spki, { name: 'RSASSA-PKCS1-v1_5', hash }, false, ['verify']);

async function signingKey(chainUrl) {
  const hit = certCache.get(chainUrl);
  if (hit && hit.until > Date.now()) return hit.key;
  let u;
  try { u = new URL(chainUrl); } catch (e) { return null; }
  // new URL() already removes dot segments; also refuse duplicate slashes in the path.
  if (u.protocol !== 'https:' || u.hostname.toLowerCase() !== 's3.amazonaws.com' || !u.pathname.startsWith('/echo.api/')
      || (u.port && u.port !== '443') || u.pathname.includes('//')) return null;
  const r = await fetch(u.toString(), { cf: { cacheTtl: 3600, cacheEverything: true } });
  if (!r.ok) return null;
  const certs = [...(await r.text()).matchAll(/-----BEGIN CERTIFICATE-----([\s\S]+?)-----END CERTIFICATE-----/g)].map((m) => parseCert(b64(m[1])));
  if (!certs.length) return null;
  const now = Date.now();
  const leaf = certs[0];
  if (!leaf.names.includes('echo-api.amazon.com')) return null;
  // Walk up: each certificate must be valid now and signed by the next, until one whose key is a trusted root.
  let until = Infinity, trusted = false;
  for (let i = 0; i < certs.length; i++) {
    const c = certs[i];
    if (!(c.notBefore <= now && now <= c.notAfter)) return null;
    until = Math.min(until, c.notAfter);
    const pin = btoa(String.fromCharCode(...new Uint8Array(await crypto.subtle.digest('SHA-256', c.spki))));
    if (ALEXA_ROOTS.has(pin)) { trusted = i > 0; break; }
    const up = certs[i + 1];
    if (!up || !c.hash || !sameBytes(c.issuer, up.subject)) return null;
    if (!(await crypto.subtle.verify('RSASSA-PKCS1-v1_5', await rsaKey(up.spki, c.hash), c.sig, c.tbs))) return null;
  }
  if (!trusted) return null;
  const key = await rsaKey(leaf.spki, 'SHA-256');
  certCache.set(chainUrl, { key, until: Math.min(until, now + 6 * 3600 * 1000) });
  return key;
}

async function verifyAlexa(req, body) {
  const chain = req.headers.get('SignatureCertChainUrl'), sig = req.headers.get('Signature-256');
  if (!chain || !sig) return false;
  const key = await signingKey(chain);
  if (!key) return false;
  let sigBytes;
  try { sigBytes = b64(sig); } catch (e) { return false; }
  return crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, sigBytes, body);
}

// ── Books ──
let catalogCache = { at: 0, books: null };
async function catalog() {
  if (catalogCache.books && Date.now() - catalogCache.at < 600000) return catalogCache.books;
  try {
    const [html, idx] = await Promise.all([
      fetch(RAW + 'index.html', { cf: { cacheTtl: 600, cacheEverything: true } }).then((r) => r.text()),
      fetchJson(RAW + 'audio-state/index.json'),
    ]);
    const m = html.match(/const BOOKS=(\[[\s\S]*?\]);\n/);
    const list = m ? JSON.parse(m[1]) : [];
    const books = [];
    for (const b of list) {
      const slug = (b.cover || '').split('/')[1];
      const parts = ((idx[slug] || {}).parts || []).filter((p) => /^audio\/[a-z0-9-]+\/[0-9]{3}\.mp3$/.test(p.r || ''));
      if (!slug || b.needsCover || !parts.length) continue;   // the same books the site shows (Kevin: unpublished until it has audio and his cover)
      books.push({ slug, title: b.t, author: b.a, cover: b.cover, parts, complete: /complete/i.test((idx[slug] || {}).note || '') });
    }
    if (books.length) catalogCache = { at: Date.now(), books };
  } catch (e) { /* keep the last good list */ }
  return catalogCache.books || [];
}

const words = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/&/g, ' and ')
  .replace(/[’'`]/g, '').replace(/[^a-z0-9]+/g, ' ').trim().split(' ').filter(Boolean);
const STOP = new Set(['the', 'a', 'an', 'of', 'and', 'by', 'book', 'audiobook', 'story', 'please', 'to', 'me', 'some', 'called', 'read', 'play', 'mr', 'dr']);

function findBook(books, query) {
  const q = words(query).filter((w) => !STOP.has(w));
  if (!q.length) return null;
  const qs = q.join(' ');
  let best = null, bestScore = 0;
  for (const b of books) {
    const t = words(b.title).filter((w) => !STOP.has(w)), a = words(b.author);
    const ts = t.join(' ');
    let score = 0;
    if (ts === qs) score = 100;
    else if (ts.includes(qs) || qs.includes(ts)) score = 60 + Math.min(qs.length, ts.length) / Math.max(qs.length, ts.length) * 30;
    else {
      // whole words, or a short form of one ("huck" for Huckleberry)
      const hit = q.filter((w) => t.some((x) => x === w || (w.length >= 3 && x.startsWith(w)))).length, ahit = q.filter((w) => a.includes(w)).length;
      score = (hit / Math.max(t.length, q.length)) * 50 + (hit ? ahit * 5 : ahit * 15);
    }
    if (score > bestScore) { best = b; bestScore = score; }
  }
  return bestScore >= 20 ? best : null;
}

function numberWords(n) {
  const ones = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen',
    'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
  return n < 20 ? ones[n] : String(n);
}

// ── Listener's place ──
async function userKey(userId) {
  const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(String(userId)));
  return 'alexa-users/' + [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, '0')).join('') + '.json';
}
async function loadUser(env, userId) {
  try { const o = await env.MEDIA.get(await userKey(userId)); if (o) return await o.json(); } catch (e) {}
  return { last: null, books: {} };
}
async function saveUser(env, userId, u) {
  await env.MEDIA.put(await userKey(userId), JSON.stringify(u), { httpMetadata: { contentType: 'application/json' } });
}
const tokenOf = (slug, i) => `${slug}|${i}`;
const parseToken = (t) => { const [slug, i] = String(t || '').split('|'); return slug && /^\d+$/.test(i || '') ? { slug, i: +i } : null; };

// ── Responses ──
const esc = (s) => String(s).replace(/&/g, 'and').replace(/[<>"]/g, '');
const say = (text) => ({ type: 'SSML', ssml: `<speak>${esc(text)}</speak>` });
const alexaJson = (response, sessionAttributes) => new Response(JSON.stringify({ version: '1.0', sessionAttributes, response }), { headers: { 'content-type': 'application/json' } });
const ask = (text, reprompt) => alexaJson({ outputSpeech: say(text), reprompt: { outputSpeech: say(reprompt || text) }, shouldEndSession: false });
const tell = (text) => alexaJson({ outputSpeech: say(text), shouldEndSession: true });
const empty = () => alexaJson({});

async function streamUrl(env, part) {
  const key = 'alexa/' + part.r.slice('audio/'.length);
  return (await env.MEDIA.head(key)) ? `${MEDIA_URL}/${key}` : `${MEDIA_URL}/${part.r}`;
}

async function playDirective(env, book, i, offset, behavior, expectedPrevious) {
  const part = book.parts[i];
  const stream = { token: tokenOf(book.slug, i), url: await streamUrl(env, part), offsetInMilliseconds: Math.max(0, Math.floor(offset || 0)) };
  if (expectedPrevious) stream.expectedPreviousToken = expectedPrevious;
  return {
    type: 'AudioPlayer.Play', playBehavior: behavior,
    audioItem: {
      stream,
      metadata: {
        title: book.title, subtitle: `${book.author} · ${part.t || 'Part ' + (i + 1)}`,
        art: { sources: [{ url: `${SITE}/${book.cover}` }] },
      },
    },
  };
}

async function startBook(env, userId, user, book, i, offset, speech) {
  user.books[book.slug] = { i, ms: offset || 0, at: Date.now() };
  user.last = book.slug;
  await saveUser(env, userId, user);
  const response = {
    directives: [await playDirective(env, book, i, offset, 'REPLACE_ALL')],
    shouldEndSession: true,
    card: { type: 'Simple', title: book.title, content: `${book.author}\nRead along at ${SITE.replace('https://', '')}/books/${book.slug}/` },
  };
  if (speech) response.outputSpeech = say(speech);
  return alexaJson(response);
}

function placeFor(user, book) {
  const p = user.books[book.slug];
  if (!p || p.done || p.i >= book.parts.length) return { i: 0, ms: 0, resumed: false };
  return { i: p.i, ms: p.ms || 0, resumed: p.i > 0 || (p.ms || 0) > 30000 };
}

function partName(book, i) {
  const t = book.parts[i].t;
  return t ? t.replace(/\(continued\)/i, '').trim() : 'part ' + numberWords(i + 1);
}

async function playBook(env, userId, user, book, fresh) {
  const place = fresh ? { i: 0, ms: 0, resumed: false } : placeFor(user, book);
  const speech = place.resumed
    ? `Picking up ${book.title} where you left off, in ${partName(book, place.i)}.`
    : `Here's ${book.title}, by ${book.author}.`;
  return startBook(env, userId, user, book, place.i, place.ms, speech);
}

const LAUNCH_NEW = 'Welcome to Boring Books: classic books, read slowly, with a quiet sound in the background, to help you fall asleep. Which book would you like? You can say play Walden, or say surprise me.';
const HELP = 'Name a book, like play Frankenstein, or say surprise me, or ask what books there are. Once a book is playing, you can say Alexa, pause, Alexa, resume, or Alexa, next. To stop after a while, say Alexa, set a sleep timer for thirty minutes. Which book would you like?';

async function alexa(req, env) {
  const raw = new Uint8Array(await req.arrayBuffer());
  if (!(await verifyAlexa(req, raw))) return new Response('bad signature', { status: 400 });
  let body;
  try { body = JSON.parse(new TextDecoder().decode(raw)); } catch (e) { return new Response('bad request', { status: 400 }); }
  const r = body.request || {};
  if (!r.timestamp || Math.abs(Date.now() - Date.parse(r.timestamp)) > 150000) return new Response('stale request', { status: 400 });
  const sys = (body.context || {}).System || {};
  const appId = (sys.application || (body.session || {}).application || {}).applicationId;
  if (env.ALEXA_SKILL_ID && appId !== env.ALEXA_SKILL_ID) return new Response('wrong skill', { status: 400 });
  const userId = (sys.user || (body.session || {}).user || {}).userId || 'anonymous';
  try {
    return await handle(env, body, r, userId);
  } catch (e) {
    console.log('alexa error', r.type, r.intent && r.intent.name, e && e.stack);
    if (r.type === 'LaunchRequest' || r.type === 'IntentRequest') return tell('Sorry, something went wrong on our end. Please try again in a minute.');
    return empty();
  }
}

async function handle(env, body, r, userId) {
  const type = r.type || '';
  const books = await catalog();
  const bySlug = (s) => books.find((b) => b.slug === s);
  const audio = (body.context || {}).AudioPlayer || {};

  // Events from the device while audio plays: keep the listener's place, queue the next chapter. No speech allowed here.
  if (type.startsWith('AudioPlayer.')) {
    const t = parseToken(r.token);
    const book = t && bySlug(t.slug);
    if (!book) return empty();
    const user = await loadUser(env, userId);
    if (type === 'AudioPlayer.PlaybackStarted' || type === 'AudioPlayer.PlaybackStopped') {
      user.books[book.slug] = { i: t.i, ms: r.offsetInMilliseconds || 0, at: Date.now() };
      user.last = book.slug;
      await saveUser(env, userId, user);
    } else if (type === 'AudioPlayer.PlaybackFinished') {
      const nextI = t.i + 1;
      user.books[book.slug] = nextI < book.parts.length ? { i: nextI, ms: 0, at: Date.now() } : { i: 0, ms: 0, done: true, at: Date.now() };
      await saveUser(env, userId, user);
    } else if (type === 'AudioPlayer.PlaybackNearlyFinished') {
      if (t.i + 1 < book.parts.length) return alexaJson({ directives: [await playDirective(env, book, t.i + 1, 0, 'ENQUEUE', r.token)] });
    } else if (type === 'AudioPlayer.PlaybackFailed') {
      console.log('alexa playback failed', r.token, JSON.stringify(r.error || {}));
    }
    return empty();
  }

  // Buttons on a remote, headphones or the Alexa app.
  if (type.startsWith('PlaybackController.')) {
    const user = await loadUser(env, userId);
    const t = parseToken(audio.token) || (user.last && { slug: user.last, i: (user.books[user.last] || {}).i || 0 });
    const book = t && bySlug(t.slug);
    if (type === 'PlaybackController.PauseCommandIssued') return alexaJson({ directives: [{ type: 'AudioPlayer.Stop' }] });
    if (!book) return empty();
    if (type === 'PlaybackController.PlayCommandIssued') {
      const p = placeFor(user, book);
      return alexaJson({ directives: [await playDirective(env, book, p.i, p.ms, 'REPLACE_ALL')] });
    }
    const i = Math.min(book.parts.length - 1, Math.max(0, t.i + (type === 'PlaybackController.NextCommandIssued' ? 1 : -1)));
    user.books[book.slug] = { i, ms: 0, at: Date.now() };
    await saveUser(env, userId, user);
    return alexaJson({ directives: [await playDirective(env, book, i, 0, 'REPLACE_ALL')] });
  }

  if (type === 'SessionEndedRequest' || type === 'System.ExceptionEncountered') return empty();

  const user = await loadUser(env, userId);
  const lastBook = user.last && bySlug(user.last);

  if (type === 'LaunchRequest') {
    if (lastBook && placeFor(user, lastBook).resumed) {
      return ask(`Welcome back to Boring Books. Say continue to pick up ${lastBook.title}, or name another book.`,
        `You can say continue, or say the name of a book, like play Walden.`);
    }
    return ask(LAUNCH_NEW, 'Which book would you like? You can say a title, or say surprise me.');
  }

  if (type !== 'IntentRequest') return empty();
  const intent = (r.intent || {}).name || '';
  const slot = (n) => (((r.intent || {}).slots || {})[n] || {}).value || '';
  const playing = parseToken(audio.token);
  const current = (playing && bySlug(playing.slug)) || lastBook;

  switch (intent) {
    case 'PlayBookIntent': {
      const q = slot('Book');
      if (/^(something|anything|whatever|a book|any book|you pick|a random book|random)$/i.test(q.trim())) return playBook(env, userId, user, books[Math.floor(Math.random() * books.length)], true);
      const book = findBook(books, q);
      if (!book) return ask(`Sorry, I couldn't find ${q ? 'that one' : 'a book by that name'}. Try another title, or say surprise me.`, 'Which book would you like?');
      return playBook(env, userId, user, book, false);
    }
    case 'SurpriseIntent': {
      const fresh = books.filter((b) => !user.books[b.slug]);
      const pool = fresh.length ? fresh : books;
      return playBook(env, userId, user, pool[Math.floor(Math.random() * pool.length)], true);
    }
    case 'ListBooksIntent': {
      const pick = [...books].sort(() => Math.random() - 0.5).slice(0, 4).map((b) => b.title);
      return ask(`There are ${books.length} books to choose from, including ${pick.slice(0, -1).join(', ')}, and ${pick[pick.length - 1]}. The full list is at boring ass books dot com. Which one would you like?`,
        'Say play and the name of a book, or say surprise me.');
    }
    case 'WhatsPlayingIntent': {
      if (!current) return ask('Nothing is playing yet. Which book would you like?', 'Which book would you like?');
      const i = playing ? playing.i : placeFor(user, current).i;
      return tell(`This is ${current.title}, by ${current.author}. ${partName(current, i)}.`);
    }
    case 'AMAZON.ResumeIntent': {
      if (!current) return ask('There is nothing to pick up yet. Which book would you like?', 'Which book would you like?');
      const p = placeFor(user, current);
      return startBook(env, userId, user, current, p.i, p.ms, null);
    }
    case 'AMAZON.PauseIntent':
    case 'AMAZON.StopIntent':
    case 'AMAZON.CancelIntent':
      if (playing || audio.playerActivity === 'PAUSED' || audio.playerActivity === 'PLAYING') return alexaJson({ directives: [{ type: 'AudioPlayer.Stop' }], shouldEndSession: true });
      return tell('Goodnight.');
    case 'AMAZON.NextIntent':
    case 'AMAZON.PreviousIntent': {
      if (!current) return ask('Nothing is playing yet. Which book would you like?', 'Which book would you like?');
      const at = playing ? playing.i : placeFor(user, current).i;
      const i = at + (intent === 'AMAZON.NextIntent' ? 1 : -1);
      if (i >= current.parts.length) return tell(current.complete ? `That was the last part of ${current.title}.` : `That's as far as ${current.title} is recorded so far. More is added over time.`);
      if (i < 0) return startBook(env, userId, user, current, 0, 0, null);
      return startBook(env, userId, user, current, i, 0, null);
    }
    case 'AMAZON.StartOverIntent':
      if (!current) return ask('Nothing is playing yet. Which book would you like?', 'Which book would you like?');
      return startBook(env, userId, user, current, playing ? playing.i : 0, 0, null);
    case 'AMAZON.RepeatIntent':
      if (!current) return ask('Nothing is playing yet. Which book would you like?', 'Which book would you like?');
      return startBook(env, userId, user, current, playing ? playing.i : placeFor(user, current).i, 0, null);
    case 'AMAZON.LoopOnIntent': case 'AMAZON.LoopOffIntent': case 'AMAZON.ShuffleOnIntent': case 'AMAZON.ShuffleOffIntent':
      return tell("Sorry, books play in order here, so I can't do that. Say Alexa, resume to keep listening.");
    case 'AMAZON.HelpIntent':
      return ask(HELP, 'Which book would you like?');
    case 'AMAZON.NavigateHomeIntent':
    case 'AMAZON.FallbackIntent':
    default:
      return ask("Sorry, I didn't catch that. Say play and the name of a book, or say surprise me.", 'Which book would you like?');
  }
}
