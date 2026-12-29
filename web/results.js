/* NameSift results sheet (v0.5): plain English, phone first.
 * Turns one /api/check result into: a verdict in words, a five-check
 * scorecard, "what this means", "what to do next", and one fold-out
 * section per check. Rules kept from the trust contract: unknown stays
 * unknown, nothing turns green without a real signal, and a
 * PRELIMINARY PASS is never called a clearance.
 */
(function () {
  'use strict';

  function esc(s) {
    return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  // Short, plain labels for the 45 Nice classes.
  const CLASS = {
    '001': 'Chemicals', '002': 'Paints', '003': 'Cosmetics & cleaning', '004': 'Oils & fuels',
    '005': 'Medicine & supplements', '006': 'Metal goods', '007': 'Machines', '008': 'Hand tools',
    '009': 'Software & electronics', '010': 'Medical devices', '011': 'Lighting & appliances',
    '012': 'Vehicles', '013': 'Firearms & fireworks', '014': 'Jewelry & watches', '015': 'Music instruments',
    '016': 'Paper & print', '017': 'Rubber & plastics', '018': 'Bags & leather', '019': 'Building materials',
    '020': 'Furniture', '021': 'Kitchen & housewares', '022': 'Rope & canvas', '023': 'Yarn & thread',
    '024': 'Textiles', '025': 'Clothing', '026': 'Sewing notions', '027': 'Rugs & flooring',
    '028': 'Toys & sports gear', '029': 'Meat, dairy & prepared food', '030': 'Coffee, bakery & snacks',
    '031': 'Fresh produce & plants', '032': 'Beer & soft drinks', '033': 'Wine & spirits', '034': 'Tobacco & cannabis accessories',
    '035': 'Business & advertising', '036': 'Finance, insurance & real estate', '037': 'Construction & repair',
    '038': 'Telecom', '039': 'Travel & delivery', '040': 'Manufacturing services', '041': 'Education & entertainment',
    '042': 'Tech & software services', '043': 'Restaurants & lodging', '044': 'Health & beauty services',
    '045': 'Legal & personal services'
  };
  const cls = c => CLASS[c] ? CLASS[c] + ' (' + Number(c) + ')' : 'class ' + c;
  const clsList = (codes, max) => {
    const uniq = [...new Set(codes)].sort();
    const shown = uniq.slice(0, max || 3).map(cls).join(', ');
    return uniq.length > (max || 3) ? shown + ' and ' + (uniq.length - (max || 3)) + ' more' : shown;
  };

  // Chip states: open, look, taken, unknown.
  const CHIP = {
    open: ['✓', 'Looks open'],
    look: ['!', 'Take a look'],
    taken: ['✕', 'In use'],
    unknown: ['?', "Couldn't check"]
  };
  const VERDICT = {
    clear: ['PRELIMINARY PASS', 'Looks open so far',
      "Nothing we could check is using this name. Some checks couldn't answer, so this is a first pass, not a green light."],
    caution: ['HOLD', 'Worth a closer look',
      'Something already uses this name or its main word. It may still work for you, but look at the items below first.'],
    conflict: ['REJECT', 'Likely taken',
      'A live trademark already uses this exact name. Using it could start a dispute, so most people pick another name.']
  };

  function handle(r) { return String(r.compact || '').toLowerCase(); }

  // ---------- one function per check: {state, summary, html, notes[], next[]} ----------

  // All 45 classes at a glance: which ones a live mark sits in, and whether
  // the empty ones were really read. 'none' only when every live mark was read.
  function classGrid(us) {
    const rows = us.classes || [];
    if (!rows.length) return '';
    const cov = us.coverage || {};
    const hit = rows.filter(c => c.state === 'exact' || c.state === 'similar');
    const rest = rows.length - hit.length;
    const TIP = { exact: 'same name', similar: 'similar name', none: 'no live match', unchecked: 'not fully checked' };
    let h = '<details class="rs-clsall"><summary>All 45 kinds of products and services</summary><ul class="rs-clslist" aria-label="Trademark classes">' + rows.map(c =>
      '<li class="k-' + esc(c.state) + '"><b>' + esc(CLASS[c.code] || 'Class ' + Number(c.code)) + '</b><span>' + TIP[c.state] + ' · class ' + Number(c.code) + '</span></li>').join('') + '</ul></details>';
    const ex = hit.filter(c => c.exact).sort((a, b) => b.exact - a.exact);
    const sim = hit.filter(c => !c.exact).sort((a, b) => b.similar - a.similar);
    if (ex.length) {
      h += '<p class="rs-sub">Same name in ' + ex.length + ' class' + (ex.length > 1 ? 'es' : '') + '</p><ul class="rs-marks">' + ex.slice(0, 8).map(c => '<li><b>' + esc(cls(c.code)) + '</b><span>' +
        c.exact + ' with this exact name' + (c.similar ? ' · ' + c.similar + ' similar' : '') + '</span></li>').join('') + '</ul>' +
        (ex.length > 8 ? '<p class="rs-more">Also the same name in ' + esc(ex.slice(8).map(c => cls(c.code)).join(', ')) + '.</p>' : '');
    }
    if (sim.length) {
      h += '<p class="rs-sub">Similar names only, in ' + sim.length + ' class' + (sim.length > 1 ? 'es' : '') + '</p><p>' +
        esc(sim.slice(0, 10).map(c => cls(c.code) + ' · ' + c.similar).join('; ')) + (sim.length > 10 ? '; and ' + (sim.length - 10) + ' more' : '') + '.</p>';
    }
    if (cov.complete) {
      h += '<p>' + (hit.length ? 'No live match in the other ' + rest + ' classes. ' : 'No live match in any of the 45 classes. ') +
        (!cov.total ? 'No live mark contains this name.' : cov.total === 1 ? 'We read the one live mark that contains this name.'
          : 'We read all ' + esc(cov.total) + ' live marks that contain this name.') + '</p>';
    } else {
      h += '<p>USPTO lists ' + esc(cov.total) + ' live marks that contain this name. We read the ' + esc(cov.read) +
        ' closest ones, so the ' + rest + ' classes without a match above aren\'t fully checked. Search them on USPTO before you count on them.</p>';
    }
    return h;
  }

  // One industry at a time, read from the 45-class table already in the result. Costs no check.
  const industries = () => (window.NameSiftData || {}).industries || [];
  function industryOf(codes) {
    const key = (codes || []).slice().sort().join();
    return key ? industries().find(i => i.classes.slice().sort().join() === key) || null : null;
  }
  function industryFilter(us) {
    const rows = us.classes || [];
    if (!rows.length || !industries().length) return '';
    const mine = industryOf(us.target_classes);
    const data = JSON.stringify(rows.map(c => [c.code, c.state, c.exact || 0, c.similar || 0]));
    return '<div class="rs-ind"><label><span>Show matches for</span><select data-rows="' + esc(data) + '"><option value="">Every kind of business</option>' +
      industries().map(i => '<option value="' + esc(i.id) + '"' + (mine && mine.id === i.id ? ' selected' : '') + '>' + esc(i.name) + '</option>').join('') + '</select></label><div class="rs-indout"></div></div>';
  }
  function industryLines(id, rows) {
    const ind = industries().find(i => i.id === id);
    if (!ind) return '';
    const pick = ind.classes.map(c => rows.find(x => x[0] === c)).filter(Boolean);
    const hits = pick.filter(x => x[2] || x[3]).length;
    return '<p>' + (hits ? (hits === pick.length ? 'Matches in every class this business uses.' : 'Matches in ' + hits + ' of the ' + pick.length + ' classes this business uses.') :
      (pick.some(x => x[1] === 'unchecked') ? 'No match read so far, but not every class was fully checked.' : 'No live mark has this full name in the class' + (pick.length > 1 ? 'es' : '') + ' this business uses.')) + '</p><ul>' +
      pick.map(x => '<li class="k-' + esc(x[1]) + '"><b>' + esc(cls(x[0])) + '</b><span>' + (x[2] || x[3] ? [x[2] ? x[2] + ' with this exact name' : '', x[3] ? x[3] + ' similar' : ''].filter(Boolean).join(', ')
        : (x[1] === 'unchecked' ? 'not fully checked' : 'no live match')) + '</span></li>').join('') + '</ul>';
  }

  function trademark(r) {
    const us = r.uspto || {};
    const out = { title: 'Trademarks (USPTO)', notes: [], next: [] };
    if (us.status === 'unknown' || us.status === 'error') {
      out.state = 'unknown';
      out.summary = "The USPTO search didn't answer, so trademarks weren't checked.";
      out.html = '<p>Nothing was guessed. Try the check again in a few minutes.</p>';
      out.notes.push("The trademark search didn't answer, so trademarks are unchecked.");
      return out;
    }
    const m = us.matches || [];
    const exact = m.filter(x => x.kind === 'exact');
    const similar = m.filter(x => x.kind !== 'exact');
    const kws = (us.key_words || []);
    const kwHits = kws.filter(k => k.count);
    const kwUnknown = kws.filter(k => k.status === 'unknown');
    const cov = us.coverage || {};
    const partial = cov.total != null && cov.complete === false;
    const counts = us.match_counts || {};
    const nExact = Math.max(exact.length, counts.exact || 0), nSimilar = Math.max(similar.length, counts.similar || 0);
    out.state = exact.length ? 'taken' : (similar.length || kwHits.length || kwUnknown.length || partial ? 'look' : 'open');
    out.summary = exact.length
      ? nExact + ' live trademark' + (nExact > 1 ? 's use' : ' uses') + ' this exact name.'
      : (kwHits.length ? 'No exact match, but its main word is already a trademark.'
        : (similar.length ? 'No exact match. ' + nSimilar + ' similar name' + (nSimilar > 1 ? 's' : '') + ' found.'
          : (partial ? 'No exact match in the ' + cov.read + ' closest of ' + cov.total + ' live marks. Not every class was fully read.'
            : 'No live trademark uses this name in any class.')));

    const markLine = x => '<li><b>' + esc(x.wordmark) + '</b><span>' + esc(clsList(x.class_codes || [], 2)) +
      (x.in_target ? ' · <em>your class</em>' : '') + '</span>' +
      (x.tsdr_url ? '<a href="' + esc(x.tsdr_url) + '" target="_blank" rel="noopener">See the record ↗</a>' : '') + '</li>';
    let h = '';
    if (exact.length) h += '<p class="rs-sub">Same name</p><ul class="rs-marks">' + exact.slice(0, 5).map(markLine).join('') + '</ul>' +
      (nExact > 5 ? '<p class="rs-more">+' + (nExact - 5) + ' more with this exact name</p>' : '');
    kws.forEach(k => {
      const W = esc(k.word.toUpperCase());
      if (k.status === 'unknown') { h += '<p class="rs-sub">The word ' + W + ' on its own</p><p>That search didn\'t answer, so it stays unchecked.</p>'; return; }
      if (!k.count) { h += '<p class="rs-sub">The word ' + W + ' on its own</p><p>No live trademark is just ' + W + '.</p>'; return; }
      const codes = k.marks.flatMap(x => x.class_codes || []);
      h += '<p class="rs-sub">The word ' + W + ' on its own · ' + k.count + (k.capped ? '+' : '') + ' live mark' + (k.count > 1 ? 's' : '') + '</p>' +
        '<p>Covers ' + esc(clsList(codes, 4)) + '. A name built on a word someone already owns can still be challenged, even with extra words added.</p>' +
        '<ul class="rs-marks">' + k.marks.slice(0, 3).map(markLine).join('') + '</ul>';
    });
    if (similar.length) h += '<p class="rs-sub">Similar spelling or sound</p><ul class="rs-marks">' + similar.slice(0, 4).map(markLine).join('') + '</ul>';
    const hist = us.history || [];
    if (hist.length) h += '<p class="rs-sub">Old marks, no longer active</p><ul class="rs-marks dim">' + hist.slice(0, 3).map(markLine).join('') + '</ul>';
    h = industryFilter(us) + h + classGrid(us);
    if (!h) h = '<p>Searched every class for: ' + esc((us.method_detail || '').split('spellings searched: ')[1] || r.name) + '.</p>';
    h += '<p class="rs-why">Trademarks protect a name for certain kinds of products or services, called classes. The same name can live in different classes, but the same class, or a famous name, is a real risk.</p>';
    out.html = h;

    if (exact.length) {
      const t = exact.filter(x => x.in_target);
      out.notes.push(nExact + ' live trademark' + (nExact > 1 ? 's' : '') + ' already use' + (nExact > 1 ? '' : 's') + ' this exact name, in ' + clsList(exact.flatMap(x => x.class_codes || []), 3) + (t.length ? ', including your class' : '') + '.');
      out.next.push('Open the USPTO record for ' + exact[0].wordmark + ' and compare what it covers with what you sell.');
    }
    kwHits.forEach(k => {
      const kc = new Set(k.marks.flatMap(x => x.class_codes || []));
      const kt = k.marks.filter(x => x.in_target).length;
      out.notes.push('The word ' + k.word.toUpperCase() + ' on its own is a live trademark ' + k.count + (k.capped ? '+' : '') + ' time' + (k.count > 1 ? 's' : '') +
        (kc.size > 3 ? ', across ' + kc.size + ' kinds of products and services' : ', in ' + clsList([...kc], 3)) + (kt ? ', including ' + kt + ' in your class' : '') + '.');
      out.next.push('Look at the ' + k.word.toUpperCase() + ' trademarks closest to what you do, or build the name on a different main word.');
    });
    kwUnknown.forEach(k => out.notes.push('The search for the word ' + k.word.toUpperCase() + ' on its own didn\'t answer.'));
    if (partial && !exact.length) out.notes.push('USPTO has ' + cov.total + ' live marks containing this name and we read the ' + cov.read + ' closest, so some classes weren\'t fully checked.');
    if (similar.length && !exact.length) out.notes.push(similar.length + ' trademark' + (similar.length > 1 ? 's are' : ' is') + ' close in spelling or sound.');
    return out;
  }

  function domains(r) {
    const d = ((r.domain || {}).tlds) || {};
    const c = handle(r);
    const out = { title: 'Website addresses', notes: [], next: [] };
    const ents = Object.entries(d);
    const word = { available: ['open', 'Looks open'], taken: ['taken', 'Has a website'], unknown: ['unknown', 'No answer'] };
    if (!ents.length || ents.every(([, v]) => v === 'unknown')) {
      out.state = 'unknown'; out.summary = "The address check didn't answer.";
    } else {
      const taken = ents.filter(([, v]) => v === 'taken').map(([t]) => '.' + t);
      out.state = d.com === 'taken' ? 'taken' : (taken.length ? 'look' : 'open');
      out.summary = !taken.length ? 'No website answers at any of the ' + ents.length + ' addresses.'
        : (d.com === 'taken' ? c + '.com already has a website.' : 'In use: ' + taken.join(', ') + '. The .com looks open.');
      if (d.com === 'taken') out.notes.push(c + '.com already has a website.');
    }
    out.html = '<ul class="rs-pills">' + ents.map(([t, v]) => {
      const w = word[v] || word.unknown;
      return '<li class="p-' + w[0] + '"><b>' + esc(c) + '.' + esc(t) + '</b><span>' + w[1] + '</span></li>';
    }).join('') + '</ul><p class="rs-why">"Looks open" means no website answers at that address. It can still be registered and parked, so confirm at the registrar you trust before you count on it.</p>';
    return out;
  }

  function registries(r) {
    const st = r.state || {};
    const ents = Object.entries(st.states || {});
    const out = { title: 'Business registries', notes: [], next: [] };
    if (st.status === 'not_requested' || !ents.length) {
      out.state = 'unknown';
      out.summary = 'Not checked. Add the states you care about to get each state\'s search.';
      out.html = '<p>' + esc(r.national_note || 'There is no single national business-name registry in the US; each state keeps its own.') + '</p>';
      return out;
    }
    const exact = ents.filter(([, x]) => x.check === 'live' && x.exact);
    const similar = ents.filter(([, x]) => x.check === 'live' && !x.exact && (x.evidence || []).length);
    const live = ents.filter(([, x]) => x.check === 'live');
    const manual = ents.filter(([, x]) => x.check !== 'live');
    const simNames = ([, x]) => (x.evidence || []).slice(0, 2).map(e => e.entity).filter(Boolean).join(', ');
    out.state = exact.length ? 'look' : (similar.length ? 'look' : (manual.length ? 'unknown' : 'open'));
    out.summary = exact.length ? 'A business with this name is registered in ' + exact.map(([k]) => k).join(', ') + '.'
      : similar.length ? 'Similar business names are on file in ' + similar.map(([k]) => k).join(', ') + '.'
      : (manual.length ? (live.length ? 'No match in ' + live.map(([k]) => k).join(', ') + '. ' : '') + manual.map(([k]) => k).join(', ') + (manual.length > 1 ? ' need' : ' needs') + ' a one-minute search on the state site.'
        : 'No business with this exact name in ' + live.map(([k]) => k).join(', ') + '.');
    out.html = '<ul class="rs-states">' + ents.map(([code, x]) => {
      const url = x.manual_url || x.url;
      const txt = x.check === 'live' ? (x.exact ? 'A business with this name is on file'
          : ((x.evidence || []).length ? 'Similar names on file: ' + simNames([code, x]) : 'No exact match on file'))
        : (x.check === 'unknown' ? "The state site didn't answer" : "This state's site doesn't allow automatic checks");
      return '<li><b>' + esc(code) + '</b><span>' + esc(txt) + '</span>' + (url ? '<a class="rs-btn" href="' + esc(url) + '" target="_blank" rel="noopener">Search ' + esc(code) + ' ↗</a>' : '') + '</li>';
    }).join('') + '</ul>' + live.filter(([, x]) => x.reason).map(([code, x]) => '<p class="rs-sub">' + esc(code) + ': ' + esc(x.reason) + '</p>').join('') +
      '<p class="rs-why">Each state keeps its own list of registered businesses. A match there doesn\'t own the name everywhere, but it matters if you plan to register in that state.</p>';
    similar.forEach(e => out.notes.push('Similar business names are on file in ' + e[0] + ': ' + simNames(e).replace(/\.+$/, '') + '.'));
    exact.forEach(([k]) => out.notes.push('A business with this name is registered in ' + k + '.'));
    if (out.state === 'unknown' && live.length) { out.chip = 'Partly checked'; out.unknown = 'business registries in ' + manual.map(([k]) => k).join(', '); }
    if (manual.length) out.next.push('Search ' + manual.map(([k]) => k).join(' and ') + ' on the state site' + (manual.length > 1 ? 's' : '') + ' (buttons below). It takes about a minute each.');
    return out;
  }

  function social(r) {
    const so = r.social || {};
    const pl = so.platforms || {};
    const h = handle(r);
    const out = { title: 'Social handles', notes: [], next: [] };
    const names = Object.keys(pl);
    if (so.status === 'skipped') { out.state = 'unknown'; out.chip = 'Turned off'; out.unknown = ''; out.summary = 'Not checked. Social handles are turned off in Settings.'; out.html = '<p><a href="/settings">Open Settings</a> to turn them back on.</p>'; return out; }
    if (!names.length) { out.state = 'unknown'; out.summary = 'Not checked.'; out.html = ''; return out; }
    const main = p => (pl[p] && typeof pl[p] === 'object') ? (pl[p][h] || 'unknown') : 'unknown';
    const known = names.filter(p => main(p) !== 'unknown');
    const unknown = names.filter(p => main(p) === 'unknown');
    const taken = known.filter(p => main(p) === 'taken');
    out.state = taken.length ? 'look' : (known.length ? 'open' : 'unknown');
    out.summary = taken.length ? '@' + h + ' is taken on ' + taken.join(', ') + '.'
      : (known.length ? '@' + h + ' looks free on ' + known.join(', ') + '.' : "Social sites didn't give an answer.");
    const word = { free: ['open', 'Looks free'], available: ['open', 'Looks free'], taken: ['taken', 'Taken'] };
    let html = '<ul class="rs-social">' + known.map(p => {
      const w = word[main(p)];
      const alts = Object.entries(pl[p]).filter(([k]) => k !== h).map(([k, v]) => '@' + esc(k) + ' ' + esc((word[v] || ['', 'unknown'])[1].toLowerCase())).join(' · ');
      return '<li class="p-' + w[0] + '"><b>' + esc(p) + '</b><span>@' + esc(h) + ': ' + w[1] + '</span>' + (alts ? '<small>' + alts + '</small>' : '') + '</li>';
    }).join('') + '</ul>';
    if (unknown.length) html += '<p class="rs-sub">Couldn\'t check: ' + esc(unknown.join(', ')) + '</p><p>These sites hide the answer from automatic checks, so we don\'t guess. Search them in the app.</p>';
    out.html = html;
    if (taken.length) out.notes.push('@' + h + ' is already taken on ' + taken.join(', ') + '.');
    return out;
  }

  function storesAndWeb(r) {
    const q = encodeURIComponent(r.name || '');
    const apple = ((r.apps || {}).apple) || {};
    const hits = (apple.matches || []).filter(m => m && m.name);
    const out = { title: 'App stores and the web', state: 'unknown', notes: [], next: [] };
    let top = '';
    if (apple.status === 'taken' && hits.length) {
      out.state = 'look';
      out.summary = 'An App Store app already uses this name.';
      out.notes.push('An App Store app is already named ' + hits[0].name + (hits[0].seller ? ' (by ' + hits[0].seller + ')' : '') + '.');
      top = '<ul class="rs-states">' + hits.map(m => '<li><b>' + esc(m.name) + '</b><span>' + esc(m.seller || 'App Store') + '</span>' +
        (m.url ? '<a class="rs-btn" href="' + esc(m.url) + '" target="_blank" rel="noopener">See the app ↗</a>' : '') + '</li>').join('') + '</ul>';
    } else if (apple.status === 'open') {
      out.summary = "No App Store app uses this exact name. Google Play and the web aren't checked automatically.";
      out.chip = 'Partly checked'; out.unknown = 'Google Play and the web';
      top = '<p>Apple App Store: no app with this exact name right now.</p>';
    } else {
      out.summary = 'Not checked automatically yet. A few taps to look yourself.';
    }
    out.html = top + '<p>Apps, plugins and companies can use a name without a trademark. These links search for it:</p>' +
      '<div class="rs-links"><a class="rs-btn" href="https://www.google.com/search?q=%22' + q + '%22" target="_blank" rel="noopener">Search the web ↗</a>' +
      '<a class="rs-btn" href="https://play.google.com/store/search?q=' + q + '&amp;c=apps" target="_blank" rel="noopener">Google Play ↗</a>' +
      '<a class="rs-btn" href="https://www.google.com/search?q=site%3Aapps.apple.com+%22' + q + '%22" target="_blank" rel="noopener">Apple App Store ↗</a></div>';
    return out;
  }

  // Starter and Pro: companies, code registries, spellings and the web (r.deep from /api/check).
  function deeper(r) {
    const d = r.deep || {};
    const label = d.layer === 'pro' ? 'Pro' : 'Starter';
    const out = { title: 'Companies, code and spellings', notes: [], next: [] };
    if (d.error) { out.state = 'unknown'; out.summary = "The deeper " + label + " checks didn't finish this time."; out.html = ''; return out; }
    const srcs = (d.sources || []), vars = (d.variants || []);
    const hits = srcs.filter(x => x.status === 'ok' && x.exact);
    const varHits = vars.filter(v => v.status === 'ok' && (v.exact_marks || []).length);
    const unknown = srcs.filter(x => x.status === 'unknown').concat(vars.filter(v => v.status !== 'ok'));
    out.state = hits.length || varHits.length ? 'look' : (unknown.length ? 'unknown' : 'open');
    out.summary = hits.length || varHits.length
      ? 'Already in use: ' + hits.map(x => x.label).concat(varHits.map(v => 'USPTO as ' + v.variant)).join(', ') + '.'
      : (unknown.length ? 'Nothing found in the checks that answered.' : 'Nothing found in ' + label + "'s deeper checks.");
    const a = (u, t) => u && /^https:\/\//.test(u) ? '<a href="' + esc(u) + '" target="_blank" rel="noopener nofollow">' + esc(t) + ' ↗</a>' : esc(t);
    let html = '<ul class="rs-states">' + srcs.map(x => {
      const ex = (x.hits || []).filter(h => h.exact).slice(0, 2);
      const said = x.status === 'ok' ? (ex.length ? ex.map(h => a(h.url, h.title)).join(', ') : 'No exact match')
        : (x.status === 'manual' ? 'Not checked' : (x.status === 'skipped' ? 'Skipped (limit)' : "Didn't answer"));
      return '<li><b>' + esc(x.label) + '</b><span>' + said + '</span>' + (x.search_url ? a(x.search_url, 'Search') : '') + '</li>';
    }).join('') + '</ul>';
    if (vars.length) html += '<p class="rs-sub">Spellings checked in USPTO</p><ul class="rs-marks">' + vars.map(v => '<li><b>' + esc(v.variant) + '</b><span>' + esc(v.why) + ': ' +
      (v.status !== 'ok' ? "didn't answer" : ((v.exact_marks || []).length ? (v.exact_marks.length + ' live mark' + (v.exact_marks.length > 1 ? 's' : '')) : 'none')) + '</span></li>').join('') + '</ul>';
    html += '<p class="rs-why">Included with ' + label + '. A company, app or package can use a name without a trademark and still cause confusion.</p>';
    out.html = html;
    hits.slice(0, 2).forEach(x => out.notes.push(x.label + ' already lists this exact name.'));
    varHits.slice(0, 1).forEach(v => out.notes.push('The spelling ' + v.variant + ' (' + v.why.toLowerCase() + ') is a live trademark.'));
    return out;
  }

  // Show only the parts that need a look, looked open, or couldn't be checked.
  const GROUP = { taken: 'look', look: 'look', open: 'open', unknown: 'unknown' };
  function sectionFilter(secs) {
    const n = g => secs.filter(s => GROUP[s.state] === g).length;
    const has = [['look', 'Needs a look'], ['open', 'Looks open'], ['unknown', 'Not fully checked']].filter(x => n(x[0]));
    if (has.length < 2) return '';
    return '<div class="rs-filter bs-tabs" role="group" aria-label="Filter this report"><button type="button" class="bs-tab on" data-sec="all" aria-pressed="true">All (' + secs.length + ')</button>' +
      has.map(x => '<button type="button" class="bs-tab" data-sec="' + x[0] + '" aria-pressed="false">' + x[1] + ' (' + n(x[0]) + ')</button>').join('') + '</div>';
  }

  function sheet(r) {
    const secs = [trademark(r), domains(r), registries(r), social(r), storesAndWeb(r)];
    if (r.deep) secs.push(deeper(r));
    let v = VERDICT[r.verdict] || VERDICT.caution;
    // A first pass can still have a taken handle or address. Say so instead of "nothing is using it".
    if (r.verdict === 'clear') {
      const WHERE = { 'Companies, code and spellings': 'a company, code registry or close spelling', 'Website addresses': 'a website address', 'Business registries': 'a state business registry', 'Social handles': 'a social handle', 'App stores and the web': 'an app store' };
      const inUse = secs.filter(s => s.state === 'taken' || s.state === 'look').map(s => WHERE[s.title] || s.title.toLowerCase());
      if (inUse.length) v = [v[0], v[1], 'No live trademark uses this exact name, but it already shows up in ' + inUse.join(' and ') + '. Look below before you decide.'];
      else if (secs.some(s => s.state === 'unknown')) v = [v[0], v[1], "Nothing that answered is using this name. Some checks couldn't answer, so this is a first pass, not a green light."];
      else v = [v[0], v[1], 'Nothing we checked is using this name. This is a first pass, not legal clearance.'];
    }
    const when = r.checked_at ? new Date(r.checked_at).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '';
    const notes = secs.flatMap(s => s.notes);
    const unknown = secs.filter(s => s.state === 'unknown').map(s => s.unknown === undefined ? s.title.toLowerCase() : s.unknown).filter(Boolean);
    const field = industryOf((r.uspto || {}).target_classes);
    if (!notes.length) notes.push('No live trademark, website or social account turned up for this name in the checks that answered.');
    if (unknown.length) notes.push("Couldn't check automatically: " + unknown.join(', ') + '.');
    const next = secs.flatMap(s => s.next);
    if (r.verdict === 'clear') next.push('If you like it, claim the website address and handles you want before you announce it.');
    next.push('Search the app stores and the web for the name (links below).');
    next.push('Before you file, sign a lease or print anything, have a trademark attorney confirm.');

    let h = '<article class="rs v-' + esc(r.verdict) + '">';
    h += '<header class="rs-head"><p class="rs-meta">Checked ' + esc(when) + (r.duration_seconds != null ? ' · ' + esc(r.duration_seconds) + 's' : '') + '</p>' +
      (field ? '<p class="rs-field">For: ' + esc(field.name) + '</p>' : '') +
      '<h3 class="rs-name">' + esc(r.name) + '</h3>' +
      '<div class="rs-verdict"><span class="rs-badge">' + v[0] + '</span><strong>' + v[1] + '</strong></div>' +
      '<p class="rs-sum">' + v[2] + '</p>' +
      '<ul class="rs-chips">' + secs.map((s, i) => '<li class="c-' + s.state + '"><button type="button" class="rs-chip" data-open="' + i + '"><i>' + CHIP[s.state][0] + '</i><span>' + esc(s.title.replace(' (USPTO)', '')) + '<small>' + (s.chip || CHIP[s.state][1]) + '</small></span></button></li>').join('') + '</ul></header>';
    h += '<section class="rs-block"><h4>What this means</h4><ul>' + notes.map(n => '<li>' + esc(n) + '</li>').join('') + '</ul></section>';
    h += '<section class="rs-block rs-next"><h4>What to do next</h4><ol>' + next.map(n => '<li>' + esc(n) + '</li>').join('') + '</ol></section>';
    h += sectionFilter(secs) + '<div class="rs-secs">' + secs.map((s, i) => '<details class="rs-sec c-' + s.state + '" id="rs-sec-' + i + '"' + (s.state === 'taken' || s.state === 'look' ? ' open' : '') + '><summary><i>' + CHIP[s.state][0] + '</i><span><b>' + esc(s.title) + '</b><small>' + esc(s.summary) + '</small></span></summary><div class="rs-body">' + s.html + '</div></details>').join('') + '</div>';
    h += '<div class="rs-actions" id="rsActions"></div>';
    h += '<p class="rs-disc">' + esc(r.disclaimer || 'Screening information only. Not legal advice or trademark clearance.') + '</p></article>';
    return h;
  }

  function wire(root) {
    root.querySelectorAll('.rs-ind select').forEach(sel => {
      const rows = JSON.parse(sel.dataset.rows), out = sel.closest('.rs-ind').querySelector('.rs-indout');
      const draw = () => { out.innerHTML = industryLines(sel.value, rows); };
      sel.addEventListener('change', draw); draw();
    });
    const bar = root.querySelector('.rs-filter');
    const show = g => {
      bar.querySelectorAll('[data-sec]').forEach(b => { const on = b.dataset.sec === g; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
      root.querySelectorAll('.rs-secs > .rs-sec').forEach(d => { d.hidden = g !== 'all' && GROUP[(d.className.match(/c-(\w+)/) || [])[1]] !== g; });
    };
    if (bar) bar.addEventListener('click', e => { const b = e.target.closest('[data-sec]'); if (b) show(b.dataset.sec); });
    root.querySelectorAll('[data-open]').forEach(a => a.addEventListener('click', e => {
      const d = root.querySelector('#rs-sec-' + a.dataset.open);
      if (d) { e.preventDefault(); if (bar && d.hidden) show('all'); d.open = true; d.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
    }));
  }

  window.BrandStormResults = { sheet, wire, esc, CLASS };
})();
