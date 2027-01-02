const test=require('node:test');const assert=require('node:assert/strict');
const view=require('../web/build-view.js');
const {File}=require('node:buffer');
test('site chrome ships with semantic controls and a separate high-contrast palette',()=>{
  const fs=require('node:fs'),path=require('node:path');
  const read=f=>fs.readFileSync(path.join(__dirname,'../web',f),'utf8');
  const html=read('index.html'),css=read('site-ui.css'),build=read('build.cjs');
  assert.match(html,/href="site-ui\.css"/);
  assert.match(build,/'site-ui\.css'/);
  for(const id of ['inspect','save','open','journal','hero','exchange','faq'])
    assert.match(html,new RegExp('<button[^>]*id="'+id+'"'));
  assert.match(css,/--ui-text:\s*#ffffff/i);
  assert.match(css,/--ui-red:\s*#ff3b30/i);
  assert.match(html,/<a class="ui-link-action"[^>]+target="_blank"/);
});
test('structured gems keep level and names; old string groups work',()=>{
assert.deepEqual(view.normalizedSkills({skillGroups:[{gems:[{name:'Lightning Arrow',level:12},{name:'Martial Tempo'}]}],groups:['ignored']}),[[{name:'Lightning Arrow',level:12},{name:'Martial Tempo',level:null}]]);
assert.deepEqual(view.normalizedSkills({groups:['Lightning Arrow · 12 + Martial Tempo']}),[[{name:'Lightning Arrow',level:12},{name:'Martial Tempo',level:null}]]);
assert.deepEqual(view.normalizedSkills({}),[]);
});
test('reported zero is preserved, missing stats absent, resistance rendered once',()=>{
const rows=view.statRows({stats:[['Life','0'],['Mana',null],['FireResist','75%'],['ColdResist',55],['Unknown',24]]});
assert.deepEqual(rows.map(x=>[x.key,x.value]),[['Life','0'],['FireResist','75%'],['ColdResist','55%']]);
});
test('socket/slot fallback labels do not imply unreported data',()=>{
assert.equal(view.runeText(null),'Няма записани сокети');assert.match(view.runeText([]),/Неизвестна/);
assert.match(view.runeText(['None','Iron Rune']),/1\/2 свободни/);
assert.equal(view.slotGlyph('Weapon 1'),'weapon');assert.equal(view.slotGlyph('Unknown slot'),'diamond');
assert.equal(view.slotArea('Body Armour'),'body');assert.equal(view.slotArea('Weapon 1'),'weapon');
assert.equal(view.slotArea('Unrecognised'),'');
});
test('local icons are normalized, bounded, and only accept raster signatures',async()=>{
  assert.equal(view.iconKey('  LIGHTNING   Arrow '),'lightning arrow');
  assert.equal(view.imageType(new Uint8Array([137,80,78,71,13,10,26,10])),'png');
  assert.equal(view.imageType(new TextEncoder().encode('<svg>bad</svg>')),null);
  const made=[],revoked=[],urls={createObjectURL(){const u='blob:'+made.length;made.push(u);return u;},revokeObjectURL(u){revoked.push(u);}};
  const png=new File([new Uint8Array([137,80,78,71,13,10,26,10])],'Lightning Arrow.png',{type:'image/png'});
  assert.equal(await view.importIcons([png],urls),1);
  await assert.rejects(view.importIcons([new File(['<svg/>'],'unsafe.svg')],urls),/Няма валидни/);
  assert.equal(await view.importIcons([png],urls),1);
  assert.deepEqual(revoked,['blob:0']);view.clearIcons(urls);assert.deepEqual(revoked,['blob:0','blob:1']);
});
// A minimal DOM double verifies text-only rendering and native interactive controls.
class Node{constructor(d,tag){this.ownerDocument=d;this.tagName=tag;this.children=[];this.dataset={};this.attrs={};this.textContent='';}append(n){this.children.push(n);}replaceChildren(){this.children=[];}setAttribute(k,v){this.attrs[k]=v;}addEventListener(k,v){this[k]=v;}focus(){}scrollIntoView(){}}
const doc={createElement(tag){return new Node(doc,tag);},createElementNS(ns,tag){return new Node(doc,tag);}};
function walk(n){return [n,...n.children.flatMap(walk)];}
test('rendered snapshot keeps untrusted strings as text and exposes details/buttons',()=>{
const panel=doc.createElement('div');const unsafe='<img onerror=alert(1)>';
view.render(panel,{title:unsafe,nodes:9,stats:[['Life',10]],notes:[unsafe],groups:[unsafe],gear:[['Weapon 1',unsafe+'\n+10 damage',['None']]]});
const nodes=walk(panel);assert.ok(nodes.some(n=>n.textContent===unsafe));assert.ok(nodes.some(n=>n.tagName==='details'));assert.ok(nodes.some(n=>n.tagName==='button'&&typeof n.click==='function'));assert.ok(!nodes.some(n=>n.tagName==='img'));
view.render(panel,null);assert.ok(walk(panel).some(n=>n.textContent==='Няма импортиран билд'));
});
test('skill cards retain explicit labels, slots, quality and weapon sets only',()=>{
  const cards=view.skillCards({skillGroups:[{label:'Clear',slot:'Weapon 1',weaponSets:[1,1,3],
    gems:[{name:'Lightning Arrow',level:12,quality:20},{name:'Innervate',quality:null}]}]});
  assert.deepEqual(cards[0],{label:'Clear',slot:'Weapon 1',weaponSets:[1],
    gems:[{name:'Lightning Arrow',level:12,quality:20},{name:'Innervate',level:null,quality:null}]});
  assert.deepEqual(view.skillCards({groups:['Lightning Arrow · 12 + Innervate']})[0].weaponSets,[]);
});
test('review steps only offer sections supported by the snapshot',()=>{
  assert.deepEqual(view.reviewSteps({}),[]);
  assert.deepEqual(view.reviewSteps({gear:[['Helmet','Cap']],groups:['Lightning Arrow'],
    passive:{nodes:[1]},notes:['Review the recorded tree.']}).map(s=>s.key),
    ['equipment','skills','tree','notes']);
  assert.deepEqual(view.reviewSteps({notes:[null,'  ']}),[]);
});
test('review cards use complete saved values, explicit references and the selected journal',()=>{
  const data={stats:[['FireResist',70],['ColdResist',35],['LightningResist',55]],
    gear:[['Boots','Boots',['None']],['Helmet','Cap',null]],
    guideSkills:[{skill:'Lightning Arrow',missing:['Innervate']}],
    passive:{nodes:[1]},guideTree:'Оставащи възли до Precision Salvo.'};
  const cards=view.reviewActions(data,{title:'Quest · Активен',description:'Read the journal.',
    boss:{name:'Boss',bg:'Existing note.'}});
  assert.deepEqual(cards.map(c=>c.key),['equipment','skills','tree','journal']);
  assert.match(cards[0].detail,/35%.*Boots/);
  assert.match(cards[1].detail,/Innervate/);
  assert.match(cards[3].detail,/Boss.*Existing note/);
  assert.deepEqual(view.reviewActions({stats:[['FireResist',20],['ColdResist',30]]}),[]);
  assert.deepEqual(view.reviewActions({stats:[['FireResist',20],['FireResist',30],['ColdResist',30],['LightningResist',40]]}),[]);
  assert.deepEqual(view.reviewActions({stats:[['FireResist',50],['ColdResist',50],['LightningResist',50]]}),[]);
});
test('build tabs support wrapped arrows and Home/End without handling other keys',()=>{
  const keys=['equipment','skills','tree','stats','notes'];
  assert.equal(view.tabTarget(keys,'equipment','ArrowLeft'),'notes');
  assert.equal(view.tabTarget(keys,'notes','ArrowRight'),'equipment');
  assert.equal(view.tabTarget(keys,'skills','ArrowRight'),'tree');
  assert.equal(view.tabTarget(keys,'tree','Home'),'equipment');
  assert.equal(view.tabTarget(keys,'tree','End'),'notes');
  assert.equal(view.tabTarget(keys,'tree','Enter'),null);
  assert.equal(view.tabTarget(keys,'missing','Home'),null);
});
test('build starts with one selected tab and preserves section on rerender',()=>{
  const panel=doc.createElement('div');
  const data={gear:[['Helmet','Cap']],passive:{nodes:[]}};
  view.render(panel,data);
  let tabs=walk(panel).filter(n=>n.attrs?.role==='tab');
  let panels=walk(panel).filter(n=>n.attrs?.role==='tabpanel');
  assert.equal(tabs.length,5);assert.equal(panels.filter(n=>!n.hidden).length,1);
  assert.equal(tabs[0].attrs['aria-selected'],'true');
  tabs[1].click();
  assert.equal(tabs[1].attrs['aria-selected'],'true');
  assert.equal(panels[0].hidden,true);assert.equal(panels[1].hidden,false);
  const result=view.render(panel,data);
  tabs=walk(panel).filter(n=>n.attrs?.role==='tab');
  assert.equal(tabs[1].attrs['aria-selected'],'true');assert.ok(result.treeHost);
});
