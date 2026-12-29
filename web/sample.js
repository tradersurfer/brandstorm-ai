/* Sample report: draws the made-up report from content.json with the same code real checks use. */
(function () {
  const box = document.getElementById('sampleOut'); if (!box) return;
  fetch('/web/content.json').then(r => r.json()).then(d => {
    box.innerHTML = '<p class="samplebar"><b>Sample</b> Made-up business, made-up trademarks.</p>' + BrandStormResults.sheet(d.sample);
    const act = box.querySelector('.rs-actions'); if (act) act.remove();
    BrandStormResults.wire(box);
  }).catch(() => { box.innerHTML = '<p class="bs-empty">The sample didn\'t load. Check your connection and open this page again.</p>'; });
})();
