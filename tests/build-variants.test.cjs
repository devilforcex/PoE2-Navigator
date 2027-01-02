const test=require('node:test');
const assert=require('node:assert/strict');
const variants=require('../web/build-variants.js');
const element=(attrs={},children=[])=>({
  getAttribute(k){return attrs[k]??null;},
  querySelectorAll(){return children;}
});
function root(){
  const sets={
    ':scope > Skills':element({activeSkillSet:'1'},[element({id:'1',title:'Campaign'}),element({id:'2',title:'Maps'})]),
    ':scope > Items':element({activeItemSet:'1'},[element({id:'1'}),element({id:'2'})]),
    ':scope > Tree':element({activeSpec:'2'},[element({title:'Early'}),element({title:'Late'})])
  };
  return {querySelector:s=>sets[s]??null};
}
test('describes explicit sets without guessing how they correspond',()=>{
  const d=variants.describe(root());
  assert.equal(d.activeSkillSet.active,'1');
  assert.equal(d.activeSpec.active,'2');
  assert.deepEqual(d.activeSkillSet.options.map(x=>x.label),['Campaign','Maps']);
  const s=variants.select(d,{activeSkillSet:'2',activeItemSet:'1',activeSpec:'1'});
  assert.equal(s.changed,true);
  assert.deepEqual(s.values,{activeSkillSet:'2',activeItemSet:'1',activeSpec:'1'});
});
test('invalid choices do not select a different or nonexistent set',()=>{
  const d=variants.describe(root());
  assert.deepEqual(variants.select(d,{activeSkillSet:'999',activeSpec:'bad'}).values,
    {activeSkillSet:'1',activeItemSet:'1',activeSpec:'2'});
  assert.equal(variants.select(d,null).changed,false);
  assert.equal(variants.clean('  A\u0000B  '),'AB');
});
test('duplicate IDs and ambiguous active sets are not guessed',()=>{
  const duplicate=element({},[element({id:'1'}),element({id:'1'}),element({id:'2'})]);
  const d=variants.describe({querySelector:s=>s===':scope > Skills'?duplicate:null});
  assert.deepEqual(d.activeSkillSet.options.map(x=>x.value),['2']);
  assert.equal(d.activeSkillSet.active,'');
});

test('stage matching compares all three explicit sets, not labels or positions',()=>{
  const d=variants.describe(root()),a=variants.select(d,null).values;
  const b=variants.select(d,{activeSkillSet:'2',activeItemSet:'2',activeSpec:'1'}).values;
  assert.equal(variants.sameValues(a,{...a}),true);
  assert.equal(variants.sameValues(a,b),false);
  assert.equal(variants.sameValues(b,{...b,activeSpec:'2'}),false);
  assert.equal(variants.sameValues({activeSkillSet:'1'},{activeSkillSet:'1',activeSpec:''}),true);
});

class Element {
  constructor(doc,tag){this.ownerDocument=doc;this.tagName=tag;this.children=[];this.attrs={};this.events={};this.value='';}
  append(n){this.children.push(n);}
  prepend(n){this.children.unshift(n);}
  replaceChildren(){this.children=[];}
  setAttribute(k,v){this.attrs[k]=v;}
  addEventListener(k,fn){this.events[k]=fn;}
  fire(k){this.events[k]?.();}
}
const fakeDoc={createElement(tag){return new Element(fakeDoc,tag);}};
const walk=n=>[n,...n.children.flatMap(walk)];
test('saved stage buttons switch the complete explicit combination and can be removed',()=>{
  const xml={},choices=variants.describe(root());
  let panel,selection=variants.select(choices,null),requested;
  function show(){
    panel=fakeDoc.createElement('main');
    variants.render(panel,xml,choices,selection,next=>{
      requested=next;selection=variants.select(choices,next);show();
    });
  }
  show();
  const byTag=t=>walk(panel).filter(n=>n.tagName===t);
  const stageButtons=()=>walk(panel).find(n=>n.className==='nbvar-stages').children.filter(n=>n.tagName==='button');
  assert.equal(stageButtons()[0].attrs['aria-pressed'],'true');
  const selects=byTag('select');
  selects[0].value='2';selects[1].value='2';selects[2].value='1';selects[0].fire('change');
  assert.deepEqual(selection.values,{activeSkillSet:'2',activeItemSet:'2',activeSpec:'1'});
  byTag('input')[0].value='Campaign';
  byTag('button').find(n=>n.textContent==='Запази вариант').fire('click');
  assert.equal(stageButtons().length,2);
  assert.equal(stageButtons()[1].textContent,'Campaign');
  stageButtons()[0].fire('click');assert.equal(requested,null);
  assert.equal(stageButtons()[0].attrs['aria-pressed'],'true');
  stageButtons()[1].fire('click');
  assert.deepEqual(requested,{activeSkillSet:'2',activeItemSet:'2',activeSpec:'1'});
  assert.equal(stageButtons()[1].attrs['aria-pressed'],'true');
  const remove=byTag('button').find(n=>n.textContent==='Премахни избрания');
  const preset=byTag('select').at(-1);preset.value='0';remove.fire('click');
  assert.equal(stageButtons().length,1);
});
