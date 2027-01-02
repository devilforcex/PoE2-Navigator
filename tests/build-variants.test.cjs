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
