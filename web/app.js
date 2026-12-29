/* NameSift app shell: top bar, bottom tabs, left drawer, bottom sheet, share,
   haptics, Android back button and offline saved names. Runs only inside the
   NameSift phone app (html.bs-app). On the public website it does nothing. */
(function () {
  const root = document.documentElement;
  if (!root.classList.contains('bs-app')) return;
  const C = window.Capacitor || null;
  const SITE = 'https://brandstorm.jecigroup.co';

  function plugin(name) {
    if (!C) return null;
    try { return (C.Plugins && C.Plugins[name]) || (C.registerPlugin ? C.registerPlugin(name) : null); } catch (_) { return null; }
  }
  const Haptics = plugin('Haptics'), Share = plugin('Share'), App = plugin('App');

  function buzz(kind) {
    try {
      if (window.BS && BS.prefs && !BS.prefs.get().haptics) return;
      if (Haptics) {
        if (kind === 'ok' || kind === 'warn' || kind === 'bad') return Haptics.notification({ type: kind === 'ok' ? 'SUCCESS' : kind === 'warn' ? 'WARNING' : 'ERROR' }).catch(() => {});
        return Haptics.impact({ style: kind === 'medium' ? 'MEDIUM' : 'LIGHT' }).catch(() => {});
      }
      if (navigator.vibrate) navigator.vibrate(kind === 'medium' ? 18 : 8);
    } catch (_) { /* no haptics on this device */ }
  }

  const I = {
    menu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 7h16M4 12h10M4 17h16"/></svg>',
    share: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m8 11 2 2 4-4M16.5 16.5 21 21"/></svg>',
    library: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h12v18l-6-4-6 4z"/></svg>',
    rejected: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="m6 6 12 12"/></svg>',
    plans: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7l9-4 9 4-9 4z"/><path d="M3 12l9 4 9-4M3 17l9 4 9-4"/></svg>',
    account: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/></svg>',
    news: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16v14H4z"/><path d="m4 6 8 7 8-7"/></svg>',
    doc: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/></svg>',
    out: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/></svg>',
    copy: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M5 16V5a2 2 0 0 1 2-2h9"/></svg>',
    search: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m16.5 16.5 4.5 4.5"/></svg>',
    gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M10.4 3h3.2l.5 2.5 1.7 1 2.4-.9 1.6 2.8-1.9 1.600v2l1.9 1.6-1.6 2.8-2.4-.9-1.7 1-.5 2.500h-3.200l-.5-2.5-1.7-1-2.4.9-1.6-2.8 1.9-1.600v-2L4.2 8.400l1.6-2.8 2.4.9 1.7-1z"/></svg>',
    tag: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12V4h8l10 10-8 8z"/><path d="M7.5 8.5v.01"/></svg>',
    pin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s7-6.2 7-11a7 7 0 0 0-14 0c0 4.8 7 11 7 11z"/><circle cx="12" cy="10" r="2.5"/></svg>',
    book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 6c-2-1.5-5-2-9-2v14c4 0 7 .5 9 2 2-1.5 5-2 9-2V4c-4 0-7 .5-9 2zM12 6v14"/></svg>',
    deep: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.6 5.7 6.2.7-4.6 4.2 1.3 6.1L12 16.6 6.5 19.7l1.3-6.1L3.2 9.4l6.2-.7z"/></svg>',
    help: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 16.5v.01"/></svg>',
    save: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h12v18l-6-4-6 4z"/></svg>'
  };

  const TABS = [
    ['/', 'Check', I.check], ['/library', 'Library', I.library], ['/rejected', 'Ruled out', I.rejected],
    ['/pricing', 'Plans', I.plans], ['/login', 'Account', I.account]
  ];
  const TITLES = { '/': 'NameSift', '/library': 'Your library', '/rejected': 'Ruled out', '/pricing': 'Plans', '/login': 'Account',
    '/how-it-works': 'How it works', '/how-we-check': 'How we check', '/waitlist': 'Product news', '/about': 'About', '/contact': 'Contact', '/terms': 'Terms',
    '/privacy': 'Privacy', '/refunds': 'Refunds', '/restore': 'Restore purchase', '/plans/starter': 'Starter', '/plans/pro': 'Pro', '/plans/full-report': 'Full report',
    '/search': 'Search', '/settings': 'Settings', '/industries': 'Industries', '/states': 'States', '/guides': 'Guides', '/sample-report': 'Sample report', '/help': 'Help', '/report': 'Full report', '/android': 'Android app' };
  const DRAWER = [
    // Tools for the name you're working on, then you. Policies and About live in Settings.
    ['/industries', 'Industries', I.tag, 'What each trademark class covers'], ['/states', 'State registries', I.pin, 'Official search for every state'],
    ['/guides', 'Naming guides', I.book, 'Pick well, read your result'], ['/sample-report', 'Sample report', I.doc, 'See a full one first'],
    ['/plans/full-report', 'Full report', I.deep, 'One deep screen, $29 once'],
    null, ['/settings', 'Settings', I.gear, 'Your industry, states and data'], ['/help', 'Help', I.help, 'Quick answers and support']
  ];
  const path = location.pathname.replace(/\/+$/, '') || '/';
  const tabPath = path.startsWith('/plans/') ? '/pricing' : (path === '/restore' ? '/login' : path);

  function el(html) { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; }

  // ---------- build the shell ----------
  const top = el('<div class="app-top" role="banner">' +
    '<button type="button" class="app-ib" id="appMenu" aria-label="Open menu" aria-expanded="false">' + I.menu + '</button>' +
    '<a class="app-title" href="/"><img src="/assets/namesift-mark.svg" alt=""><span>' + (path === '/' ? 'NameSift<sup>™</sup>' : (TITLES[path] || (path.startsWith('/guides/') ? 'Guide' : document.title.replace(/ — NameSift$/, '')))) + '</span></a>' +
    '<a class="app-ib" href="/search" aria-label="Search"' + (path === '/search' ? ' aria-current="page"' : '') + '>' + I.search + '</a>' +
    '<a class="app-ib app-gear" href="/settings" aria-label="Settings"' + (path === '/settings' ? ' aria-current="page"' : '') + '>' + I.gear + '</a>' +
    '<button type="button" class="app-ib app-share" id="appShare" aria-label="Share this check" hidden>' + I.share + '</button></div>');
  const offline = el('<div class="app-offline" role="status">You\'re offline. Your saved names still open.</div>');
  const tabs = el('<nav class="app-tabs" aria-label="App">' + TABS.map(t =>
    '<a href="' + t[0] + '"' + (t[0] === tabPath ? ' aria-current="page"' : '') + '>' + t[2] + '<span>' + t[1] + '</span></a>').join('') + '</nav>');
  const scrim = el('<div class="app-scrim"></div>');
  const drawer = el('<aside class="app-drawer" aria-label="More" aria-hidden="true"><header><img src="/web/icons/icon-192.png" alt=""><div>NameSift<sup>™</sup><small>NAME WITH CONFIDENCE</small></div></header><a class="app-plan" href="/login"><b id="appPlan">Free plan</b><span id="appUse">20 checks a month</span></a><nav>' +
    DRAWER.map(d => d ? '<a href="' + d[0] + '"' + (d[0].startsWith('http') ? ' rel="noopener"' : '') + '>' + d[2] + '<span>' + d[1] + (d[3] ? '<small>' + d[3] + '</small>' : '') + '</span></a>' : '<hr>').join('') +
    '</nav><div class="app-ver">Screening information only. Not legal advice.</div></aside>');
  const sheet = el('<div class="app-sheet" role="dialog" aria-label="Check actions" aria-hidden="true"><div class="grab"></div><h3 id="appSheetTitle">This check</h3>' +
    '<button type="button" data-act="share">' + I.share + 'Share the result</button>' +
    '<button type="button" data-act="save">' + I.save + 'Save to your library</button>' +
    '<button type="button" data-act="copy">' + I.copy + 'Copy the name</button></div>');
  const toast = el('<div class="app-toast" role="status"></div>');

  const main = document.querySelector('main');
  document.body.insertBefore(top, document.body.firstChild);
  if (main) { main.parentNode.insertBefore(offline, main); main.parentNode.insertBefore(tabs, main.nextSibling); }
  else document.body.appendChild(tabs);
  [scrim, drawer, sheet, toast].forEach(n => document.body.appendChild(n));

  let toastT;
  function say(msg) { toast.textContent = msg; toast.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => toast.classList.remove('on'), 2200); }

  // ---------- drawer + sheet ----------
  function setDrawer(open) {
    drawer.classList.toggle('on', open); drawer.setAttribute('aria-hidden', String(!open));
    scrim.classList.toggle('on', open || sheet.classList.contains('on'));
    top.querySelector('#appMenu').setAttribute('aria-expanded', String(open));
    if (open) { buzz('light'); planLine(); }
  }
  // The plan and this month's checks, from what this device already knows.
  function planLine() {
    const L = window.BrandStormLibrary, p = L ? L.planState() : (() => { try { return JSON.parse(localStorage.getItem('brandstorm.plan.v1') || 'null'); } catch (_) { return null; } })();
    const plan = p && p.plan && p.plan !== 'none' && p.plan !== 'report' ? p.plan : '';
    drawer.querySelector('#appPlan').textContent = plan === 'pro' ? 'Pro plan' : plan === 'starter' ? 'Starter plan' : 'Free plan';
    drawer.querySelector('#appUse').textContent = plan === 'pro' ? 'No monthly cap' : ((window.BS && BS.usage && BS.usage.line()) || (plan === 'starter' ? '50' : '20') + ' checks a month');
  }
  function setSheet(open) {
    sheet.classList.toggle('on', open); sheet.setAttribute('aria-hidden', String(!open));
    scrim.classList.toggle('on', open || drawer.classList.contains('on'));
    if (open) buzz('light');
  }
  top.querySelector('#appMenu').addEventListener('click', () => setDrawer(!drawer.classList.contains('on')));
  scrim.addEventListener('click', () => { setDrawer(false); setSheet(false); });
  let sx = null;
  drawer.addEventListener('touchstart', e => { sx = e.touches[0].clientX; }, { passive: true });
  drawer.addEventListener('touchend', e => { if (sx != null && sx - e.changedTouches[0].clientX > 60) setDrawer(false); sx = null; }, { passive: true });
  let sy = null;
  sheet.addEventListener('touchstart', e => { sy = e.touches[0].clientY; }, { passive: true });
  sheet.addEventListener('touchend', e => { if (sy != null && e.changedTouches[0].clientY - sy > 60) setSheet(false); sy = null; }, { passive: true });

  // ---------- tabs: haptic tap, no reload on the current tab, warm the others ----------
  tabs.addEventListener('click', e => {
    const a = e.target.closest('a'); if (!a) return;
    buzz('light');
    if (a.getAttribute('aria-current') === 'page' && main) { e.preventDefault(); main.scrollTo({ top: 0, behavior: 'smooth' }); }
  });
  function warm() {
    TABS.forEach(t => { if (t[0] !== tabPath) { const l = document.createElement('link'); l.rel = 'prefetch'; l.href = t[0]; document.head.appendChild(l); } });
  }
  (window.requestIdleCallback || (f => setTimeout(f, 800)))(warm);

  // ---------- results: share, haptics, actions sheet ----------
  function current() {
    const art = document.querySelector('#resultList .rs'); if (!art) return null;
    const t = s => { const n = art.querySelector(s); return n ? n.textContent.trim() : ''; };
    return { name: t('.rs-name'), verdict: t('.rs-verdict strong'), badge: t('.rs-badge'), summary: t('.rs-sum'), art };
  }
  function shareText(r) {
    return 'I checked "' + r.name + '" on NameSift: ' + (r.verdict || r.badge) + '. ' + (r.summary ? r.summary + ' ' : '') +
      'Check your own business name free at ' + SITE;
  }
  async function shareResult() {
    const r = current(); if (!r) return;
    const text = shareText(r), title = 'NameSift: ' + r.name;
    try {
      if (Share) { await Share.share({ title, text, url: SITE, dialogTitle: 'Share this check' }); return; }
      if (navigator.share) { await navigator.share({ title, text, url: SITE }); return; }
    } catch (e) { if (e && /cancel/i.test(String(e.message || e))) return; }
    copy(text, 'Result copied. Paste it anywhere.');
  }
  function copy(text, msg) {
    const done = () => { say(msg); buzz('light'); };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, () => say('Copy didn\'t work on this phone.'));
    else say('Copy didn\'t work on this phone.');
  }
  sheet.addEventListener('click', e => {
    const b = e.target.closest('button[data-act]'); if (!b) return;
    const r = current(); setSheet(false); if (!r) return;
    if (b.dataset.act === 'share') shareResult();
    if (b.dataset.act === 'copy') copy(r.name, 'Name copied.');
    if (b.dataset.act === 'save') {
      const btn = Array.from(document.querySelectorAll('#rsActions button')).find(x => /save/i.test(x.textContent));
      if (btn) { btn.click(); buzz('ok'); } else { say('Open Plans to save checks to your library.'); }
    }
  });
  const shareBtn = top.querySelector('#appShare');
  shareBtn.addEventListener('click', () => { const r = current(); if (!r) return; sheet.querySelector('#appSheetTitle').textContent = r.name; setSheet(true); });
  const list = document.getElementById('resultList');
  if (list) {
    new MutationObserver(() => {
      const r = current(); shareBtn.hidden = !r; top.classList.toggle('has-share', !!r); if (!r) return;
      const v = (r.art.className.match(/v-(\w+)/) || [])[1];
      buzz(v === 'clear' ? 'ok' : v === 'conflict' ? 'bad' : 'warn');
      if (main) requestAnimationFrame(() => { const s = document.getElementById('results'); if (s) main.scrollTo({ top: s.offsetTop - 8, behavior: 'smooth' }); });
    }).observe(list, { childList: true });
  }
  document.addEventListener('submit', () => buzz('medium'), true);

  // ---------- Android back button: sheet, then drawer, then page, then leave ----------
  if (App && App.addListener) {
    App.addListener('backButton', ev => {
      if (sheet.classList.contains('on')) return setSheet(false);
      if (drawer.classList.contains('on')) return setDrawer(false);
      if (path !== '/' && (ev && ev.canGoBack)) return history.back();
      if (path !== '/') { location.href = '/'; return; }
      if (App.minimizeApp) App.minimizeApp().catch(() => App.exitApp && App.exitApp()); else if (App.exitApp) App.exitApp();
    });
  }
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { setSheet(false); setDrawer(false); } });

  // ---------- offline: saved names keep opening ----------
  function net() { root.classList.toggle('bs-offline', !navigator.onLine); }
  window.addEventListener('online', net); window.addEventListener('offline', net); net();
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {});
})();
