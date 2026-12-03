/* Snapshot runtime: runs the dashboard page from data built into this file
   (window.__AMC_BUNDLE) instead of live connectors. Same dash.* API the page uses. */
(function () {
  const B = window.__AMC_BUNDLE || { raw: {}, args: {}, presets: {} };
  const P = B.presets; // { '14': {start,end}, '28': {...}, all: {amc, bsn, end} }
  const loaders = {}, calcs = {}, draws = {}, mounted = new WeakMap();
  let params = { start: P['28'].start, end: P['28'].end, ga_start: P['28'].start };
  let cache = {}, loaded = null, scheduled = false;

  // Datasets fetched once for the widest range, then cut to the chosen dates.
  const SLICE = {
    ga_daily: (r) => r.date, fb_daily: (r) => r.date, ig_daily: (r) => r.date,
    fb_posts: (r) => r.post_created_time, brevo_campaigns: (r) => r.sentDate, brevo_links: (r) => r.sentDate,
    planable_posts: (r) => r.date, bsn_posts: (r) => r.date, ig_trend: (r) => r.date, bsn_ig_trend: (r) => r.date,
  };
  // Datasets fetched separately for each preset (totals that can't be added up by day).
  const PER_PRESET = ['ga_totals', 'ga_channels', 'ga_events', 'ga_geo', 'ga_tech', 'ga_email_visits'];

  const presetKey = () => (params.start === P.all.amc || params.start === P.all.bsn ? 'all'
    : (Math.round((new Date(params.end) - new Date(params.start)) / 864e5) + 1) <= 20 ? '14' : '28');

  function snap(p) {
    const s = p.start, e = p.end;
    let key;
    if (s === P.all.amc || s === P.all.bsn) key = 'all';
    else { const days = Math.round((new Date(e || P['28'].end) - new Date(s || P['28'].start)) / 864e5) + 1; key = days <= 20 ? '14' : '28'; }
    if (key === 'all') { const st = s === P.all.bsn ? P.all.bsn : P.all.amc; return { start: st, end: P.all.end, ga_start: st }; }
    return { start: P[key].start, end: P[key].end, ga_start: P[key].start };
  }

  async function runLoaders() {
    const out = {};
    const ids = Object.keys(loaders);
    for (const id of ids) {
      const keys = PER_PRESET.includes(id) ? ['14', '28', 'all'] : [null];
      for (const k of keys) {
        const rawKey = k ? id + '@' + k : (B.raw[id + '@all'] !== undefined ? id + '@all' : id);
        const answer = B.raw[rawKey];
        const slot = k ? id + '@' + k : id;
        if (answer === undefined) { out[slot] = { status: 'error', error: 'Not in this snapshot', data: [] }; continue; }
        const args = B.args[rawKey] || {};
        const call = async (tool, a, opts) => {
          if (opts && opts.poll) return answer;
          if (/get_email_campaign$/.test(tool)) { const r = B.raw['brevo_device@' + a.campaignId]; if (r === undefined) throw new Error('Device report missing'); return r; }
          if (a && a.offset !== undefined) { const r = B.raw[rawKey + '#' + a.offset]; return r === undefined ? { items: [], campaigns: [], contacts: [] } : r; }
          return answer;
        };
        try { out[slot] = { status: 'ok', data: await loaders[id].fn({ answer, call, args }) || [] }; }
        catch (e) { out[slot] = { status: 'error', error: String(e && e.message || e), data: [] }; }
      }
    }
    return out;
  }

  function inRange(v) { const d = String(v || '').slice(0, 10); return d >= params.start && d <= params.end; }

  function dataset(id) {
    if (!loaded) return { status: 'loading', data: [] };
    if (PER_PRESET.includes(id)) return loaded[id + '@' + presetKey()] || { status: 'error', data: [] };
    const d = loaded[id];
    if (!d) return { status: 'error', data: [] };
    if (d.status !== 'ok') return d;
    if (SLICE[id]) return { status: 'ok', data: d.data.filter((r) => inRange(SLICE[id](r))) };
    if (id === 'brevo_devices') {
      const camps = dataset('brevo_campaigns'); const keep = new Set((camps.data || []).map((c) => String(c.id)));
      return { status: 'ok', data: d.data.filter((r) => keep.has(String(r.campaignId))) };
    }
    return d;
  }

  function data(id) {
    if (cache[id]) return cache[id];
    let res;
    if (calcs[id]) {
      const ins = calcs[id].inputs.map((i) => data(i));
      if (ins.some((x) => x.status === 'loading')) res = { status: 'loading', data: [] };
      else if (ins.some((x) => x.status === 'error')) res = { status: 'error', data: [] };
      else { try { res = { status: 'ok', data: calcs[id].fn(...ins.map((x) => x.data)) || [] }; } catch (e) { console.error(id, e); res = { status: 'error', data: [] }; } }
    } else res = dataset(id);
    cache[id] = res;
    return res;
  }

  function render() {
    scheduled = false; cache = {};
    document.querySelectorAll('[data-draw]').forEach((el) => {
      const d = draws[el.dataset.draw]; if (!d) return;
      try {
        if (typeof d === 'function') d(el);
        else {
          const m = mounted.get(el);
          if (!m || m.d !== d) mounted.set(el, { d, r: d.mount ? d.mount(el) : {} });
          if (d.update) d.update(el, mounted.get(el).r);
        }
      } catch (e) { console.error('draw', el.dataset.draw, e); }
    });
  }
  const schedule = () => { if (!scheduled) { scheduled = true; requestAnimationFrame(render); } };

  window.dash = {
    loader: (name, o) => { loaders[name] = o; },
    calc: (name, o) => { calcs[name] = o; },
    draw: (name, f) => { draws[name] = f; schedule(); },
    data, params: () => Object.assign({}, params),
    setParams: (p) => { params = snap(Object.assign({}, params, p)); schedule(); },
    setLink: (name) => { try { history.replaceState(null, '', '#' + name); } catch (e) {} },
    onData: (f) => { document.addEventListener('amc-data', f); },
    snapshot: B,
  };
  window.addEventListener('DOMContentLoaded', async () => {
    schedule();
    loaded = await runLoaders();
    schedule();
    document.dispatchEvent(new Event('amc-data'));
  });
  let rt; window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(schedule, 150); });
})();
