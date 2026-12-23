/* Product news sign-up (FormSubmit plain post). Signers get a confirmation email. */
(function () {
  const $ = id => document.getElementById(id);
  const wf = $('waitlistForm'); if (!wf) return;
  const wb = $('waitBtn'), wm = $('waitMsg'); let waitTo = '';
  BS.plans.then(d => { waitTo = d.waitlist || ''; });
  wf.addEventListener('submit', async e => {
    e.preventDefault(); const email = $('waitEmail').value.trim();
    if (!/^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/.test(email)) { wm.className = 'hint bad'; wm.textContent = 'Enter a real email address.'; return; }
    if ($('waitWebsite').value) { wm.className = 'hint ok'; wm.textContent = "You're on the list."; return; }
    if (!waitTo) { wm.className = 'hint bad'; wm.textContent = "The list isn't switched on yet. Nothing was sent."; return; }
    const plan = $('waitPlan').value; wb.disabled = true; wb.textContent = 'SENDING…';
    // Plain form post (FormSubmit's main path; its AJAX endpoint proved slow and unreliable).
    const f = document.createElement('form'); f.method = 'POST'; f.action = 'https://formsubmit.co/' + encodeURIComponent(waitTo); f.style.display = 'none';
    const back = location.origin + '/waitlist?joined=1';
    Object.entries({ email, plan, source: 'brandstorm.jecigroup.co waitlist', _subject: 'New BrandStorm waitlist signup (' + plan + ')', _template: 'table', _captcha: 'false', _replyto: email, _next: back, _honey: '', _autoresponse: "Thanks for joining the BrandStorm list. We'll email you when new BrandStorm features ship. You can check a name free any time at brandstorm.jecigroup.co." })
      .forEach(([k, v]) => { const i = document.createElement('input'); i.type = 'hidden'; i.name = k; i.value = v; f.appendChild(i); });
    document.body.appendChild(f); f.submit();
  });
  if (new URLSearchParams(location.search).get('joined') === '1') { wm.className = 'hint ok'; wm.textContent = "You're on the list. A confirmation email is on its way to you."; history.replaceState(null, '', location.pathname); }
})();
