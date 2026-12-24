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

  const form = $('checkForm');
  if (form) {
    const btn = $('checkBtn'), error = $('checkError');
    form.addEventListener('submit', async e => {
      e.preventDefault(); const name = $('nameInput').value.trim(); if (!name) return;
      const states = $('statesInput').value.toUpperCase().split(/[\s,;]+/).filter(Boolean).slice(0, 8);
      btn.disabled = true; btn.textContent = 'CHECKING…'; error.textContent = '';
      try {
        const res = await fetch('/api/check', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, states, social: true }) });
        let data; try { data = await res.json(); } catch (_) { throw new Error('The check did not finish. Nothing was guessed. Try again in a moment.'); }
        if (!res.ok) throw new Error(data.error || 'The check did not finish. Nothing was guessed.');
        render(data);
      } catch (err) { error.textContent = err.message || 'The check did not finish. Nothing was guessed.'; }
      finally { btn.disabled = false; btn.textContent = 'CHECK IT ↗'; }
    });
  }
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
