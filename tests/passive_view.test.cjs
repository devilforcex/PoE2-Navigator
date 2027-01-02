const test=require('node:test');
const assert=require('node:assert/strict');
const {createHash,webcrypto}=require('node:crypto');
const view=require('../web/passive-view.js');
const fixture=()=>({tree:'Default',nodes:{
  root:{out:['1']},
  '1':{skill:1,name:'First',x:0,y:0,stats:['10% increased [Fire|Fire] Damage'],out:['2','99']},
  '2':{skill:2,name:'Second',x:100,y:100,in:['1'],connections:[{to:'1'}],isNotable:true},
  '3':{skill:3,name:'Ascendancy',x:2,y:3,ascendancyId:'Ranger1'},
  '4':{skill:4,name:'Invalid',x:Infinity,y:4},
  '5':{skill:8,name:'Wrong ID',x:1,y:2}
}});
test('floating details flip at the edge and stay within the viewport',()=>{
  const size={width:320,height:220},vp={left:0,top:0,width:1000,height:700};
  assert.deepEqual(view.placeFloat({x:100,y:100},size,vp),{x:114,y:88});
  assert.deepEqual(view.placeFloat({x:950,y:690},size,vp),{x:616,y:472});
  assert.deepEqual(view.placeFloat({x:2,y:1},size,{left:0,top:0,width:340,height:240}),{x:12,y:8});
  assert.deepEqual(view.placeFloat({x:60,y:70},size,{left:20,top:30,width:340,height:250}),{x:32,y:52});
});
test('parse accepts only matching base-tree IDs and deduplicates links',()=>{
  const graph=view.parseExport(fixture());
  assert.deepEqual([...graph.nodes.keys()],[1,2]);
  assert.deepEqual(graph.edges,[[1,2]]);
  assert.equal(graph.nodes.get(1).stats[0],'10% increased Fire Damage');
  assert.equal(graph.nodes.get(2).kind,'notable');
  assert.deepEqual(graph.bounds,{minX:0,maxX:100,minY:0,maxY:100});
  assert.throws(()=>view.parseExport({tree:'Other',nodes:{}}));
});
test('projection, hit testing and missing allocations use stable IDs',()=>{
  const graph=view.parseExport(fixture()),cam=view.fit(graph.bounds,232,232);
  assert.deepEqual(view.project(graph.nodes.get(1),cam,232,232),{x:16,y:16});
  assert.equal(view.hitTest(graph.nodes,cam,232,232,16,16),1);
  assert.equal(view.hitTest(graph.nodes,cam,232,232,116,16),null);
  assert.deepEqual(view.reconcile([1,'2',2,3,0,'bad'],graph),{shown:[1,2],missing:[3]});
});
test('Git blob verification hashes exact bytes and rejects unpinned exports',async()=>{
  const bytes=new TextEncoder().encode('test 🧭');
  const expected=createHash('sha1').update('blob '+bytes.byteLength+'\0').update(bytes).digest('hex');
  assert.equal(await view.gitBlobSha(bytes,webcrypto),expected);
  await assert.rejects(view.verifiedExport(bytes.buffer,'0_5',webcrypto),/версия/);
  await assert.rejects(view.verifiedExport(bytes.buffer,'1_0',webcrypto),/не съвпада/);
  await assert.rejects(view.gitBlobSha(bytes,{}),/HTTPS/);
});
test('remote load is opt-in, pinned, bounded and sends no profile',async()=>{
  let call;
  const fetch=async (url,options)=>{call={url,options};return {ok:true,headers:new Map([['content-length',view.LIMIT+1]])};};
  await assert.rejects(view.fetchExport(fetch,webcrypto),/8 MiB/);
  assert.equal(call.url,view.PIN.url);
  const {signal,...options}=call.options;
  assert.deepEqual(options,{credentials:'omit',referrerPolicy:'no-referrer',cache:'default'});
  assert.equal(signal.aborted,false);
});
test('weapon-set records stay separate and reject ambiguous or invalid IDs',()=>{
  const child=(tagName,nodes)=>({tagName,getAttribute:key=>key==='nodes'?nodes:null});
  const spec={children:[child('WeaponSet1','1, 2'),child('WeaponSet2','3,4'),child('Other','5')]};
  assert.deepEqual(view.readWeaponSets(spec),[{id:1,nodes:[1,2]},{id:2,nodes:[3,4]}]);
  assert.deepEqual(view.readWeaponSets({children:[child('WeaponSet1','1,1'),child('WeaponSet2','bad')]}),[]);
  assert.deepEqual(view.readWeaponSets({children:[child('WeaponSet1','1'),child('WeaponSet1','2')]}),[]);
  assert.deepEqual(view.readWeaponSets({children:[child('WeaponSet1',''),child('WeaponSet2',null)]}),[{id:1,nodes:[]}]);
});
test('passive search matches names, IDs and recorded stats without changing allocations',()=>{
  const node={id:123,name:'First',stats:['10% increased Fire Damage']};
  assert.equal(view.matchesNode(node,' fire '),true);
  assert.equal(view.matchesNode(node,'123'),true);
  assert.equal(view.matchesNode(node,'cold'),false);
  assert.equal(view.matchesNode(node,''),true);
  assert.deepEqual(node,{id:123,name:'First',stats:['10% increased Fire Damage']});
});
test('passive symbols are derived from recorded text, with a neutral fallback',()=>{
  assert.equal(view.nodeSymbol({name:'Projectile Damage',stats:[] }),'bow');
  assert.equal(view.nodeSymbol({name:'Storm',stats:['10% increased Lightning Damage']}),'lightning');
  assert.equal(view.nodeSymbol({name:'Unknown',stats:[]}),'generic');
  const f=fixture();f.nodes['1'].icon='Art/2DArt/SkillIcons/passives/BowDamage.png';
  f.nodes['2'].icon='https://example.com/unsafe.png';
  const graph=view.parseExport(f);
  assert.equal(graph.nodes.get(1).icon,'Art/2DArt/SkillIcons/passives/BowDamage.webp');
  assert.equal(graph.nodes.get(2).icon,null);
});
