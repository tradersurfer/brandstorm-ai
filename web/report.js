/* Full report page (/report): check this device's credit, run the deep screen, show and print it. */
(function () {
  const $ = id => document.getElementById(id);
  const esc = t => String(t == null ? '' : t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const link = (url, text) => url && /^https:\/\//.test(url)
    ? '<a href="' + esc(url) + '" target="_blank" rel="noopener nofollow">' + esc(text) + ' ↗</a>' : esc(text);
  const LIGHT = { green: 'Green: nothing close found', yellow: 'Yellow: possible, with care', red: 'Red: stop and rethink' };
  const STATUS = { ok: 'Searched', taken: 'Taken', available: 'Free', open: 'Open', unknown: "Didn't answer", manual: 'Not checked (open the link)', skipped: 'Skipped (run limit)' };
  const STRENGTH = { strong: 'Strong', medium: 'Medium', weak: 'Weak' };

  function session() {
    const p = window.BrandStormLibrary && BrandStormLibrary.planState ? BrandStormLibrary.planState() : null;
    return p && p.session ? p.session : '';
  }
  function api(body) {
    return fetch('/api/report', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(Object.assign({ account: { session: session() } }, body)) })
      .then(r => r.json().catch(() => ({})).then(d => ({ ok: r.ok, status: r.status, d: d })));
  }
  function gate(text, links) {
    $('frGateText').textContent = text; $('frGateLinks').hidden = !links; $('frForm').hidden = true;
  }
  function creditLine(s) {
    if (s.preview) return 'Preview mode: reports run without a credit here.';
    const parts = [];
    if (s.credits_left) parts.push(s.credits_left + ' Full report' + (s.credits_left > 1 ? 's' : '') + ' ready to use');
    if (s.reruns_left) parts.push(s.reruns_left + ' free re-run of a name you screened in the last 7 days');
    return parts.join(' · ');
  }
  function status() {
    return api({ action: 'status' }).then(({ ok, status, d }) => {
      if (status === 401) return gate('Log in on this device to use your Full report. Buyers are logged in straight from checkout.', true);
      if (!ok) return gate(d.error || "Couldn't check your Full report right now. Try again shortly.", true);
      if (!d.credits_left && !d.reruns_left && !d.preview) return gate('No Full report is waiting on this login yet.', true);
      $('frGate').hidden = true; $('frForm').hidden = false; $('frCredit').textContent = creditLine(d);
    }).catch(() => gate("Couldn't reach NameSift. Check your connection and reload.", false));
  }

  // ---------- rendering ----------
  function section(title, inner, open) {
    return '<details class="fr-sec"' + (open ? ' open' : '') + '><summary>' + esc(title) + '</summary>' + inner + '</details>';
  }
  function riskList(rs) {
    if (!rs.length) return '<p>No conflicts scored in the checks that answered.</p>';
    return '<ol class="fr-risks">' + rs.map(r => '<li><b>' + link(r.url, r.title) + '</b><span>' + esc(r.why) + '</span><small>' + esc(r.source) + '</small></li>').join('') + '</ol>';
  }
  function variantTable(vs) {
    if (!vs.length) return '<p>No extra spellings to screen for this name.</p>';
    return '<table class="fr-tbl"><tr><th>Spelling</th><th>Why</th><th>Live exact marks</th></tr>' + vs.map(v => {
      const ms = v.exact_marks || [];
      const cell = v.status !== 'ok' ? "Didn't answer" : ms.length
        ? ms.slice(0, 3).map(m => link(m.tsdr_url, m.wordmark + ' · class ' + (m.class_codes || []).map(c => +c).join(', '))).join('<br>') : 'None';
      return '<tr><td>' + link(v.search_url, v.variant) + '</td><td>' + esc(v.why) + '</td><td>' + cell + '</td></tr>';
    }).join('') + '</table>';
  }
  function sourceBlocks(ss) {
    const groups = {};
    ss.forEach(s => { (groups[s.group] = groups[s.group] || []).push(s); });
    const NAMES = { business: 'Companies and businesses', code: 'Code and packages', plugins: 'Plugin and extension stores', reference: 'Reference', web: 'Web', launches: 'Launch sites', marketplaces: 'Marketplaces' };
    return Object.keys(groups).map(g => '<h4>' + esc(NAMES[g] || g) + '</h4><ul class="fr-src">' + groups[g].map(s => {
      const hits = (s.hits || []).filter(h => h.exact).slice(0, 3);
      const what = s.status === 'ok'
        ? (s.exact ? hits.map(h => link(h.url, h.title)).join(', ') : (s.count ? s.count + ' results, none with this exact name' : 'Nothing found'))
        : (STATUS[s.status] || s.status);
      return '<li><b>' + link(s.search_url, s.label) + '</b> <span class="fr-st fr-' + esc(s.status) + (s.exact ? ' fr-hit' : '') + '">' + what + '</span></li>';
    }).join('') + '</ul>').join('');
  }
  function methods(ms) {
    return '<table class="fr-tbl fr-log"><tr><th>Check</th><th>Searched</th><th>Result</th></tr>' + ms.map(m =>
      '<tr><td>' + esc(m.tier) + ' · ' + esc(m.what) + '</td><td>' + link(m.url, m.query) + '</td><td>' + esc(STATUS[m.status] || m.status)
      + (m.count != null ? ' (' + esc(m.count) + ')' : '') + (m.note ? '<br><small>' + esc(m.note) + '</small>' : '') + '</td></tr>').join('') + '</table>';
  }
  function render(r) {
    const v = r.verdict || {}, st = r.strength || {}, c = r.counts || {};
    const when = r.checked_at ? new Date(r.checked_at).toLocaleString() : '';
    let h = '<article class="fr-report" id="frReport">'
      + '<header class="fr-head fr-' + esc(v.level) + '"><small>NameSift Full report · ' + esc(when) + '</small>'
      + '<h2>' + esc(r.name) + '</h2><strong class="fr-light">' + esc(LIGHT[v.level] || v.level) + '</strong><p>' + esc(v.summary) + '</p>'
      + '<p class="fr-counts">' + esc(c.searches) + ' searches · ' + esc(c.answered) + ' answered · ' + esc(c.unknown) + " didn't answer · " + esc(c.not_checked) + ' not checked</p></header>';
    h += '<section class="fr-block"><h3>Riskiest conflicts</h3>' + riskList(v.riskiest || []) + '</section>';
    if ((v.not_checked || []).length) h += '<section class="fr-block"><h3>What couldn\'t be checked</h3><p>These kept the verdict from being green: ' + v.not_checked.map(esc).join(', ') + '.</p></section>';
    h += '<section class="fr-block"><h3>Name strength: ' + esc(STRENGTH[st.level] || st.level) + '</h3><p>' + esc(st.summary) + '</p>'
      + (st.points || []).map(p => '<p>' + esc(p) + '</p>').join('') + '<p class="hint small">' + esc(st.note) + '</p></section>';
    h += section('Spellings screened (' + (r.variants || []).length + ')', variantTable(r.variants || []), true);
    h += section('Common-law sweep', sourceBlocks(r.sources || []), true);
    h += section('Methods log: every search', methods(r.methods || []), false);
    h += '<section class="fr-block fr-legal"><p><b>' + esc(r.attorney_note) + '</b></p><p class="hint small">' + esc(r.disclaimer) + '</p></section>';
    h += '<p class="pnav"><button type="button" class="startcta" id="frPdf">Save as PDF</button></p></article>';
    $('frOut').innerHTML = h;
    $('frPdf').onclick = () => {
      const area = $('bsPrint'); area.innerHTML = $('frReport').outerHTML;
      area.querySelectorAll('details').forEach(d => { d.open = true; });
      area.querySelector('#frPdf').remove();
      document.body.classList.add('bs-printing');
      const done = () => { document.body.classList.remove('bs-printing'); area.innerHTML = ''; window.removeEventListener('afterprint', done); };
      window.addEventListener('afterprint', done); setTimeout(() => window.print(), 50);
    };
    $('frOut').scrollIntoView({ behavior: 'smooth' });
  }

  const form = $('frForm');
  if (!form) return;
  form.addEventListener('submit', e => {
    e.preventDefault();
    const name = $('frName').value.trim(); if (!name) return;
    const btn = $('frRun'), err = $('frError');
    err.hidden = true; btn.disabled = true; btn.textContent = 'Screening… up to two minutes';
    api({ action: 'run', name: name,
      classes: $('frClasses').value.split(/[^0-9]+/).filter(Boolean),
      states: $('frStates').value.split(/[^A-Za-z]+/).filter(Boolean) })
      .then(({ ok, d }) => {
        if (!ok) throw new Error(d.error || "The report didn't finish. Your report wasn't used.");
        render(d);
        if (d.credit && d.credit.kind !== 'preview') $('frCredit').textContent = creditLine(d.credit) || 'No Full report left on this login.';
      })
      .catch(x => { err.textContent = x.message || "The report didn't finish. Your report wasn't used."; err.hidden = false; })
      .finally(() => { btn.disabled = false; btn.textContent = 'Run my Full report'; });
  });
  status();
})();
