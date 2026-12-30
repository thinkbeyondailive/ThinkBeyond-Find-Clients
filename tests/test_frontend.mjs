import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../store/find-clients.html',import.meta.url),'utf8'),js=readFileSync(new URL('../store/find-clients.js',import.meta.url),'utf8');
class Elem{
  constructor(tag='div'){this.tagName=tag;this.children=[];this.dataset={};this.attrs={};this.listeners={};this.value='';this.hidden=false;this.disabled=false;this.checked=false;this.textContent='';this.className=''}
  append(...els){this.children.push(...els)}
  replaceChildren(...els){this.children=els}
  addEventListener(name,fn){(this.listeners[name]??=[]).push(fn)}
  async fire(name){for(const fn of this.listeners[name]||[])await fn({preventDefault(){}})}
  setAttribute(k,v){this.attrs[k]=v}
  removeAttribute(k){delete this.attrs[k];delete this[k]}
  scrollIntoView(){}
  click(){return this.fire('click')}
  remove(){}
}
const ids=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],new Elem()]));
for(const [k,v] of Object.entries({'website-filter':'all',sort:'source',lang:'en',country:'IN',zoom:'15',depth:'5','max-time':'600'}))ids[k].value=v;
ids.email.checked=ids.socials.checked=true;
const document={getElementById:id=>ids[id]||null,createElement:t=>new Elem(t),body:new Elem('body'),hidden:false};
const jid='aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',jobs=[],requests=[];
const fetch=async(path,opts={})=>{
 requests.push({path,opts});
 if(path.endsWith('/status'))return Response.json({ready:true,per_session_daily:3,browser_sites:false});
 if(path.endsWith('/jobs')&&opts.method==='POST'){jobs.push({id:jid,name:'Dentists in Test city',created:'2026-12-30',status:'working',progress:{places:1,percent:50,stage:'search'}});return Response.json({id:jid},{status:201})}
 if(path.endsWith('/jobs'))return Response.json({jobs});
 if(path.endsWith('/results'))return Response.json({source:'TEST FIXTURE',rows:[{title:'Test Dental',address:'Test address',phone:'0123',review_rating:'4.5',latitude:'26',longitude:'94'}]});
 return Response.json({cities:[]});
};
const t=vm.createContext({document,location:{protocol:'https:'},URL,Blob,fetch,console,confirm:()=>true,setInterval:()=>0,setTimeout:()=>0,clearTimeout(){}});
vm.runInContext(js,t);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
test('UI connects to job API, starts a real-shaped job and loads result detail',async()=>{
 await tick();await tick();
 assert.equal(ids['provider-label'].textContent,'Scraper connected');assert.equal(ids['search-button'].disabled,false);
 ids.category.value='Dentists';ids.location.value='Test city';await ids['search-form'].fire('submit');
 assert.ok(requests.some(r=>r.opts.method==='POST'&&JSON.parse(r.opts.body).categories[0]==='Dentists'));
 assert.equal(ids.jobs.children.length,1);
 const job=ids.jobs.children[0], view=job.children[4].children[0].children[0];
 await view.fire('click');
 assert.equal(ids.total.textContent,'1');assert.equal(ids.phones.textContent,'1');assert.equal(ids.missing.textContent,'1');
 const business=ids.rows.children[0].children[0].children[0];assert.equal(business.textContent,'Test Dental');
 await business.fire('click');assert.equal(ids['detail-title'].textContent,'Test Dental');assert.match(ids['google-link'].href,/https:\/\/www.google.com\/maps\/search\//);
 ids.filter.value='not present';await ids.filter.fire('input');assert.match(ids.rows.children[0].children[0].children[0].textContent,/No matching/);
});
