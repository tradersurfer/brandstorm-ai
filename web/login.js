/* Account and log in.
 * A device logs in one of two ways, and never by typing an email alone:
 *  1. Straight back from Stripe checkout (/login?checkout=cs_...): the session id
 *     only the buyer's browser has logs that device in once.
 *  2. An emailed one-time link (/login?token=...), once email links are switched on
 *     (/api/plans "login"). Until then the email form is replaced by a plain note.
 * Used by /login (Account) and /restore (Restore a purchase). */
(function () {
  const $ = id => document.getElementById(id);
  const L = () => window.BrandStormLibrary;
  if (!L()) return;
  const f = $('loginForm'), m = $('loginMsg'), i = $('loginEmail'), b = $('loginBtn');
  const status = $('acctStatus'), out = $('logoutBtn'), soon = $('loginSoon');
  const name = plan => (L().PLAN_NAME[plan] || plan);
  const say = (cls, text) => { if (!m) return; m.className = 'hint' + (cls ? ' ' + cls : ''); m.textContent = text; m.hidden = false; };

  function paintStatus(note) {
    const p = L().planState();
    const on = p && p.plan && p.plan !== 'none';
    if (status) {
      status.className = 'acct-status' + (on ? ' on' : '');
      status.innerHTML = '<b>' + (on ? name(p.plan) + ' is on for this device.' : (p && p.session ? "You're logged in. No active plan shows for that payment yet." : 'No plan on this device.')) + '</b>' +
        '<span>' + (note || (on ? (p.plan === 'report' ? 'Your Full report is ready to run.' : 'Library and PDF reports are ready' + (p.plan === 'pro' ? ', plus brand projects.' : '.')) : 'Free checks still work. Paid plans switch on after checkout.')) + '</span>' +
        (p && p.session ? '<a class="more" href="/report">Run a Full report you bought →</a>' : '');
    }
    const use = $('acctUse'), line = window.BS && BS.usage ? BS.usage.line() : '';
    if (use) { use.hidden = !line; use.textContent = line + '. The count starts over on the 1st.'; }
    if (out) out.hidden = !(p && (p.session || p.email));
  }

  const q = new URLSearchParams(location.search);
  const token = q.get('token'), cs = q.get('checkout');
  if (token || cs) history.replaceState(null, '', location.pathname);  // keep one-time ids out of history and screenshots

  if (cs && /^cs_(live|test)_/.test(cs)) {
    paintStatus('Payment received. Switching your plan on…');
    L().checkoutLogin(cs).then(() => L().waitForPlan(6)).then(() => paintStatus("You're logged in from checkout. Stripe has emailed your receipt."))
      .catch(err => paintStatus(err.message || "Couldn't finish the log in right now."));
  } else if (cs) {
    paintStatus('Payment received. Thank you. Stripe has emailed your receipt.');
  } else if (token) {
    paintStatus('Logging you in…');
    L().finishLogin(token).then(() => L().waitForPlan(4)).then(() => paintStatus())
      .catch(err => paintStatus(err.message || "Couldn't log in right now."));
  } else paintStatus();

  if (out) out.addEventListener('click', () => { L().logout().then(() => paintStatus('Logged out on this device. Your plan itself is unchanged.')); });

  let loginOn = false;
  fetch('/api/plans').then(r => r.json()).then(d => {
    loginOn = !!d.login;
    if (f) f.hidden = !loginOn;
    if (soon) soon.hidden = loginOn;
  }).catch(() => { if (soon) soon.hidden = false; });

  if (!f) return;
  f.addEventListener('submit', e => {
    e.preventDefault(); if (!loginOn) return;
    const v = i.value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(v)) { say('bad', 'Enter the email you paid with.'); return; }
    b.disabled = true; say('', 'Sending your link…');
    L().login('start', { email: v }).then(({ ok, d }) => {
      if (!ok) throw new Error(d.error || "Couldn't send a link right now.");
      if (d.sent) say('ok', 'Check your email for a log in link. It works once and expires in 15 minutes.');
      else say('bad', "We didn't find an active plan for that email. Use the email on your Stripe receipt. A new payment can take a minute to show.");
    }).catch(err => say('bad', err.message || "Couldn't send a link right now.")).finally(() => { b.disabled = false; });
  });
})();
