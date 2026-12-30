/* Shared on every NameSift page: menu, plan links from /api/plans, status pill, checkout buttons. */
(function () {
  const $ = id => document.getElementById(id);
  window.BS = window.BS || {};

  // ---------- settings and small per-device notes (this device only, never sent anywhere) ----------
  const SKEY = 'namesift.settings.v1', UKEY = 'namesift.usage.v1';
  const DEFAULTS = { industry: '', states: [], social: true, warn: true, keep: true, text: '', haptics: true };
  const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k) || 'null') || d; } catch (_) { return d; } };
  BS.prefs = {
    get: () => Object.assign({}, DEFAULTS, read(SKEY, {})),
    set(key, value) {
      const p = Object.assign(read(SKEY, {}), { [key]: value });
      try { localStorage.setItem(SKEY, JSON.stringify(p)); } catch (_) { return false; }
      if (key === 'text') document.documentElement.classList.toggle('ns-lg', value === 'lg');
      return true;
    }
  };
  // The allowance from the last check. Only shown while its month is still the current one.
  BS.usage = {
    save(u) { try { if (u && u.month) localStorage.setItem(UKEY, JSON.stringify(u)); } catch (_) { /* private mode */ } },
    line() {
      const u = read(UKEY, null);
      if (!u || u.limit == null || u.month !== new Date().toISOString().slice(0, 7)) return '';
      return Math.min(u.used, u.limit) + ' of ' + u.limit + ' checks used this month';
    }
  };
  // One-time notes from one page to the next (this tab only), so nothing you type goes in a web address.
  BS.pass = {
    put(k, v) { try { sessionStorage.setItem('ns.' + k, JSON.stringify(v)); } catch (_) { /* fine without */ } },
    take(k) { try { const v = JSON.parse(sessionStorage.getItem('ns.' + k) || 'null'); sessionStorage.removeItem('ns.' + k); return v; } catch (_) { return null; } }
  };
  BS.esc = t => String(t == null ? '' : t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  // State picker: a phone-friendly list that turns into removable chips.
  const MAX_STATES = 8;
  function statePicker(box) {
    const sel = box.querySelector('select'), chips = box.querySelector('.statechips'), form = box.dataset.states === 'check', out = $('statesInput');
    const label = {}; Array.from(sel.options).forEach(o => { if (o.value) label[o.value] = o.textContent; });
    let list = BS.prefs.get().states.filter(c => label[c]).slice(0, MAX_STATES);
    function draw() {
      chips.innerHTML = list.map(c => '<button type="button" data-c="' + c + '" aria-label="Remove ' + BS.esc(label[c]) + '">' + BS.esc(label[c]) + ' <i aria-hidden="true">✕</i></button>').join('');
      sel.disabled = list.length >= MAX_STATES;
      sel.options[0].textContent = list.length >= MAX_STATES ? 'That\'s all 8' : (list.length ? 'Add another state' : (form ? 'Add a state (optional)' : 'Add a state…'));
      if (form && out) out.value = list.join(', ');
      if (!form) BS.prefs.set('states', list);
    }
    sel.addEventListener('change', () => { const c = sel.value; sel.value = ''; if (c && !list.includes(c) && list.length < MAX_STATES) { list = list.concat(c); draw(); } });
    chips.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { list = list.filter(c => c !== b.dataset.c); draw(); } });
    draw();
  }
  document.querySelectorAll('.statepick').forEach(statePicker);

  // Find boxes and filter buttons over a list on the same page (states, classes, guides).
  document.querySelectorAll('.findbar').forEach(bar => {
    const list = $(bar.dataset.find), input = bar.querySelector('input'), note = bar.querySelector('[role=status]');
    if (!list) return;
    const items = Array.from(list.children); let chip = 'all';
    function run() {
      const words = input.value.toLowerCase().split(/\s+/).filter(Boolean); let n = 0;
      items.forEach(li => {
        const hay = ' ' + li.dataset.text, ok = (chip === 'all' || li.dataset.chip === chip) && words.every(w => hay.includes(w.length < 3 ? ' ' + w : w));
        li.hidden = !ok; if (ok) n++;
      });
      note.textContent = n === items.length ? '' : (n ? n + ' of ' + items.length + ' shown' : 'Nothing matches. Try a shorter word' + (chip === 'all' ? '.' : ' or tap All.'));
    }
    input.addEventListener('input', run);
    bar.addEventListener('click', e => {
      const b = e.target.closest('[data-chip]'); if (!b) return; chip = b.dataset.chip;
      bar.querySelectorAll('[data-chip]').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-pressed', String(x === b)); }); run();
    });
    const pre = BS.pass.take('find');
    if (pre) { input.value = pre; run(); bar.scrollIntoView(); }
  });

  // Sent to Help from Search: open that answer.
  if (document.querySelector('.faq')) {
    const want = BS.pass.take('faq'), d = want && Array.from(document.querySelectorAll('.faq')).find(x => x.querySelector('summary').textContent === want);
    if (d) { d.open = true; d.scrollIntoView({ block: 'center' }); }
  }

  // "Check a name for this" on Industries
  document.querySelectorAll('[data-industry]').forEach(b => b.addEventListener('click', () => { BS.pass.put('industry', b.dataset.industry); location.href = '/'; }));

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
      if (links[key]) { a.href = links[key]; a.hidden = false; if (w) w.textContent = 'Available now'; }
      else { a.hidden = true; a.removeAttribute('href'); if (w) w.textContent = 'Coming soon'; }
    });
    // Copy that only fits before (data-soon) or after (data-sale) a plan goes on sale.
    document.querySelectorAll('[data-soon]').forEach(n => { n.hidden = !!links[n.dataset.soon]; });
    document.querySelectorAll('[data-sale]').forEach(n => { n.hidden = !links[n.dataset.sale]; });
  }
  document.querySelectorAll('.billing button').forEach(b => b.addEventListener('click', () => {
    bill = b.dataset.bill;
    document.querySelectorAll('.billing button').forEach(x => x.setAttribute('aria-pressed', String(x.dataset.bill === bill)));
    paint();
  }));
  BS.plans = fetch('/api/plans').then(r => r.ok ? r.json() : { links: {} }).catch(() => ({ links: {} }));
  BS.plans.then(d => {
    if (window.BrandStormLibrary) BrandStormLibrary.setGating(d.gating !== false);
    links = d.links || {};
    if (!Object.keys(links).length) return;
    document.querySelectorAll('.billing').forEach(t => { t.hidden = !(links.starter_year || links.pro_year); });
    const st = $('statusText'), sp = $('statusPill');
    if (st) st.textContent = 'Live · plans available';
    if (sp) sp.classList.add('on');
    if (d.test_mode && $('testNote')) $('testNote').hidden = false;
    paint();
  });
  paint();
})();
