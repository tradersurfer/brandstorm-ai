/* Shared on every BrandStorm page: menu, plan links from /api/plans, status pill, checkout buttons. */
(function () {
  const $ = id => document.getElementById(id);
  window.BS = window.BS || {};

  // Menu
  (function () {
    const b = $('menuBtn'), m = $('siteMenu'); if (!b || !m) return;
    function set(open) { m.hidden = !open; b.setAttribute('aria-expanded', String(open)); b.setAttribute('aria-label', open ? 'Close menu' : 'Open menu'); b.classList.toggle('open', open); }
    b.addEventListener('click', e => { e.stopPropagation(); set(m.hidden); });
    document.addEventListener('click', e => { if (!m.hidden && !m.contains(e.target)) set(false); });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && !m.hidden) { set(false); b.focus(); } });
  })();

  // Plans and checkout links
  let links = {}, bill = 'month';
  function paint() {
    document.querySelectorAll('[data-plan]').forEach(el => {
      const p = el.dataset.plan, key = p === 'report' ? 'report' : p + '_' + bill;
      el.querySelectorAll('[data-' + bill + ']').forEach(n => { n.textContent = n.dataset[bill]; });
      const a = el.querySelector('.buy'), w = el.querySelector('.wait');
      if (!a) return;
      if (links[key]) { a.href = links[key]; a.hidden = false; if (w) w.textContent = 'Checkout open'; }
      else { a.hidden = true; a.removeAttribute('href'); if (w) w.textContent = 'Coming soon'; }
    });
  }
  document.querySelectorAll('.billing button').forEach(b => b.addEventListener('click', () => {
    bill = b.dataset.bill;
    document.querySelectorAll('.billing button').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.bill === bill)));
    paint();
  }));
  BS.plans = fetch('/api/plans').then(r => r.ok ? r.json() : { links: {} }).catch(() => ({ links: {} }));
  BS.plans.then(d => {
    if (window.BrandStormLibrary) BrandStormLibrary.setGating(!!d.gating);
    links = d.links || {};
    if (!Object.keys(links).length) return;
    document.querySelectorAll('.billing').forEach(t => { t.hidden = !(links.starter_year || links.pro_year); });
    const st = $('statusText'), sp = $('statusPill');
    if (st) st.textContent = 'Live · checkout open';
    if (sp) sp.classList.add('on');
    if (d.test_mode && $('testNote')) $('testNote').hidden = false;
    paint();
  });
  paint();
})();
