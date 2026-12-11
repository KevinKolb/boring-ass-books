// Boring Ass Books media gate (Cloudflare Worker, bound to the private R2 bucket "bab-media").
//
//   GET  /sample/<slug>.mp3              public   the free 5-minute sample          (R2 key samples/<slug>.mp3)
//   GET  /audio/<slug>/<NNN>.mp3?t=CODE  code     the full chapter; CODE is the book's bedtime code (printed in the book) or its /get/<token>/ code  (R2 key audio/<slug>/<NNN>.mp3)
//                                                 add &dl=1 to download it instead of streaming
//   GET  /unlock?c=CODE                  public   which book a code opens: {"slug":"frankenstein"} or 404
//   PUT  /put/<r2 key>                   farm     upload; needs  Authorization: Bearer <UPLOAD_SECRET>
//   POST /checkout   {slug,title,cover,back}  public   starts a Stripe Checkout for the book's eBook (PDF + EPUB), answers {"url": "<stripe page>"}
//   POST /signin     {email}                  public   emails a "Find my books" sign-in link (answers ok whether or not they bought anything)
//   GET  /library?s=SESSION                   public   with a signed session from the link: {"email","s","books":[{"slug"}]}
//   GET  /claim?cs=<checkout session id>      public   right after paying: checks the purchase with Stripe, answers like /library (signs this device in)
//   GET  /ebook/<slug>.<pdf|epub>?s=SESSION&n=<File-Name>   owner   the bought file, from the private bucket (R2 key ebooks/<slug>.<ext>)
//   POST /ebooks/import?slug=&path=&sha=      public   copies one PDF/EPUB from the repo at that commit into R2 (used by the "Move eBooks" workflow)
//
// Settings on the Worker (Settings > Variables and Secrets):
//   Binding  MEDIA          R2 bucket  bab-media
//   Secret   UPLOAD_SECRET  long random text; the farm computers use it to upload
//   Secret   TOKENS         optional, JSON like {"dracula":["EXTRACODE"]}: extra codes on top of the ones read from the repo (see below)
//   Secret   STRIPE_KEY     Stripe restricted key (rk_live_...) with Checkout Sessions: Write. Needed for /checkout, /signin and /library.
//   Secret   RESEND_KEY     Resend API key (re_...), sends the "Find my books" sign-in email. (Or a send_email binding named EMAIL, Cloudflare Email Service.)
//   Variable MAIL_FROM      optional, the sender, default  Boring Ass Books <books@boringassbooks.com>  (its domain must be verified in Resend)
//   Secret   SIGN_SECRET    optional, signs sign-in links; STRIPE_KEY is used when it is not set
// Uploads over 100 MB are refused by Cloudflare's free plan; one chapter is at most about 40 minutes (30 MB).

const CORS = {
  'access-control-allow-origin': '*',
  'access-control-allow-methods': 'GET, HEAD, PUT, POST, OPTIONS',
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
let cache = { at: 0, map: null, buyers: {} };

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
  if (Object.keys(map).length) cache = { at: Date.now(), map, buyers: buyers || {} };  // keep the last good list if GitHub is unreachable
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

// ---------------------------------------------------------------------------------------------
// eBook store: Stripe Checkout + "Find my books" (passwordless email sign-in).
// Purchases are found in Stripe itself (Checkout Sessions whose metadata has the book's slug; the older
// per-book Payment Links copy their slug metadata onto each session too), so there is no database.
// An index from buyer email (lowercased) to slugs is kept in R2 under buyers/ and topped up from Stripe on
// every sign-in, because Stripe's own email filter is case-sensitive.
// The same email sign-in is meant to become the member login later (subscriptions, bundles).
const SITE = 'https://boringassbooks.com';
const EBOOK_CENTS = 199;

function form(obj, prefix = '', out = []) {
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null) continue;
    const key = prefix ? `${prefix}[${k}]` : k;
    if (typeof v === 'object') form(v, key, out); else out.push([key, String(v)]);
  }
  return out;
}

async function stripe(env, method, path, params) {
  const q = params ? new URLSearchParams(form(params)).toString() : '';
  const r = await fetch(`https://api.stripe.com/v1/${path}${method === 'GET' && q ? '?' + q : ''}`, {
    method,
    headers: { authorization: `Bearer ${env.STRIPE_KEY}`, 'content-type': 'application/x-www-form-urlencoded' },
    body: method === 'GET' ? undefined : q,
  });
  const j = await r.json();
  if (!r.ok) throw new Error((j.error && j.error.message) || 'Stripe error');
  return j;
}

const b64u = (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const unb64u = (s) => decodeURIComponent(escape(atob(s.replace(/-/g, '+').replace(/_/g, '/'))));
async function hmac(env, text) {
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(env.SIGN_SECRET || env.STRIPE_KEY), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  return b64u(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(text)));
}
// A signed "email|expires|kind" string. kind l = the emailed link (1 day), s = a device session (1 year).
async function sign(env, email, kind, days) {
  const body = btoa(unescape(encodeURIComponent(`${email}|${Date.now() + days * 864e5}|${kind}`))).replace(/=+$/, '');
  return `${body}.${await hmac(env, body)}`;
}
async function verify(env, tok) {
  const [body, sig] = String(tok || '').split('.');
  if (!body || !sig || sig !== (await hmac(env, body))) return null;
  const [email, exp, kind] = unb64u(body).split('|');
  return Date.now() < +exp ? { email, kind } : null;
}

const cleanEmail = (e) => { e = String(e || '').trim().toLowerCase(); return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e) && e.length < 200 ? e : null; };
async function sha(text) { return b64u(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))).slice(0, 32); }

// Bring the email -> books index in R2 up to date with every completed Checkout Session since the last sync.
async function syncBuyers(env) {
  const state = (await (await env.MEDIA.get('buyers/_sync.json'))?.json().catch(() => null)) || {};
  const found = {};  // email -> Set of slugs
  let newest = null, after = null, guard = 0;
  // Stripe lists newest first; walk back until the newest session seen at the last sync.
  outer: while (guard++ < 50) {
    const page = await stripe(env, 'GET', 'checkout/sessions', { limit: 100, status: 'complete', starting_after: after || undefined });
    for (const s of page.data) {
      if (s.id === state.newest) break outer;
      if (!newest) newest = s.id;
      const email = cleanEmail(s.customer_details && s.customer_details.email);
      const slug = s.metadata && s.metadata.slug;
      if (email && slug && s.payment_status !== 'unpaid') (found[email] = found[email] || new Set()).add(slug);
    }
    if (!page.has_more || !page.data.length) break;
    after = page.data[page.data.length - 1].id;
  }
  for (const [email, slugs] of Object.entries(found)) {
    const key = `buyers/${await sha(email)}.json`;
    const had = (await (await env.MEDIA.get(key))?.json().catch(() => null)) || { books: [] };
    const books = [...new Set([...had.books, ...slugs])];
    await env.MEDIA.put(key, JSON.stringify({ books }), { httpMetadata: { contentType: 'application/json' } });
  }
  if (newest) await env.MEDIA.put('buyers/_sync.json', JSON.stringify({ newest, at: new Date().toISOString() }), { httpMetadata: { contentType: 'application/json' } });
}

async function booksFor(env, email) {
  const r = await env.MEDIA.get(`buyers/${await sha(email)}.json`);
  return r ? ((await r.json().catch(() => null)) || { books: [] }).books : [];
}

async function sendMail(env, to, subject, text, html) {
  const from = env.MAIL_FROM || 'Boring Ass Books <books@boringassbooks.com>';
  if (env.EMAIL && env.EMAIL.send) { await env.EMAIL.send({ to, from, subject, text, html }); return; }
  if (!env.RESEND_KEY) throw new Error('No email sender set up on the Worker (RESEND_KEY).');
  const r = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: { authorization: `Bearer ${env.RESEND_KEY}`, 'content-type': 'application/json' },
    body: JSON.stringify({ from, to: [to], subject, text, html }),
  });
  if (!r.ok) throw new Error('Email failed: ' + (await r.text()).slice(0, 200));
}

async function readJson(req) { try { return await req.json(); } catch (e) { return {}; } }

async function checkout(env, req) {
  const b = await readJson(req);
  const slug = String(b.slug || '');
  await tokens(env);
  const token = (cache.buyers || {})[slug];
  if (!/^[a-z0-9-]+$/.test(slug) || !token) return json({ error: 'Unknown book' }, 404);
  const title = String(b.title || slug).replace(/[\u0000-\u001f<>]/g, '').slice(0, 120);
  const cover = /^books\/[a-z0-9-]+\/[A-Za-z0-9._-]+\.(jpg|jpeg|png|webp)$/.test(b.cover || '') ? `${SITE}/${b.cover}` : undefined;
  const back = typeof b.back === 'string' && b.back.startsWith(SITE + '/') ? b.back : SITE + '/';
  const dl = `${SITE}/mybooks/`;
  const s = await stripe(env, 'POST', 'checkout/sessions', {
    mode: 'payment',
    line_items: [{ quantity: 1, price_data: { currency: 'usd', unit_amount: EBOOK_CENTS, tax_behavior: 'exclusive',
      product_data: { name: `${title} (eBook: printable PDF + EPUB)`, tax_code: 'txcd_10302000', images: cover ? [cover] : undefined, metadata: { kind: 'ebook', slug } } } }],
    metadata: { kind: 'ebook', slug },
    automatic_tax: { enabled: true },
    customer_creation: 'if_required',
    invoice_creation: { enabled: true, invoice_data: {
      description: `${title}, eBook (printable PDF + EPUB)`,
      footer: `Read or download your books any time at ${dl} (type the email you used to buy).`,
      custom_fields: [{ name: 'Download', value: dl.replace('https://', '') }] } },
    success_url: `${dl}?cs={CHECKOUT_SESSION_ID}`,
    cancel_url: back,
  });
  return json({ url: s.url });
}

async function signin(env, req) {
  const b = await readJson(req);
  const email = cleanEmail(b.email);
  if (!email) return json({ error: 'That email address doesn’t look right.' }, 400);
  const link = `${SITE}/mybooks/#k=${await sign(env, email, 'l', 1)}`;
  const text = `Here is your link to your Boring Ass Books library:\n\n${link}\n\nIt works for 24 hours. If you didn't ask for this, you can ignore this email.`;
  const html = `<div style="font:16px/1.5 Georgia,serif;color:#222;max-width:480px"><p>Here is your link to your Boring Ass Books library.</p>
<p><a href="${link}" style="display:inline-block;padding:12px 20px;border-radius:10px;background:#e6c98a;color:#0a0f26;font-weight:bold;text-decoration:none">Open my books</a></p>
<p style="color:#777;font-size:13px">The button works for 24 hours. If you didn't ask for this, you can ignore this email.</p></div>`;
  await sendMail(env, email, 'Your Boring Ass Books library', text, html);
  return json({ ok: true });
}

async function library(env, url) {
  const who = await verify(env, url.searchParams.get('s'));
  if (!who) return json({ error: 'This sign-in link has run out. Ask for a new one.' }, 401);
  try { await syncBuyers(env); } catch (e) {}
  await tokens(env);
  // Swap a one-day emailed link for a one-year session kept on this device.
  const s = who.kind === 's' ? url.searchParams.get('s') : await sign(env, who.email, 's', 365);
  return json({ email: who.email, s, books: (await booksFor(env, who.email)).map((slug) => ({ slug })) });
}

async function addBook(env, email, slug) {
  const key = `buyers/${await sha(email)}.json`;
  const had = (await (await env.MEDIA.get(key))?.json().catch(() => null)) || { books: [] };
  if (!had.books.includes(slug)) {
    had.books.push(slug);
    await env.MEDIA.put(key, JSON.stringify({ books: had.books }), { httpMetadata: { contentType: 'application/json' } });
  }
}

// Right after Stripe Checkout: check the session, record the book, sign this device in for a year.
async function claim(env, url) {
  const cs = String(url.searchParams.get('cs') || '');
  if (!/^cs_(live|test)_[A-Za-z0-9]+$/.test(cs)) return json({ error: 'Unknown purchase' }, 400);
  const ses = await stripe(env, 'GET', `checkout/sessions/${cs}`);
  const email = cleanEmail(ses.customer_details && ses.customer_details.email);
  const slug = ses.metadata && ses.metadata.slug;
  if (ses.status !== 'complete' || ses.payment_status === 'unpaid' || !email || !slug) return json({ error: 'That purchase isn\u2019t finished yet.' }, 402);
  await addBook(env, email, slug);
  const s = await sign(env, email, 's', 365);
  return json({ email, s, bought: slug, books: (await booksFor(env, email)).map((x) => ({ slug: x })) });
}

// A bought PDF or EPUB, streamed from the private bucket.
async function ebook(env, req, url, slug, ext) {
  const who = await verify(env, url.searchParams.get('s'));
  if (!who) return json({ error: 'Please sign in again at boringassbooks.com/mybooks' }, 401);
  let owned = await booksFor(env, who.email);
  if (!owned.includes(slug)) { try { await syncBuyers(env); } catch (e) {} owned = await booksFor(env, who.email); }
  if (!owned.includes(slug)) return json({ error: 'This email hasn\u2019t bought that book.' }, 403);
  const obj = await env.MEDIA.get(`ebooks/${slug}.${ext}`);
  if (!obj) return json({ error: 'File not found. Please try again later.' }, 404);
  const name = (String(url.searchParams.get('n') || slug).replace(/[^A-Za-z0-9-]/g, '') || slug) + '.' + ext;
  const h = new Headers(CORS);
  h.set('content-type', ext === 'pdf' ? 'application/pdf' : 'application/epub+zip');
  h.set('content-length', String(obj.size));
  h.set('cache-control', 'private, no-store');
  h.set('content-disposition', `attachment; filename="${name}"`);
  return new Response(req.method === 'HEAD' ? null : obj.body, { headers: h });
}

// Copy one eBook file from the repo (at a given commit) into the private bucket. Only repo files can be copied,
// so this needs no secret. The "Move eBooks to private storage" workflow calls it, then deletes the repo copy.
async function importEbook(env, url) {
  const slug = String(url.searchParams.get('slug') || ''), path = String(url.searchParams.get('path') || ''), sha = String(url.searchParams.get('sha') || '');
  const m = path.match(/^(?:get\/[0-9a-f]{16}|books\/([a-z0-9-]+))\/[A-Za-z0-9-]+\.(pdf|epub)$/);
  await tokens(env);
  if (!m || !/^[0-9a-f]{40}$/.test(sha) || !(cache.buyers || {})[slug] || (m[1] && m[1] !== slug)) return json({ error: 'bad request' }, 400);
  if (path.startsWith('get/') && path.split('/')[1] !== cache.buyers[slug]) return json({ error: 'path is not this book' }, 400);
  const r = await fetch(`https://raw.githubusercontent.com/KevinKolb/boring-ass-books/${sha}/${path}`);
  if (!r.ok) return json({ error: `GitHub answered ${r.status}` }, 502);
  const buf = await r.arrayBuffer(), head = new Uint8Array(buf.slice(0, 4));
  const ok = m[2] === 'pdf' ? String.fromCharCode(...head) === '%PDF' : head[0] === 0x50 && head[1] === 0x4b;
  if (!ok || buf.byteLength < 10000) return json({ error: 'not a real book file' }, 422);
  await env.MEDIA.put(`ebooks/${slug}.${m[2]}`, buf, { httpMetadata: { contentType: m[2] === 'pdf' ? 'application/pdf' : 'application/epub+zip' } });
  return json({ ok: true, key: `ebooks/${slug}.${m[2]}`, size: buf.byteLength });
}

// Free for now (2026-12-04): anyone can stream full chapters without a code. Downloads (?dl=1) still need one. Set false to require codes again.
const FREE_STREAMING = true;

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

    if (req.method === 'POST' && path === '/ebooks/import') return importEbook(env, url);

    if (req.method === 'POST' && (path === '/checkout' || path === '/signin')) {
      if (!env.STRIPE_KEY) return json({ error: 'The store isn\u2019t switched on yet.' }, 503);
      try { return path === '/checkout' ? await checkout(env, req) : await signin(env, req); }
      catch (e) { return json({ error: String(e.message || e) }, 502); }
    }

    if (req.method !== 'GET' && req.method !== 'HEAD') return json({ error: 'method not allowed' }, 405);

    if (path === '/library') {
      if (!env.STRIPE_KEY) return json({ error: 'The store isn\u2019t switched on yet.' }, 503);
      try { return await library(env, url); } catch (e) { return json({ error: String(e.message || e) }, 502); }
    }
    if (path === '/claim') {
      if (!env.STRIPE_KEY) return json({ error: 'The store isn\u2019t switched on yet.' }, 503);
      try { return await claim(env, url); } catch (e) { return json({ error: String(e.message || e) }, 502); }
    }
    let e = path.match(/^\/ebook\/([a-z0-9-]+)\.(pdf|epub)$/);
    if (e) {
      if (!env.STRIPE_KEY) return json({ error: 'The store isn\u2019t switched on yet.' }, 503);
      return ebook(env, req, url, e[1], e[2]);
    }

    if (path === '/unlock') {
      const slug = await bookFor(env, url.searchParams.get('c'));
      return slug ? json({ slug }) : json({ error: 'no book for that code' }, 404);
    }

    let m = path.match(/^\/sample\/([a-z0-9-]+)\.mp3$/);
    if (m) return serve(env, req, `samples/${m[1]}.mp3`, 'public, max-age=3600', false);

    m = path.match(/^\/audio\/([a-z0-9-]+)\/([0-9]{3})\.mp3$/);
    if (m) {
      const dl = url.searchParams.get('dl') === '1';
      if ((!FREE_STREAMING || dl) && !(await allowed(env, m[1], url.searchParams.get('t')))) return json({ error: 'The full audiobook needs the code from your book.' }, 403);
      return serve(env, req, `audio/${m[1]}/${m[2]}.mp3`, 'private, no-store', dl);
    }

    return json({ error: 'not found' }, 404);
  },
};
