const test=require('node:test');
const assert=require('node:assert/strict');
const {deflateSync}=require('node:zlib');
const pob=require('../web/pob-import.js');
const xml='<PathOfBuilding2><Build className="Ranger" level="40"/></PathOfBuilding2>';
const code=s=>deflateSync(Buffer.from(s)).toString('base64url');
test('PoB2 codes, wrapped codes and XML decode locally',async()=>{
  assert.equal(await pob.decode(code(xml)),xml);
  const c=code(xml);
  assert.equal(await pob.decode(c.slice(0,12)+'\n'+c.slice(12)),xml);
  assert.equal(await pob.decode(' \ufeff'+xml+' '),xml);
});
test('invalid input, external declarations and oversized builds are rejected',async()=>{
  await assert.rejects(pob.decode(''),/Постави/);
  await assert.rejects(pob.decode('https://example.com/build'),/Невалиден/);
  await assert.rejects(pob.decode('not-a-valid-zlib-stream'),/Невалиден/);
  await assert.rejects(pob.decode('<!DOCTYPE x><PathOfBuilding2/>'),/забранени/);
  await assert.rejects(pob.decode('<!ENTITY x SYSTEM "file:///x">'),/забранени/);
  await assert.rejects(pob.decode('x'.repeat(pob.MAX_INPUT+1)),/голям/);
  await assert.rejects(pob.decode(code('x'.repeat(pob.MAX_XML+1))),/голям/);
  await assert.rejects(pob.decode(code(xml).slice(0,-4)),/Невалиден/);
});
