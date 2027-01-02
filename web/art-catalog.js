/* Resolve only catalogued PoE2 artwork. No profile data is sent to the image host. */
(function(root,factory){
  if(typeof module!=='undefined'&&module.exports)module.exports=factory();
  else root.NavigatorArt=factory();
})(typeof globalThis!=='undefined'?globalThis:this,function(){
  'use strict';
  const origin='https://cdn.poe2db.tw/image/';
  const key=s=>typeof s==='string'?s.normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase():'';
  function validPath(p){
    return typeof p==='string' && /^Art\/2D(?:Items|Art)\/[A-Za-z0-9_ .()'\/-]+\.webp$/.test(p)
      && !p.split('/').some(s=>!s||s==='.'||s==='..');
  }
  function own(table,k){return table&&Object.prototype.hasOwnProperty.call(table,k)?table[k]:null;}
  function url(p){return validPath(p)?origin+p.split('/').map(encodeURIComponent).join('/'):null;}
  // The pinned tree export uses PNG paths; the public image CDN serves WebP.
  // Accept only skill-icon paths, never arbitrary URLs or traversal segments.
  function passivePath(p){
    if(typeof p!=='string'||p.length>240||!/^Art\/2DArt\/SkillIcons\/[A-Za-z0-9_ .()'\/-]+\.(?:png|webp)$/i.test(p))return null;
    if(p.split('/').some(s=>!s||s==='.'||s==='..'))return null;
    const result=p.replace(/\.(?:png|webp)$/i,'.webp');
    return validPath(result)?result:null;
  }
  function passiveUrl(p){const path=passivePath(p);return path?url(path):null;}
  function gem(c,name){
    const row=own(c?.gems,key(name));
    return Array.isArray(row)&&validPath(row[0])?{path:row[0],kind:'gem',color:row[1]}:null;
  }
  function item(c,name,base){
    let p=own(c?.uniques,key(name));
    if(validPath(p))return {path:p,kind:'unique'};
    for(const n of [base,name]){
      p=own(c?.bases,key(n));
      if(validPath(p))return {path:p,kind:'base'};
    }
    return null;
  }
  function validCatalog(c){
    return !!c && c.version===1 && c.gems && c.bases && c.uniques
      && typeof c.gems==='object' && typeof c.bases==='object' && typeof c.uniques==='object';
  }
  return {key,validPath,url,passivePath,passiveUrl,gem,item,validCatalog};
});
