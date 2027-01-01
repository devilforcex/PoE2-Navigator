const assert = require("node:assert/strict");
const test = require("node:test");
const auth = require("../web/api/auth");
process.chdir(require("node:path").resolve(__dirname, "../web"));
async function request(query, cookie="", method="GET", origin="https://drusabot.pro") {
  const headers = {};
  const res = {setHeader(k,v){headers[k]=v},end(body){this.data=body && JSON.parse(body)}};
  await auth({url:"/api/auth?"+query,method,headers:{host:"drusabot.pro",cookie,origin}},res);
  return {...res,headers};
}
test("Steam handoff, callback binding, session and logout",async t=>{
  const first = await request("action=steam");
  const url = new URL(first.headers.Location);
  assert.equal(url.origin,"https://steamcommunity.com");
  const callback = new URL(url.searchParams.get("openid.return_to"));
  const state = first.headers["Set-Cookie"].split(";")[0];
  const query = callback.searchParams;
  const steamId = "76561198000000000";
  const identity = "https://steamcommunity.com/openid/id/"+steamId;
  for(const [k,v] of Object.entries({ns:url.searchParams.get("openid.ns"),mode:"id_res",
    op_endpoint:url.origin+url.pathname,return_to:callback.href,claimed_id:identity,identity,
    assoc_handle:"test",sig:"test",response_nonce:new Date().toISOString().slice(0,19)+"Ztest",
    signed:"op_endpoint,return_to,claimed_id,identity,response_nonce,assoc_handle"})) query.set("openid."+k,v);
  let valid = false;
  const verify=t.mock.method(global,"fetch",async (address,options)=>{
    assert.equal(address,"https://steamcommunity.com/openid/login");
    assert.equal(options.body.get("openid.mode"),"check_authentication");
    return new Response("is_valid:"+valid+"\n");
  });
  assert.equal((await request(query)).headers.Location,"/?login=failed");
  assert.equal(verify.mock.callCount(),0);
  assert.equal((await request(query,state)).headers.Location,"/?login=failed");
  assert.equal(verify.mock.callCount(),1);
  valid=true;
  const success=await request(query,state);
  assert.equal(success.headers.Location,"/?login=success");
  const session=success.headers["Set-Cookie"][1];
  assert.match(session,/Secure; HttpOnly; SameSite=Lax/);
  const token=session.split(";")[0];
  assert.equal((await request("action=session",token)).data.steamId,steamId);
  assert.equal((await request("action=session",token+"a")).data.steamId,null);
  assert.equal((await request("action=logout",token,"POST","https://example.org")).statusCode,403);
  assert.match((await request("action=logout",token,"POST")).headers["Set-Cookie"][0],/Max-Age=0/);
});
