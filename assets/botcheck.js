// Bot check (Cloudflare Turnstile) for the forms that send an email: newsletter box, Sleep Book Club, members page.
// The media Worker says whether it's on by sending its public site key ("turnstile"); without one, nothing loads here.
//   const check = babCheck(form, sitekey);   const t = await check.token();   // send as {turnstile: t}
// Cloudflare's script loads when someone first touches the form. Most people see nothing; a few get a box to tick.
(function () {
  let loading;
  const load = () => loading || (loading = new Promise((ok, no) => {
    const s = document.createElement('script');
    s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    s.onload = () => (window.turnstile ? ok() : no());
    s.onerror = () => { loading = null; s.remove(); no(); };
    document.head.appendChild(s);
  }));
  window.babCheck = function (form, key) {
    if (!key) return { token: async () => '' };
    let id, tok = '', asking = false, wake = [], started;
    const start = () => started || (started = load().then(() => {
      const box = document.createElement('div');
      box.style.flexBasis = '100%';
      form.appendChild(box);
      id = window.turnstile.render(box, {
        sitekey: key, theme: 'dark', appearance: 'interaction-only',
        callback: (t) => { tok = t; asking = false; wake.splice(0).forEach((f) => f()); },
        'expired-callback': () => { tok = ''; },
        'error-callback': () => { tok = ''; return true; },
        'before-interactive-callback': () => { asking = true; wake.splice(0).forEach((f) => f()); },
      });
    }).catch((e) => { started = null; throw e; }));
    form.addEventListener('focusin', () => start().catch(() => {}), { once: true });
    return {
      async token() {
        const blocked = new Error('We couldn\u2019t check that you\u2019re not a bot. Please turn off any ad blocker for this page, or try another browser.');
        try { await start(); } catch (e) { throw blocked; }
        if (!tok && !asking) await new Promise((ok) => { wake.push(ok); setTimeout(ok, 15000); });
        if (!tok) throw asking ? new Error('Please tick the box to show you\u2019re not a bot, then tap the button again.') : blocked;
        const t = tok;
        tok = '';                                      // each pass works once, so get a fresh one ready for another try
        window.turnstile.reset(id);
        return t;
      },
    };
  };
})();
