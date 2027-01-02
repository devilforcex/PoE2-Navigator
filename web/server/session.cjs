const {createHmac,timingSafeEqual}=require('node:crypto');
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const origin='https://drusabot.pro';
const session='__Host-navigator';
function sign(data){
  const key=readFileSync(join(__dirname,'..','session.key'));
  if(key.length!==32)throw Error('session unavailable');
  return createHmac('sha256',key).update(data).digest('base64url');
}
function readSteamSession(cookieHeader){
  const values=(cookieHeader||'').split(/;\s*/).filter(x=>x.startsWith(session+'='));
  if(values.length!==1)return null;
  const match=/^(7656119\d{10})\.(\d{13})\.([\w-]{43})$/.exec(values[0].slice(session.length+1));
  return match&&Number(match[2])>Date.now()&&timingSafeEqual(Buffer.from(match[3]),Buffer.from(sign(match[1]+'.'+match[2])))?match[1]:null;
}
module.exports={sign,readSteamSession,origin,session};
