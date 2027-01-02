const test=require('node:test');
const assert=require('node:assert/strict');
const {parseItem,tagged,socketInfo}=require('../web/item-detail.js');

const rare=['Rarity: RARE','Dusk Crown','Iron Crown','Armour: 123','Quality: +20%',
  'Sockets: S S','Rune: None','Rune: Iron Rune','LevelReq: 42','Item Level: 70','Implicits: 1',
  '{implicit}+12 to Armour','{rune}{enchant}+5 to Strength',
  '{prefix}{crafted}+18 to maximum Life','{suffix}{fractured}10% increased Cold Resistance',
  '{variant:2}{disabled}Gain 4 Life while moving','Corrupted'].join('\n');
test('recognizes explicit properties, requirements, flags, modifiers and sockets',()=>{
  const item=parseItem(rare,['None','Iron Rune']);
  assert.equal(item.name,'Dusk Crown');assert.equal(item.base,'Iron Crown');assert.equal(item.rarity,'RARE');
  assert.deepEqual(item.properties.map(x=>x.label),['Броня','Качество','Ниво на предмета']);
  assert.deepEqual(item.requirements,[{label:'Ниво',value:'42'}]);
  assert.equal(item.modifiers.implicit[0].text,'+12 to Armour');
  assert.equal(item.modifiers.rune[0].text,'+5 to Strength');
  assert.deepEqual(item.modifiers.explicit[0].flags,['Префикс','Изработен']);
  assert.deepEqual(item.modifiers.other[0].conditions,['variant:2']);
  assert.deepEqual(item.modifiers.other[0].flags,['Изключен']);
  assert.deepEqual(item.flags,['Покварен']);
  assert.deepEqual(item.sockets.slots,[{type:'S',name:''},{type:'S',name:'Iron Rune'}]);
  assert.equal(item.original,rare);
});
test('never guesses untagged modifiers or missing bases and retains unknown text',()=>{
  const item=parseItem('Rarity: NORMAL\nSimple Bow\nPhysical Damage: 4-9\nImplicits: 1\nGrants a skill\nUnknown condition (when moving)');
  assert.equal(item.base,'');assert.equal(item.implicitCount,1);
  assert.deepEqual(item.modifiers.other.map(x=>x.text),['Grants a skill','Unknown condition (when moving)']);
  assert.equal(item.modifiers.implicit.length,0);
  assert.deepEqual(tagged('{tags:fire}{range:0.5}{prefix}+10% while moving').flags,['prefix']);
  assert.equal(tagged('{unrecognized}<b>literal</b>').text,'{unrecognized}<b>literal</b>');
});
test('socket states distinguish missing, unknown, empty and filled without inferring',()=>{
  assert.equal(socketInfo([],null).state,'missing');
  assert.equal(socketInfo([],[]).state,'unknown');
  assert.deepEqual(socketInfo(['Sockets: S S'],[]),{state:'unknown',slots:[{type:'S',name:null},{type:'S',name:null}]});
  assert.deepEqual(socketInfo(['Sockets: J'],[]).slots,[{type:'J',name:null}]);
  assert.equal(socketInfo(['Sockets: S S'],['None']).state,'unknown');
  assert.deepEqual(socketInfo(['Sockets: S'],['None']).slots,[{type:'S',name:''}]);
});
test('bounded presentation leaves full original available and treats markup as text',()=>{
  const raw='Rarity: UNIQUE\n<svg onload=alert(1)>\nBase\nImplicits: 0\n'+('x'.repeat(70000));
  const item=parseItem(raw);assert.equal(item.name,'<svg onload=alert(1)>');
  assert.equal(item.truncated,true);assert.equal(item.original,raw);
});
