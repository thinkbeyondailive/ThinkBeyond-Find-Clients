// Append to the verified current Worker. Never replace the store or checkout bundle.
const tbFcOriginalFetch=worker_default.fetch;
const tbFcPaths=new Map([['/find-clients',[tbFcHtml,'text/html']],['/studio/find-clients/v2.css',[tbFcCss,'text/css']],['/studio/find-clients/v2.js',[tbFcJs,'application/javascript']]]);
const tbFcHeaders={'X-Content-Type-Options':'nosniff','Referrer-Policy':'strict-origin-when-cross-origin','Permissions-Policy':'camera=(), microphone=(), geolocation=()','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-src https://www.google.com/maps/embed; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; object-src 'none'",'Cache-Control':'no-store'};
const tbFcJson=(data,status=200,headers={})=>new Response(JSON.stringify(data),{status,headers:{...tbFcHeaders,'Content-Type':'application/json; charset=utf-8',...headers}});
function tbFcConfig(env){
  if(env?.FIND_CLIENTS_ENABLED!=='enabled'||typeof env?.TB_GATEWAY_KEY!=='string'||env.TB_GATEWAY_KEY.length<32)return null;
  try{const u=new URL(env.TB_GATEWAY_URL);if(u.protocol!=='https:'||u.username||u.password||u.search||u.hash||u.pathname!=='/')return null;return {origin:u.origin,key:env.TB_GATEWAY_KEY}}catch{return null}
}
function tbFcSession(req){
  const match=(req.headers.get('Cookie')||'').match(/(?:^|;\s*)__Host-tbfc=([a-f0-9]{64})(?:;|$)/);
  if(match)return {id:match[1],headers:{}};
  const bytes=crypto.getRandomValues(new Uint8Array(32)), id=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
  return {id,headers:{'Set-Cookie':'__Host-tbfc='+id+'; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=604800'}}
}
async function tbFcRead(req,limit){
  const reader=req.body?.getReader();if(!reader)throw Error('Missing body');
  const decoder=new TextDecoder('utf-8',{fatal:true});let n=0,s='';
  try{while(true){const {done,value}=await reader.read();if(done)break;n+=value.byteLength;if(n>limit){await reader.cancel();throw Error('Too large')}s+=decoder.decode(value,{stream:true})}return JSON.parse(s+decoder.decode())}finally{reader.releaseLock()}
}
async function tbFcForward(req,config,path,session,body){
  const headers={'Authorization':'Bearer '+config.key,'X-TB-Session':session.id,'Accept':'application/json'};
  if(body!==undefined)headers['Content-Type']='application/json';
  const r=await fetch(config.origin+path,{method:req.method,headers,body:body===undefined?undefined:JSON.stringify(body),redirect:'error'});
  if(path==='/source'){
    if(!r.ok)return tbFcJson({message:'Source archive currently unavailable.'},503,session.headers);
    return new Response(r.body,{headers:{...tbFcHeaders,'Content-Type':'application/zip','Content-Disposition':'attachment; filename="ThinkBeyond-Find-Clients-Corresponding-Source.zip"',...session.headers}})
  }
  if(!/^application\/json(?:;|$)/i.test(r.headers.get('Content-Type')||''))return tbFcJson({message:'Search service temporarily unavailable.'},503,session.headers);
  // The gateway already bounds and sanitizes JSON. Stream it to stay within free Worker CPU limits.
  return new Response(r.body,{status:r.status,headers:{...tbFcHeaders,'Content-Type':'application/json; charset=utf-8',...session.headers}});
}
worker_default.fetch=async function(req,env,ctx){
  const u=new URL(req.url),p=u.pathname,config=tbFcConfig(env),preview=env?.FIND_CLIENTS_PREVIEW==='enabled';
  if(!config&&!preview)return tbFcOriginalFetch.call(this,req,env,ctx);
  if(tbFcPaths.has(p)&&['GET','HEAD'].includes(req.method)){
    const [body,type]=tbFcPaths.get(p),session=tbFcSession(req);
    return new Response(req.method==='HEAD'?null:body,{headers:{...tbFcHeaders,'Content-Type':type+'; charset=utf-8',...(p==='/find-clients'?session.headers:{})}});
  }
  if(p==='/find-clients/source.zip'){
    if(req.method!=='GET')return tbFcJson({message:'Method not allowed.'},405);
    if(!config)return tbFcJson({message:'Source archive is not activated.'},503);
    try{return await tbFcForward(req,config,'/source',tbFcSession(req))}catch{return tbFcJson({message:'Source archive unavailable.'},503)}
  }
  if(p.startsWith('/api/find-clients/')){
    const route=p.slice('/api/find-clients'.length),session=tbFcSession(req);
    if(route==='/status'){
      if(req.method!=='GET')return tbFcJson({message:'Method not allowed.'},405,session.headers);
      if(!config)return tbFcJson({ready:false,browser_sites:false},200,session.headers);
      try{return await tbFcForward(req,config,'/health',session)}catch{return tbFcJson({ready:false,browser_sites:false},200,session.headers)}
    }
    const valid=route==='/jobs'&&['GET','POST'].includes(req.method)||route==='/cities'&&req.method==='GET'||/^\/jobs\/[a-f0-9-]{36}$/.test(route)&&['GET','DELETE'].includes(req.method)||/^\/jobs\/[a-f0-9-]{36}\/results$/.test(route)&&req.method==='GET';
    if(!valid)return tbFcJson({message:'Not found.'},404,session.headers);
    if(['POST','DELETE'].includes(req.method)&&req.headers.get('Origin')!==u.origin)return tbFcJson({message:'Same-origin request required.'},403,session.headers);
    if(!config)return tbFcJson({message:'Online search service is not connected.'},503,session.headers);
    let body;
    if(req.method==='POST'){
      if(!/^application\/json(?:\s*;|$)/i.test(req.headers.get('Content-Type')||''))return tbFcJson({message:'JSON required.'},415,session.headers);
      try{body=await tbFcRead(req,8192)}catch{return tbFcJson({message:'Invalid search request.'},400,session.headers)}
    }
    const path=route==='/cities'?route+'?q='+encodeURIComponent((u.searchParams.get('q')||'').slice(0,100)):route;
    try{return await tbFcForward(req,config,path,session,body)}catch{return tbFcJson({message:'Search service temporarily unavailable.'},503,session.headers)}
  }
  // Only the homepage navigation changes when production is explicitly configured.
  if(p!=='/'||req.method!=='GET'||!config)return tbFcOriginalFetch.call(this,req,env,ctx);
  let forwarded=req;
  if(req.headers.has('if-none-match')||req.headers.has('if-modified-since')){const h=new Headers(req.headers);h.delete('if-none-match');h.delete('if-modified-since');forwarded=new Request(req,{headers:h})}
  const original=await tbFcOriginalFetch.call(this,forwarded,env,ctx);
  if(original.status!==200||!/^text\/html(?:;|$)/i.test(original.headers.get('Content-Type')||''))return original;
  try{
    const body=await original.clone().text();if(/href=["']\/find-clients["']/.test(body))return original;
    let patched=false;
    const updated=body.replace(/<nav\b[^>]*>[\s\S]*?<\/nav>/gi,nav=>{
      if(patched||!nav.includes('Website kits')||!nav.includes('How it works')||!nav.includes('Pricing'))return nav;
      const link=/<a\b[^>]*>\s*Website kits\s*<\/a>/i;if(!link.test(nav))return nav;patched=true;
      return nav.replace(link,m=>m+'<a href="/find-clients">Find Clients</a>');
    });
    if(!patched)return original;
    const headers=new Headers(original.headers);for(const n of ['content-length','content-encoding','etag','last-modified','content-md5','digest','accept-ranges'])headers.delete(n);
    headers.set('Cache-Control','no-store');return new Response(updated,{status:original.status,statusText:original.statusText,headers})
  }catch{return original}
};
