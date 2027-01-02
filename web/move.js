/* One-time move of what this browser saved at NameSift's first address.
 *
 * Browsers keep saved data per address, so the Library, Ruled out list, settings and the
 * logged-in plan from brandstorm.jecigroup.co don't show at namesift.jecigroup.co by
 * themselves. On the first visit here this opens the old address's /move page in a hidden
 * frame, which hands those four items to this address and no other. They go from browser
 * storage to browser storage and never to a server. The old copy is removed only after the
 * new one has been read back. If the old address can't be reached, the next visit tries again. */
(function () {
  const NEW = 'https://namesift.jecigroup.co', OLD = 'https://brandstorm.jecigroup.co';
  const DONE = 'namesift.moved.v1';
  const LIB = 'brandstorm.library.v1', REJ = 'brandstorm.rejected.v1', PLAN = 'brandstorm.plan.v1', SET = 'namesift.settings.v1';
  const MAX = 200;

  const parse = (s, d) => { try { return JSON.parse(s) || d; } catch (_) { return d; } };
  const list = v => (Array.isArray(v) ? v : []);
  const real = p => !!(p && p.plan && p.plan !== 'none');

  // Join what was saved there with what is already here. Nothing here is replaced, except
  // that the newer of two entries for the same ruled out name wins.
  function merge(here, there) {
    const out = {};
    if (there[LIB]) {
      const a = parse(here[LIB], {}), b = parse(there[LIB], {});
      const same = x => x.name + '|' + x.checked_at, seen = new Set(list(a.items).map(same)), ids = new Set(list(a.projects).map(p => p.id));
      out[LIB] = JSON.stringify({
        items: list(a.items).concat(list(b.items).filter(x => !seen.has(same(x)))).slice(0, MAX),
        projects: list(a.projects).concat(list(b.projects).filter(p => !ids.has(p.id)))
      });
    }
    if (there[REJ]) {
      const by = new Map();
      list(parse(here[REJ], [])).concat(list(parse(there[REJ], []))).forEach(x => {
        const was = by.get(x.key);
        if (!was || (Date.parse(x.checked_at) || 0) > (Date.parse(was.checked_at) || 0)) by.set(x.key, x);
      });
      out[REJ] = JSON.stringify(Array.from(by.values()).sort((x, y) => (Date.parse(y.checked_at) || 0) - (Date.parse(x.checked_at) || 0)).slice(0, MAX));
    }
    const mine = parse(here[PLAN], null), theirs = parse(there[PLAN], null);
    if (theirs && !real(mine) && (real(theirs) || !mine)) out[PLAN] = there[PLAN];
    if (there[SET] && !here[SET]) out[SET] = there[SET];
    return out;
  }
  window.NameSiftMove = { merge };

  if (location.origin !== NEW) return;
  // A log in link or checkout return is finishing on this page. Leave it alone; the next page moves things.
  if (/[?&](checkout|token)=/.test(location.search)) return;
  try { if (localStorage.getItem(DONE)) return; } catch (_) { return; }

  function start() {
    const frame = document.createElement('iframe');
    frame.hidden = true; frame.title = ''; frame.setAttribute('aria-hidden', 'true'); frame.src = OLD + '/move';
    const stop = () => { window.removeEventListener('message', onMessage); frame.remove(); };
    const late = setTimeout(stop, 15000);
    function onMessage(e) {
      if (e.origin !== OLD || e.source !== frame.contentWindow || !e.data || e.data.type !== 'namesift-move') return;
      clearTimeout(late);
      window.removeEventListener('message', onMessage);
      let changed = false;
      try {
        const here = {}; [LIB, REJ, PLAN, SET].forEach(k => { here[k] = localStorage.getItem(k); });
        const out = merge(here, e.data.saved || {});
        Object.keys(out).forEach(k => {
          localStorage.setItem(k, out[k]);
          if (localStorage.getItem(k) !== out[k]) throw new Error('not saved');
          if (out[k] !== here[k]) changed = true;
        });
        localStorage.setItem(DONE, new Date().toISOString());
      } catch (_) { frame.remove(); return; }   // no room or private mode: the old copy stays where it is
      frame.contentWindow.postMessage({ type: 'namesift-moved' }, OLD);
      setTimeout(() => {
        frame.remove();
        if (!changed) return;
        if (/^\/(library|rejected|settings|login|restore|report)\/?$/.test(location.pathname)) location.reload();
        else if (window.BrandStormLibrary) BrandStormLibrary.renderLibrary();
      }, 300);
    }
    window.addEventListener('message', onMessage);
    document.body.appendChild(frame);
  }
  if (document.readyState === 'complete') start(); else window.addEventListener('load', start);
})();
