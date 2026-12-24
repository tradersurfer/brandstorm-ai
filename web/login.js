/* Log in: email a one-time sign-in link, then switch the plan on for this device.
 * Until email Log in is switched on (/api/plans "login"), the payment email
 * alone unlocks the plan, as before. */
(function () {
  const f = document.getElementById('loginForm'), m = document.getElementById('loginMsg'), i = document.getElementById('loginEmail'), b = document.getElementById('loginBtn');
  if (!f) return;
  const L = () => window.BrandStormLibrary;
  const say = (cls, text) => { m.className = 'hint' + (cls ? ' ' + cls : ''); m.textContent = text; };
  const name = plan => (L().PLAN_NAME[plan] || plan);
  let loginOn = false;

  const token = new URLSearchParams(location.search).get('token');
  if (token) {
    history.replaceState(null, '', '/login');  // keep the one-time link out of history and screenshots
    say('', 'Logging you in…');
    L().finishLogin(token).then(s => {
      if (!s || s.plan === 'none') say('bad', "You're logged in, but we didn't find an active plan for that email.");
      else say('ok', "You're logged in. " + name(s.plan) + ' is on for this device.');
    }).catch(err => say('bad', err.message || "Couldn't log in right now."));
  } else {
    const p = L() && L().planState();
    if (p && p.plan && p.plan !== 'none') say('ok', name(p.plan) + ' is on for this device.');
  }

  fetch('/api/plans').then(r => r.json()).then(d => {
    loginOn = !!d.login;
    if (!loginOn && !token) {
      const note = document.getElementById('loginSoon');
      if (note) note.hidden = false;
    }
  }).catch(() => {});

  f.addEventListener('submit', e => {
    e.preventDefault(); const v = i.value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(v)) { say('bad', 'Enter the email you paid with.'); return; }
    b.disabled = true; say('', loginOn ? 'Sending your link…' : 'Checking…');
    const done = () => { b.disabled = false; };
    if (loginOn) {
      L().login('start', { email: v }).then(({ ok, d }) => {
        if (!ok) throw new Error(d.error || "Couldn't send a link right now.");
        if (d.sent) say('ok', 'Check your email for a log in link. It works once and expires in 15 minutes.');
        else say('bad', "We didn't find an active plan for that email. Use the email on your Stripe receipt. A new payment can take a minute to show.");
      }).catch(err => say('bad', err.message || "Couldn't send a link right now.")).finally(done);
      return;
    }
    L().unlock(v).then(s => {
      if (s.plan === 'none') say('bad', "We didn't find an active plan for that email. Use the email on your Stripe receipt. A new payment can take a minute to show.");
      else say('ok', name(s.plan) + ' is on for this device.');
    }).catch(err => say('bad', err.message || "Couldn't check right now.")).finally(done);
  });
})();
