/* Search: every page, guide, answer, class and state, plus the names saved on this device.
 * It runs on the device. What someone types is never sent anywhere and never goes in the address. */
(function () {
  const $ = id => document.getElementById(id);
  const input = $('searchInput'), out = $('searchOut'); if (!input || !window.BS) return;
  const esc = BS.esc, WORD = { clear: 'Preliminary pass', caution: 'Hold', conflict: 'Reject' };
  let index = [], ready = false, shown = [];

  function build(d) {
    d.pages.forEach(p => index.push({ g: 'Pages', t: p.title, s: p.about, k: p.words, go: p.path, w: 1 }));
    d.guides.forEach(g => index.push({ g: 'Guides', t: g.title, s: g.summary, go: '/guides/' + g.slug, w: 1.1,
      b: g.blocks.map(b => b.text || b.items.join(' ')).join(' ') }));
    d.help.forEach(h => h.items.forEach(x => index.push({ g: 'Answers', t: x.q, s: x.a, go: '/help', open: x.q, w: .9 })));
    d.industries.forEach(i => index.push({ g: 'Industries and classes', t: i.name, s: i.examples, go: '/industries', w: 1 }));
    d.classes.forEach(c => index.push({ g: 'Industries and classes', t: 'Class ' + Number(c.code) + ': ' + c.name, s: c.covers, go: '/industries', find: 'class ' + Number(c.code) + ' ', w: .95 }));
    d.states.forEach(s => index.push({ g: 'States', t: s.name, s: (s.live ? 'We check it for you. ' : 'Official search link. ') + s.portal, k: s.code, go: '/states', find: s.name, w: 1 }));
  }
  function mine() {
    const L = window.BrandStormLibrary, RJ = window.BrandStormRejected, rows = [];
    if (L.canUse('library')) L.load().items.forEach(i => rows.push({ g: 'Your names', t: i.name, s: (WORD[i.verdict] || '') + ' · saved in your Library', go: '/library', openId: i.id, w: 2 }));
    const have = new Set(rows.map(r => RJ.norm(r.t)));
    RJ.load().forEach(e => { if (!have.has(e.key)) rows.push({ g: 'Your names', t: e.name, s: (WORD[e.verdict] || '') + ' · on your Ruled out list', go: '/rejected', rej: e.name, w: 2 }); });
    return rows;
  }
  function score(x, words) {
    const t = ' ' + x.t.toLowerCase().replace(/[^a-z0-9.$]+/g, ' '), k = ' ' + (x.k || '').toLowerCase(), s = ' ' + (x.s || '').toLowerCase(), b = ' ' + (x.b || '').toLowerCase();
    let n = 0;
    for (const w of words) {
      const v = t.includes(' ' + w) ? 10 : k.includes(' ' + w) ? 7 : (w.length > 2 && t.includes(w)) ? 5 : s.includes(' ' + w) ? 4 : (w.length > 2 && b.includes(' ' + w)) ? 2 : 0;
      if (!v) return 0; n += v;
    }
    return n * x.w;
  }
  const row = (x, i) => '<button type="button" class="hit" data-i="' + i + '"><b>' + esc(x.t) + '</b><span>' + esc(x.s) + '</span></button>';

  function draw() {
    const q = input.value.trim(), words = q.toLowerCase().split(/[^a-z0-9.$]+/).filter(Boolean);
    if (!words.length) {
      const names = mine().slice(0, 4);
      shown = names.concat(['/industries', '/states', '/guides', '/sample-report', '/pricing', '/help'].map(p => index.find(x => x.go === p && x.g === 'Pages')).filter(Boolean));
      out.innerHTML = (names.length ? '<h2>Your names</h2>' + names.map(row).join('') : '') + '<h2>Good places to start</h2>' + shown.slice(names.length).map((x, i) => row(x, i + names.length)).join('');
      return;
    }
    const hits = mine().concat(index).map(x => [score(x, words), x]).filter(x => x[0]).sort((a, b) => b[0] - a[0]).map(x => x[1]);
    const groups = []; hits.forEach(x => { let g = groups.find(y => y.n === x.g); if (!g) groups.push(g = { n: x.g, l: [] }); if (g.l.length < 6) g.l.push(x); });
    shown = [];
    out.innerHTML = '<button type="button" class="hit checkit" data-check="1"><b>Check “' + esc(q) + '” as a business name</b><span>Puts it in the check form. Nothing runs until you press the button.</span></button>' +
      (groups.length ? groups.map(g => '<h2>' + esc(g.n) + '</h2>' + g.l.map(x => { shown.push(x); return row(x, shown.length - 1); }).join('')).join('') :
        '<p class="bs-empty">' + (ready ? 'Nothing here matches “' + esc(q) + '”. Try one word, like a state, a product or “refund”.' : 'Loading…') + '</p>');
  }
  function go(x) {
    BS.pass.put('search', input.value.trim());
    if (x.openId) BS.pass.put('open', x.openId);
    if (x.rej) BS.pass.put('rejfind', x.rej);
    if (x.find) BS.pass.put('find', x.find.trim());
    if (x.open) BS.pass.put('faq', x.open);
    location.href = x.go;
  }
  out.addEventListener('click', e => {
    const b = e.target.closest('.hit'); if (!b) return;
    if (b.dataset.check) { BS.pass.put('search', input.value.trim()); BS.pass.put('name', input.value.trim()); location.href = '/'; return; }
    go(shown[b.dataset.i]);
  });
  input.addEventListener('input', draw);
  $('searchForm').addEventListener('submit', e => { e.preventDefault(); input.blur(); });
  input.value = BS.pass.take('search') || '';
  draw();
  fetch('/web/content.json').then(r => r.json()).then(d => { build(d); ready = true; draw(); })
    .catch(() => { ready = true; draw(); });
  if (window.BS.plans) BS.plans.then(draw);
  if (!input.value) input.focus();
})();
