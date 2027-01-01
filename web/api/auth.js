const {randomBytes, createHmac, timingSafeEqual} = require('node:crypto');
const {readFileSync} = require('node:fs');
const origin = 'https://drusabot.pro';
const endpoint = 'https://steamcommunity.com/openid/login';
const ns = 'http://specs.openid.net/auth/2.0';
const session = '__Host-navigator';
const state = '__Host-steam-state';
const cookie = (key, value, seconds) =>
  key + '=' + value + '; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=' + seconds;
const callback = token => origin + '/api/auth?action=callback&state=' + token;

module.exports = async function auth(req,res) {
  res.setHeader('Cache-Control','private, no-store');
  res.setHeader('Referrer-Policy','no-referrer');
  const finish = (status, data) => {
    res.setHeader('Content-Type','application/json; charset=utf-8');
    res.statusCode = status;
    res.end(JSON.stringify(data));
  };
  const redirect = location => {
    res.statusCode = 303;
    res.setHeader('Location', location);
    res.end();
  };
  const params = new URL(req.url, origin).searchParams;
  const action = params.get('action');
  if (req.headers.host !== 'drusabot.pro') return finish(403,{error:'canonical-domain'});
  if (new Set(params.keys()).size !== params.size) return finish(400,{error:'duplicate'});
  const cookies = Object.fromEntries((req.headers.cookie || '').split(/;\s*/).map(s=>s.split('=')));
  if (action === 'logout') {
    if (req.method !== 'POST' || req.headers.origin !== origin) return finish(403,{error:'origin'});
    res.setHeader('Set-Cookie',[cookie(session,'',0),cookie(state,'',0)]);
    return finish(200,{steamId:null});
  }
  if (req.method !== 'GET') return finish(405,{error:'method'});
  try {
    const key = readFileSync(require('node:path').join(__dirname, '..', 'session.key'));
    if (key.length !== 32) throw Error();
    const sign = data => createHmac('sha256',key).update(data).digest('base64url');
    if (action === 'session') {
      const match = /^(7656119\d{10})\.(\d{13})\.([\w-]{43})$/.exec(cookies[session] || '');
      if (match && Number(match[2]) > Date.now() &&
          timingSafeEqual(Buffer.from(match[3]),Buffer.from(sign(match[1]+'.'+match[2])))) {
        return finish(200,{steamId:match[1]});
      }
      return finish(200,{steamId:null});
    }
    if (action === 'steam') {
      const token = randomBytes(32).toString('hex');
      res.setHeader('Set-Cookie',cookie(state,token,600));
      const select = ns + '/identifier_select';
      const query = new URLSearchParams({'openid.ns':ns,'openid.mode':'checkid_setup',
        'openid.realm':origin+'/', 'openid.return_to':callback(token),
        'openid.claimed_id':select,'openid.identity':select});
      return redirect(endpoint+'?'+query);
    }
    if (action !== 'callback') return finish(404,{error:'action'});
    const token = params.get('state');
    const fail = () => redirect('/?login=failed');
    if (!/^[0-9a-f]{64}$/.test(token) || token !== cookies[state]) return fail();
    res.setHeader('Set-Cookie',cookie(state,'',0));
    const get = name => params.get('openid.'+name);
    if (get('mode') === 'cancel') return redirect('/?login=cancelled');
    const id = /^https:\/\/steamcommunity\.com\/openid\/id\/(7656119\d{10})$/.exec(get('claimed_id'));
    const signed = (get('signed') || '').split(',');
    const issued = Date.parse((get('response_nonce') || '').slice(0,20));
    if (!id || get('identity') !== id[0] || get('ns') !== ns || get('mode') !== 'id_res' ||
        get('op_endpoint') !== endpoint || get('return_to') !== callback(token) ||
        !Number.isFinite(issued) || Math.abs(Date.now()-issued)>300000 ||
        !['claimed_id','identity','op_endpoint','return_to','response_nonce','assoc_handle']
          .every(k=>signed.includes(k) && get(k)) || !get('sig')) return fail();
    const body = new URLSearchParams([...params].filter(([k])=>k.startsWith('openid.')));
    body.set('openid.mode','check_authentication');
    const check = await fetch(endpoint,{method:'POST',body,redirect:'error',signal:AbortSignal.timeout(8000)});
    if (!check.ok || !/^is_valid:true\r?$/m.test(await check.text())) return fail();
    const payload = id[1]+'.'+(Date.now()+8*3600000);
    res.setHeader('Set-Cookie',[cookie(state,'',0),cookie(session,payload+'.'+sign(payload),28800)]);
    return redirect('/?login=success');
  } catch {
    return action === 'callback' ? redirect('/?login=failed') : finish(503,{error:'unavailable'});
  }
};
