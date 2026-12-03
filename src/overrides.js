/* Snapshot-only changes: fixed date choices and an "Updated" stamp. Runs after the page's own scripts. */
(function () {
  const B = dash.snapshot, P = B.presets;
  AMC.maxDate = P.all.end;
  AMC.firstDay = { amc: P.all.amc, bsn: P.all.bsn };
  dash.setParams({ start: P['28'].start, end: P['28'].end });

  const updated = new Date(B.generatedAt);
  const stamp = isNaN(updated) ? B.generatedAt : updated.toLocaleString('en-US', { timeZone: 'America/New_York', month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' }) + ' ET';

  dash.draw('range-controls', {
    mount(el) {
      const lab = document.createElement('label'); lab.className = 'amc-field'; lab.append('Range');
      const sel = document.createElement('select'); sel.className = 'dash-select';
      sel.setAttribute('aria-label', 'Date range');
      [['14', 'Last 14 days'], ['28', 'Last 28 days'], ['all', 'All time']].forEach(([v, t]) => sel.append(new Option(t, v)));
      lab.append(sel);
      const up = document.createElement('p'); up.className = 'amc-range-note'; up.style.margin = '0';
      up.textContent = 'Updated ' + stamp + '. This page refreshes twice a day.';
      el.replaceChildren(lab, up);
      sel.onchange = () => {
        if (sel.value === 'all') { const isB = !!document.querySelector('.amc.is-bsn'); dash.setParams({ start: isB ? P.all.bsn : P.all.amc, end: P.all.end }); }
        else dash.setParams({ start: P[sel.value].start, end: P[sel.value].end });
      };
      return { sel };
    },
    update(el, r) {
      const p = dash.params();
      r.sel.value = (p.start === P.all.amc || p.start === P.all.bsn) ? 'all' : (p.start === P['14'].start ? '14' : '28');
    },
  });
  dash.draw('ga-note', (el) => { el.textContent = ''; });
})();
