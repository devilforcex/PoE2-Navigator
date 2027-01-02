const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const view=require('../web/build-view.js');
test('equipment grid remains bounded and selection is a separate inspector',()=>{
  const css=fs.readFileSync(path.join(__dirname,'../web/build-view.css'),'utf8');
  assert.match(css,/\.nbv \.nbv-gear-grid\{display:grid;grid-template-columns:repeat\(auto-fill,minmax\(min\(100%,155px\),1fr\)\)/);
  assert.doesNotMatch(css,/grid-(?:template-areas|area)\s*:/);
  assert.equal(view.slotRank('Helmet')<view.slotRank('Charm 1'),true);
  assert.equal(view.itemDisplay('Name\nUnique ID: private\n{tags:fire}{prefix}+10 Fire'), 'Name\n+10 Fire');
});
class Node{
  constructor(doc,tag){this.ownerDocument=doc;this.tagName=tag;this.children=[];this.dataset={};this.attrs={};this.textContent='';}
  append(n){n.parentNode=this;this.children.push(n);} replaceChildren(){for(const n of this.children)n.parentNode=null;this.children=[];}
  setAttribute(k,v){this.attrs[k]=v;} addEventListener(k,v){this[k]=v;} focus(){} scrollIntoView(){}
}
const doc={createElement(tag){return new Node(doc,tag);},createElementNS(ns,tag){return new Node(doc,tag);}};
const walk=n=>[n,...n.children.flatMap(walk)];
test('selecting gear opens a separate inspector without changing the card grid',()=>{
  const panel=doc.createElement('div');
  view.render(panel,{gear:[['Charm 1','Rite of Passage\nGolden Charm',null],['Helmet','Rare Crown\nIron Crown\n{prefix}+10 Life',[]]]});
  const all=walk(panel),cards=all.filter(n=>n.className==='nbv-gear-card'),inspector=all.find(n=>n.className==='nbv-item-inspector');
  assert.equal(cards.length,2);assert.equal(inspector.hidden,true);
  cards[0].click();assert.equal(cards[0].attrs['aria-expanded'],'true');assert.equal(inspector.hidden,false);
  assert.ok(walk(inspector).some(n=>n.textContent==='Rare Crown'));
  assert.ok(walk(inspector).some(n=>n.textContent==='Iron Crown'));
  assert.ok(walk(inspector).some(n=>n.textContent==='Префикс'));
  assert.ok(walk(inspector).some(n=>n.textContent==='+10'));
  cards[1].click();assert.equal(cards[0].attrs['aria-expanded'],'false');assert.equal(cards[1].attrs['aria-expanded'],'true');
  cards[1].click();assert.equal(inspector.hidden,true);
});
