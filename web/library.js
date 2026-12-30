/* BrandStorm Library, brand projects and PDF reports (v0.5).
 *
 * Everything here lives in this browser's own storage (localStorage).
 * Nothing is sent to or kept on BrandStorm's servers, so the promise
 * "nothing you search is stored" still holds: the user chooses to keep a
 * check on their own device, and can delete it any time.
 *
 * Plan gating: Library, PDF and 2 projects are Starter features, 5 projects are Pro,
 * and a Full Report unlocks PDF. Paid features stay locked unless
 * /api/plans answers that plans aren't on sale yet (setGating), so a failed
 * or offline answer never opens them. People log in with a one-time link emailed to the
 * address they paid with (/api/login), or straight back from Stripe checkout.
 * The payment email alone no longer unlocks anything. The plan is remembered
 * on this device and checked again once a day.
 */
(function () {
  'use strict';
  const R = window.BrandStormResults;
  const esc = R.esc;
  const KEY = 'brandstorm.library.v1';
  const PROJECT_LIMITS = { starter: 2, pro: 5 };
  const MAX_ITEMS = 200;
  const WORD = { clear: 'Preliminary pass', caution: 'Hold', conflict: 'Reject' };

  const PLAN_KEY = 'brandstorm.plan.v1';
  const RECHECK_MS = 24 * 60 * 60 * 1000;
  let gating = true;
  function planState() {
    try { const p = JSON.parse(localStorage.getItem(PLAN_KEY) || 'null'); return p && typeof p === 'object' ? p : null; }
    catch (_) { return null; }
  }
  // feature: 'library' | 'pdf' | 'projects'
  function canUse(feature) {
    if (!gating) return true;
    const p = planState();
    return !!(p && Array.isArray(p.features) && p.features.indexOf(feature) !== -1);
  }
  // How many brand projects this plan can hold. Extra ones made on Pro stay readable after a move to Starter.
  function maxProjects() {
    if (!gating) return PROJECT_LIMITS.pro;
    const p = planState();
    return canUse('projects') ? (PROJECT_LIMITS[p.plan] || 0) : 0;
  }
  const PLAN_NAME = { pro: 'Pro', starter: 'Starter', report: 'Full Report' };
  function lockNote() {
    return '<p class="bs-lock">Saving to your Library and PDF reports come with Starter or Pro. Starter has 2 brand projects and Pro has 5. ' +
      '<a href="/login">Paid already? Log in</a> · <a href="/pricing">See plans</a></p>';
  }
  function unlock(email) {
    return fetch('/api/unlock', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email }) })
      .then(r => r.json().then(d => ({ ok: r.ok, d: d })))
      .then(({ ok, d }) => {
        if (!ok) throw new Error(d.error || 'Could not check right now.');
        const state = { email: email, plan: d.plan, features: d.features || [], checked: Date.now() };
        try {
          if (d.plan === 'none') localStorage.removeItem(PLAN_KEY); else localStorage.setItem(PLAN_KEY, JSON.stringify(state));
        } catch (_) { /* private mode */ }
        refresh();
        return state;
      });
  }
  function savePlan(state) {
    try {
      // A logged-in device keeps its session even before its plan shows, so it can ask again.
      if (!state || (state.plan === 'none' && !state.session)) localStorage.removeItem(PLAN_KEY); else localStorage.setItem(PLAN_KEY, JSON.stringify(state));
    } catch (_) { /* private mode */ }
    refresh();
    return state;
  }
  function login(action, body) {
    return fetch('/api/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(Object.assign({ action: action }, body)) })
      .then(r => r.json().then(d => ({ ok: r.ok, status: r.status, d: d })));
  }
  // Finish an emailed sign-in link: one use, then this device keeps a session.
  function finishLogin(token) {
    return login('verify', { token: token }).then(({ ok, d }) => {
      if (!ok) throw new Error(d.error || 'Could not log in right now.');
      return savePlan({ plan: d.plan, features: d.features || [], session: d.session, checked: Date.now() });
    });
  }
  // Straight back from Stripe checkout: the session id in the return link logs this
  // device in once. Stripe's confirmation can land a few seconds after the browser does.
  function checkoutLogin(sessionId, tries) {
    tries = tries == null ? 10 : tries;
    return login('checkout', { session_id: sessionId }).then(({ ok, status, d }) => {
      if (ok) return savePlan({ plan: d.plan, features: d.features || [], session: d.session, checked: Date.now() });
      if ((status === 404 && d.pending || status === 429) && tries > 1) return new Promise(r => setTimeout(r, 3000)).then(() => checkoutLogin(sessionId, tries - 1));
      throw new Error(d.error || 'Could not log in right now.');
    });
  }
  // A new subscription can show a moment after the log in. Ask again a few times.
  function waitForPlan(tries) {
    const p = planState();
    if (!p || !p.session || (p.plan && p.plan !== 'none') || tries <= 0) return Promise.resolve(p);
    return new Promise(r => setTimeout(r, 2500)).then(() => login('session', { session: p.session })).then(({ ok, d }) => {
      if (ok && d.plan !== 'none') return savePlan(Object.assign({}, p, { plan: d.plan, features: d.features || [], checked: Date.now() }));
      return waitForPlan(tries - 1);
    });
  }
  function logout() {
    const p = planState();
    savePlan(null);
    if (p && p.session) return login('logout', { session: p.session }).catch(() => {});
    return Promise.resolve();
  }
  function recheck() {
    const p = planState();
    if (!p || Date.now() - (p.checked || 0) <= RECHECK_MS) return;
    if (p.session) {
      login('session', { session: p.session }).then(({ ok, status, d }) => {
        if (ok) savePlan(Object.assign({}, p, { plan: d.plan, features: d.features || [], checked: Date.now() }));
        else if (status === 401) savePlan(null);
      }).catch(() => {});
    } else if (p.email) unlock(p.email).catch(() => {});
  }
  function setGating(on) {
    gating = !!on;
    if (gating) recheck();
    refresh();
  }
  function refresh() { renderLibrary(); if (current) actions(current); if (window.BrandStormRejected) window.BrandStormRejected.render(); }

  function load() {
    try {
      const d = JSON.parse(localStorage.getItem(KEY) || '{}');
      return { items: Array.isArray(d.items) ? d.items : [], projects: Array.isArray(d.projects) ? d.projects : [] };
    } catch (_) { return { items: [], projects: [] }; }
  }
  function save(d) {
    try { localStorage.setItem(KEY, JSON.stringify(d)); return true; }
    catch (_) { return false; }
  }
  const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
  const $ = id => document.getElementById(id);

  let current = null;   // the result on screen
  let filter = 'all';   // library filter: 'all' | project id | 'none'
  let find = '', verdict = '', sort = 'new';   // find box, result filter and order

  // ---------- result sheet actions ----------
  function actions(result) {
    current = result;
    const sec = $('library');
    if (sec) sec.hidden = false;
    const box = $('rsActions');
    if (!box) return;
    const lib = load();
    const saved = lib.items.find(i => sameCheck(i.result, result));
    const opts = lib.projects.map(p => '<option value="' + esc(p.id) + '"' + (saved && saved.project === p.id ? ' selected' : '') + '>' + esc(p.name) + '</option>').join('');
    const canLib = canUse('library'), canPdf = canUse('pdf'), canProj = canUse('projects');
    box.innerHTML =
      (canLib ? '<button type="button" class="primary" id="bsSave">' + (saved ? 'Saved ✓' : 'Save to Library') + '</button>' : '') +
      (canPdf ? '<button type="button" id="bsPdf">PDF report</button>' : '') +
      (canLib && canProj ? '<label class="wide bs-pick"><span>Brand project</span><select id="bsProject"><option value="">No project</option>' + opts +
        (lib.projects.length < maxProjects() ? '<option value="__new">+ New project…</option>' : '') + '</select></label>' : '') +
      (!canLib || !canPdf ? '<div class="wide">' + lockNote() + '</div>' : '') +
      '<button type="button" class="wide" id="bsAgain">Check another name</button>' +
      '<p class="rs-toast" id="bsToast" role="status"></p>';
    if (canLib) $('bsSave').onclick = () => { saveCurrent(); };
    if (canPdf) $('bsPdf').onclick = () => printReport([current], current.name);
    if ($('bsProject')) $('bsProject').onchange = e => {
      let pid = e.target.value;
      if (pid === '__new') {
        askName($('rsActions'), 'Project name, e.g. Coffee shop rename', '', v => {
          const id = v && addProject(v);
          if (id) saveCurrent(id); else actions(current);
        });
        return;
      }
      saveCurrent(pid || '');
    };
    $('bsAgain').onclick = () => { const i = $('nameInput'); if (!i) { location.href = '/'; return; } $('check').scrollIntoView({ behavior: 'smooth' }); i.value = ''; i.focus({ preventScroll: true }); };
  }

  function sameCheck(a, b) { return a && b && a.name === b.name && a.checked_at === b.checked_at; }

  function toast(msg) { const t = $('bsToast'); if (t) t.textContent = msg; }

  function saveCurrent(project) {
    if (!current || !canUse('library')) return;
    const lib = load();
    let item = lib.items.find(i => sameCheck(i.result, current));
    if (!item) {
      item = { id: uid(), name: current.name, verdict: current.verdict, checked_at: current.checked_at, project: '', result: current };
      lib.items.unshift(item);
      lib.items = lib.items.slice(0, MAX_ITEMS);
    }
    if (project !== undefined) item.project = project;
    if (!save(lib)) { toast("This device wouldn't save it. Private browsing can block saving."); return; }
    const p = lib.projects.find(x => x.id === item.project);
    actions(current);
    toast('Saved to your Library' + (p ? ' in ' + p.name : '') + '. It stays on this device only.');
    renderLibrary();
  }

  function addProject(name) {
    if (!canUse('projects')) return null;
    name = String(name || '').trim().slice(0, 40);
    const lib = load();
    if (!name) return null;
    const max = maxProjects();
    if (lib.projects.length >= max) { toast('Your plan holds ' + max + ' brand projects. Delete one to start another' + (max < PROJECT_LIMITS.pro ? ', or move up to Pro for ' + PROJECT_LIMITS.pro : '') + '.'); return null; }
    const p = { id: uid(), name, created: new Date().toISOString() };
    lib.projects.push(p);
    save(lib);
    return p.id;
  }

  // A small inline "name this project" box, so phones never get a pop-up.
  function askName(where, label, value, done) {
    const old = where.querySelector('.bs-ask');
    if (old) old.remove();
    const f = document.createElement('form');
    f.className = 'bs-ask';
    f.innerHTML = '<input maxlength="40" placeholder="' + esc(label) + '" value="' + esc(value || '') + '" aria-label="' + esc(label) + '"><button type="submit">Save</button><button type="button" class="x">Cancel</button>';
    f.onsubmit = e => { e.preventDefault(); const v = f.querySelector('input').value.trim(); f.remove(); if (v) done(v); };
    f.querySelector('.x').onclick = () => { f.remove(); done(null); };
    const tabs = where.querySelector('.bs-tabs');
    if (tabs) tabs.insertAdjacentElement('afterend', f); else where.appendChild(f);
    f.querySelector('input').focus();
  }

  // ---------- PDF report (the browser's own Save as PDF) ----------
  function printReport(results, title) {
    if (!canUse('pdf') || !results.length) return;
    const area = $('bsPrint');
    const when = new Date().toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
    area.innerHTML = '<header class="bs-print-head"><strong>NameSift report</strong><span>' + esc(title) + ' · ' + results.length +
      ' name' + (results.length > 1 ? 's' : '') + ' · made ' + esc(when) + '</span></header>' +
      (results.length > 1 ? '<table class="bs-print-sum"><tr><th>Name</th><th>Verdict</th><th>Checked</th></tr>' +
        results.map(r => '<tr><td>' + esc(r.name) + '</td><td>' + esc(WORD[r.verdict] || r.verdict) + '</td><td>' +
          esc(new Date(r.checked_at).toLocaleDateString()) + '</td></tr>').join('') + '</table>' : '') +
      results.map(r => R.sheet(r)).join('<div class="bs-break"></div>');
    area.querySelectorAll('details').forEach(d => { d.open = true; });
    area.querySelectorAll('.rs-actions,.rs-filter,.rs-ind').forEach(a => a.remove());
    document.body.classList.add('bs-printing');
    const done = () => { document.body.classList.remove('bs-printing'); area.innerHTML = ''; window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done);
    setTimeout(() => window.print(), 50);
  }

  // ---------- Library panel ----------
  function renderLibrary() {
    const box = $('bsLibrary');
    if (!box) return;
    const lib = load();
    const count = lib.items.length;
    const sec = $('library');
    if (sec && !sec.hasAttribute('data-always')) sec.hidden = !count && !current && !lib.projects.length;
    const nav = $('navLibrary');
    if (nav) nav.textContent = 'LIBRARY' + (count ? ' (' + count + ')' : '');
    if (!canUse('library')) {
      // The result card already shows the plan note, so the home page shows it once, not twice.
      if (sec && !sec.hasAttribute('data-always')) { sec.hidden = true; return; }
      box.innerHTML = lockNote(); return;
    }
    const canProj = canUse('projects'), canPdf = canUse('pdf');
    if (filter !== 'all' && filter !== 'none' && !lib.projects.some(p => p.id === filter)) filter = 'all';
    const inProject = lib.items.filter(i => filter === 'all' || (filter === 'none' ? !i.project : i.project === filter));
    const q = find.trim().toLowerCase();
    const items = inProject.filter(i => (!verdict || i.verdict === verdict) && (!q || i.name.toLowerCase().includes(q)))
      .sort((a, b) => sort === 'az' ? a.name.localeCompare(b.name) : (sort === 'old' ? 1 : -1) * ((Date.parse(a.checked_at) || 0) - (Date.parse(b.checked_at) || 0)));
    const typing = document.activeElement && document.activeElement.id === 'bsFind' ? document.activeElement.selectionStart : null;
    const proj = lib.projects.find(p => p.id === filter);
    let h = '<div class="bs-tabs" role="tablist">' +
      tab('all', 'All (' + count + ')') +
      lib.projects.map(p => tab(p.id, p.name + ' (' + lib.items.filter(i => i.project === p.id).length + ')')).join('') +
      (canProj && lib.projects.length < maxProjects() ? '<button type="button" class="bs-tab add" data-act="newproj">+ Project</button>' : '') +
      '</div><p class="bs-cap">' + (canProj ? lib.projects.length + ' of ' + maxProjects() + ' brand projects · ' : '') + 'saved on this device only</p>';
    if (proj) h += '<div class="bs-projbar">' + (items.length && canPdf ? '<button type="button" data-act="projpdf">PDF report for this project</button>' : '') + '<button type="button" data-act="projrename">Rename</button><button type="button" data-act="projdel">Delete project</button></div>';
    if (count) h += toolbar('bsFind', find, 'lib', [['', 'Any result'], ['clear', 'Preliminary pass'], ['caution', 'Hold'], ['conflict', 'Reject']], verdict, [['new', 'Newest first'], ['old', 'Oldest first'], ['az', 'A to Z']], sort);
    if (!items.length && inProject.length) {
      h += '<p class="bs-empty">No saved name fits those filters. <button type="button" class="minibtn" data-act="clearfilters">Clear filters</button></p>';
    } else if (!items.length) {
      h += '<p class="bs-empty">' + (count ? 'Nothing in this project yet. Open a saved check and pick this project.' :
        'Nothing saved yet. Run a check, then tap Save to Library. Saved checks stay on this device, not on our servers.') + '</p>' +
        (count ? '' : '<p class="bs-cap">Here\'s what a saved check looks like:</p><ul class="bs-items bs-sample" aria-label="Sample saved check"><li class="v-caution"><span class="bs-open"><b>Northfield Roasters</b>' +
          '<span>Hold · sample, not a real check' + (canProj ? ' · Coffee shop rename' : '') + '</span></span></li></ul>');
    } else {
      h += '<ul class="bs-items">' + items.map(i => {
        const p = lib.projects.find(x => x.id === i.project);
        return '<li class="v-' + esc(i.verdict) + '"><button type="button" class="bs-open" data-act="open" data-id="' + esc(i.id) + '"><b>' + esc(i.name) +
          '</b><span>' + esc(WORD[i.verdict] || i.verdict) + ' · ' + esc(new Date(i.checked_at).toLocaleDateString()) + (p ? ' · ' + esc(p.name) : '') +
          '</span></button><button type="button" class="bs-del" data-act="del" data-id="' + esc(i.id) + '" aria-label="Delete ' + esc(i.name) + '">✕</button></li>';
      }).join('') + '</ul>';
    }
    box.innerHTML = h;
    if (typing != null && $('bsFind')) { $('bsFind').focus(); $('bsFind').setSelectionRange(typing, typing); }
  }
  // Find box, filter and order for a list. Shared with the Ruled out page.
  function toolbar(id, value, key, filters, on, sorts, order) {
    const pick = (name, label, opts, cur) => '<label class="fld"><span>' + label + '</span><select data-' + key + '="' + name + '">' +
      opts.map(o => '<option value="' + esc(o[0]) + '"' + (o[0] === cur ? ' selected' : '') + '>' + esc(o[1]) + '</option>').join('') + '</select></label>';
    return '<div class="bs-toolbar"><label class="fld wide"><span>Find a name</span><input type="search" id="' + id + '" autocomplete="off" value="' + esc(value) + '"></label>' +
      pick('filter', key === 'rej' ? 'Industry' : 'Result', filters, on) + pick('sort', 'Order', sorts, order) + '</div>';
  }
  function tab(id, label) {
    return '<button type="button" class="bs-tab' + (filter === id ? ' on' : '') + '" data-act="filter" data-id="' + esc(id) + '">' + esc(label) + '</button>';
  }

  function onLibraryClick(e) {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const lib = load();
    const act = b.dataset.act, id = b.dataset.id;
    if (act === 'clearfilters') { find = ''; verdict = ''; renderLibrary(); }
    else if (act === 'filter') { filter = id; renderLibrary(); }
    else if (act === 'newproj') {
      askName($('bsLibrary'), 'Project name, e.g. Coffee shop rename', '', v => {
        const pid = v && addProject(v);
        if (pid) { filter = pid; renderLibrary(); if (current) actions(current); }
      });
    }
    else if (act === 'open') {
      const it = lib.items.find(i => i.id === id);
      if (it && window.BrandStormShow) window.BrandStormShow(it.result);
    } else if (act === 'del') {
      const it = lib.items.find(i => i.id === id);
      if (it && window.confirm('Delete ' + it.name + ' from your Library?')) {
        lib.items = lib.items.filter(i => i.id !== id); save(lib); renderLibrary();
        if (current && sameCheck(it.result, current)) actions(current);
      }
    } else if (act === 'projpdf') {
      const p = lib.projects.find(x => x.id === filter);
      const rs = lib.items.filter(i => i.project === filter).map(i => i.result);
      if (p && rs.length) printReport(rs, p.name);
    } else if (act === 'projrename') {
      const p = lib.projects.find(x => x.id === filter);
      if (p) askName($('bsLibrary'), 'New project name', p.name, v => {
        const d = load(); const q = d.projects.find(x => x.id === p.id);
        if (q && v) { q.name = v.slice(0, 40); save(d); renderLibrary(); if (current) actions(current); }
      });
    } else if (act === 'projdel') {
      const p = lib.projects.find(x => x.id === filter);
      if (p && window.confirm('Delete the project ' + p.name + '? Its saved checks stay in your Library.')) {
        lib.projects = lib.projects.filter(x => x.id !== p.id);
        lib.items.forEach(i => { if (i.project === p.id) i.project = ''; });
        save(lib); filter = 'all'; renderLibrary(); if (current) actions(current);
      }
    }
  }

  let bound = false;
  function init() {
    const box = $('bsLibrary');
    if (box && !bound) {
      box.addEventListener('click', onLibraryClick);
      box.addEventListener('input', e => { if (e.target.id === 'bsFind') { find = e.target.value; renderLibrary(); } });
      box.addEventListener('change', e => { const k = e.target.dataset.lib; if (k === 'filter') verdict = e.target.value; else if (k === 'sort') sort = e.target.value; else return; renderLibrary(); });
      bound = true;
    }
    renderLibrary();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

  window.BrandStormLibrary = { toolbar, wipe: () => { save({ items: [], projects: [] }); refresh(); }, actions, renderLibrary, printReport, load, maxProjects, setGating, unlock, login, finishLogin, checkoutLogin, waitForPlan, logout, planState, canUse, PLAN_NAME };
})();
