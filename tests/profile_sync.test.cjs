const assert=require('node:assert/strict');
const test=require('node:test');
const sync=require('../web/api/sync');
const {sign}=require('../web/server/session.cjs');
const key='1'.repeat(64), steamId='76561198000000000';
process.env.NAVIGATOR_SYNC_SECRET=key;
process.env.NAVIGATOR_SUPABASE_URL='https://example-test.supabase.co';
process.env.NAVIGATOR_SUPABASE_PUBLISHABLE_KEY='test-key';
const id='c62552f2-4ee3-4f69-950b-d98194d62401';
async function req(body,headers={},method='POST'){
  const res={setHeader(){},end(s){this.body=JSON.parse(s)}};
  await sync({method,headers:{host:'drusabot.pro','content-type':'application/json',...headers},body},res);
  return res;
}
test('server-key RPC isolates credentials and propagates revision conflict',async t=>{
  const payload=steamId+'.'+(Date.now()+10000);
  const cookie='__Host-navigator='+payload+'.'+sign(payload);
  const h={origin:'https://drusabot.pro',cookie};
  const calls=[];
  t.mock.method(global,'fetch',async(address,options)=>{
    assert.equal(String(address),'https://example-test.supabase.co/rest/v1/rpc/navigator_sync');
    const {request_text}=JSON.parse(options.body), r=JSON.parse(request_text);calls.push(r);
    assert.equal(options.headers['x-navigator-server-key'],key);
    assert.match(r.nonce,/^[a-f0-9]{32}$/);
    return new Response(JSON.stringify({status:r.action==='put'?409:200,body:r.action==='put'?{error:'conflict'}:{profiles:[]}}));
  });
  assert.equal((await req({action:'list',steamId:'76561198000000001'},h)).statusCode,200);
  assert.equal(calls[0].steamId,steamId);
  assert.equal((await req({action:'put',id,expectedVersion:2,document:{name:'Example'}},h)).statusCode,409);
  assert.equal((await req({action:'list'},{...h,origin:'https://wrong.example'})).statusCode,403);
  assert.equal((await req({action:'list'},{origin:h.origin})).statusCode,401);
  assert.equal((await req({action:'list'},{authorization:'Bearer '+'a'.repeat(64)})).statusCode,200);
  assert.equal(calls[2].deviceToken,'a'.repeat(64));assert.equal(calls[2].steamId,undefined);
  assert.equal((await req({action:'pair_create'},{authorization:'Bearer '+'a'.repeat(64)})).statusCode,403);
  assert.equal((await req({action:'pair_exchange',code:'a'.repeat(32)},h)).statusCode,400);
  assert.equal((await req({action:'pair_exchange',code:'a'.repeat(32)})).statusCode,200);
  assert.equal(calls.length,4);
});

test('health checks the database without a user identity',async t=>{
  let seen;
  t.mock.method(global,'fetch',async(address,options)=>{
    seen=JSON.parse(JSON.parse(options.body).request_text);
    assert.equal(options.headers['x-navigator-server-key'],key);
    return new Response(JSON.stringify({status:401,body:{error:'unauthorized'}}));
  });
  const res={headers:{},setHeader(k,v){this.headers[k]=v},end(s){this.body=JSON.parse(s)}};
  await sync({method:'GET',url:'/api/sync?health=1',headers:{host:'drusabot.pro'}},res);
  assert.equal(res.statusCode,200);assert.deepEqual(res.body,{ready:true});
  assert.equal(seen.action,'health');assert.equal(seen.steamId,undefined);assert.equal(seen.deviceToken,undefined);
});
