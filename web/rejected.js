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
 */
(function () {
  'use strict';
  const KEY = 'brandstorm.rejected.v1';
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
  const CLASSWORD = c => {
    const R = window.BrandStormResults;
    const label = R && R.CLASS && R.CLASS[c.code] ? R.CLASS[c.code] + ' (' + Number(c.code) + ')' : 'class ' + Number(c.code);
    return label + (c.exact ? ' (' + c.exact + ')' : '');
  };
  function item(e) {
    const cl = e.classes || [];
    const ex = cl.filter(c => c.exact), sim = cl.filter(c => !c.exact);
    const where = [ex.length ? 'same name in ' + ex.length + ' class' + (ex.length > 1 ? 'es' : '') : '',
      sim.length ? 'similar names in ' + sim.length + ' more' : ''].filter(Boolean).join(', ');
    return '<li class="v-' + esc(e.verdict) + '"><div class="bs-rej-body"><b>' + esc(e.name) + '</b><span>' +
      esc(WORD[e.verdict] || e.verdict) + ' · checked ' + esc(day(e.checked_at)) + (e.times > 1 ? ' · checked ' + e.times + ' times' : '') +
      (where ? ' · trademarks: ' + esc(where) : '') + '</span>' +
      '<ul>' + (e.reasons || []).map(x => '<li>' + esc(x) + '</li>').join('') +
      (ex.length ? '<li>Same name in: ' + esc(ex.slice(0, 6).map(CLASSWORD).join('; ')) + (ex.length > 6 ? '; and ' + (ex.length - 6) + ' more classes' : '') + '.</li>' : '') +
      (e.partial ? '<li>Not every class was fully read in this check.</li>' : '') + '</ul></div>' +
      '<button type="button" class="bs-del" data-act="rejdel" data-key="' + esc(e.key) + '" aria-label="Take ' + esc(e.name) + ' off the list">✕</button></li>';
  }
  function render() {
    const box = $('bsRejected');
    if (!box) return;
    const all = load().slice(0, cap());
    const list = all.filter(e => filter === 'all' || e.verdict === filter);
    const paid = can('library'), pdf = can('pdf');
    const n = v => all.filter(e => e.verdict === v).length;
    let h = '<div class="bs-tabs" role="tablist">' +
      ['all', 'conflict', 'caution'].map(f => '<button type="button" class="bs-tab' + (filter === f ? ' on' : '') + '" data-act="rejfilter" data-f="' + f + '">' +
        (f === 'all' ? 'All (' + all.length + ')' : WORD[f] + ' (' + n(f) + ')') + '</button>').join('') + '</div>' +
      '<p class="bs-cap">' + all.length + ' of ' + cap() + ' names kept · saved on this device only</p>';
    if (!paid) h += '<p class="bs-lock">Free keeps your last ' + FREE_MAX + ' rejected names. Starter and Pro keep up to ' + PAID_MAX + ' and add a PDF of the list. <a href="/login">Paid already? Log in</a> · <a href="/pricing">See plans</a></p>';
    if (!list.length) {
      h += '<p class="bs-empty">' + (all.length ? 'No names with this verdict.' :
        'No rejected names yet. When a check comes back Reject or Hold, the name and the reasons land here, so you don\'t spend a check on it twice.') + '</p>';
    } else {
      h += '<div class="bs-rej-tools">' + (pdf ? '<button type="button" data-act="rejpdf">PDF of this list</button>' : '') +
        '<button type="button" data-act="rejclear">Clear the list</button></div><ul class="bs-rej">' + list.map(item).join('') + '</ul>';
    }
    box.innerHTML = h;
  }

  function printList() {
    if (!can('pdf')) return;
    const list = load().slice(0, cap()).filter(e => filter === 'all' || e.verdict === filter);
    const area = $('bsPrint');
    if (!area || !list.length) return;
    area.innerHTML = '<header class="bs-print-head"><strong>BrandStorm rejected names</strong><span>' + list.length + ' name' + (list.length > 1 ? 's' : '') +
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

  function onClick(e) {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'rejfilter') { filter = b.dataset.f; render(); }
    else if (act === 'rejdel') remove(b.dataset.key);
    else if (act === 'rejpdf') printList();
    else if (act === 'rejclear' && window.confirm('Clear every rejected name on this device?')) { save([]); render(); }
  }

  function init() {
    const box = $('bsRejected');
    if (box && !box.dataset.bound) { box.addEventListener('click', onClick); box.dataset.bound = '1'; }
    render();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();

  window.BrandStormRejected = { record, find, remove, load, seenNote, changeNote, render, norm, FREE_MAX, PAID_MAX };
})();
