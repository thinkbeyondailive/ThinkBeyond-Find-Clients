import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {webcrypto} from 'node:crypto';
const home='<html><head></head><body><nav><a href="#collection">Website kits</a><a href="#steps">How it works</a><a href="#bundle">Pricing</a></nav><main>STOREFRONT</main></body></html>';
const code=readFileSync(new URL('../store/worker-overlay.js',import.meta.url),'utf8');
const calls=[];
const backend=async(url,init)=>{
  calls.push({url,init});assert.equal(new URL(url).origin,'https://backend.example');assert.equal(init.headers.Authorization,'Bearer '+'X'.repeat(64));assert.match(init.headers['X-TB-Session'],/^[a-f0-9]{64}$/);
  if(url.endsWith('/health'))return Response.json({ready:true,engine:'Google Maps Scraper Kit 2.5.2'});
  if(url.endsWith('/source'))return new Response('SOURCE');
  if(url.endsWith('/jobs')&&init.method==='POST')return Response.json({id:'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa'},{status:201});
  if(url.endsWith('/results'))return Response.json({rows:[{title:'TEST FIXTURE'}]});
  return Response.json({jobs:[]});
};
const context=vm.createContext({Request,Response,Headers,URL,TextDecoder,Uint8Array,crypto:webcrypto,fetch:backend,console,home});
vm.runInContext("var worker_default={fetch(req){const url=new URL(req.url);return new Response(url.pathname==='/'?home:'UNCHANGED '+url.pathname,{headers:{'Content-Type':'text/html','ETag':'original'}})}};"+code,context);
const worker=context.worker_default;
const base='https://store.example', request=(p,i)=>new Request(base+p,i);
const env={FIND_CLIENTS_ENABLED:'enabled',TB_GATEWAY_URL:'https://backend.example',TB_GATEWAY_KEY:'X'.repeat(64)};
const preview={FIND_CLIENTS_PREVIEW:'enabled'};
test('disabled preserves homepage and checkout; preview does not insert nav',async()=>{
  for(const e of [{},preview,{...env,TB_GATEWAY_URL:'http://backend.example'}])assert.equal(await (await worker.fetch(request('/'),e)).text(),home);
  assert.equal(await (await worker.fetch(request('/api/checkout'),env)).text(),'UNCHANGED /api/checkout');
});
test('configured homepage adds Find Clients only',async()=>{
  const r=await worker.fetch(request('/'),env);assert.equal(await r.text(),home.replace('Website kits</a>','Website kits</a><a href="/find-clients">Find Clients</a>'));assert.equal(r.headers.get('etag'),null)
});
test('page + assets + secure cookie + CSP',async()=>{
  const r=await worker.fetch(request('/find-clients'),preview);assert.match(await r.text(),/Search jobs/);assert.match(r.headers.get('Set-Cookie'),/__Host-tbfc=[a-f0-9]{64}; Path=\/; Secure; HttpOnly; SameSite=Strict/);
  assert.match(r.headers.get('Content-Security-Policy'),/frame-src https:\/\/www.google.com\/maps\/embed/);
  for(const e of ['js','css'])assert.equal((await worker.fetch(request('/studio/find-clients/v2.'+e),preview)).status,200);
});
test('preview status false, no backend requests',async()=>{
  const n=calls.length;assert.equal((await (await worker.fetch(request('/api/find-clients/status'),preview)).json()).ready,false);assert.equal(calls.length,n)
});
test('real gateway route translation and isolated session capability',async()=>{
  const c='a'.repeat(64),headers={Cookie:'__Host-tbfc='+c,Origin:base,'Content-Type':'application/json'};
  const r=await worker.fetch(request('/api/find-clients/jobs',{method:'POST',headers,body:JSON.stringify({categories:['Dental'],location:'Test city'})}),env);
  assert.equal(r.status,201);assert.equal(calls.at(-1).init.headers['X-TB-Session'],c);assert.deepEqual(JSON.parse(calls.at(-1).init.body),{categories:['Dental'],location:'Test city'});
  assert.equal((await (await worker.fetch(request('/api/find-clients/jobs/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa/results',{headers}),env)).json()).rows[0].title,'TEST FIXTURE');
});
test('cross-origin POST and DELETE, unexpected API paths and oversize body rejected',async()=>{
  const post=(origin,body)=>request('/api/find-clients/jobs',{method:'POST',headers:{Origin:origin,'Content-Type':'application/json'},body:JSON.stringify(body)});
  const n=calls.length;
  assert.equal((await worker.fetch(post('https://wrong.example',{}),env)).status,403);
  assert.equal((await worker.fetch(post(base,{x:'x'.repeat(9000)}),env)).status,400);
  assert.equal((await worker.fetch(request('/api/find-clients/jobs/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',{method:'DELETE',headers:{Origin:'https://wrong.example'}}),env)).status,403);
  assert.equal((await worker.fetch(request('/api/find-clients/internal'),env)).status,404);
  assert.equal(calls.length,n)
});
test('source available through protected server path only',async()=>{
  const r=await worker.fetch(request('/find-clients/source.zip'),env);assert.equal(await r.text(),'SOURCE');assert.match(r.headers.get('Content-Disposition'),/attachment/);
});
