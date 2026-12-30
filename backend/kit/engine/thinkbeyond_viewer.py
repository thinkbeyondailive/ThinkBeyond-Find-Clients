"""ThinkBeyond personal results viewer for Google Maps Scraper Kit v2.5.2.
UI only: existing same-origin API, manual Google Maps share embeds, no API key.
Distributed with the upstream kit under AGPL-3.0-compatible terms; see LICENSE.
"""
from html import escape

CSS = r'''
main { max-width: 1320px; }
#h-new, #f { max-width: 1080px; }
#tb-view { margin-top: 24px; padding: 22px; border: 1px solid var(--rule); border-radius: 16px; background: var(--sheet); }
#tb-view button, #tb-view select, #tb-view input { font-family: var(--sans); }
#tb-view h2, #tb-view h3 { font-family: var(--sans); }
#tb-view h2 { font-size: 1.45rem; margin: 0 0 3px; }
#tb-view h3 { font-size: 1rem; margin: 0 0 8px; }
.tb-head, .tb-toolbar, .tb-pages { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; justify-content: space-between; }
.tb-head { margin-bottom: 18px; }
.tb-head p { margin: 0; overflow-wrap: anywhere; }
.tb-head > div:first-child { flex: 1; min-width: 200px; }
.tb-toolbar { margin: 0 0 16px; align-items: end; }
.tb-toolbar label { flex: 1 1 130px; }
.tb-toolbar label:first-child { flex: 2 1 190px; }
.tb-toolbar select { min-height: 44px; border: 1px solid var(--rule); background: var(--paper); border-radius: 8px; color: var(--ink); font: inherit; padding: 8px; width: 100%; }
.tb-stats { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 10px; margin: 12px 0 18px; }
.tb-stat { background: var(--paper); border: 1px solid var(--rule); border-radius: 10px; padding: 11px 14px; }
.tb-stat b { display: block; font-size: 1.4rem; color: var(--go); }
.tb-stat span { display: block; color: var(--soft); font-size: .83rem; }
.tb-split { display: grid; grid-template-columns: minmax(0,1.65fr) minmax(300px,1fr); gap: 16px; align-items: start; }
.tb-results, .tb-side { min-width: 0; border: 1px solid var(--rule); border-radius: 12px; overflow: hidden; background: var(--paper); }
.tb-list { overflow-x: auto; max-height: 650px; }
#tb-table { table-layout: fixed; min-width: 520px; border-collapse: collapse; }
#tb-table th { padding: 12px 10px; position: sticky; top: 0; background: var(--paper); z-index: 1; font-size: .7rem; letter-spacing: .03em; }
#tb-table th:nth-child(1) { width: 37%; } #tb-table th:nth-child(2) { width: 23%; } #tb-table th:nth-child(3) { width: 17%; } #tb-table th:nth-child(4) { width: 23%; }
#tb-table td { padding: 12px 10px; overflow-wrap: anywhere; font-size: .9rem; }
#tb-table tr:last-child td { border-bottom: 0; }
#tb-table tr[aria-selected=true] { background: color-mix(in srgb,var(--go) 13%,var(--paper)); }
#tb-table .tb-name { border: 0; background: transparent; padding: 0; min-height: 0; font-weight: 650; text-align: left; color: var(--ink); text-decoration: underline; text-underline-offset: 3px; cursor: pointer; overflow-wrap: anywhere; }
#tb-table .tb-name:hover { color: var(--go); }
.tb-name + .soft { display: block; margin-top: 3px; }
.tb-pages { padding: 10px 12px; border-top: 1px solid var(--rule); font-size: .85rem; }
.tb-side { padding: 16px; }
.tb-side p { margin: 6px 0 12px; overflow-wrap: anywhere; }
.tb-side dl { display: grid; grid-template-columns: 92px minmax(0,1fr); gap: 7px 10px; margin: 12px 0; font-size: .9rem; }
.tb-side dt { color: var(--soft); }
.tb-side dd { margin: 0; overflow-wrap: anywhere; }
.tb-map { border-top: 1px solid var(--rule); margin-top: 16px; padding-top: 15px; }
.tb-map iframe { display: block; width: 100%; height: 340px; border: 1px solid var(--rule); border-radius: 10px; background: var(--sheet); margin: 10px 0; }
.tb-map textarea { min-height: 80px; max-width: 100%; width: 100%; padding: 9px; color: var(--ink); background: var(--sheet); border: 1px solid var(--rule); border-radius: 8px; resize: vertical; overflow-wrap: anywhere; }
.tb-map label { font-weight: 500; }
.tb-map-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.tb-map a.tb-open, #tb-search-map { display: inline-flex; align-items: center; justify-content: center; border: 1px solid var(--go); border-radius: 8px; font-weight: 650; text-decoration: none; color: var(--go); padding: 9px 12px; min-height: 40px; }
.tb-map a.tb-open:hover, #tb-search-map:hover { background: color-mix(in srgb,var(--go) 11%,var(--paper)); }
#tb-map-msg { color: var(--soft); font-size: .85rem; }
#tb-map-msg[data-error=true] { color: var(--bad); }
.tb-empty { padding: 24px; color: var(--soft); }
@media (max-width: 990px) { .tb-split { grid-template-columns: minmax(0,1fr); } .tb-list { max-height: 475px; } }
@media (max-width: 560px) { #tb-view { padding: 12px; } .tb-stat { padding: 9px; } .tb-stat b { font-size: 1.1rem; } .tb-stat span { font-size: .72rem; } #tb-table thead { display: table-header-group; } #tb-table tr { display: table-row; padding: 0; } #tb-table td { display: table-cell; border-bottom: 1px solid var(--rule); } .tb-map iframe { height: 300px; } }
'''

HTML = '''
<section id="tb-view" hidden aria-labelledby="tb-title">
  <div class="tb-head"><div><h2 id="tb-title">Business results</h2><p class="soft" id="tb-job-name"></p></div>
    <a id="tb-search-map" target="_blank" rel="noopener noreferrer" hidden>Search in Google Maps</a><button id="tb-refresh" type="button">Refresh</button><button id="tb-close" type="button">Close</button></div>
  <p id="tb-status" class="soft" role="status" aria-live="polite">Select a job to view its results.</p>
  <div class="tb-stats"><div class="tb-stat"><b id="tb-total">0</b><span>Businesses</span></div><div class="tb-stat"><b id="tb-phone-count">0</b><span>Phone available</span></div><div class="tb-stat"><b id="tb-no-web">0</b><span>Website not found</span></div></div>
  <div class="tb-toolbar"><label>Search results<input id="tb-filter" type="search" placeholder="Name, address, category, phone"></label>
    <label>Website<select id="tb-website"><option value="all">All businesses</option><option value="none">Website not found</option><option value="has">Website available</option></select></label>
    <label>Sort by<select id="tb-sort"><option value="source">Original order</option><option value="name">Name A–Z</option><option value="rating">Highest rating</option><option value="reviews">Most reviews</option></select></label></div>
  <div class="tb-split"><div class="tb-results"><div class="tb-list"><table id="tb-table"><thead><tr><th>Business / category</th><th>Address</th><th>Rating / reviews</th><th>Phone / website</th></tr></thead><tbody id="tb-rows"></tbody></table></div>
    <div class="tb-pages"><span id="tb-page-label">0 results</span><div class="row"><button type="button" id="tb-prev">Previous</button><button type="button" id="tb-next">Next</button></div></div></div>
    <aside class="tb-side" aria-label="Selected business and Google Maps"><h3 id="tb-business-name">Select a business</h3><p id="tb-business-empty" class="soft">Click a business name to view its contact details and Google Maps location.</p><dl id="tb-business-details" hidden></dl>
      <div class="tb-map" id="tb-map" hidden><h3>Google Maps</h3><a class="tb-open" id="tb-open-map" target="_blank" rel="noopener noreferrer" hidden>Open in Google Maps</a>
        <iframe id="tb-map-frame" title="Google Maps location" hidden loading="lazy" referrerpolicy="no-referrer" sandbox="allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox" allowfullscreen></iframe>
        <p id="tb-map-hint" class="soft">To see a map here without billing, open the business in Google Maps, click Share → Embed a map → Copy HTML, and paste the code below. This works only for locations Google allows to be embedded.</p>
        <label for="tb-embed">Google Maps embed link or copied HTML<textarea id="tb-embed" placeholder="Paste Google Maps embed link or copied HTML" autocomplete="off" spellcheck="false"></textarea></label>
        <div class="tb-map-actions"><button type="button" id="tb-save-map">Show map here</button><button type="button" id="tb-clear-map">Remove saved map</button></div><p id="tb-map-msg" role="status" aria-live="polite"></p>
      </div></aside></div>
</section>
'''

JS = r'''
(function () {
  'use strict';
  const el = id => document.getElementById(id);
  const state = {job: null, rows: [], chosen: null, page: 0, serial: 0, loading: false, closed: false, stamp: '', last: 0};
  const PAGE_SIZE = 25;
  const text = value => typeof value === 'string' ? value.trim() : (typeof value === 'number' ? String(value) : '');
  const value = (row, key) => text(row[key]);
  const make = (tag, textValue, cls) => { const node = document.createElement(tag); if (textValue !== undefined) node.textContent = textValue; if (cls) node.className = cls; return node; };
  const append = (parent, ...nodes) => { parent.append(...nodes); return parent; };
  const hasWebsite = r => { const t = value(r, 'website'); try { const u = new URL(t); return ['http:', 'https:'].includes(u.protocol) && !!u.hostname && !u.username && !u.password; } catch (_) { return false; } };
  const number = (r,k) => { const t = value(r,k).replace(/,/g,''); return t !== '' && Number.isFinite(Number(t)) ? Number(t) : -1; };
  const lookup = (r) => {
    // Prefer the actual documented Maps link from the engine, otherwise build a documented Maps URL.
    const existing = value(r,'link');
    try { const u = new URL(existing); if (u.origin === 'https://www.google.com' && u.pathname.startsWith('/maps/') && !u.username && !u.password) return u.href; } catch (_) {}
    const lat = value(r,'latitude'), lon = value(r,'longitude');
    const goodCoords = lat !== '' && lon !== '' && Number.isFinite(Number(lat)) && Number.isFinite(Number(lon)) && Math.abs(Number(lat)) <= 90 && Math.abs(Number(lon)) <= 180 && !(Number(lat) === 0 && Number(lon) === 0);
    const query = goodCoords ? lat + ',' + lon : [value(r,'title'),value(r,'address')].filter(Boolean).join(', ');
    if (!query) return '';
    const u = new URL('https://www.google.com/maps/search/'); u.searchParams.set('api','1'); u.searchParams.set('query',query);
    const pid = value(r,'place_id'); if (pid) u.searchParams.set('query_place_id',pid);
    return u.href;
  };
  const rowKey = r => [value(r,'place_id'),value(r,'data_id'),value(r,'link'),value(r,'title'),value(r,'address'),value(r,'latitude'),value(r,'longitude')].join('|');
  const mapKey = r => 'thinkbeyond-google-embed-v1:' + rowKey(r);
  const link = (label, href) => { const a = make('a',label); a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; };
  function mapMessage(message, error=false) { const m = el('tb-map-msg'); m.textContent = message; m.dataset.error = String(error); }
  function validEmbed(input) {
    let src = String(input || '').trim();
    if (!src || src.length > 25000) return '';
    if (src.startsWith('<')) { const match = src.match(/^<iframe\b[^>]*?\s+src\s*=\s*(["'])([^"']+)\1/i); if (!match) return ''; src = match[2].replace(/&amp;/g,'&'); }
    try { const u = new URL(src); if (u.origin === 'https://www.google.com' && u.pathname === '/maps/embed' && !u.username && !u.password && u.searchParams.has('pb') && u.searchParams.get('pb')) return u.href; } catch (_) {}
    return '';
  }
  function setFrame(src) { const f = el('tb-map-frame'); if (src) { if (f.getAttribute('src') !== src) f.src = src; f.hidden = false; } else { f.hidden = true; f.removeAttribute('src'); } }
  function readSaved(row) { try { return validEmbed(localStorage.getItem(mapKey(row))); } catch (_) { return ''; } }
  function showDetails(row, resetMap=true) {
    const head = el('tb-business-name'), empty = el('tb-business-empty'), dl = el('tb-business-details'), map = el('tb-map');
    dl.replaceChildren();
    if (!row) { head.textContent = 'Select a business'; empty.hidden = false; dl.hidden = true; map.hidden = true; setFrame(''); return; }
    head.textContent = value(row,'title') || 'Unnamed business'; empty.hidden = true; dl.hidden = false;
    const detail = (label, val) => { if (!val) return; const dd = make('dd'); if (typeof val === 'string') dd.textContent = val; else dd.append(val); append(dl,make('dt',label),dd); };
    detail('Category',value(row,'category')); detail('Address',value(row,'address') || 'Not available');
    const rating = value(row,'review_rating'), reviews = value(row,'review_count'); detail('Rating',[rating ? rating + ' / 5' : '',reviews ? reviews + ' reviews' : ''].filter(Boolean).join(' · '));
    detail('Phone',value(row,'phone')); detail('Email',value(row,'emails')); detail('Website',hasWebsite(row) ? link(value(row,'website'),value(row,'website')) : 'Not found');
    for (const name of ['instagram','facebook','linkedin','tiktok','youtube','x']) { const t = value(row,name); if (t) { let u; try { u = new URL(t); } catch (_) {} detail(name[0].toUpperCase()+name.slice(1),u && ['https:','http:'].includes(u.protocol) && !u.username && !u.password ? link(t,u.href) : t); } }
    const coords = [value(row,'latitude'),value(row,'longitude')]; if (coords.every(Boolean)) detail('Coordinates',coords.join(', '));
    map.hidden = false;
    const url = lookup(row), a = el('tb-open-map'); a.hidden = !url; if (url) a.href = url; else a.removeAttribute('href');
    if (resetMap) { const saved = readSaved(row); el('tb-embed').value = saved; setFrame(saved); mapMessage(saved ? 'Saved Google Maps embed for this business.' : ''); }
  }
  function selectedRow() { return state.rows.find(r => rowKey(r) === state.chosen) || null; }
  function choose(row) { state.chosen = rowKey(row); showDetails(row); renderList(); }
  function filteredRows() {
    const q = el('tb-filter').value.trim().toLowerCase(), web = el('tb-website').value, order = el('tb-sort').value;
    const rows = state.rows.filter(r => (!q || ['title','address','category','phone','emails','website'].some(k => value(r,k).toLowerCase().includes(q))) && (web === 'all' || (web === 'has' ? hasWebsite(r) : !hasWebsite(r))));
    if (order === 'name') rows.sort((a,b) => value(a,'title').localeCompare(value(b,'title')));
    if (order === 'rating') rows.sort((a,b) => number(b,'review_rating') - number(a,'review_rating'));
    if (order === 'reviews') rows.sort((a,b) => number(b,'review_count') - number(a,'review_count'));
    return rows;
  }
  function renderList() {
    const rows = filteredRows(), n = rows.length, pageCount = Math.max(1,Math.ceil(n/PAGE_SIZE)); state.page = Math.min(Math.max(0,state.page),pageCount-1);
    const tb = el('tb-rows'); tb.replaceChildren();
    for (const r of rows.slice(state.page*PAGE_SIZE,(state.page+1)*PAGE_SIZE)) {
      const tr = make('tr'); tr.setAttribute('aria-selected',String(rowKey(r)===state.chosen));
      const first = make('td'), b = make('button',value(r,'title') || 'Unnamed business','tb-name'); b.type = 'button'; b.addEventListener('click',()=>choose(r)); append(first,b,make('span',value(r,'category'),'soft'));
      const addr = make('td',value(r,'address') || 'Not available');
      const rat = make('td'); append(rat,make('div',value(r,'review_rating') ? '★ ' + value(r,'review_rating') : '—'),make('div',value(r,'review_count') ? value(r,'review_count')+' reviews' : '','soft'));
      const contact = make('td'); append(contact,make('div',value(r,'phone') || '—')); if (hasWebsite(r)) contact.append(link('Website',value(r,'website'))); else contact.append(make('span','Website not found','soft'));
      append(tr,first,addr,rat,contact); tb.append(tr);
    }
    if (!n) { const tr = make('tr'), td = make('td',state.rows.length ? 'No businesses match your filters.' : 'No available rows yet.','tb-empty'); td.colSpan = 4; append(tr,td); tb.append(tr); }
    el('tb-page-label').textContent = n ? (state.page*PAGE_SIZE+1)+'–'+Math.min((state.page+1)*PAGE_SIZE,n)+' of '+n+' results' : '0 results';
    el('tb-prev').disabled = state.page === 0; el('tb-next').disabled = state.page >= pageCount-1;
    el('tb-total').textContent = String(state.rows.length); el('tb-phone-count').textContent = String(state.rows.filter(r=>value(r,'phone')).length); el('tb-no-web').textContent = String(state.rows.filter(r=>!hasWebsite(r)).length);
  }
  function setRows(rows) { state.rows = rows; const row = selectedRow(); if (row) showDetails(row,false); else { state.chosen = null; showDetails(null); } renderList(); }
  async function fetchRows() {
    const j = state.job; if (!j || state.loading) return;
    const serial = ++state.serial; state.loading = true; state.last = Date.now(); el('tb-refresh').disabled = true;
    el('tb-status').textContent = state.rows.length ? 'Refreshing local results…' : 'Loading local results…';
    try {
      const r = await api('GET','/api/v1/jobs/'+encodeURIComponent(j.ID)+'/download?format=json');
      if (serial !== state.serial || state.job?.ID !== j.ID) return;
      if (r.status === 404) { setRows([]); el('tb-status').textContent = 'No stored results for this job yet.'; return; }
      if (!r.ok) throw new Error('Could not read results (HTTP '+r.status+').');
      const data = await r.json(); if (!Array.isArray(data)) throw new Error('Unexpected result format.');
      if (serial !== state.serial || state.job?.ID !== j.ID) return;
      setRows(data.filter(x => x && typeof x === 'object' && !Array.isArray(x)));
      const status = state.job.Status; el('tb-status').textContent = state.rows.length + ' local results' + (status === 'working' || status === 'pending' ? ' so far · refreshes while this job runs.' : ' · no download needed.');
    } catch (err) { if (serial === state.serial) el('tb-status').textContent = String(err.message || err); }
    finally { if (serial === state.serial) { state.loading = false; el('tb-refresh').disabled = false; } }
  }
  function openJob(j, scroll) {
    if (!j || !/^[0-9a-f-]{36}$/i.test(j.ID || '')) return;
    state.closed = false; el('tb-view').hidden = false;
    if (state.job?.ID !== j.ID) { state.serial++; state.loading = false; state.job = j; state.stamp = ''; state.page = 0; state.chosen = null; state.rows = []; el('tb-filter').value = ''; el('tb-website').value='all'; el('tb-sort').value='source'; showDetails(null); renderList(); }
    state.job = j; el('tb-job-name').textContent = j.Name || 'Selected search';
    const a = el('tb-search-map'); if (j.Name) { const u=new URL('https://www.google.com/maps/search/');u.searchParams.set('api','1');u.searchParams.set('query',j.Name);a.href=u.href;a.hidden=false; } else { a.hidden=true;a.removeAttribute('href'); }
    fetchRows(); if (scroll) el('tb-view').scrollIntoView({behavior:'smooth',block:'start'});
  }
  window.tbViewResults = j => { openJob(j,true); };
  window.tbSyncJobs = list => {
    if (state.closed) return;
    if (!state.job) { const j = list.find(x => x.Status === 'ok' || (x.Progress || {}).places > 0); if (j) openJob(j,false); return; }
    const found = list.find(j => j.ID === state.job.ID);
    if (!found) { state.serial++;state.loading=false;state.job=null;state.rows=[];state.chosen=null;el('tb-view').hidden=true;setFrame('');return; }
    state.job = found;
    const stamp = JSON.stringify([found.Status,found.Progress || {}]);
    if (!state.loading && (state.stamp !== stamp || (found.Status === 'working' && Date.now()-state.last > 12000))) { state.stamp = stamp;fetchRows(); }
  };
  el('tb-refresh').addEventListener('click',fetchRows);
  el('tb-close').addEventListener('click',()=>{state.closed=true;state.serial++;state.loading=false;state.job=null;state.rows=[];state.chosen=null;el('tb-view').hidden=true;setFrame('');});
  for (const id of ['tb-filter','tb-website','tb-sort']) el(id).addEventListener(id==='tb-filter'?'input':'change',()=>{state.page=0;renderList();});
  el('tb-prev').addEventListener('click',()=>{state.page--;renderList();}); el('tb-next').addEventListener('click',()=>{state.page++;renderList();});
  el('tb-save-map').addEventListener('click',()=>{const row=selectedRow(); if (!row) return; const src=validEmbed(el('tb-embed').value); if (!src) { mapMessage('Paste the official Google Maps Share → Embed a map code (www.google.com/maps/embed?pb=…).',true);return; }
    setFrame(src); el('tb-embed').value=src; try { localStorage.setItem(mapKey(row),src);mapMessage('Map loaded and saved in this browser for this business.'); } catch (_) { mapMessage('Map loaded for this session; browser storage is unavailable.'); } });
  el('tb-clear-map').addEventListener('click',()=>{const r=selectedRow();if(r){try{localStorage.removeItem(mapKey(r));}catch(_){}}el('tb-embed').value='';setFrame('');mapMessage('Saved map removed.');});
})();
'''


def enhance(page, nonce):
    """Inject the viewer into the already-rendered same-origin UI with the upstream nonce."""
    nonce = escape(nonce, quote=True)
    return (page.replace('</style></head>', f'</style><style nonce="{nonce}">{CSS}</style></head>', 1)
            .replace('</main>\n<script', HTML + '\n</main>\n<script', 1)
            .replace('</script></body></html>', f'</script><script nonce="{nonce}">{JS}</script></body></html>', 1))
