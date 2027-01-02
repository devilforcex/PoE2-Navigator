const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const art=require('../web/art-catalog.js');
test('passive icon paths resolve only to the approved image CDN',()=>{
  assert.equal(art.passivePath('Art/2DArt/SkillIcons/passives/BowDamage.png'),'Art/2DArt/SkillIcons/passives/BowDamage.webp');
  assert.equal(art.passiveUrl('Art/2DArt/SkillIcons/Support/UpheavalSupport.png'),
    'https://cdn.poe2db.tw/image/Art/2DArt/SkillIcons/Support/UpheavalSupport.webp');
  for(const p of ['https://evil.test/icon.png','Art/2DArt/SkillIcons/../secret.png',
    'Art/2DArt/SkillIcons/a.svg','Art/2DArt/SkillIcons/a.png?x=1'])assert.equal(art.passiveUrl(p),null);
});
const catalog=JSON.parse(fs.readFileSync(path.join(__dirname,'../web/art-catalog.json'),'utf8'));
test('catalog resolves exact gems and distinguishes unique from base artwork',()=>{
  assert.equal(art.validCatalog(catalog),true);
  assert.match(art.gem(catalog,' Lightning Arrow ').path,/RangerLightningArrow\.webp$/);
  assert.match(art.gem(catalog,'Elemental Armament II').path,/WeaponElementalDamageSupport\.webp$/);
  assert.equal(art.item(catalog,'The Flame of Hope','Tribal Bow').kind,'unique');
  assert.equal(art.item(catalog,'Random rare name','Tribal Bow').kind,'base');
  assert.equal(art.item(catalog,'Unknown','Not in catalog'),null);
});
test('art URLs are constrained to the image CDN and safe catalog paths',()=>{
  for(const p of ['https://evil.example/x.webp','Art/2DItems/../secret.webp','Art/2DArt/a.webp?x=1','//evil.example/x.webp','Art/2DItems/%2e%2e/x.webp']){
    assert.equal(art.url(p),null);
  }
  assert.equal(art.gem(catalog,'__proto__'),null);
  assert.equal(art.url('Art/2DItems/Test Image.webp'),'https://cdn.poe2db.tw/image/Art/2DItems/Test%20Image.webp');
  for(const p of [...Object.values(catalog.bases),...Object.values(catalog.uniques),...Object.values(catalog.gems).map(x=>x[0])])assert.ok(art.validPath(p),p);
});
