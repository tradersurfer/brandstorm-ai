/* Settings page: writes the choices every other page reads (BS.prefs), and clears what this device keeps. */
(function () {
  const $ = id => document.getElementById(id);
  const root = $('settings'); if (!root || !window.BS) return;
  const L = window.BrandStormLibrary, RJ = window.BrandStormRejected;
  const p = BS.prefs.get();
  const say = t => { $('setMsg').textContent = t; };
  root.querySelectorAll('[data-pref]').forEach(el => {
    const k = el.dataset.pref, box = el.type === 'checkbox';
    if (box) el.checked = !!p[k]; else el.value = p[k] || '';
    el.addEventListener('change', () => {
      if (!BS.prefs.set(k, box ? el.checked : el.value)) say("This device wouldn't save that. Private browsing can block saving.");
    });
  });
  function counts() {
    const lib = L.load().items.length, rej = RJ.load().length;
    $('setLib').textContent = lib + ' saved check' + (lib === 1 ? '' : 's');
    $('setRej').textContent = rej + ' name' + (rej === 1 ? '' : 's');
    root.querySelector('[data-wipe=library]').disabled = !lib && !L.load().projects.length;
    root.querySelector('[data-wipe=rejected]').disabled = !rej;
    const pl = L.planState(), name = pl && pl.plan && pl.plan !== 'none' ? L.PLAN_NAME[pl.plan] : 'Free';
    $('setPlan').textContent = name + (BS.usage.line() ? ' · ' + BS.usage.line() : '');
  }
  root.addEventListener('click', e => {
    const w = e.target.closest('[data-wipe]'); if (!w) return;
    const lib = w.dataset.wipe === 'library';
    if (!window.confirm(lib ? 'Delete every saved check and brand project on this device? This can\'t be undone.' : 'Delete every ruled out name on this device? This can\'t be undone.')) return;
    (lib ? L : RJ).wipe(); counts(); say(lib ? 'Your Library is empty.' : 'Your Ruled out list is empty.');
  });
  $('setRefresh').addEventListener('click', () => {
    const go = () => location.replace('/settings?fresh=' + Date.now());
    if (!('caches' in window)) return go();
    caches.keys().then(ks => Promise.all(ks.map(k => caches.delete(k)))).then(go, go);
  });
  if (/[?&]fresh=/.test(location.search)) { history.replaceState(null, '', location.pathname); say('You have the latest version.'); }
  counts();
})();
