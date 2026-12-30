(()=>{'use strict';
const $=id=>document.getElementById(id), state={rows:[],saved:new Set(),page:0,selected:null,history:[],ready:false,loading:false,source:'',query:'',jobs:[],activeJob:null,jobStamp:'',polling:false,resultsToken:0}, PAGE=25, LIMIT=5000;
const str=v=>typeof v==='string'?v.trim():typeof v==='number'&&Number.isFinite(v)?String(v):'', field=(r,...ks)=>ks.map(k=>str(r[k])).find(Boolean)||'';
const make=(tag,t,cls)=>{const n=document.createElement(tag);if(t!==undefined)n.textContent=t;if(cls)n.className=cls;return n};
const note=(s,e=false)=>{$('notice').textContent=s;$('notice').dataset.error=String(e)};
function httpURL(v){try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)&&u.hostname&&!u.username&&!u.password?u.href:''}catch{return ''}}
function normalize(raw){const r={name:field(raw,'name','title','business_name'),category:field(raw,'category','type'),address:field(raw,'address','full_address'),rating:field(raw,'rating','review_rating'),reviews:field(raw,'reviews','review_count'),phone:field(raw,'phone','telephone'),email:field(raw,'email','emails'),website:httpURL(field(raw,'website','web')),latitude:field(raw,'latitude','lat'),longitude:field(raw,'longitude','lon','lng'),placeId:field(raw,'place_id','placeId','placeid'),map:field(raw,'map','map_url','link','google_maps_url')};for(const k of ['instagram','facebook','linkedin','tiktok','youtube','x'])r[k]=field(raw,k);return r}
function key(r){return r.placeId||[r.name,r.address,r.latitude,r.longitude].join('|')}
function mapsURL(query,placeId=''){const u=new URL('https://www.google.com/maps/search/');u.searchParams.set('api','1');u.searchParams.set('query',query);if(placeId)u.searchParams.set('query_place_id',placeId);return u.href}
function resultMap(r){try{const u=new URL(r.map);if(u.origin==='https://www.google.com'&&u.pathname.startsWith('/maps/')&&!u.username&&!u.password)return u.href}catch{}const lat=r.latitude,lon=r.longitude;const coords=lat!==''&&lon!==''&&Number.isFinite(+lat)&&Number.isFinite(+lon)&&Math.abs(+lat)<=90&&Math.abs(+lon)<=180&&!(+lat===0&&+lon===0);const q=coords?lat+','+lon:[r.name,r.address].filter(Boolean).join(', ');return q?mapsURL(q,r.placeId):''}
function link(t,url,cls='link'){const a=make('a',t,cls);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a}
function number(v){const s=str(v).replace(/,/g,'');return s&&Number.isFinite(+s)?+s:-1}
function filtered(){const q=$('filter').value.toLowerCase().trim(), f=$('website-filter').value, s=$('sort').value;const rows=state.rows.filter(r=>(!q||[r.name,r.category,r.address,r.phone,r.email,r.website].some(v=>v.toLowerCase().includes(q)))&&(f==='all'||f==='present'&&r.website||f==='missing'&&!r.website||f==='shortlisted'&&state.saved.has(key(r))));if(s==='name')rows.sort((a,b)=>a.name.localeCompare(b.name));if(s==='rating')rows.sort((a,b)=>number(b.rating)-number(a.rating));if(s==='reviews')rows.sort((a,b)=>number(b.reviews)-number(a.reviews));return rows}
function render(){const all=state.rows, list=filtered(), total=list.length,max=Math.max(0,Math.ceil(total/PAGE)-1);state.page=Math.min(max,Math.max(0,state.page));$('total').textContent=String(all.length);$('phones').textContent=String(all.filter(r=>r.phone).length);$('missing').textContent=String(all.filter(r=>!r.website).length);$('saved').textContent=String(all.filter(r=>state.saved.has(key(r))).length);const tbody=$('rows');tbody.replaceChildren();for(const r of list.slice(state.page*PAGE,(state.page+1)*PAGE)){const tr=make('tr');if(state.selected&&key(r)===key(state.selected))tr.className='selected';let td=make('td'),b=make('button',r.name||'Unnamed business','biz');b.type='button';b.addEventListener('click',()=>select(r));td.append(b,make('span',r.category,'small'));tr.append(td);tr.append(make('td',r.address||'Not available'));td=make('td');td.append(make('span',r.rating?'★ '+r.rating:'Not listed','rating'),make('span',r.reviews?r.reviews+' reviews':'','small'));tr.append(td);td=make('td');td.append(make('div',r.phone||'Not listed'));if(r.website)td.append(link('Website ↗',r.website));else td.append(make('span','Website not found','small'));tr.append(td);td=make('td');const star=make('button',state.saved.has(key(r))?'★':'☆','star');star.setAttribute('aria-label','Shortlist '+r.name);star.setAttribute('aria-pressed',String(state.saved.has(key(r))));star.type='button';star.addEventListener('click',()=>{if(state.saved.has(key(r)))state.saved.delete(key(r));else state.saved.add(key(r));render()});td.append(star);tr.append(td);tbody.append(tr)}if(!total){const tr=make('tr'),td=make('td',undefined,'empty'),label=all.length?'No matching businesses':'No results yet';td.colSpan=5;td.append(make('strong',label),make('span',all.length?'Try different filters.':'Run a connected search or import authorized records.'));tr.append(td);tbody.append(tr)}$('page-label').textContent=total?`${state.page*PAGE+1}–${Math.min(total,(state.page+1)*PAGE)} of ${total} results`:'0 results';$('prev').disabled=state.page===0;$('next').disabled=state.page===max;$('csv-button').disabled=!total;$('json-button').disabled=!total}
function frame(src){const f=$('map-frame');if(src){f.src=src;f.hidden=false}else{f.removeAttribute('src');f.hidden=true}}
const embeds=new Map();function select(r){state.selected=r;$('select-empty').hidden=!(!r);$('detail').hidden=!r;if(!r){frame('');return}$('detail-title').textContent=r.name||'Unnamed business';$('detail-category').textContent=r.category;const dl=$('details-list');dl.replaceChildren();function add(k,v,url=''){if(!v)return;const dd=make('dd');if(url)dd.append(link(v,url));else dd.textContent=v;dl.append(make('dt',k),dd)}add('Address',r.address||'Not listed');add('Rating',r.rating?r.rating+' / 5':'Not listed');add('Reviews',r.reviews);add('Phone',r.phone);add('Email',r.email);add('Website',r.website||'Not found',r.website);for(const k of ['instagram','facebook','linkedin','tiktok','youtube','x'])add(k[0].toUpperCase()+k.slice(1),r[k],httpURL(r[k]));if(r.latitude&&r.longitude)add('Coordinates',r.latitude+', '+r.longitude);const u=resultMap(r);$('google-link').hidden=!u;if(u)$('google-link').href=u;else $('google-link').removeAttribute('href');const saved=embeds.get(key(r))||'';$('embed').value=saved;frame(saved);$('map-message').textContent='';render()}
function validEmbed(input){let src=str(input);if(src.length>25000)return '';if(src.startsWith('<')){const m=src.match(/^<iframe\b[^>]*?\s+src\s*=\s*(["'])([^"']+)\1/i);if(!m)return '';src=m[2].replace(/&amp;/g,'&')}try{const u=new URL(src);return u.origin==='https://www.google.com'&&u.pathname==='/maps/embed'&&u.searchParams.get('pb')&&!u.username&&!u.password?u.href:''}catch{return ''}}
$('show-embed').addEventListener('click',()=>{if(!state.selected)return;const u=validEmbed($('embed').value);$('map-message').dataset.error=String(!u);$('map-message').textContent=u?'Google Maps embed loaded.':'Paste an official Google Maps Share → Embed a map code.';if(u){embeds.set(key(state.selected),u);frame(u)}});$('clear-embed').addEventListener('click',()=>{if(state.selected)embeds.delete(key(state.selected));$('embed').value='';frame('');$('map-message').textContent='Map removed.'});
function history(){const box=$('history-list');box.replaceChildren();$('history-count').textContent=String(state.history.length);for(const h of state.history){const row=make('div',undefined,'history-item'),left=make('div');left.append(make('strong',h.query),make('span',h.rows.length+' businesses · '+h.source,'small'));const b=make('button','View', 'secondary');b.addEventListener('click',()=>{state.activeJob=null;state.resultsToken++;renderJobs();load(h.rows,h.query,h.source,false)});row.append(left,b);box.append(row)}if(!state.history.length)box.append(make('p','Search history for this session appears here.','muted'))}
function load(raw,query,source,record=true,refresh=false){const seen=new Set(),rows=[];for(const data of raw.slice(0,LIMIT)){if(!data||typeof data!=='object'||Array.isArray(data))continue;const r=normalize(data);if(!r.name)continue;const k=key(r);if(seen.has(k))continue;seen.add(k);rows.push(r)}const selected=state.selected?key(state.selected):null;state.rows=rows;if(!refresh){state.saved.clear();state.page=0;$('filter').value='';$('website-filter').value='all';$('sort').value='source';}state.source=source;state.query=query;$('result-label').textContent=query+' · '+source;select(refresh&&selected?rows.find(r=>key(r)===selected)||null:null);render();if(record){state.history.unshift({rows:raw.slice(0,LIMIT),query,source});state.history=state.history.slice(0,8);history()}note(rows.length?`${rows.length} businesses available. Verify details before outreach.`:'No businesses available yet.');if(!refresh)$('results').scrollIntoView({block:'start',behavior:'smooth'})}

const API='/api/find-clients';
async function api(path,method='GET',body){
  const opts={method,credentials:'same-origin',cache:'no-store'};
  if(body!==undefined){opts.headers={'Content-Type':'application/json'};opts.body=JSON.stringify(body)}
  const r=await fetch(API+path,opts);let data;try{data=await r.json()}catch{throw Error('Search service unavailable. Try again later.')}
  if(!r.ok)throw Error(str(data.message)||'Search service unavailable.');return data
}
async function status(){
  try{
    if(location.protocol==='file:')throw Error('Local preview');
    const x=await api('/status');
    state.ready=x.ready===true;$('provider-state').dataset.ready=String(state.ready);
    $('provider-label').textContent=state.ready?'Scraper connected':'Online search not connected';
    $('source-note').textContent=state.ready?('Original Google Maps Scraper Kit · '+(x.per_session_daily||3)+' searches per browser per 24 hours. Results depend on source and availability.'):
        'The online scraper is not connected. Authorized records can still be imported.';
    $('browser-sites').disabled=!state.ready||x.browser_sites!==true;if($('browser-sites').disabled)$('browser-sites').checked=false;
  }catch{
    state.ready=false;$('provider-state').dataset.ready='false';$('provider-label').textContent='Online search unavailable';$('source-note').textContent='The scraper server is not connected. Authorized records can still be imported.';
    $('browser-sites').disabled=true;
  }finally{$('search-button').disabled=!state.ready||state.loading;$('refresh-jobs').disabled=!state.ready}
}
function updateMapResearch(){
  const q=[$('category').value.trim(),$('location').value.trim()].filter(Boolean).join(' in '),a=$('maps-research');a.hidden=!q;if(q)a.href=mapsURL(q)
}
for(const id of ['category','location'])$(id).addEventListener('input',updateMapResearch);
const citySuggestions=new Map();let cityTimer=0;
$('location').addEventListener('input',()=>{
  clearTimeout(cityTimer);const q=$('location').value.trim();if(!state.ready||q.length<2||q.includes(';'))return;
  cityTimer=setTimeout(async()=>{try{const data=await api('/cities?q='+encodeURIComponent(q));if($('location').value.trim()!==q)return;const list=$('city-suggestions');list.replaceChildren();for(const c of data.cities||[]){if(!c.label)continue;citySuggestions.set(c.label,c);const o=make('option');o.value=c.label;list.append(o)}}catch{}},350);
});
function jobNotice(msg){$('job-notice').textContent=msg}
function renderJobs(){
  const tbody=$('jobs');tbody.replaceChildren();if(!state.jobs.length){const tr=make('tr'),td=make('td','No search jobs yet.','empty');td.colSpan=5;tr.append(td);tbody.append(tr);return}
  for(const j of state.jobs){
    if(!j||typeof j.id!=='string')continue;
    const tr=make('tr');if(j.id===state.activeJob)tr.className='job-current';
    tr.append(make('td',j.name||'Search'));const created=new Date(j.created);tr.append(make('td',Number.isNaN(+created)?j.created:created.toLocaleString()));
    const statusTd=make('td'),labels={pending:'Queued',working:'Searching',ok:'Completed',failed:'Incomplete'},chip=make('span',labels[j.status]||'Queued','job-status');chip.dataset.status=j.status;
    statusTd.append(chip);if(j.status==='working'||j.status==='pending'){const bar=make('progress');bar.max=100;bar.value=Number(j.progress?.percent)||0;bar.setAttribute('aria-label','Search progress');statusTd.append(bar,make('span',(j.progress?.stage||'queued')+' · '+bar.value+'%','small'))}if(j.error)statusTd.append(make('span',j.error,'small'));tr.append(statusTd,make('td',String(j.progress?.places||0)));
    const actions=make('td'),row=make('div',undefined,'actions'),view=make('button','View results','secondary'),del=make('button',j.status==='working'||j.status==='pending'?'Stop / delete':'Delete','secondary');
    view.type='button';del.type='button';view.addEventListener('click',()=>openJob(j,false));del.addEventListener('click',async()=>{if(!confirm('Delete this search and its saved results?'))return;try{await api('/jobs/'+j.id,'DELETE');if(state.activeJob===j.id){state.activeJob=null;state.resultsToken++;load([],'Search removed','Google Maps Scraper Kit',false,true)}await refreshJobs();jobNotice('Search deleted.')}catch(e){jobNotice(e.message)}});
    row.append(view,del);actions.append(row);tr.append(actions);tbody.append(tr);
  }
}
async function openJob(j,refresh){
  if(!j)return;if(!refresh){state.activeJob=j.id;state.jobStamp='';renderJobs()}
  const token=++state.resultsToken;
  try{
    const d=await api('/jobs/'+j.id+'/results');
    if(token!==state.resultsToken||state.activeJob!==j.id)return;
    if(!Array.isArray(d.rows))throw Error('Invalid results response.');
    load(d.rows,j.name,d.source||'Google Maps Scraper Kit',false,refresh);
    if(d.truncated)note('Showing up to 500 results for this job.');
    state.jobStamp=[j.status,j.progress?.places,j.progress?.percent,j.progress?.stage].join('|');
  }catch(e){if(token===state.resultsToken&&state.activeJob===j.id)jobNotice(e.message)}
}
async function refreshJobs(){
  if(!state.ready||state.polling)return;
  state.polling=true;
  try{
    const data=await api('/jobs');state.jobs=Array.isArray(data.jobs)?data.jobs:[];renderJobs();
    const active=state.jobs.find(j=>j.id===state.activeJob);
    if(active&&[active.status,active.progress?.places,active.progress?.percent,active.progress?.stage].join('|')!==state.jobStamp)await openJob(active,true)
  }catch(e){jobNotice(e.message)}finally{state.polling=false}
}
$('refresh-jobs').addEventListener('click',refreshJobs);
$('search-form').addEventListener('submit',async e=>{
  e.preventDefault();if(!state.ready||state.loading)return;
  const split=v=>[...new Set(v.split(';').map(s=>s.trim()).filter(Boolean))],
    categories=split($('category').value),cities=split($('location').value);
  if(!categories.length||!cities.length||categories.length>3||cities.length>3){jobNotice('Choose up to 3 business types and up to 3 cities. Separate multiple values with semicolons.');return}
  state.loading=true;$('search-button').disabled=true;$('search-button').textContent='Starting…';jobNotice('Submitting jobs to the scraper…');
  let started=0;
  try{
    for(const city of cities){
      const suggestion=citySuggestions.get(city);
      const body={categories,location:city,lang:$('lang').value.trim().toLowerCase(),country:$('country').value.trim()||suggestion?.country||'',zoom:Number($('zoom').value),depth:Number($('depth').value),max_time:Number($('max-time').value),email:$('email').checked,socials:$('socials').checked,browser_sites:$('browser-sites').checked&&!$('browser-sites').disabled,verify_emails:$('verify').checked};
      if(suggestion&&suggestion.lat!==undefined&&suggestion.lon!==undefined){body.lat=suggestion.lat;body.lon=suggestion.lon}
      await api('/jobs','POST',body);started++;
    }
    jobNotice(started+' search job'+(started===1?'':'s')+' started. Progress updates automatically.');
  }catch(err){jobNotice((started?started+' job(s) started. ':'')+(err.message||'Search could not start.'))}
  finally{state.loading=false;$('search-button').textContent='Start scraping ↗';$('search-button').disabled=!state.ready;await refreshJobs()}
});
for(const id of ['filter','website-filter','sort'])$(id).addEventListener(id==='filter'?'input':'change',()=>{state.page=0;render()});$('prev').addEventListener('click',()=>{state.page--;render()});$('next').addEventListener('click',()=>{state.page++;render()});
function parseCSV(input){const text=input.replace(/^\uFEFF/,'');const rows=[];let row=[],v='',quoted=false;for(let i=0;i<text.length;i++){const c=text[i];if(quoted){if(c==='"'&&text[i+1]==='"'){v+='"';i++}else if(c==='"')quoted=false;else v+=c}else if(c==='"'&&v==='')quoted=true;else if(c===','){row.push(v);v=''}else if(c==='\n'||c==='\r'){if(c==='\r'&&text[i+1]==='\n')i++;row.push(v);rows.push(row);row=[];v='';if(rows.length>LIMIT+2)break}else v+=c}if(quoted)throw Error('Invalid CSV: unclosed quoted field.');if(row.length||v){row.push(v);rows.push(row)}const header=(rows.shift()||[]).map(x=>x.trim().toLowerCase());return rows.filter(r=>r.some(Boolean)).map(r=>Object.fromEntries(header.map((h,i)=>[h,r[i]||''])))}
$('import-button').addEventListener('click',()=>$('import-file').click());$('import-file').addEventListener('change',async()=>{const file=$('import-file').files?.[0];if(!file)return;try{if(file.size>10*1024*1024)throw Error('Please import a file under 10 MB.');const text=await file.text(), raw=file.name.toLowerCase().endsWith('.json')?JSON.parse(text):parseCSV(text);if(!Array.isArray(raw))throw Error('File must contain a CSV table or a JSON array.');state.activeJob=null;state.resultsToken++;renderJobs();load(raw,'Imported records','User-provided file (local to this browser)')}catch(e){note(e.message||'Import failed.',true)}finally{$('import-file').value=''}});
const csvCell=v=>{let t=String(v??'');if(/^[\s]*[=+\-@\t\r\n]/.test(t))t="'"+t;return '"'+t.replace(/"/g,'""')+'"'};function exportFile(kind){const records=filtered(),keys=['name','category','address','rating','reviews','phone','email','website','latitude','longitude','placeId','map','instagram','facebook','linkedin','tiktok','youtube','x'];const out=records.map(r=>({...r,map:resultMap(r)}));const data=kind==='json'?JSON.stringify(out,null,2):'\ufeff'+keys.map(csvCell).join(',')+'\r\n'+out.map(r=>keys.map(k=>csvCell(r[k])).join(',')).join('\r\n');const blob=new Blob([data],{type:kind==='json'?'application/json':'text/csv;charset=utf-8'}),url=URL.createObjectURL(blob),a=make('a');a.href=url;a.download='thinkbeyond-clients.'+kind;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000)}$('csv-button').addEventListener('click',()=>exportFile('csv'));$('json-button').addEventListener('click',()=>exportFile('json'));
status().then(refreshJobs);history();setInterval(()=>{if(!document.hidden&&state.ready)refreshJobs()},5000);setInterval(()=>{if(!document.hidden&&!state.ready)status().then(refreshJobs)},30000);
})();
