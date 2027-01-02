const {randomBytes} = require('node:crypto');
const {origin,readSteamSession} = require('../server/session.cjs');
const MAX = 1048576;
const allowed = new Set(['pair_create','pair_exchange','list','get','put','revoke_devices','device_revoke']);
module.exports = async function sync(req,res) {
  res.setHeader('Cache-Control','private, no-store');
  res.setHeader('Referrer-Policy','no-referrer');
  res.setHeader('Content-Type','application/json; charset=utf-8');
  const finish = (status, data) => {res.statusCode=status;res.end(JSON.stringify(data));};
  if(req.headers.host!=='drusabot.pro') return finish(403,{error:'canonical-domain'});
  // A fixed synthetic request checks the server-to-database path without reading a user.
  if(req.method==='GET' && req.url==='/api/sync?health=1'){
    try {
      const key=process.env.NAVIGATOR_SYNC_SECRET, base=process.env.NAVIGATOR_SUPABASE_URL;
      const api=process.env.NAVIGATOR_SUPABASE_PUBLISHABLE_KEY;
      if(!/^[0-9a-f]{64}$/.test(key||'')||!/^https:\/\/[a-z0-9-]+\.supabase\.co\/?$/.test(base||'')||!api)
        return finish(503,{ready:false});
      const request_text=JSON.stringify({action:'health',ts:Date.now(),nonce:randomBytes(16).toString('hex')});
      const rpc=await fetch(new URL('/rest/v1/rpc/navigator_sync',base),{method:'POST',
        headers:{apikey:api,'Content-Type':'application/json','x-navigator-server-key':key},
        body:JSON.stringify({request_text}),signal:AbortSignal.timeout(10000),redirect:'error'});
      const out=rpc.ok?await rpc.json():null;
      if(out?.status===401 && out?.body?.error==='unauthorized'){
        res.setHeader('Cache-Control','public, max-age=0, s-maxage=60, stale-while-revalidate=120');
        return finish(200,{ready:true});
      }
    } catch {}
    return finish(503,{ready:false});
  }
  if(req.method!=='POST') return finish(405,{error:'method'});
  if(!/^application\/json(?:;|$)/i.test(req.headers['content-type']||'')) return finish(415,{error:'content-type'});
  if(Number(req.headers['content-length']||0)>MAX) return finish(413,{error:'size'});
  try {
    let b=req.body;
    if(Buffer.isBuffer(b)) b=b.toString('utf8');
    if(typeof b==='string') {if(Buffer.byteLength(b)>MAX)return finish(413,{error:'size'}); b=JSON.parse(b);}
    if(!b||typeof b!=='object'||Array.isArray(b)||Buffer.byteLength(JSON.stringify(b))>MAX) return finish(400,{error:'request'});
    if(!allowed.has(b.action)) return finish(400,{error:'action'});
    const request={action:b.action,ts:Date.now(),nonce:randomBytes(16).toString('hex')};
    const bearer=req.headers.authorization;
    if(b.action==='pair_exchange') {
      if(req.headers.origin||bearer||!(/^[0-9a-f]{32}$/.test(b.code||''))) return finish(400,{error:'code'});
      request.code=b.code;
    } else if(bearer) {
      if(req.headers.origin||!/^Bearer [0-9a-f]{64}$/.test(bearer)||['pair_create','revoke_devices'].includes(b.action)) return finish(403,{error:'device'});
      request.deviceToken=bearer.slice(7);
    } else {
      if(req.headers.origin!==origin||b.action==='device_revoke') return finish(403,{error:'origin'});
      request.steamId=readSteamSession(req.headers.cookie);
      if(!request.steamId) return finish(401,{error:'unauthorized'});
    }
    if(['get','put'].includes(b.action)) {
      if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(b.id||''))return finish(400,{error:'id'});
      request.id=b.id;
    }
    if(b.action==='put'){
      if(!Number.isSafeInteger(b.expectedVersion)||b.expectedVersion<0||b.expectedVersion>999999999||!b.document||typeof b.document!=='object'||Array.isArray(b.document))return finish(400,{error:'document'});
      if(Buffer.byteLength(JSON.stringify(b.document))>524288)return finish(413,{error:'size'});
      request.expectedVersion=b.expectedVersion;
      request.document=b.document;
    }
    const key=process.env.NAVIGATOR_SYNC_SECRET;
    const base=process.env.NAVIGATOR_SUPABASE_URL;
    const api=process.env.NAVIGATOR_SUPABASE_PUBLISHABLE_KEY;
    if(!/^[0-9a-fA-F]{64}$/.test(key||'')||!/^https:\/\/[a-z0-9-]+\.supabase\.co\/?$/.test(base||'')||!api)return finish(503,{error:'unavailable'});
    const request_text=JSON.stringify(request);
    const rpc=await fetch(new URL('/rest/v1/rpc/navigator_sync',base),{method:'POST',
      headers:{apikey:api,'Content-Type':'application/json','x-navigator-server-key':key},body:JSON.stringify({request_text}),signal:AbortSignal.timeout(10000),redirect:'error'});
    if(!rpc.ok)return finish(503,{error:'unavailable'});
    const out=await rpc.json();
    if(!out||![200,400,401,403,404,409].includes(out.status)||!out.body||typeof out.body!=='object')return finish(503,{error:'unavailable'});
    return finish(out.status,out.body);
  } catch {return finish(503,{error:'unavailable'});}
};
