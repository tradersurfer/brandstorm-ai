/* Name check and results: home page, plus the Library page for reopening saved checks. */
(function () {
  const $ = id => document.getElementById(id);
  function render(r) {
    const box = $('resultList'); if (!box) return;
    box.innerHTML = BrandStormResults.sheet(r); BrandStormResults.wire(box);
    if (window.BrandStormLibrary) BrandStormLibrary.actions(r);
    const sec = $('results'); sec.classList.add('show'); sec.scrollIntoView({ behavior: 'smooth' });
  }
  if ($('resultList')) window.BrandStormShow = render;
  window.addEventListener('beforeprint', () => document.querySelectorAll('#resultList details').forEach(d => { d.dataset.was = d.open ? '1' : ''; d.open = true; }));
  window.addEventListener('afterprint', () => document.querySelectorAll('#resultList details').forEach(d => { d.open = d.dataset.was === '1'; }));

  // The plan this device unlocked (session or payment email), so paid checks count against the plan.
  function account() {
    const p = window.BrandStormLibrary && BrandStormLibrary.planState ? BrandStormLibrary.planState() : null;
    if (!p) return {};
    return p.session ? { session: p.session } : (p.email ? { email: p.email } : {});
  }
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
  // e.g. "3 of 20 free checks used this month"
  function showUsage(u) {
    const el = $('checkUsage'); if (!u) return;
    if (window.BS && BS.usage) BS.usage.save(u);
    if (!el) return;
    if (u.limit == null) { el.hidden = true; return; }
    const kind = u.plan === 'starter' ? 'Starter' : 'free';
    el.textContent = Math.min(u.used, u.limit) + ' of ' + u.limit + ' ' + kind + ' checks used this month.';
    el.hidden = false;
  }

  const prefs = () => (window.BS && BS.prefs ? BS.prefs.get() : { social: true, warn: true, keep: true, industry: '' });
  const industry = $('industryInput');
  if (industry) industry.value = (BS.pass.take('industry') || prefs().industry || '');
  function classesPicked() {
    const id = industry ? industry.value : '', all = (window.NameSiftData || {}).industries || [];
    const hit = all.find(x => x.id === id);
    return hit ? hit.classes : [];
  }

  const form = $('checkForm');
  if (form) {
    const btn = $('checkBtn'), error = $('checkError');
    form.addEventListener('submit', async e => {
      e.preventDefault(); const name = $('nameInput').value.trim(); if (!name) return;
      // Already ruled out on this device? Say why first, so a check isn't spent twice.
      const RJ = window.BrandStormRejected, seen = $('checkSeen');
      const prior = RJ ? RJ.find(name) : null;
      if (prior && prefs().warn && form.dataset.again !== RJ.norm(name)) {
        if (seen) {
          seen.innerHTML = RJ.seenNote(prior); seen.hidden = false;
          const again = $('bsSeenAgain');
          if (again) again.onclick = () => { form.dataset.again = RJ.norm(name); seen.hidden = true; form.requestSubmit ? form.requestSubmit() : form.submit(); };
          return;
        }
      }
      delete form.dataset.again; if (seen) seen.hidden = true;
      const states = $('statesInput').value.toUpperCase().split(/[\s,;]+/).filter(Boolean).slice(0, 8);
      btn.disabled = true; btn.textContent = 'CHECKING…'; error.textContent = '';
      try {
        const res = await fetch('/api/check', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, states, classes: classesPicked(), social: prefs().social, account: account(), preview_layer: (location.search.match(/[?&]layer=(starter|pro)\b/) || [])[1] }) });
        let data; try { data = await res.json(); } catch (_) { throw new Error('The check did not finish. Nothing was guessed. Try again in a moment.'); }
        if (data && data.usage) showUsage(data.usage);
        if (!res.ok) {
          if (data && data.limit_reached) { error.innerHTML = esc(data.error) + ' <a href="/pricing" style="color:#b3a9ff">See plans</a>'; return; }
          throw new Error(data.error || 'The check did not finish. Nothing was guessed.');
        }
        render(data);
        if (RJ && prefs().keep) { const note = RJ.changeNote(RJ.record(data), data); const t = $('bsToast'); if (note && t) t.textContent = note; }
      } catch (err) { error.textContent = err.message || 'The check did not finish. Nothing was guessed.'; }
      finally { btn.disabled = false; btn.textContent = 'CHECK IT ↗'; }
    });
  }
  // Sent here from Search with a name to check: fill it in and wait for the button.
  const typed = form && window.BS ? BS.pass.take('name') : '';
  if (typed) { $('nameInput').value = String(typed).slice(0, 80); $('check').scrollIntoView(); $('checkBtn').focus({ preventScroll: true }); }
  // Sent here from Ruled out to check a name again: fill it in and wait for the button.
  const again = form && window.BrandStormRejected ? BrandStormRejected.takeRecheck() : '';
  if (again) {
    $('nameInput').value = again; form.dataset.again = BrandStormRejected.norm(again);
    if ($('checkUsage')) { $('checkUsage').textContent = 'Press Check it to run a new check on ' + again + '. It uses one check.'; $('checkUsage').hidden = false; }
    $('check').scrollIntoView(); $('checkBtn').focus({ preventScroll: true });
  }
  // Home: the last few names on this device, so people can carry on.
  function recent() {
    const box = $('homeRecentList'), sec = $('homeRecent'), L = window.BrandStormLibrary, RJ = window.BrandStormRejected;
    if (!box || !L || !RJ) return;
    const lib = L.canUse('library') ? L.load().items.map(i => ({ id: i.id, name: i.name, verdict: i.verdict, at: i.checked_at, saved: true })) : [];
    const out = RJ.load().filter(e => !lib.some(i => RJ.norm(i.name) === e.key)).map(e => ({ name: e.name, verdict: e.verdict, at: e.checked_at }));
    const all = lib.concat(out).sort((a, b) => (Date.parse(b.at) || 0) - (Date.parse(a.at) || 0)).slice(0, 3);
    sec.hidden = !all.length;
    const W = { clear: 'Preliminary pass', caution: 'Hold', conflict: 'Reject' };
    box.innerHTML = '<ul class="bs-items">' + all.map((x, i) => '<li class="v-' + esc(x.verdict) + '"><button type="button" class="bs-open" data-i="' + i + '"><b>' + esc(x.name) + '</b><span>' +
      esc(W[x.verdict] || x.verdict) + ' · ' + esc(new Date(x.at).toLocaleDateString()) + (x.saved ? ' · open the report' : ' · see why') + '</span></button></li>').join('') + '</ul>';
    box.onclick = e => {
      const b = e.target.closest('[data-i]'); if (!b) return; const x = all[b.dataset.i];
      if (x.saved) { const it = L.load().items.find(i => i.id === x.id); if (it) render(it.result); }
      else { BS.pass.put('rejfind', x.name); location.href = '/rejected'; }
    };
  }
  recent();
  if (window.BS && BS.plans) BS.plans.then(recent);
  // Sent here from Search to open one saved report.
  const openId = window.BS && $('bsLibrary') && document.querySelector('[data-always]') ? BS.pass.take('open') : null;
  if (openId) { const it = BrandStormLibrary.load().items.find(i => i.id === openId); if (it) render(it.result); }

  const cta = $('closingCta');
  if (cta) cta.addEventListener('click', () => {
    const c = $('check');
    if (!c) { location.href = '/'; return; }
    c.scrollIntoView({ behavior: 'smooth' }); $('nameInput').focus({ preventScroll: true });
  });
  const q = new URLSearchParams(location.search);
  if (q.get('checkout') === 'success' && $('paidNote')) { $('paidNote').hidden = false; history.replaceState(null, '', location.pathname); }
  if ($('paidClose')) $('paidClose').addEventListener('click', () => { $('paidNote').hidden = true; });
})();
