// Boring Ass Books media gate (Cloudflare Worker, bound to the private R2 bucket "bab-media").
//
//   GET  /sample/<slug>.mp3              public   the free 5-minute sample          (R2 key samples/<slug>.mp3)
//   GET  /audio/<slug>/<NNN>.mp3?t=CODE  code     the full chapter; CODE is the book's bedtime code (printed in the book) or its /get/<token>/ code  (R2 key audio/<slug>/<NNN>.mp3)
//                                                 add &dl=1 to download it instead of streaming
//   GET  /unlock?c=CODE                  public   which book a code opens: {"slug":"frankenstein"} or 404
//   GET  /alexa/<slug>/<NNN>.mp3         public   the chapter with the book's background sound mixed in, for Alexa (R2 key alexa/<slug>/<NNN>.mp3,
//                                                 made by tools/make_alexa_audio.py; Alexa plays one stream at a time, so the sound is baked in)
//   GET  /podcast/<slug>/<NNN>.mp3       public   a podcast episode: the host's intro + the chapter + the host's outro, joined on the fly
//                                                 (clips from the repo's podcast/host/, see tools/podcast_host.py; feed: tools/make_podcast.py)
//   POST /alexa                          Alexa    the "Boring Books" Alexa skill's endpoint (see the Alexa section at the end of this file)
//   PUT  /put/<r2 key>                   farm     upload; needs  Authorization: Bearer <UPLOAD_SECRET>
//   /members/...                         membership (join, sign in, status, billing); see the Membership section below
//   POST /newsletter  {email}            site     newsletter sign-up: emails a confirm link; see the Newsletter section below
//   GET/POST /newsletter/confirm?k=      public   the page behind that link; its button puts the address on the list
//   GET  /newsletter/list                admin    subscribers for admin/newsletter.html; needs  Authorization: Bearer <Kevin's GitHub key>
//   POST /play?b=<slug>&e=start|10m|30m  site     counts a listen (the site player sends it); see the Play counter section below
//   GET  /plays?days=30                  public   play counts per day and per book, for admin/stats.html
//   POST /poll/vote {p, a, v}            site     a newsletter poll vote from boringassbooks.com/poll/; see the Polls section below
//   GET  /poll/results?p=<id>            public   vote counts for one poll
//
// Settings on the Worker (Settings > Variables and Secrets):
//   Binding  MEDIA          R2 bucket  bab-media
//   Secret   UPLOAD_SECRET  long random text; the farm computers use it to upload
//   Secret   TOKENS         optional, JSON like {"dracula":["EXTRACODE"]}: extra codes on top of the ones read from the repo (see below)
//   Variable ALEXA_SKILL_ID optional, the skill's ID (amzn1.ask.skill....): when set, requests from any other skill are refused
//   Secret   STRIPE_KEY     Stripe restricted key (rk_live_...) for memberships: Checkout Sessions write, Customers read,
//                           Subscriptions read, Customer portal write. Without it the /members/ calls answer 503 and nothing else changes.
//   Secret   RESEND_KEY     Resend API key (re_...), sends the sign-in email. Variable MAIL_FROM overrides the sender.
//   Variable TURNSTILE_SITEKEY and Secret TURNSTILE_SECRET  the bot check on the sign-up forms (Cloudflare > Turnstile). The check is
//                           on only while both are set; remove either one to switch it off.
//   Secret   SIGN_SECRET    long random text that signs sign-in links (STRIPE_KEY is used if missing)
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

// ---------------------------------------------------------------------------------------------
// Shared helpers: Stripe calls, signed email sign-in tokens, email sending.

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
// kinds: which kinds this caller accepts, so a newsletter link (n, 7 days) can never be used to sign in.
async function verify(env, tok, kinds = ['l', 's']) {
  const [body, sig] = String(tok || '').split('.');
  if (!body || !sig || sig !== (await hmac(env, body))) return null;
  const [email, exp, kind] = unb64u(body).split('|');
  return Date.now() < +exp && kinds.includes(kind) ? { email, kind } : null;
}

const cleanEmail = (e) => { e = String(e || '').trim().toLowerCase(); return /^[^\s@|<>"(),:;\\]+@[a-z0-9.-]+\.[a-z0-9-]{2,}$/.test(e) && e.length < 200 ? e : null; };
async function sha(text) { return b64u(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))).slice(0, 32); }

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

// Limits on emails that a stranger can make us send to any address (newsletter confirm, member sign-up and sign-in),
// added 2026-12-27 after bots fed a list of other people's addresses into the newsletter box.
// Each try is one empty R2 object under limits/<UTC day>/, so tries never race; earlier days are cleared as we go.
const LIMIT_IP = 5, LIMIT_EMAIL = 2, LIMIT_ALL = 60;   // emails a day: per visitor, per address, and altogether
async function overLimit(env, req, email) {
  const day = new Date().toISOString().slice(0, 10);
  let ip = req.headers.get('cf-connecting-ip') || 'none';
  if (ip.includes(':')) ip = ip.split(':').slice(0, 4).join(':');   // one IPv6 home or phone owns a whole /64
  const hit = async (name, max) => {
    const prefix = `limits/${day}/${name}/`;
    await env.MEDIA.put(prefix + crypto.randomUUID(), '');
    return (await env.MEDIA.list({ prefix, limit: max + 1 })).objects.length > max;
  };
  if (await hit('ip-' + (await sha(day + '|ip|' + ip)), LIMIT_IP)) return true;
  if (await hit('to-' + (await sha(day + '|to|' + email)), LIMIT_EMAIL)) return true;
  if (await hit('all', LIMIT_ALL)) return true;
  const old = (await env.MEDIA.list({ prefix: 'limits/', limit: 200 })).objects.map((o) => o.key).filter((k) => k.slice(7, 17) < day);
  if (old.length) await env.MEDIA.delete(old);
  return false;
}
// Bot check (Cloudflare Turnstile, 2026-12-28), done before the limits so bots can't use up the day's emails.
// Off until both settings exist. If Cloudflare can't answer, or our secret is wrong, people are let through (the limits
// above still hold) and the problem shows at GET /newsletter, so a setup mistake never shuts real readers out.
const botKey = (env) => (String(env.TURNSTILE_SECRET || '').trim() && String(env.TURNSTILE_SITEKEY || '').trim()) || null;
async function looksLikeBot(env, req, b) {
  if (!botKey(env)) return false;
  const response = String(b.turnstile || '');
  if (!response || response.length > 2048) return true;
  let j;
  try {
    const r = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST', headers: { 'content-type': 'application/json' }, signal: AbortSignal.timeout(8000),
      body: JSON.stringify({ secret: String(env.TURNSTILE_SECRET).trim(), response, remoteip: req.headers.get('cf-connecting-ip') || undefined }),
    });
    j = await r.json();
  } catch (e) { j = { 'error-codes': ['internal-error'] }; }
  if (j.success) return false;
  const ours = (j['error-codes'] || []).filter((c) => ['internal-error', 'missing-input-secret', 'invalid-input-secret'].includes(c));
  if (!ours.length) return true;
  await nlError(env, 'bot check: ' + ours.join(', '));
  return false;
}
const botNo = () => json({ error: 'The bot check didn\u2019t go through. Please reload this page and try again.' }, 400);
const tooMany = () => json({ error: 'Too many tries for today. Please try again tomorrow.' }, 429);

async function readJson(req) { try { return await req.json(); } catch (e) { return {}; } }


// ---------------------------------------------------------------------------------------------
// Membership: one subscription for the whole library (built 2026-12-12, not on the site yet).
// Members sign in with their email (no password): a signed session token comes back, and every member
// call takes it as ?s=TOKEN or as "Authorization: Bearer TOKEN", so a phone app can use the same calls later.
// Membership is looked up in Stripe (the customer's subscriptions) and remembered in R2 under members/
// for a few hours, so there is no database. Prices are found by their lookup keys, so the same code works in any Stripe account (sandbox or live).
//
//   POST /members/register {email, newsletter:true|false}  becomes a member (no charge): emails a link that finishes sign-up;
//                                                          the newsletter choice is applied when that link is opened
//   POST /members/newsletter (token) {on:true|false}       turn the newsletter on or off for the signed-in member
//   POST /members/join     {plan:"month"|"year", email?}  starts Stripe Checkout for a paid supporter membership, answers {"url"}
//   GET  /members/welcome?cs=<checkout session id>         right after paying: answers like /members/me and signs this device in
//   POST /members/signin   {email}                        emails a sign-in link to boringassbooks.com/members/ (answers ok either way)
//   GET  /members/me       (token)                         {"email","s","member":true,"newsletter","supporter","plan","renews","ends","support"}
// 2026-12-17 (Kevin): everyone can become a member by email; everything stays open. Paying (supporter) is optional and only
// offered once STRIPE_KEY is set ("support": true). Members are kept in R2 under accounts/<hash>.json.
//   POST /members/billing  (token)                         Stripe's own billing page (change card, switch plan, cancel), answers {"url"}
const LOOKUP = { month: 'bab_member_month', year: 'bab_member_year' };
let priceCache = { at: 0, ids: null };
// {month: price id, year: price id} for whichever Stripe account STRIPE_KEY belongs to; kept for an hour.
async function prices(env) {
  if (priceCache.ids && Date.now() - priceCache.at < 36e5) return priceCache.ids;
  const list = await stripe(env, 'GET', 'prices', { lookup_keys: Object.values(LOOKUP), active: true, limit: 10 });
  const ids = {};
  for (const [plan, key] of Object.entries(LOOKUP)) { const p = list.data.find((x) => x.lookup_key === key); if (p) ids[plan] = p.id; }
  if (!ids.month || !ids.year) throw new Error('Membership prices are missing in Stripe (lookup keys bab_member_month, bab_member_year).');
  priceCache = { at: Date.now(), ids };
  return ids;
}
const MEMBER_PAGE = 'https://boringassbooks.com/members/';
const LIVE = ['active', 'trialing', 'past_due'];
// When true, MP3 downloads (?dl=1) also open for members (with their token as &s=). Only matters once FREE_DOWNLOADS is false.
const MEMBERS_DOWNLOAD = true;

const memberKey = async (email) => `members/${await sha(email)}.json`;
async function memberRecord(env, email) {
  const r = await env.MEDIA.get(await memberKey(email));
  return r ? (await r.json().catch(() => null)) : null;
}
async function saveMember(env, email, rec) {
  await env.MEDIA.put(await memberKey(email), JSON.stringify({ ...rec, checked: Date.now() }), { httpMetadata: { contentType: 'application/json' } });
}
function fromSub(sub) {
  if (!sub) return { member: false };
  const item = sub.items && sub.items.data && sub.items.data[0];
  const interval = item && item.price && item.price.recurring && item.price.recurring.interval;
  const end = (item && item.current_period_end) || sub.current_period_end;
  return { member: LIVE.includes(sub.status), status: sub.status, sub: sub.id, plan: interval || null,
    until: end ? end * 1000 : null, cancels: !!sub.cancel_at_period_end };
}
// Ask Stripe about this email's membership. Customers are found by the id saved at checkout, or by email.
async function refreshMember(env, email, rec) {
  let customers = rec && rec.customer ? [rec.customer] : [];
  if (!customers.length) {
    const found = await stripe(env, 'GET', 'customers', { email, limit: 10 });
    customers = found.data.map((c) => c.id);
  }
  const ours = Object.values(await prices(env));
  let best = null;
  for (const customer of customers) {
    const subs = await stripe(env, 'GET', 'subscriptions', { customer, status: 'all', limit: 20 });
    for (const s of subs.data) {
      if (!s.items.data.some((i) => i.price && ours.includes(i.price.id))) continue;
      if (!best || (LIVE.includes(s.status) && !LIVE.includes(best.s.status)) || (LIVE.includes(s.status) === LIVE.includes(best.s.status) && s.created > best.s.created)) best = { s, customer };
    }
  }
  const out = { customer: best ? best.customer : customers[0] || null, ...fromSub(best && best.s) };
  await saveMember(env, email, out);
  return out;
}
// Cached for 6 hours while a member, 10 minutes while not (so a new member shows up quickly).
async function memberStatus(env, email, fresh) {
  if (!env.STRIPE_KEY) return { member: false };
  const rec = await memberRecord(env, email);
  const age = rec ? Date.now() - (rec.checked || 0) : Infinity;
  const stillGood = rec && rec.member && (!rec.until || rec.until > Date.now());
  if (!fresh && rec && age < (stillGood ? 6 * 36e5 : 6e5)) return rec;
  try { return await refreshMember(env, email, rec); } catch (e) { return rec || { member: false }; }
}
function sessionToken(req, url) {
  const a = req.headers.get('authorization') || '';
  return a.startsWith('Bearer ') ? a.slice(7) : url.searchParams.get('s');
}
async function isMember(env, req, url) {
  const who = await verify(env, sessionToken(req, url));
  return !!who && who.kind !== 'l' && (await memberStatus(env, who.email)).member;
}
const publicStatus = (env, email, s, st, acct) => ({ email, s, member: true, newsletter: !!(acct && acct.newsletter),
  supporter: !!st.member, support: !!env.STRIPE_KEY, plan: st.plan || null,
  renews: st.member && !st.cancels && st.until ? new Date(st.until).toISOString() : null,
  ends: st.member && st.cancels && st.until ? new Date(st.until).toISOString() : null });

async function join(env, req) {
  const b = await readJson(req);
  if (!LOOKUP[b.plan]) return json({ error: 'Pick monthly or yearly.' }, 400);
  const email = b.email ? cleanEmail(b.email) : null;
  if (email && (await memberStatus(env, email, true)).member) return json({ error: 'That email is already a member. Sign in instead.', member: true }, 409);
  const price = (await prices(env))[b.plan];
  const rec = email ? await memberRecord(env, email) : null;
  const params = {
    mode: 'subscription',
    line_items: [{ price, quantity: 1 }],
    customer: rec && rec.customer ? rec.customer : undefined,
    customer_email: rec && rec.customer ? undefined : email || undefined,
    automatic_tax: { enabled: true },
    allow_promotion_codes: true,
    metadata: { kind: 'membership', plan: b.plan },
    subscription_data: { metadata: { kind: 'membership' }, billing_mode: { type: 'flexible' } },
    success_url: `${MEMBER_PAGE}?cs={CHECKOUT_SESSION_ID}`,
    cancel_url: MEMBER_PAGE,
  };
  let s;
  try { s = await stripe(env, 'POST', 'checkout/sessions', params); }
  catch (e) {
    // Stripe Tax not set up on this account (e.g. a fresh sandbox): take the payment without automatic tax.
    if (!/tax/i.test(e.message)) throw e;
    delete params.automatic_tax;
    s = await stripe(env, 'POST', 'checkout/sessions', params);
  }
  return json({ url: s.url });
}
async function welcome(env, url) {
  const cs = String(url.searchParams.get('cs') || '');
  if (!/^cs_(live|test)_[A-Za-z0-9]+$/.test(cs)) return json({ error: 'Unknown checkout' }, 400);
  const ses = await stripe(env, 'GET', `checkout/sessions/${cs}`, { expand: ['subscription'] });
  const email = cleanEmail(ses.customer_details && ses.customer_details.email);
  if (ses.mode !== 'subscription' || ses.status !== 'complete' || !email) return json({ error: 'That checkout isn’t finished yet.' }, 402);
  const st = { customer: ses.customer, ...fromSub(ses.subscription) };
  await saveMember(env, email, st);
  const acct = await saveAccount(env, email, (a) => { a.supporter = true; });
  return json(publicStatus(env, email, await sign(env, email, 's', 365), st, acct));
}
const accountKey = async (email) => `accounts/${await sha('acct|' + email)}.json`;
async function getAccount(env, email) {
  const o = await env.MEDIA.get(await accountKey(email));
  return o ? (await o.json().catch(() => null)) : null;
}
// Read, change and save a member's record (created on first use).
async function saveAccount(env, email, change) {
  const a = (await getAccount(env, email)) || { email, joined: new Date().toISOString() };
  if (change) change(a);
  await env.MEDIA.put(await accountKey(email), JSON.stringify(a), { httpMetadata: { contentType: 'application/json' } });
  return a;
}
async function sendLink(env, email, welcome) {
  const link = `${MEMBER_PAGE}#k=${await sign(env, email, 'l', 1)}`;
  const lead = welcome ? 'Welcome to Boring Ass Books. Tap the button to finish becoming a member.' : 'Here is your link to sign in to Boring Ass Books.';
  const btn = welcome ? 'Finish signing up' : 'Sign me in';
  const text = `${lead}\n\n${link}\n\nIt works for 24 hours. If you didn't ask for this, you can ignore this email.`;
  const html = `<div style="font:16px/1.5 Georgia,serif;color:#222;max-width:480px"><p>${lead}</p>
<p><a href="${link}" style="display:inline-block;padding:12px 20px;border-radius:10px;background:#e6c98a;color:#0a0f26;font-weight:bold;text-decoration:none">${btn}</a></p>
<p style="color:#777;font-size:13px">The button works for 24 hours. If you didn't ask for this, you can ignore this email.</p></div>`;
  await sendMail(env, email, welcome ? 'Welcome to Boring Ass Books' : 'Sign in to Boring Ass Books', text, html);
}
async function register(env, req) {
  const b = await readJson(req);
  if (b.website) return json({ ok: true });            // hidden field only bots fill in
  const email = cleanEmail(b.email);
  if (!email) return json({ error: 'That email address doesn\u2019t look right.' }, 400);
  if (await looksLikeBot(env, req, b)) return botNo();
  if (await overLimit(env, req, email)) return tooMany();
  const had = await getAccount(env, email);
  await saveAccount(env, email, (a) => { a.wantsNewsletter = !!b.newsletter; if (!a.from) a.from = String(b.from || '').slice(0, 60); });
  await sendLink(env, email, !(had && had.confirmed));
  return json({ ok: true });
}
async function setNewsletter(env, email, on, from) {
  if (on) await addToNewsletter(env, email, from || 'members');
  else await removeFromNewsletter(env, email);
  return saveAccount(env, email, (a) => { a.newsletter = !!on; delete a.wantsNewsletter; });
}
async function newsletterToggle(env, req, url) {
  const who = await verify(env, sessionToken(req, url));
  if (!who || who.kind === 'l') return json({ error: 'Please sign in again.' }, 401);
  const b = await readJson(req);
  const acct = await setNewsletter(env, who.email, !!b.on);
  return json({ ok: true, newsletter: !!acct.newsletter });
}
async function memberSignin(env, req) {
  const b = await readJson(req);
  const email = cleanEmail(b.email);
  if (!email) return json({ error: 'That email address doesn\u2019t look right.' }, 400);
  if (await looksLikeBot(env, req, b)) return botNo();
  if (await overLimit(env, req, email)) return tooMany();
  const had = await getAccount(env, email);
  await sendLink(env, email, !(had && had.confirmed));
  return json({ ok: true });
}
async function me(env, req, url) {
  const tok = sessionToken(req, url);
  const who = await verify(env, tok);
  if (!who) return json({ error: 'This sign-in has run out. Ask for a new link.' }, 401);
  // Swap a one-day emailed link for a one-year session kept on this device (or in the app).
  const s = who.kind === 's' ? tok : await sign(env, who.email, 's', 365);
  let acct = await getAccount(env, who.email);
  if (who.kind === 'l') {                              // an emailed link was opened: the address is real, so finish sign-up
    acct = await saveAccount(env, who.email, (a) => { if (!a.confirmed) a.confirmed = new Date().toISOString(); });
    if (acct.wantsNewsletter !== undefined) acct = await setNewsletter(env, who.email, acct.wantsNewsletter, acct.from);
  }
  const st = await memberStatus(env, who.email, who.kind === 'l' || url.searchParams.get('fresh') === '1');
  return json(publicStatus(env, who.email, s, st, acct));
}
async function billing(env, req, url) {
  const who = await verify(env, sessionToken(req, url));
  if (!who || who.kind === 'l') return json({ error: 'Please sign in again.' }, 401);
  const st = await memberStatus(env, who.email, true);
  if (!st.customer) return json({ error: 'No membership found for this email.' }, 404);
  const p = await stripe(env, 'POST', 'billing_portal/sessions', { customer: st.customer, return_url: MEMBER_PAGE });
  return json({ url: p.url });
}
async function membersRoute(env, req, url, path) {
  try {
    if (path === '/members/ping') return json({ ok: true, support: !!env.STRIPE_KEY, turnstile: botKey(env) });   // lets the site show member links only once this Worker is live
    if (req.method === 'POST' && path === '/members/register') return await register(env, req);
    if (req.method === 'POST' && path === '/members/signin') return await memberSignin(env, req);
    if (req.method === 'GET' && path === '/members/me') return await me(env, req, url);
    if (req.method === 'POST' && path === '/members/newsletter') return await newsletterToggle(env, req, url);
    if (!env.STRIPE_KEY) return json({ error: 'Supporting with a payment isn’t switched on yet.' }, 503);
    if (req.method === 'POST' && path === '/members/join') return await join(env, req);
    if (req.method === 'POST' && path === '/members/billing') return await billing(env, req, url);
    if (req.method === 'GET' && path === '/members/welcome') return await welcome(env, url);
  } catch (e) { return json({ error: String(e.message || e) }, 502); }
  return json({ error: 'not found' }, 404);
}

// ---------------------------------------------------------------------------------------------
// Newsletter (2026-12-13): the sign-up box at the bottom of the home page posts {email} here.
// Since 2026-12-27 nobody joins until they confirm: the box only sends an email with a signed link (nothing is stored),
// the link opens /newsletter/confirm, and the button there puts them on the list. It takes a button press because mail
// scanners open links by themselves. Records made this way have "confirmed"; older ones without it were never checked.
// Confirmed sign-ups are kept in R2 under newsletter/<hash>.json, and, when RESEND_KEY is set,
// added to Resend's Contacts, where the newsletter itself is written and sent as a Broadcast
// (Resend handles the unsubscribe link and keeps unsubscribed people off later sends).
// A short welcome email goes out on the first sign-up only.
async function newsletter(env, req) {
  if (!PLAY_ORIGINS.test(req.headers.get('origin') || '')) return json({ error: 'Please sign up at boringassbooks.com.' }, 403);
  const b = await readJson(req);
  if (b.website) return json({ ok: true });            // hidden field only bots fill in
  const email = cleanEmail(b.email);
  if (!email) return json({ error: 'That email doesn\u2019t look right.' }, 400);
  if (await looksLikeBot(env, req, b)) return botNo();
  if (await overLimit(env, req, email)) return tooMany();
  const from = String(b.from || '').slice(0, 60);
  const link = `${new URL(req.url).origin}/newsletter/confirm?k=${encodeURIComponent(await sign(env, email, 'n', 7))}&from=${encodeURIComponent(from)}`;
  const lead = 'Someone, hopefully you, asked to get The Nightcap, the Boring Ass Books newsletter, at this address.';
  const foot = 'The link works for 7 days. If this wasn\u2019t you, ignore this email and you won\u2019t be added.';
  await sendMail(env, email, 'Please confirm: The Nightcap', `${lead}\n\nTo confirm, open this link:\n${link}\n\n${foot}`,
    `<div style="font:16px/1.5 Georgia,serif;color:#222;max-width:480px"><p>${lead}</p>
<p><a href="${link.replace(/&/g, '&amp;')}" style="display:inline-block;padding:12px 20px;border-radius:10px;background:#e6c98a;color:#0a0f26;font-weight:bold;text-decoration:none">Yes, sign me up</a></p>
<p style="color:#777;font-size:13px">${foot}</p></div>`).catch(async (e) => { await nlError(env, 'confirm: ' + String(e.message || e).slice(0, 300)); throw e; });
  return json({ ok: true, confirm: true });
}
const nlPage = (title, body, status = 200) => new Response(`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>${title}</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0a0f26;color:#e9e4d6;font:18px/1.6 Georgia,serif;text-align:center}main{max-width:26em;padding:24px}h1{font-size:1.7rem;color:#e6c98a}button,.b{display:inline-block;font:bold 1rem Georgia,serif;padding:14px 24px;border:0;border-radius:10px;background:#e6c98a;color:#0a0f26;text-decoration:none;cursor:pointer}</style></head><body><main><h1>${title}</h1>${body}</main></body></html>`,
  { status, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store', 'referrer-policy': 'no-referrer', 'x-frame-options': 'DENY' } });
async function nlConfirm(env, req, url) {
  const who = await verify(env, url.searchParams.get('k'), ['n']).catch(() => null);
  if (!who) return nlPage('This link has run out', '<p>Please sign up again and we\u2019ll send you a new one.</p><p><a class="b" href="https://boringassbooks.com/#newsletter">Back to Boring Ass Books</a></p>', 410);
  if (req.method !== 'POST') return nlPage('One last tap', '<p>Confirm that you\u2019d like The Nightcap, a short, quiet email about once a week.</p><form method="post"><button>Yes, sign me up</button></form>');
  await addToNewsletter(env, who.email, url.searchParams.get('from'));
  return nlPage('You\u2019re on the list', '<p>You\u2019re in the Sleep Book Club too.</p><p><a class="b" href="https://boringassbooks.com/club/?from=nightcap">Open the Sleep Book Club</a></p>');
}
// Only for addresses their owner has confirmed (the newsletter link, or a member's own sign-in link).
async function addToNewsletter(env, email, from) {
  const key = 'newsletter/' + (await sha('nl|' + email)) + '.json';
  const old = await env.MEDIA.get(key);
  const rec = old ? await old.json().catch(() => ({})) : { email, at: new Date().toISOString(), from: String(from || '').slice(0, 60) };
  delete rec.unsubscribed;
  if (!rec.confirmed) rec.confirmed = new Date().toISOString();
  if (env.RESEND_KEY) {
    const r = await fetch('https://api.resend.com/contacts', {
      method: 'POST',
      headers: { authorization: `Bearer ${env.RESEND_KEY}`, 'content-type': 'application/json' },
      body: JSON.stringify({ email, unsubscribed: false }),
    });
    if (r.status === 409) await resendContact(env, email, false);   // already there (maybe unsubscribed): switch back on
    else if (!r.ok) await nlError(env, 'contact ' + r.status + ': ' + (await r.text()).slice(0, 300));
    if (!rec.welcomed) {                               // welcome once; retried on a later sign-up if it failed
      try {
        await sendMail(env, email, 'You\u2019re on the list',
          'Thanks for signing up for the Boring Ass Books newsletter.\n\nAbout once a week we\u2019ll send a short, quiet note: which books just got their audio, a sleepy passage to read before bed, and what\u2019s coming next.\n\nhttps://boringassbooks.com\n\nSleep well.',
          '<p>Thanks for signing up for the Boring Ass Books newsletter.</p><p>About once a week we\u2019ll send a short, quiet note: which books just got their audio, a sleepy passage to read before bed, and what\u2019s coming next.</p><p><a href="https://boringassbooks.com">boringassbooks.com</a></p><p>Sleep well.</p>');
        rec.welcomed = new Date().toISOString();
      } catch (e) { await nlError(env, 'welcome: ' + String(e.message || e).slice(0, 300)); }
    }
  }
  await env.MEDIA.put(key, JSON.stringify(rec), { httpMetadata: { contentType: 'application/json' } });
}
async function resendContact(env, email, unsubscribed) {
  const r = await fetch('https://api.resend.com/contacts/' + encodeURIComponent(email), {
    method: 'PATCH',
    headers: { authorization: `Bearer ${env.RESEND_KEY}`, 'content-type': 'application/json' },
    body: JSON.stringify({ unsubscribed }),
  });
  if (!r.ok && r.status !== 404) await nlError(env, 'contact update ' + r.status + ': ' + (await r.text()).slice(0, 300));
}
async function removeFromNewsletter(env, email) {
  const key = 'newsletter/' + (await sha('nl|' + email)) + '.json';
  const old = await env.MEDIA.get(key);
  if (old) {
    const rec = await old.json().catch(() => ({ email }));
    rec.unsubscribed = new Date().toISOString();
    await env.MEDIA.put(key, JSON.stringify(rec), { httpMetadata: { contentType: 'application/json' } });
  }
  if (env.RESEND_KEY) await resendContact(env, email, true);
}
// The last newsletter email problem, readable at GET /newsletter (no addresses or keys in it), so a failure is visible.
async function nlError(env, msg) {
  console.log('newsletter', msg);
  await env.MEDIA.put('newsletter-status/last-error.json', JSON.stringify({ at: new Date().toISOString(), error: msg }),
    { httpMetadata: { contentType: 'application/json' } });
}
// Admin list: the caller proves who they are with the same GitHub key the admin pages already keep (localStorage bab_gh).
// GitHub is asked whose key it is; only logins in ADMIN_LOGINS (default KevinKolb) get the list. Answers are cached 10 minutes.
const adminCache = new Map();
async function isAdmin(env, req) {
  const tok = (req.headers.get('authorization') || '').replace(/^Bearer\s+/i, '').trim();
  if (!tok) return false;
  const h = await sha('adm|' + tok), c = adminCache.get(h);
  if (c && Date.now() - c.at < 600000) return c.ok;
  let ok = false;
  try {
    const r = await fetch('https://api.github.com/user', { headers: { authorization: 'Bearer ' + tok, 'user-agent': 'bab-media-gate', accept: 'application/vnd.github+json' } });
    if (r.ok) { const u = await r.json(); ok = (env.ADMIN_LOGINS || 'KevinKolb').split(',').map((x) => x.trim().toLowerCase()).includes(String(u.login || '').toLowerCase()); }
  } catch (e) {}
  adminCache.set(h, { at: Date.now(), ok });
  return ok;
}
async function nlList(env, req) {
  if (!(await isAdmin(env, req))) return json({ error: 'That GitHub key isn’t allowed to see subscribers.' }, 403);
  const keys = [];
  let cursor;
  do {
    const l = await env.MEDIA.list({ prefix: 'newsletter/', cursor, limit: 1000 });
    for (const o of l.objects) keys.push(o.key);
    cursor = l.truncated ? l.cursor : null;
  } while (cursor && keys.length < 5000);
  const subs = [];
  for (let i = 0; i < keys.length; i += 50) {
    const part = await Promise.all(keys.slice(i, i + 50).map(async (k) => { const o = await env.MEDIA.get(k); return o ? o.json().catch(() => null) : null; }));
    for (const r of part) if (r && r.email) subs.push({ email: r.email, at: r.at || '', from: r.from || '', welcomed: r.welcomed || '', confirmed: r.confirmed || '', unsubscribed: r.unsubscribed || '' });
  }
  subs.sort((a, b) => (b.at > a.at ? 1 : -1));
  const st = await env.MEDIA.get('newsletter-status/last-error.json');
  return json({ ok: true, resend: !!env.RESEND_KEY, lastError: st ? await st.json().catch(() => null) : null, subscribers: subs });
}
async function nlStatus(env) {
  const o = await env.MEDIA.get('newsletter-status/last-error.json');
  return json({ ok: true, turnstile: botKey(env), resend: !!env.RESEND_KEY, cfEmailBinding: !!(env.EMAIL && env.EMAIL.send),
    from: env.MAIL_FROM || 'Boring Ass Books <books@boringassbooks.com>', lastError: o ? await o.json().catch(() => null) : null });
}

// ---------------------------------------------------------------------------------------------
// Play counter (2026-12-15, Kevin: "anybody using the website audio player?").
// The site player sends POST /play?b=<slug>&e=<event> once per book per page load for each event:
//   start = the book started playing, 10m / 30m = that many minutes actually listened.
// Each one is an empty R2 object  plays/<YYYY-MM-DD>/<slug>/<event>/<country>-<time>-<random>  (no cookies, no IPs kept),
// so there is no database. GET /plays adds them up; the answer is cached for 5 minutes.
const PLAY_EVENTS = ['start', '10m', '30m'];
const PLAY_ORIGINS = /^https:\/\/(www\.)?boringassbooks\.com$|^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/;
async function playPing(env, req, url) {
  const slug = url.searchParams.get('b') || '', ev = url.searchParams.get('e') || 'start';
  const origin = req.headers.get('origin') || '';
  if (!PLAY_ORIGINS.test(origin)) return json({ error: 'forbidden' }, 403);
  if (!/^[a-z0-9-]{1,100}$/.test(slug) || !PLAY_EVENTS.includes(ev)) return json({ error: 'bad play' }, 400);
  const cc = String((req.cf && req.cf.country) || 'XX').replace(/[^A-Z]/gi, '').slice(0, 2).toUpperCase() || 'XX';
  const day = new Date().toISOString().slice(0, 10);
  const key = `plays/${day}/${slug}/${ev}/${cc}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  await env.MEDIA.put(key, '');
  return json({ ok: true });
}
async function plays(env, url) {
  const days = Math.max(1, Math.min(90, parseInt(url.searchParams.get('days') || '30', 10) || 30));
  const cacheKey = new Request(`https://plays.cache/${days}`);
  const hit = await caches.default.match(cacheKey);
  if (hit) return new Response(hit.body, { headers: { ...CORS, 'content-type': 'application/json' } });
  const dates = [];
  for (let i = days - 1; i >= 0; i--) dates.push(new Date(Date.now() - i * 864e5).toISOString().slice(0, 10));
  const rows = {}, countries = {};
  await Promise.all(dates.map(async (d) => {
    let cursor, n = 0;
    do {
      const l = await env.MEDIA.list({ prefix: `plays/${d}/`, cursor, limit: 1000 });
      for (const o of l.objects) {
        const [, , slug, ev, rest] = o.key.split('/');
        if (!PLAY_EVENTS.includes(ev)) continue;
        const r = rows[d + '|' + slug] = rows[d + '|' + slug] || { date: d, book: slug, start: 0, '10m': 0, '30m': 0 };
        r[ev]++;
        if (ev === 'start') { const cc = (rest || 'XX').slice(0, 2); countries[cc] = (countries[cc] || 0) + 1; }
      }
      cursor = l.truncated ? l.cursor : null;
    } while (cursor && ++n < 50);
  }));
  const body = JSON.stringify({ updated: new Date().toISOString(), days, rows: Object.values(rows), countries });
  await caches.default.put(cacheKey, new Response(body, { headers: { 'content-type': 'application/json', 'cache-control': 'max-age=300' } }));
  return new Response(body, { headers: { ...CORS, 'content-type': 'application/json' } });
}

// ───────────────────────────── Polls ─────────────────────────────
// Newsletter polls (Kevin, 2026-12-24). Each answer in the email links to boringassbooks.com/poll/?p=<id>&a=<n>.
// That page sends the vote from the browser (POST, only from the site's own origin, with a random id kept on the
// device), so mail scanners that only fetch the link don't count. One vote per device per poll; voting again
// changes the answer. Each vote is one empty R2 object, polls/<id>/<voter hash>.<answer>, so votes never race.
const POLL_ID = /^[a-z0-9-]{1,60}$/;
async function pollVote(env, req) {
  if (!PLAY_ORIGINS.test(req.headers.get('origin') || '')) return json({ error: 'forbidden' }, 403);
  const b = await req.json().catch(() => ({}));
  const p = String(b.p || ''), a = parseInt(b.a, 10), v = String(b.v || '');
  if (!POLL_ID.test(p) || !(a >= 0 && a <= 9) || !/^[a-z0-9]{12,64}$/i.test(v)) return json({ error: 'bad vote' }, 400);
  const who = (await sha('poll|' + p + '|' + v)).slice(0, 32);
  const old = await env.MEDIA.list({ prefix: `polls/${p}/${who}.` });
  await Promise.all(old.objects.map((o) => env.MEDIA.delete(o.key)));
  await env.MEDIA.put(`polls/${p}/${who}.${a}`, '');
  return pollResults(env, null, p, true);
}
async function pollResults(env, url, id, fresh) {
  const p = id || (url && url.searchParams.get('p')) || '';
  if (!POLL_ID.test(p)) return json({ error: 'bad poll' }, 400);
  const cacheKey = new Request(`https://polls.cache/${p}`);
  if (!fresh) { const hit = await caches.default.match(cacheKey); if (hit) return new Response(hit.body, { headers: { ...CORS, 'content-type': 'application/json' } }); }
  const counts = {}; let total = 0, cursor, n = 0;
  do {
    const l = await env.MEDIA.list({ prefix: `polls/${p}/`, cursor, limit: 1000 });
    for (const o of l.objects) { const a = o.key.split('.').pop(); counts[a] = (counts[a] || 0) + 1; total++; }
    cursor = l.truncated ? l.cursor : null;
  } while (cursor && ++n < 50);
  const body = JSON.stringify({ poll: p, total, counts });
  await caches.default.put(cacheKey, new Response(body, { headers: { 'content-type': 'application/json', 'cache-control': 'max-age=60' } }));
  return new Response(body, { headers: { ...CORS, 'content-type': 'application/json' } });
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

    if (path.startsWith('/members/')) return membersRoute(env, req, url, path);

    if (req.method === 'GET' && path === '/newsletter') return nlStatus(env);
    if (req.method === 'GET' && path === '/newsletter/list') { try { return await nlList(env, req); } catch (e) { return json({ error: String(e.message || e) }, 502); } }   // lets the site show the sign-up box only once this Worker is live
    if ((req.method === 'GET' || req.method === 'POST') && path === '/newsletter/confirm') {
      try { return await nlConfirm(env, req, url); } catch (e) { return nlPage('Something went wrong', '<p>Please go back and try again in a bit.</p>', 502); }
    }
    if (req.method === 'POST' && path === '/newsletter') {
      try { return await newsletter(env, req); } catch (e) { return json({ error: 'Something went wrong. Please try again.' }, 502); }
    }

    if (req.method === 'POST' && path === '/poll/vote') { try { return await pollVote(env, req); } catch (e) { return json({ error: 'not counted' }, 502); } }
    if (req.method === 'GET' && path === '/poll/results') { try { return await pollResults(env, url); } catch (e) { return json({ error: String(e.message || e) }, 502); } }

    if (req.method === 'POST' && path === '/play') { try { return await playPing(env, req, url); } catch (e) { return json({ error: 'not counted' }, 502); } }
    if (req.method === 'GET' && path === '/plays') { try { return await plays(env, url); } catch (e) { return json({ error: String(e.message || e) }, 502); } }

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
      if ((dl ? !FREE_DOWNLOADS : !FREE_STREAMING) && !(await allowed(env, m[1], url.searchParams.get('t'))) && !(MEMBERS_DOWNLOAD && env.STRIPE_KEY && (await isMember(env, req, url)))) return json({ error: 'The full audiobook needs the code from your book.' }, 403);
      return serve(env, req, `audio/${m[1]}/${m[2]}.mp3`, 'private, no-store', dl);
    }

    m = path.match(/^\/podcast\/([a-z0-9-]+)\/([0-9]{3})\.mp3$/);
    if (m) return PODCAST_LIVE ? podcastEpisode(env, req, m[1], parseInt(m[2], 10)) : json({ error: 'not found' }, 404);

    m = path.match(/^\/alexa\/([a-z0-9-]+)\/([0-9]{3})\.mp3$/);
    if (m) return serve(env, req, `alexa/${m[1]}/${m[2]}.mp3`, 'public, max-age=86400', false);

    return json({ error: 'not found' }, 404);
  },
};

// ───────────────────────────── Podcast ─────────────────────────────
// Kevin (2026-12-17): a podcast with a TCM-style host who gets ready for bed, introduces the book and climbs in.
// An episode is   host intro + chapter + host outro   in one MP3. Nothing is re-encoded: the host clips (podcast/host/ in
// the repo, made by tools/podcast_host.py in exactly the narration's format, 24 kHz mono 96 kbps) are put in front of
// and behind the chapter's MP3 frames (its ID3 tag and cover picture skipped). Range requests work across the join,
// which podcast apps need for seeking. If a chapter is in some other format, or a clip can't be fetched, the episode is
// served with whatever pieces fit, so it always plays.
// Off for now (2026-12-24): Kevin will record Lionel himself, so the computer-voiced host stays unpublished.
// Set true (and LIVE = True in tools/make_podcast.py) once his recordings are in podcast/host/.
const PODCAST_LIVE = false;
const POD_RAW = 'https://raw.githubusercontent.com/KevinKolb/boring-ass-books/main/podcast/host/';

async function podClip(name) {
  const r = await fetch(POD_RAW + name, { cf: { cacheTtl: 86400, cacheEverything: true } });
  return r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
}

// Same rule as pick() in tools/podcast_host.py.
const podPick = (slug, n, size, salt = 0) => ([...slug].reduce((a, c) => a + c.charCodeAt(0), 0) + n * 7 + salt) % size;

// Same as pieces() in tools/make_podcast.py.
function podPieces(slug, n, pools) {
  const before = n === 0 ? [`book/${slug}-first.mp3`]
    : [`open-${podPick(slug, n, pools.open)}.mp3`, `book/${slug}-more.mp3`, `settle-${podPick(slug, n, pools.settle, 3)}.mp3`];
  return [before, [`outro-${podPick(slug, n, pools.outro, 5)}.mp3`]];
}

async function r2bytes(env, key, offset, length) {
  const o = await env.MEDIA.get(key, { range: { offset, length } });
  return o ? new Uint8Array(await o.arrayBuffer()) : new Uint8Array(0);
}

async function podcastEpisode(env, req, slug, n) {
  const key = `audio/${slug}/${String(n).padStart(3, '0')}.mp3`;
  const head = await env.MEDIA.head(key);
  if (!head) return json({ error: 'not found' }, 404);

  // Skip the chapter's ID3 tag (it holds the cover picture), then check its first frame is MPEG-2 layer III, 96 kbps,
  // 24 kHz, mono: the host clips' format. Anything else is served without the host, rather than as a broken join.
  let skip = 0;
  const id3 = await r2bytes(env, key, 0, 10);
  if (id3.length === 10 && id3[0] === 0x49 && id3[1] === 0x44 && id3[2] === 0x33) {
    skip = 10 + ((id3[6] & 127) << 21 | (id3[7] & 127) << 14 | (id3[8] & 127) << 7 | (id3[9] & 127)) + (id3[5] & 0x10 ? 10 : 0);
  }
  const fh = await r2bytes(env, key, skip, 4);
  const sameFormat = fh.length === 4 && fh[0] === 0xff && (fh[1] & 0xfe) === 0xf2 && (fh[2] >> 4) === 10 && ((fh[2] >> 2) & 3) === 1 && (fh[3] >> 6) === 3;

  let before = [], after = [];
  if (sameFormat) {
    let pools = { open: 8, settle: 4, outro: 4 };
    try {
      const r = await fetch(POD_RAW + 'manifest.json', { cf: { cacheTtl: 300, cacheEverything: true } });
      if (r.ok) pools = (await r.json()).pools || pools;
    } catch (e) { /* keep the defaults */ }
    const [b, a] = podPieces(slug, n, pools);
    const got = await Promise.all([...b, ...a].map(podClip));
    before = got.slice(0, b.length).filter(Boolean);
    after = got.slice(b.length).filter(Boolean);
  }

  const parts = [...before.map((u) => ({ mem: u, size: u.length })), { off: skip, size: head.size - skip },
    ...after.map((u) => ({ mem: u, size: u.length }))];
  const total = parts.reduce((a, p) => a + p.size, 0);

  const h = new Headers(CORS);
  h.set('content-type', 'audio/mpeg');
  h.set('accept-ranges', 'bytes');
  h.set('cache-control', 'public, max-age=3600');
  h.set('etag', `"${head.etag}-${total}"`);
  let start = 0, end = total - 1, status = 200;
  const m = (req.headers.get('range') || '').match(/^bytes=(\d*)-(\d*)$/);
  if (m && (m[1] !== '' || m[2] !== '')) {
    if (m[1] === '') { start = Math.max(0, total - parseInt(m[2], 10)); }
    else { start = parseInt(m[1], 10); if (m[2] !== '') end = Math.min(parseInt(m[2], 10), total - 1); }
    if (start >= total || start > end) {
      h.set('content-range', `bytes */${total}`);
      return new Response(null, { status: 416, headers: h });
    }
    h.set('content-range', `bytes ${start}-${end}/${total}`);
    status = 206;
  }
  h.set('content-length', String(end - start + 1));
  if (req.method === 'HEAD') return new Response(null, { status, headers: h });

  const { readable, writable } = new FixedLengthStream(end - start + 1);
  (async () => {
    const w = writable.getWriter();
    try {
      let pos = 0;
      for (const p of parts) {
        const a = Math.max(start, pos), b = Math.min(end + 1, pos + p.size);   // the bit of this piece that is wanted
        if (a < b) {
          if (p.mem) await w.write(p.mem.subarray(a - pos, b - pos));
          else {
            const o = await env.MEDIA.get(key, { range: { offset: p.off + (a - pos), length: b - a } });
            const rd = o.body.getReader();
            for (;;) { const { done, value } = await rd.read(); if (done) break; await w.write(value); }
          }
        }
        pos += p.size;
      }
      await w.close();
    } catch (e) { await w.abort(e); }
  })();
  return new Response(readable, { status, headers: h });
}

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
      if (!slug || b.needsCover || b.holdForVideo || !b.yt || !parts.length) continue;   // the same books the site shows (Kevin 2026-12-21: published only when fully done, i.e. its YouTube video is public)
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
