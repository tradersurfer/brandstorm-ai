/* BrandStorm rejected names (v0.6).
 *
 * Every name a check marks REJECT (likely taken) or HOLD (worth a closer
 * look) is kept on this device with the reasons and the trademark classes
 * behind it, so people don't spend a check on a name they already ruled
 * out and can see why each one failed. Like the Library, it lives in this
 * browser's localStorage only. Nothing reaches BrandStorm's servers, and
 * no server storage is used (the Hobby Blob write limit stays untouched).
 *
 * Plans: everyone gets the record and the "you checked this already"
 * warning. Free keeps the last 10 names. Starter and Pro (the Library
 * feature) keep up to 200 and can download the list as a PDF. Gating
 * follows BrandStormLibrary.canUse, so it is open until checkout is live.
 *
 * Tapping a name opens the report saved for it in the Library, on this page
 * and without a new check. A report already on the device opens even when no
 * plan is active: it is the person's own data, only saving needs a plan. A
 * name with no saved report says so and offers to check it again.
 */
(function () {
  'use strict';
  const KEY = 'brandstorm.rejected.v1';
  const RECHECK_KEY = 'brandstorm.recheck.v1';   // name handed to the check form, this tab only
  const FREE_MAX = 10;
  const PAID_MAX = 200;
  const WORD = { conflict: 'Reject', caution: 'Hold' };
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const L = () => window.BrandStormLibrary;
  const can = f => (L() && L().canUse ? L().canUse(f) : true);
  const cap = () => (can('library') ? PAID_MAX : FREE_MAX);
  // "My CEO", "myCEO" and "my-ceo" are the same name to a re-check.
  const norm = name => String(name || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
  const day = iso => { try { return new Date(iso).toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' }); } catch (_) { return ''; } };

  function load() {
    try { const d = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(d) ? d : []; }
    catch (_) { return []; }
  }
  function save(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, cap()))); return true; }
    catch (_) { return false; }
  }

  // Classes a live mark sits in, from the all-class table (or the matches on older results).
  function classesOf(r) {
    const us = r.uspto || {};
    if (Array.isArray(us.classes) && us.classes.length) {
      return us.classes.filter(c => c.state === 'exact' || c.state === 'similar')
        .map(c => ({ code: c.code, state: c.state, exact: c.exact || 0, similar: c.similar || 0 }));
    }
    const out = {};
    (us.matches || []).forEach(m => (m.class_codes || []).forEach(code => {
      const o = out[code] || (out[code] = { code: code, state: 'similar', exact: 0, similar: 0 });
      if (m.kind === 'exact') { o.exact++; o.state = 'exact'; } else o.similar++;
    }));
    return Object.values(out).sort((a, b) => a.code.localeCompare(b.code));
  }

  function entryFrom(r) {
    const cov = (r.uspto || {}).coverage || {};
    return {
      key: norm(r.name), name: r.name, verdict: r.verdict,
      reasons: (r.reasons || []).slice(0, 4),
      classes: classesOf(r),
      partial: cov.complete === false,
      checked_at: r.checked_at || new Date().toISOString(),
      times: 1
    };
  }

  // Called after every fresh check. Returns what changed: 'added' | 'updated' | 'cleared' | null.
  function record(r) {
    if (!r || !r.name) return null;
    const k = norm(r.name);
    const list = load();
    const i = list.findIndex(e => e.key === k);
    if (r.verdict === 'conflict' || r.verdict === 'caution') {
      const e = entryFrom(r);
      if (i !== -1) { e.times = (list[i].times || 1) + 1; list.splice(i, 1); }
      list.unshift(e);
      save(list);
      render();
      return i !== -1 ? 'updated' : 'added';
    }
    if (i !== -1) { list.splice(i, 1); save(list); render(); return 'cleared'; }
    return null;
  }

  function find(name) { const k = norm(name); return k ? load().find(e => e.key === k) || null : null; }
  function remove(key) { save(load().filter(e => e.key !== key)); render(); }

  // The Library check that belongs to a ruled-out name: the very same check when
  // it was saved, otherwise the newest saved check of that name. Null when none.
  function savedChecks() {
    const lib = L() && L().load ? L().load() : null;
    return ((lib && lib.items) || []).filter(i => i && i.result && i.result.name);
  }
  function savedFor(e, items) {
    if (!e) return null;
    const mine = (items || savedChecks()).filter(i => norm(i.result.name) === e.key);
    return mine.find(i => i.result.checked_at === e.checked_at) ||
      mine.sort((a, b) => (Date.parse(b.result.checked_at) || 0) - (Date.parse(a.result.checked_at) || 0))[0] || null;
  }

  // The note shown before spending a check on a name already ruled out.
  function seenNote(e) {
    const why = (e.reasons || [])[0] || '';
    return '<div class="bs-seen" role="status"><strong>You checked ' + esc(e.name) + ' on ' + esc(day(e.checked_at)) +
      ': ' + esc(WORD[e.verdict] || e.verdict) + '.</strong> ' + esc(why) +
      '<br><button type="button" id="bsSeenAgain">Check it again</button><a href="/rejected">See your rejected names →</a></div>';
  }

  // Line under a fresh result saying what happened to the record.
  function changeNote(what, r) {
    if (what === 'added') return 'Added ' + r.name + ' to your rejected names on this device, with the reasons.';
    if (what === 'updated') return 'Updated ' + r.name + ' in your rejected names.';
    if (what === 'cleared') return r.name + ' was on your rejected names. It looks open now, so it came off the list.';
    return '';
  }

  // ---------- the /rejected page ----------
  let filter = 'all';
  let find_ = '', industry = '', sort = 'new';   // find box, industry and order
  const industries = () => (window.NameSiftData || {}).industries || [];
  const inIndustry = (e, id) => { const i = industries().find(x => x.id === id); return !i || (e.classes || []).some(c => i.classes.includes(c.code)); };
  let openKey = null;   // the row without a saved report that is showing its options
  let shownKey = null;  // the row whose report is on the page
  const CLASSWORD = c => {
    const R = window.BrandStormResults;
    const label = R && R.CLASS && R.CLASS[c.code] ? R.CLASS[c.code] + ' (' + Number(c.code) + ')' : 'class ' + Number(c.code);
    return label + (c.exact ? ' (' + c.exact + ')' : '');
  };
  // Shown under a tapped name that has no saved report.
  function noReport(e) {
    return '<div class="bs-rej-none" id="rejnone-' + esc(e.key) + '"><p><strong>This report wasn\'t saved.</strong> Only the reasons above were kept. ' +
      'Checking ' + esc(e.name) + ' again uses one check and gives you a new report. ' +
      (can('library') ? 'Tap Save to Library on it, and it opens from here next time.'
        : 'Saving reports so they open from here comes with Starter or Pro. <a href="/pricing">See plans</a>') + '</p>' +
      '<button type="button" data-act="rejagain" data-key="' + esc(e.key) + '">Check it again</button></div>';
  }
  function item(e, saved) {
    const report = savedFor(e, saved), open = !report && openKey === e.key;
    const cl = e.classes || [];
    const ex = cl.filter(c => c.exact), sim = cl.filter(c => !c.exact);
    const where = [ex.length ? 'same name in ' + ex.length + ' class' + (ex.length > 1 ? 'es' : '') : '',
      sim.length ? 'similar names in ' + sim.length + ' more' : ''].filter(Boolean).join(', ');
    return '<li class="v-' + esc(e.verdict) + '"><div class="bs-rej-main"><div class="bs-rej-body">' +
      '<button type="button" class="bs-rej-open" data-act="rejopen" data-key="' + esc(e.key) + '"' +
      (report ? ' aria-label="Open the saved report for ' + esc(e.name) + '"' : ' aria-expanded="' + open + '" aria-label="' + esc(e.name) + ', report not saved"') +
      '><b>' + esc(e.name) + '</b></button><span>' +
      esc(WORD[e.verdict] || e.verdict) + ' · checked ' + esc(day(e.checked_at)) + (e.times > 1 ? ' · checked ' + e.times + ' times' : '') +
      (where ? ' · trademarks: ' + esc(where) : '') + '</span>' +
      '<ul>' + (e.reasons || []).map(x => '<li>' + esc(x) + '</li>').join('') +
      (ex.length ? '<li>Same name in: ' + esc(ex.slice(0, 6).map(CLASSWORD).join('; ')) + (ex.length > 6 ? '; and ' + (ex.length - 6) + ' more classes' : '') + '.</li>' : '') +
      (e.partial ? '<li>Not every class was fully read in this check.</li>' : '') + '</ul>' +
      '<span class="bs-rej-go' + (report ? ' has' : '') + '" aria-hidden="true">' + (report ? 'Open saved report →' : 'Report not saved ' + (open ? '▴' : '▾')) + '</span></div>' +
      (open ? noReport(e) : '') + '</div>' +
      '<button type="button" class="bs-del" data-act="rejdel" data-key="' + esc(e.key) + '" aria-label="Take ' + esc(e.name) + ' off the list">✕</button></li>';
  }
  function shown(all) {
    const q = find_.trim().toLowerCase();
    return all.filter(e => (filter === 'all' || e.verdict === filter) && (!q || e.name.toLowerCase().includes(q)) && (!industry || inIndustry(e, industry)))
      .sort((a, b) => sort === 'az' ? a.name.localeCompare(b.name) : sort === 'most' ? (b.times || 1) - (a.times || 1) : (Date.parse(b.checked_at) || 0) - (Date.parse(a.checked_at) || 0));
  }
  function render() {
    const box = $('bsRejected');
    if (!box) return;
    const all = load().slice(0, cap());
    const list = shown(all);
    const typing = document.activeElement && document.activeElement.id === 'rejFind' ? document.activeElement.selectionStart : null;
    const saved = savedChecks();
    const paid = can('library'), pdf = can('pdf');
    const n = v => all.filter(e => e.verdict === v).length;
    let h = '<div class="bs-tabs" role="tablist">' +
      ['all', 'conflict', 'caution'].map(f => '<button type="button" class="bs-tab' + (filter === f ? ' on' : '') + '" data-act="rejfilter" data-f="' + f + '">' +
        (f === 'all' ? 'All (' + all.length + ')' : WORD[f] + ' (' + n(f) + ')') + '</button>').join('') + '</div>' +
      '<p class="bs-cap">' + all.length + ' of ' + cap() + ' names kept · saved on this device only</p>';
    if (!paid) h += '<p class="bs-lock">Free keeps your last ' + FREE_MAX + ' rejected names. Starter and Pro keep up to ' + PAID_MAX + ' and add a PDF of the list. <a href="/login">Paid already? Log in</a> · <a href="/pricing">See plans</a></p>';
    // Only industries that a kept name really hit, so no choice comes up empty by itself.
    const hitBy = industries().filter(i => all.some(e => inIndustry(e, i.id)));
    if (all.length > 1 && L() && L().toolbar) h += L().toolbar('rejFind', find_, 'rej', [['', 'Any industry']].concat(hitBy.map(i => [i.id, i.name])), industry, [['new', 'Newest first'], ['az', 'A to Z'], ['most', 'Checked most']], sort);
    if (!list.length) {
      h += '<p class="bs-empty">' + (all.length ? 'No name fits those filters. <button type="button" class="minibtn" data-act="rejreset">Clear filters</button>' :
        'No rejected names yet. When a check comes back Reject or Hold, the name and the reasons land here, so you don\'t spend a check on it twice.') + '</p>';
    } else {
      h += '<div class="bs-rej-tools">' + (pdf ? '<button type="button" data-act="rejpdf">PDF of this list</button>' : '') +
        '<button type="button" data-act="rejclear">Clear the list</button></div><ul class="bs-rej">' + list.map(e => item(e, saved)).join('') + '</ul>';
    }
    box.innerHTML = h;
    if (typing != null && $('rejFind')) { $('rejFind').focus(); $('rejFind').setSelectionRange(typing, typing); }
  }

  function printList() {
    if (!can('pdf')) return;
    const list = shown(load().slice(0, cap()));
    const area = $('bsPrint');
    if (!area || !list.length) return;
    area.innerHTML = '<header class="bs-print-head"><strong>NameSift rejected names</strong><span>' + list.length + ' name' + (list.length > 1 ? 's' : '') +
      ' · made ' + esc(new Date().toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })) + '</span></header>' +
      '<table class="bs-print-sum"><tr><th>Name</th><th>Verdict</th><th>Checked</th><th>Why</th></tr>' +
      list.map(e => '<tr><td>' + esc(e.name) + '</td><td>' + esc(WORD[e.verdict] || e.verdict) + '</td><td>' + esc(day(e.checked_at)) + '</td><td>' +
        esc((e.reasons || []).join(' ')) + ((e.classes || []).length ? ' Classes: ' + esc(e.classes.map(c => Number(c.code)).join(', ')) + '.' : '') + '</td></tr>').join('') +
      '</table><p class="rs-disc">Screening information only. Not legal advice or trademark clearance.</p>';
    document.body.classList.add('bs-printing');
    const done = () => { document.body.classList.remove('bs-printing'); area.innerHTML = ''; window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done);
    setTimeout(() => window.print(), 50);
  }

  function focusRow(key) {
    const box = $('bsRejected');
    const b = box && key ? Array.from(box.querySelectorAll('.bs-rej-open')).find(x => x.dataset.key === key) : null;
    if (b) b.focus();
    return b || null;
  }
  // Opens the saved report under the list, or shows what can be done without one.
  function openRow(key) {
    const e = load().find(x => x.key === key);
    if (!e) return;
    const s = savedFor(e);
    if (!s || !window.BrandStormShow) {
      openKey = openKey === key ? null : key;
      render(); focusRow(key);
      return;
    }
    if (openKey) { openKey = null; render(); }
    shownKey = key;
    const top = $('rejReportTop');
    if (top) {
      const older = s.result.checked_at !== e.checked_at;
      top.innerHTML = '<button type="button" class="bs-rej-back" id="rejBack">← Back to your list</button><p class="bs-cap">The report you saved. No check used.' +
        (older ? ' It is from ' + esc(day(s.result.checked_at)) + '. You last checked this name on ' + esc(day(e.checked_at)) + '.' : '') + '</p>';
      $('rejBack').onclick = closeReport;
    }
    window.BrandStormShow(s.result);
    const h = document.querySelector('#resultList .rs-name');
    if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); }
  }
  function closeReport() {
    const sec = $('results'), list = $('resultList');
    if (sec) sec.classList.remove('show');
    if (list) list.innerHTML = '';
    const b = focusRow(shownKey);
    if (b) b.scrollIntoView({ block: 'center' });
    shownKey = null;
  }
  // Hands the name to the check form on the home page. Nothing runs until they press Check it.
  function checkAgain(key) {
    const e = load().find(x => x.key === key);
    if (!e) return;
    try { sessionStorage.setItem(RECHECK_KEY, e.name); } catch (_) { /* private mode: they type it */ }
    location.href = '/';
  }
  function takeRecheck() {
    try { const n = sessionStorage.getItem(RECHECK_KEY); sessionStorage.removeItem(RECHECK_KEY); return n || ''; }
    catch (_) { return ''; }
  }

  function onClick(e) {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'rejfilter') { filter = b.dataset.f; render(); }
    else if (act === 'rejopen') openRow(b.dataset.key);
    else if (act === 'rejagain') checkAgain(b.dataset.key);
    else if (act === 'rejdel') remove(b.dataset.key);
    else if (act === 'rejreset') { filter = 'all'; find_ = ''; industry = ''; render(); }
    else if (act === 'rejpdf') printList();
    else if (act === 'rejclear' && window.confirm('Clear every rejected name on this device?')) { save([]); render(); }
  }

  function init() {
    const box = $('bsRejected');
    if (box && !box.dataset.bound) {
      box.addEventListener('click', onClick); box.dataset.bound = '1';
      box.addEventListener('input', e => { if (e.target.id === 'rejFind') { find_ = e.target.value; render(); } });
      box.addEventListener('change', e => { const k = e.target.dataset.rej; if (k === 'filter') industry = e.target.value; else if (k === 'sort') sort = e.target.value; else return; render(); });
      const pre = window.BS && BS.pass ? BS.pass.take('rejfind') : null;
      if (pre) find_ = pre;
    }
    render();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

  window.BrandStormRejected = { wipe: () => { save([]); render(); }, record, find, remove, load, seenNote, changeNote, render, norm, savedFor, takeRecheck, FREE_MAX, PAID_MAX };
})();
