/* Unlock a paid plan on this device with the email someone paid with. */
(function () {
  const f = document.getElementById('unlockForm'), m = document.getElementById('unlockMsg'), i = document.getElementById('unlockEmail'), b = document.getElementById('unlockBtn');
  if (!f) return;
  const L = () => window.BrandStormLibrary;
  const p = L() && L().planState();
  if (p && p.plan && p.plan !== 'none') { m.className = 'hint ok'; m.textContent = (L().PLAN_NAME[p.plan] || p.plan) + ' is unlocked on this device for ' + p.email + '.'; i.value = p.email; }
  f.addEventListener('submit', e => {
    e.preventDefault(); const v = i.value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(v)) { m.className = 'hint bad'; m.textContent = 'Enter the email you paid with.'; return; }
    b.disabled = true; m.className = 'hint'; m.textContent = 'Checking…';
    L().unlock(v).then(s => {
      if (s.plan === 'none') { m.className = 'hint bad'; m.textContent = "We didn't find an active plan for that email. Use the email on your Stripe receipt. A new payment can take a minute to show."; }
      else { m.className = 'hint ok'; m.textContent = (L().PLAN_NAME[s.plan] || s.plan) + ' is on for this device.'; }
    }).catch(err => { m.className = 'hint bad'; m.textContent = err.message || "Couldn't check right now."; }).finally(() => { b.disabled = false; });
  });
})();
