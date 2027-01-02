const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const dir=path.join(__dirname,'../web');
const catalog=JSON.parse(fs.readFileSync(path.join(dir,'art-catalog.json'),'utf8'));
class Node{
  constructor(doc,tag){this.ownerDocument=doc;this.tagName=tag;this.children=[];this.dataset={};this.attrs={};this.textContent='';}
  append(n){n.parentNode=this;this.children.push(n);}
  replaceChildren(){for(const n of this.children)n.parentNode=null;this.children=[];}
  setAttribute(k,v){this.attrs[k]=v;} addEventListener(k,v){this[k]=v;}
  focus(){} scrollIntoView(){}
}
const doc={createElement(tag){return new Node(doc,tag);},createElementNS(ns,tag){return new Node(doc,tag);}};
const walk=n=>[n,...n.children.flatMap(walk)];
test('external artwork loads only after opt-in and can be disabled',async()=>{
  const calls=[],storage=new Map(),win={localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},
    fetch:async(url,opts)=>{calls.push([url,opts]);return {ok:true,json:async()=>catalog};}};
  const ctx=vm.createContext({window:win,globalThis:win});
  for(const file of ['art-catalog.js','item-detail.js','build-view.js'])vm.runInContext(fs.readFileSync(path.join(dir,file),'utf8'),ctx);
  const panel=doc.createElement('div');
  win.NavigatorBuildView.render(panel,{skillGroups:[{gems:[{name:'Lightning Arrow'}]}],gear:[['Weapon 1','The Flame of Hope\nTribal Bow',[]]]});
  const toggle=walk(panel).find(n=>n.className==='nbv-art-toggle');
  assert.equal(calls.length,0);assert.ok(!walk(panel).some(n=>n.tagName==='img'));
  await toggle.click();
  assert.equal(calls.length,1);assert.equal(calls[0][0],'art-catalog.json');
  const images=walk(panel).filter(n=>n.tagName==='img');
  assert.equal(images.length,2);assert.ok(images.every(n=>n.src.startsWith('https://cdn.poe2db.tw/image/')&&n.referrerPolicy==='no-referrer'));
  assert.equal(storage.get('navigator-art-enabled-v1'),'1');
  await toggle.click();assert.equal(storage.get('navigator-art-enabled-v1'),'0');
  assert.ok(!walk(panel).some(n=>n.tagName==='img'));
});
