/* Read-only, local passive-tree viewer. No game interaction or profile upload. */
(function (root) {
  'use strict';
  const PIN = {
    version: '1_0',
    blob: '9a58e4a3e7b6166a2d0a07706c6a8f3d3f4dfe78',
    commit: '1a72b08b75823aae3110523a81f164a99511e7e7',
    url: 'https://raw.githubusercontent.com/grindinggear/poe2-skilltree-export/1a72b08b75823aae3110523a81f164a99511e7e7/data.json'
  };
  const LIMIT = 8 * 1024 * 1024;
  const art=typeof module!=='undefined'&&module.exports?require('./art-catalog.js'):root.NavigatorArt;
  // Original schematic symbols remain available without contacting an image host.
  const symbols={
    fire:'M12 2c-1 7 7 8 7 13a7 7 0 1 1-14 0c0-4 3-6 4-9 0 4 3 6 3 6 3-3 0-7 0-10Z',
    cold:'M12 2v20M3 7l18 10M3 17 21 7M8 4l4 4 4-4M8 20l4-4 4 4',
    lightning:'M14 2 4 14h7l-1 8 10-13h-7Z',
    life:'M12 21 4 13C-1 7 7 2 12 8c5-6 13-1 8 5Z',
    mana:'M12 2C8 8 5 12 5 15a7 7 0 0 0 14 0c0-3-3-7-7-13Z',
    shield:'M12 3 21 6v7c0 4-5 7-9 9-4-2-9-5-9-9V6Z',
    bow:'M4 3c12 2 16 6 17 17L4 3ZM4 3l17 17M3 21 17 7M13 7h4v4',
    speed:'M3 8h13a4 4 0 1 0-4-4M3 13h17a3 3 0 1 1-3 3M3 18h8',
    crit:'M12 2 15 9 22 12 15 15 12 22 9 15 2 12 9 9Z',
    minion:'M5 8 3 3l6 3a9 9 0 0 1 6 0l6-3-2 5v8l-7 6-7-6Z M8 12h2m4 0h2',
    chaos:'M12 2 21 8v8l-9 6-9-6V8Z M12 2v20M3 8l9 5 9-5',
    generic:'M12 2 22 12 12 22 2 12Z M8 12h8m-4-4v8'
  };
  const symbolColours={fire:'#ff9468',cold:'#a5ceff',lightning:'#f6d577',life:'#ff7886',
    mana:'#8db8ff',shield:'#dfc092',bow:'#d7b18b',speed:'#a8dfcd',crit:'#f3b4df',
    minion:'#c8b3ed',chaos:'#c5a6fa',generic:'#cbb7bb'};
  // Coordinates are viewport-relative, like clientX/clientY and fixed CSS.
  function placeFloat(anchor,size,viewport,gap=14,margin=8){
    const left=viewport.left||0,top=viewport.top||0,right=left+viewport.width,bottom=top+viewport.height;
    const clamp=(v,min,max)=>Math.max(min,Math.min(v,Math.max(min,max)));
    const onRight=anchor.x+gap,onLeft=anchor.x-gap-size.width;
    const x=onRight+size.width<=right-margin?onRight:
      onLeft>=left+margin?onLeft:clamp(onRight,left+margin,right-margin-size.width);
    return {x:clamp(x,left+margin,right-margin-size.width),
      y:clamp(anchor.y-12,top+margin,bottom-margin-size.height)};
  }
  function nodeSymbol(node){
    const s=[node?.name,...(node?.stats||[])].join(' ').toLowerCase();
    for(const [key,re] of [['lightning',/lightning|shock/],['fire',/fire|ignite|burn/],
      ['cold',/cold|chill|freeze/],['chaos',/chaos|poison/],['minion',/minion|companion/],
      ['life',/\blife\b|recover/],['mana',/\bmana\b|spirit/],['bow',/\bbow\b|projectile/],
      ['shield',/armour|armor|shield|resistan|evasion|block/],['crit',/critical|crit/],
      ['speed',/speed|movement/]])if(re.test(s))return key;
    return 'generic';
  }
  const cleanText = value => String(value ?? '').replace(/\[([^\]|]*\|)?([^\]]+)\]/g, '$2').replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g, '').slice(0, 512);
  const validId = value => /^\d{1,10}$/.test(String(value)) && Number.isSafeInteger(Number(value)) && Number(value) > 0;
  function parseExport(raw) {
    if (!raw || raw.tree !== 'Default' || !raw.nodes || typeof raw.nodes !== 'object' || Array.isArray(raw.nodes)) throw Error('Невалиден официален формат.');
    const entries = Object.entries(raw.nodes);
    if (entries.length > 20000) throw Error('Твърде много възли.');
    const nodes = new Map(), source = new Map();
    for (const [key, n] of entries) {
      if (!validId(key) || !n || !validId(n.skill) || Number(key) !== Number(n.skill) || n.ascendancyId || n.isProxy) continue;
      if (typeof n.x !== 'number' || typeof n.y !== 'number' || !Number.isFinite(n.x) || !Number.isFinite(n.y) || Math.abs(n.x) > 100000 || Math.abs(n.y) > 100000) continue;
      const id = Number(key);
      nodes.set(id, {id, x:n.x, y:n.y, name:cleanText(n.name) || 'Възел #' + id,
        stats:(Array.isArray(n.stats) ? n.stats : []).slice(0, 16).map(cleanText),
        kind:n.isKeystone ? 'keystone' : n.isNotable ? 'notable' : n.isJewelSocket ? 'socket' : 'small',
        icon:art?.passivePath(n.icon)||null});
      source.set(id, n);
    }
    if (!nodes.size) throw Error('Няма валидни възли.');
    const edges = [], seen = new Set();
    for (const [id, n] of source) {
      const adjacent = [...(Array.isArray(n.in) ? n.in : []), ...(Array.isArray(n.out) ? n.out : []),
        ...(Array.isArray(n.connections) ? n.connections.map(c => c && c.to) : [])];
      for (const v of adjacent.slice(0, 100)) {
        if (!validId(v)) continue;
        const other = Number(v);
        if (other === id || !nodes.has(other)) continue;
        const a = Math.min(id, other), b = Math.max(id, other), key = a + ':' + b;
        if (seen.has(key)) continue;
        seen.add(key); edges.push([a,b]);
        if (edges.length > 60000) throw Error('Твърде много връзки.');
      }
    }
    const all = [...nodes.values()];
    const bounds = {minX:Math.min(...all.map(n=>n.x)), maxX:Math.max(...all.map(n=>n.x)),
      minY:Math.min(...all.map(n=>n.y)), maxY:Math.max(...all.map(n=>n.y))};
    return {nodes, edges, bounds};
  }
  async function gitBlobSha(bytes, cryptoImpl) {
    if (!cryptoImpl?.subtle) throw Error('Нужна е защитена връзка HTTPS или localhost.');
    const prefix = new TextEncoder().encode('blob ' + bytes.byteLength + '\0');
    const framed = new Uint8Array(prefix.length + bytes.byteLength);
    framed.set(prefix); framed.set(bytes, prefix.length);
    const digest = new Uint8Array(await cryptoImpl.subtle.digest('SHA-1', framed));
    return [...digest].map(n => n.toString(16).padStart(2, '0')).join('');
  }
  async function verifiedExport(buffer, version, cryptoImpl) {
    const bytes = new Uint8Array(buffer);
    if (version !== PIN.version) throw Error('Тази версия на дървото не е проверена.');
    if (!bytes.length || bytes.length > LIMIT) throw Error('Файлът е празен или надхвърля 8 MiB.');
    if (await gitBlobSha(bytes, cryptoImpl) !== PIN.blob) throw Error('Файлът не съвпада с проверения официален експорт 1.0.1.');
    return parseExport(JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes)));
  }
  async function fetchExport(fetchImpl, cryptoImpl) {
    const controller=typeof AbortController==='undefined'?null:new AbortController();
    const timeout=controller?setTimeout(()=>controller.abort(),30000):null;
    try {
    const response = await fetchImpl(PIN.url, {credentials:'omit', referrerPolicy:'no-referrer', cache:'default',...(controller?{signal:controller.signal}:{})});
    if (!response.ok) throw Error('Официалният експорт не е достъпен.');
    const declared = Number(response.headers?.get('content-length'));
    if (declared > LIMIT) throw Error('Файлът надхвърля 8 MiB.');
    let bytes;
    if (response.body?.getReader) {
      const reader = response.body.getReader(), chunks = []; let size = 0;
      for (;;) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > LIMIT) { await reader.cancel(); throw Error('Файлът надхвърля 8 MiB.'); }
        chunks.push(value);
      }
      bytes = new Uint8Array(size); let offset = 0;
      for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
    } else bytes = new Uint8Array(await response.arrayBuffer());
    return await verifiedExport(bytes.buffer, PIN.version, cryptoImpl);
    } finally {if(timeout!==null)clearTimeout(timeout);}
  }
  // Read only explicitly named, bounded weapon-set node lists. These are
  // separate source records; do not union them with the main allocation.
  function readWeaponSets(spec) {
    const found=new Map(),ambiguous=new Set();
    for(const child of spec?.children||[]){
      const m=/^WeaponSet([12])$/.exec(child.tagName||'');if(!m)continue;
      const id=Number(m[1]),raw=child.getAttribute('nodes');
      if(found.has(id)){ambiguous.add(id);continue;}
      found.set(id,null);
      if(raw==null||raw.length>65536)continue;
      const parts=raw.trim()?raw.split(',').map(x=>x.trim()):[];
      if(parts.length>20000||parts.some(x=>!validId(x)))continue;
      const nodes=parts.map(Number);
      if(new Set(nodes).size!==nodes.length)continue;
      found.set(id,nodes);
    }
    return [...found].filter(([id,nodes])=>!ambiguous.has(id)&&nodes!==null)
      .sort((a,b)=>a[0]-b[0]).map(([id,nodes])=>({id,nodes}));
  }
  function matchesNode(node,query){
    const term=String(query??'').trim().toLocaleLowerCase();
    return !term||[node.name,String(node.id),...(node.stats||[])].some(x=>String(x).toLocaleLowerCase().includes(term));
  }
  function project(n, camera, width, height) {
    return {x:(n.x-camera.x)*camera.scale+width/2, y:(n.y-camera.y)*camera.scale+height/2};
  }
  function fit(bounds, width, height) {
    return {x:(bounds.minX+bounds.maxX)/2, y:(bounds.minY+bounds.maxY)/2,
      scale:Math.max(0.00001, Math.min(Math.max(1,width-32)/Math.max(1,bounds.maxX-bounds.minX),
        Math.max(1,height-32)/Math.max(1,bounds.maxY-bounds.minY)))};
  }
  function hitTest(nodes, camera, width, height, x, y, radius=8) {
    let found = null, best = radius*radius;
    for (const n of nodes.values()) {
      const p=project(n,camera,width,height), d=(p.x-x)**2+(p.y-y)**2;
      if (d < best) { found=n.id; best=d; }
    }
    return found;
  }
  function reconcile(ids, graph) {
    const unique = [...new Set((Array.isArray(ids) ? ids : []).filter(validId).map(Number))];
    return {shown:unique.filter(id=>graph.nodes.has(id)), missing:unique.filter(id=>!graph.nodes.has(id))};
  }
  let cached = null,floatSequence=0;
  function render(panel, passive) {
    const doc=panel.ownerDocument;
    function el(parent, tag, cls, value) {
      const n=doc.createElement(tag); if(cls)n.className=cls;
      if(value!==undefined)n.textContent=String(value); parent.append(n); return n;
    }
    const box=el(panel,'section','npv');
    const heading=el(box,'h3','','Пасивно дърво');heading.id='npv-tree';heading.tabIndex=-1;
    if(!passive) {el(box,'p','npv-muted','Няма избрано дърво в импорта.');return;}
    const weaponSets=Array.isArray(passive.weaponSets)?passive.weaponSets:[];
    if(passive.specialised&&!weaponSets.length) {el(box,'p','npv-muted','Има оръжейни набори без разпознати списъци. Прегледай ги в PoB2; не обединяваме възлите.');return;}
    if(passive.version !== PIN.version) {
      el(box,'p','npv-muted','Няма проверена геометрия за версия '+(passive.version||'неизвестна')+'. Взети възли: '+passive.nodes.length+'.');
      return;
    }
    el(box,'p','npv-muted','Схематичен изглед на взетите пасиви. Официален експорт 1.0.1; стойностите може да се различават между пачове. Данните от профила не се изпращат.');
    const actions=el(box,'div','npv-actions');
    const load=el(actions,'button','','Зареди официалното дърво');load.type='button';
    const file=el(actions,'input','');file.type='file';file.accept='.json,application/json';file.setAttribute('aria-label','Избери официалния data.json');
    const link=el(actions,'a','','Официален файл');link.href=PIN.url;link.target='_blank';link.rel='noopener noreferrer';
    const artButton=el(actions,'button','npv-art-toggle');artButton.type='button';
    const artHint=el(box,'p','npv-muted','По избор: игровите икони се зареждат от Poe2DB. Заявките разкриват показаните икони и IP адреса ти, но не изпращат профила.');
    const artState=()=>Boolean(root.NavigatorBuildView?.artworkEnabled());
    function syncArt(){
      artButton.textContent=artState()?'Изключи игровите икони':'Покажи игровите икони';
      artButton.setAttribute('aria-pressed',String(artState()));
    }
    syncArt();
    artButton.addEventListener('click',async()=>{
      if(!root.NavigatorBuildView?.setArtworkEnabled)return;
      artButton.disabled=true;
      try{await root.NavigatorBuildView.setArtworkEnabled(!artState());}
      finally{artButton.disabled=false;syncArt();}
    });
    const artListener=()=>{
      if(!box.isConnected){root.removeEventListener?.('navigator-art-preference',artListener);return;}
      syncArt();
    };
    root.addEventListener?.('navigator-art-preference',artListener);
    box.addEventListener('focusin',syncArt);
    let activeNodes=passive.nodes,loadedGraph=null;
    const status=el(box,'p','npv-muted','Зареждането от GitHub става само при натискане. Можеш и да избереш вече свален файл.');
    status.setAttribute('role','status');
    const body=el(box,'div','npv-body');
    if(weaponSets.length){
      const label=el(actions,'label','','Запис от PoB: '),select=el(label,'select','');
      select.setAttribute('aria-label','Отделен запис на пасивите');
      const main=el(select,'option','','Основен запис');main.value='main';
      for(const set of weaponSets){const opt=el(select,'option','','Оръжеен набор '+set.id);opt.value=String(set.id);}
      el(box,'p','npv-muted','Показват се само ID от избрания запис. Наборите не се обединяват автоматично.');
      select.addEventListener('change',()=>{
        const set=weaponSets.find(s=>String(s.id)===select.value);
        activeNodes=set?set.nodes:passive.nodes;
        if(loadedGraph){body.replaceChildren();mountGraph(body,loadedGraph,activeNodes);}
      });
    }
    async function run(source) {
      load.disabled=true;file.disabled=true;status.textContent='Зареждам и проверявам официалния експорт…';
      try {
        const graph=source ? await verifiedExport(await source.arrayBuffer(),passive.version,globalThis.crypto)
          : cached || await fetchExport(globalThis.fetch,globalThis.crypto);
        if(!source)cached=graph;
        loadedGraph=graph;body.replaceChildren(); mountGraph(body,graph,activeNodes);
        status.textContent='Официалният файл е проверен. Изборът е само за преглед.';
      } catch(e) {status.textContent=e?.message||'Дървото не може да бъде заредено.';}
      finally {load.disabled=false;file.disabled=false;file.value='';}
    }
    load.addEventListener('click',()=>run(null));
    file.addEventListener('change',()=>{const f=file.files?.[0];if(f){if(f.size>LIMIT){status.textContent='Файлът надхвърля 8 MiB.';file.value='';}else run(f);}});
    if(cached) {loadedGraph=cached;mountGraph(body,cached,activeNodes);status.textContent='Използва се провереният файл от тази сесия.';}
  }
  function mountGraph(target,graph,ids) {
      const doc=target.ownerDocument;
      const artState=()=>Boolean(root.NavigatorBuildView?.artworkEnabled());
      function el(parent,tag,cls,value){
        const n=doc.createElement(tag);if(cls)n.className=cls;
        if(value!==undefined)n.textContent=String(value);parent.append(n);return n;
      }
      const {shown,missing}=reconcile(ids,graph), chosen=new Set(shown);
      if(missing.length)el(target,'p','npv-muted',missing.length+' възела не са в основното дърво (възможно ascendancy или различен пач).');
      const controls=el(target,'div','npv-actions'), plus=el(controls,'button','','+'), minus=el(controls,'button','','−'), reset=el(controls,'button','','Цялото дърво');
      for(const b of [plus,minus,reset])b.type='button';
      plus.setAttribute('aria-label','Приближи');minus.setAttribute('aria-label','Отдалечи');
      el(target,'p','npv-muted','Посочи или избери възел в списъка или дървото. Влачи за местене; колелцето мащабира при фокус върху дървото.');
      const searchBar=el(target,'div','npv-actions'),search=el(searchBar,'input','npv-search');
      search.type='search';search.placeholder='Търси име, ID или бонус';
      search.setAttribute('aria-label','Търси сред записаните пасиви');
      const clearSearch=el(searchBar,'button','','Изчисти');clearSearch.type='button';clearSearch.disabled=true;
      const searchStatus=el(target,'p','npv-muted','');searchStatus.setAttribute('role','status');
      const layout=el(target,'div','npv-layout'), list=el(layout,'div','npv-list');
      list.setAttribute('aria-label','Взети пасиви');
      const canvas=el(layout,'canvas','npv-canvas');canvas.tabIndex=0;
      canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Схема на пасивното дърво. Използвай списъка за достъпен избор на възли.');
      const popup=el(target,'div','npv-float');popup.id='npv-float-'+(++floatSequence);
      popup.hidden=true;popup.tabIndex=0;popup.setAttribute('role','dialog');
      popup.setAttribute('aria-modal','false');popup.setAttribute('aria-label','Информация за пасива');
      const popupHead=el(popup,'div','npv-float-head');
      const pinButton=el(popupHead,'button','','Задръж');pinButton.type='button';
      const closeButton=el(popupHead,'button','','Затвори');closeButton.type='button';
      const detail=el(popup,'div','npv-detail');
      const ctx=canvas.getContext('2d');
      if(!ctx){popup.hidden=true;el(target,'p','npv-muted','Canvas не е достъпен.');return;}
      let width=1,height=1,camera=fit(graph.bounds,1,1),hover=null,selected=null,drag=null,frame=0,autoFit=true;
      const rows=new Map();
      let shownId=null,pinnedId=null,floatAnchor=null,floatOwner=null,hideTimer=null,returnFocus=null;
      function viewport(){
        const v=root.visualViewport;
        return {left:v?.offsetLeft||0,top:v?.offsetTop||0,
          width:v?.width||doc.documentElement.clientWidth,height:v?.height||doc.documentElement.clientHeight};
      }
      function anchorPoint(anchor){
        if(!anchor)return null;
        if(anchor.type==='point')return {x:anchor.x,y:anchor.y};
        const element=anchor.type==='node'?canvas:anchor.element;
        if(!element?.isConnected)return null;
        const r=element.getBoundingClientRect();
        if(anchor.type==='element'&&list.contains(element)){
          const bounds=list.getBoundingClientRect();
          if(r.bottom<bounds.top||r.top>bounds.bottom)return null;
        }
        if(anchor.type==='node'){
          const n=graph.nodes.get(anchor.id);if(!n)return null;
          const p=project(n,camera,width,height);return {x:r.left+p.x,y:r.top+p.y};
        }
        return {x:r.right,y:r.top+Math.min(r.height/2,24)};
      }
      function positionFloat(){
        if(popup.hidden)return;
        const a=anchorPoint(floatAnchor);if(!a)return;
        const v=viewport();
        popup.style.maxWidth=Math.max(1,v.width-16)+'px';
        popup.style.maxHeight=Math.max(1,Math.min(420,v.height-16))+'px';
        const r=popup.getBoundingClientRect(),p=placeFloat(a,{width:r.width,height:r.height},v);
        popup.style.left=p.x+'px';popup.style.top=p.y+'px';
      }
      function headingToFloat(x,y){
        if(popup.hidden||!floatAnchor)return false;
        const a=anchorPoint(floatAnchor),r=popup.getBoundingClientRect();if(!a)return false;
        const edge=r.left>a.x?r.left:r.right;
        return x>=Math.min(a.x,edge)-2&&x<=Math.max(a.x,edge)+2&&y>=r.top-4&&y<=r.bottom+4;
      }
      function cancelHide(){if(hideTimer!==null){clearTimeout(hideTimer);hideTimer=null;}}
      function clearOwner(owner){
        if(!owner)return;
        owner.removeAttribute('aria-describedby');
        if(owner.tagName==='BUTTON')owner.setAttribute('aria-expanded','false');
      }
      function hideFloat(restore=false){
        cancelHide();clearOwner(floatOwner);
        popup.hidden=true;shownId=null;pinnedId=null;floatAnchor=null;floatOwner=null;
        if(restore&&returnFocus?.isConnected){
          returnFocus.focus({preventScroll:true});
          clearOwner(floatOwner);popup.hidden=true;shownId=null;floatAnchor=null;floatOwner=null;
        }
        returnFocus=null;
        highlight(selected);
      }
      function hideSoon(){
        cancelHide();if(pinnedId!==null)return;
        hideTimer=setTimeout(()=>{
          hideTimer=null;
          if(popup.contains(doc.activeElement)||floatAnchor?.type==='element'&&floatAnchor.element===doc.activeElement)return;
          hideFloat();
        },350);
      }
      function showFloat(id,anchor,owner,force=false){
        if(id==null||!graph.nodes.has(id)){hideSoon();return;}
        if(pinnedId!==null&&!force)return;
        // Keep the preview stationary while the pointer moves within a node.
        // This lets the user enter and scroll the panel instead of chasing it.
        if(!force&&!popup.hidden&&popup.contains(doc.activeElement))return;
        if(!force&&shownId===id&&anchor?.type==='point'&&floatAnchor?.type==='point'){cancelHide();return;}
        cancelHide();
        if(floatOwner!==owner)clearOwner(floatOwner);
        floatAnchor=anchor;floatOwner=owner;
        if(owner){owner.setAttribute('aria-describedby',popup.id);
          if(owner.tagName==='BUTTON')owner.setAttribute('aria-expanded','true');}
        if(shownId!==id){
          shownId=id;const n=graph.nodes.get(id);detail.replaceChildren();
          el(detail,'strong','',n.name+' · #'+id);
          for(const s of n.stats)el(detail,'p','',s);
          if(!chosen.has(id))el(detail,'p','npv-muted','Не е взет в избрания комплект.');
          popup.scrollTop=0;
        }
        popup.hidden=false;pinButton.textContent=pinnedId===id?'Задържано':'Задръж';
        pinButton.disabled=pinnedId===id;positionFloat();
      }
      function pinFloat(id,anchor,owner,keyboard=false){
        if(id==null)return;
        pinnedId=id;selected=id;returnFocus=owner;
        for(const [key,row] of rows)row.setAttribute('aria-pressed',String(key===id));
        showFloat(id,anchor,owner,true);highlight(id);
        if(keyboard||doc.activeElement===pinButton)popup.focus({preventScroll:true});
      }
      popup.addEventListener('pointerenter',cancelHide);
      popup.addEventListener('pointerleave',hideSoon);
      popup.addEventListener('focusin',cancelHide);
      popup.addEventListener('focusout',hideSoon);
      pinButton.addEventListener('click',()=>{if(shownId!==null)pinFloat(shownId,floatAnchor,floatOwner);});
      closeButton.addEventListener('click',()=>hideFloat(true));
      const imageCache=new Map(),paths=new Map();let pendingImages=0,wasArt=false;
      if(root.Path2D)for(const [key,path] of Object.entries(symbols))paths.set(key,new root.Path2D(path));
      function badge(parent,node){
        const key=nodeSymbol(node),ns='http://www.w3.org/2000/svg',svg=doc.createElementNS(ns,'svg'),path=doc.createElementNS(ns,'path');
        svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('class','npv-symbol');
        svg.setAttribute('aria-hidden','true');svg.style.color=symbolColours[key];
        path.setAttribute('d',symbols[key]);svg.append(path);parent.append(svg);
      }
      function imageFor(node,allowRequest){
        const url=art?.passiveUrl(node.icon);
        if(!url||!root.Image)return null;
        const old=imageCache.get(url);
        if(old)return old.state==='ready'?old.img:null;
        if(!allowRequest||pendingImages>=6)return null;
        if(imageCache.size>=256){
          const evict=[...imageCache].find(([,v])=>v.state!=='loading');
          if(!evict)return null;imageCache.delete(evict[0]);
        }
        const img=new root.Image(),entry={img,state:'loading'};imageCache.set(url,entry);pendingImages++;
        img.referrerPolicy='no-referrer';
        const finish=state=>{entry.state=state;pendingImages--;if(canvas.isConnected)schedule();};
        img.onload=()=>finish('ready');img.onerror=()=>finish('failed');img.src=url;
        return null;
      }
      function reveal(id){
        const r=rows.get(id);
        if(r&&!r.hidden)list.scrollTop=r.offsetTop-list.clientHeight/2;
      }
      function highlight(id, scroll=false) {
        if(hover===id)return;
        if(rows.has(hover))rows.get(hover).classList.remove('npv-hot');
        hover=id;
        if(rows.has(id))rows.get(id).classList.add('npv-hot');
        if(scroll)reveal(id);
        schedule();
      }
      function filterRows(){
        let visible=0;
        for(const [id,row] of rows){
          row.hidden=!matchesNode(graph.nodes.get(id),search.value);
          if(!row.hidden)visible++;
        }
        clearSearch.disabled=!search.value.trim();
        searchStatus.textContent=search.value.trim()?'Показани '+visible+' от '+rows.size+' записани възела.':'';
      }
      search.addEventListener('input',filterRows);
      clearSearch.addEventListener('click',()=>{search.value='';filterRows();search.focus();});
      const sorted=shown.map(id=>graph.nodes.get(id)).sort((a,b)=>a.name.localeCompare(b.name)||a.id-b.id);
      if(!sorted.length)el(list,'p','npv-muted','Няма съвпадащи взети възли.');
      for(const n of sorted) {
        const row=el(list,'button','npv-node');row.type='button';row.setAttribute('aria-pressed','false');rows.set(n.id,row);
        badge(row,n);el(row,'span','npv-node-label',n.name+' · '+n.id);
        row.setAttribute('aria-controls',popup.id);row.setAttribute('aria-expanded','false');
        row.setAttribute('aria-label',[n.name+' · '+n.id,...n.stats].join('. '));
        const anchor={type:'element',element:row};
        row.addEventListener('pointerenter',()=>{highlight(n.id);showFloat(n.id,anchor,row);});
        row.addEventListener('pointerleave',hideSoon);
        row.addEventListener('focus',()=>{highlight(n.id);showFloat(n.id,anchor,row);});
        row.addEventListener('blur',hideSoon);
        row.addEventListener('click',e=>{
          pinFloat(n.id,anchor,row,e.detail===0);autoFit=false;camera.x=n.x;camera.y=n.y;
          camera.scale=Math.max(camera.scale,fit(graph.bounds,width,height).scale*5);schedule();
        });
      }
      function schedule(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;draw();if(pinnedId!==null&&floatAnchor?.type==='node')positionFloat();});}
      function draw() {
        const dpr=globalThis.devicePixelRatio||1;
        ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
        ctx.fillStyle='#110e12';ctx.fillRect(0,0,width,height);
        ctx.strokeStyle='#49313a';ctx.lineWidth=1;ctx.beginPath();
        for(const [a,b] of graph.edges){const p=project(graph.nodes.get(a),camera,width,height),q=project(graph.nodes.get(b),camera,width,height);
          if((p.x<0&&q.x<0)||(p.x>width&&q.x>width)||(p.y<0&&q.y<0)||(p.y>height&&q.y>height))continue;
          ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);}
        ctx.stroke();
        function dots(test,colour,radius) {
          ctx.fillStyle=colour;ctx.beginPath();
          for(const n of graph.nodes.values()){if(!test(n))continue;const p=project(n,camera,width,height);
            if(p.x<-10||p.y<-10||p.x>width+10||p.y>height+10)continue;
            ctx.moveTo(p.x+radius,p.y);ctx.arc(p.x,p.y,radius,0,Math.PI*2);}
          ctx.fill();
        }
        dots(n=>!chosen.has(n.id),'#77616a',2);
        dots(n=>chosen.has(n.id),'#ed5968',3.3);
        const enabled=artState();
        if(wasArt&&!enabled){imageCache.clear();canvas.width=canvas.width;}
        wasArt=enabled;
        const zoomLevel=camera.scale/fit(graph.bounds,width,height).scale;
        const markers=[];
        for(const n of graph.nodes.values()){
          const focus=n.id===hover||n.id===selected,allocated=chosen.has(n.id),major=n.kind!=='small';
          if(!focus&&!allocated&&!major&&zoomLevel<3)continue;
          const p=project(n,camera,width,height);
          const radius=focus?12:n.kind==='keystone'?11:n.kind==='notable'?8:allocated?7:major?7:5;
          if(p.x < -radius||p.y < -radius||p.x > width+radius||p.y > height+radius)continue;
          markers.push({n,p,radius,priority:focus?3:allocated?2:major?1:0});
        }
        // Request only a bounded set of visible icons, prioritising selected nodes.
        markers.sort((a,b)=>b.priority-a.priority);
        for(const [index,{n,p,radius}] of markers.entries()){
          const key=nodeSymbol(n),r=radius,allocated=chosen.has(n.id);
          ctx.save();ctx.translate(p.x,p.y);
          ctx.beginPath();ctx.arc(0,0,r,0,Math.PI*2);ctx.fillStyle='#20151b';ctx.fill();
          const img=enabled?imageFor(n,index<120):null;
          if(img){
            ctx.save();ctx.beginPath();ctx.arc(0,0,r-1,0,Math.PI*2);ctx.clip();
            ctx.drawImage(img,-r,-r,r*2,r*2);ctx.restore();
          }else if(paths.has(key)){
            ctx.save();ctx.translate(-r*.72,-r*.72);ctx.scale(r*1.44/24,r*1.44/24);
            ctx.strokeStyle=symbolColours[key];ctx.lineWidth=2;ctx.lineCap='round';ctx.lineJoin='round';ctx.stroke(paths.get(key));ctx.restore();
          }
          ctx.beginPath();ctx.arc(0,0,r,0,Math.PI*2);ctx.strokeStyle=allocated?'#ff737d':'#694a54';ctx.lineWidth=allocated?2:1;ctx.stroke();ctx.restore();
        }
        if(hover!=null&&graph.nodes.has(hover)){const p=project(graph.nodes.get(hover),camera,width,height);
          ctx.strokeStyle='#fff0ce';ctx.lineWidth=2;ctx.beginPath();ctx.arc(p.x,p.y,7,0,Math.PI*2);ctx.stroke();}
      }
      function resize(first=false) {
        if(!canvas.getClientRects().length){hideFloat();return;}
        const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight),dpr=globalThis.devicePixelRatio||1;
        if(w===width&&h===height)return;
        width=w;height=h;canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
        if(first||autoFit)camera=fit(graph.bounds,w,h);schedule();
      }
      function zoom(factor){autoFit=false;const base=fit(graph.bounds,width,height).scale;camera.scale=Math.max(base*.7,Math.min(base*100,factor*camera.scale));schedule();}
      plus.addEventListener('click',()=>zoom(1.5));minus.addEventListener('click',()=>zoom(1/1.5));
      reset.addEventListener('click',()=>{autoFit=true;camera=fit(graph.bounds,width,height);schedule();});
      function point(e){const r=canvas.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top};}
      canvas.addEventListener('pointerdown',e=>{
        if(e.button!==0)return;canvas.focus({preventScroll:true});const p=point(e);
        drag={id:e.pointerId,x:p.x,y:p.y,cx:camera.x,cy:camera.y,moved:false};canvas.setPointerCapture(e.pointerId);
      });
      canvas.addEventListener('pointermove',e=>{const p=point(e);
        if(drag&&drag.id===e.pointerId){
          const dx=p.x-drag.x,dy=p.y-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.moved=true;
          if(drag.moved){autoFit=false;camera.x=drag.cx-dx/camera.scale;camera.y=drag.cy-dy/camera.scale;
            if(pinnedId===null)hideFloat();schedule();}return;
        }
        if(e.pointerType==='touch')return;
        if(headingToFloat(e.clientX,e.clientY))return;
        const id=hitTest(graph.nodes,camera,width,height,p.x,p.y,12);
        highlight(id,pinnedId===null);
        if(id===null)hideSoon();else showFloat(id,{type:'point',x:e.clientX,y:e.clientY},canvas);
      });
      canvas.addEventListener('pointerup',e=>{if(!drag||drag.id!==e.pointerId)return;const p=point(e);
        if(!drag.moved){const id=hitTest(graph.nodes,camera,width,height,p.x,p.y,12);
          if(id!=null)pinFloat(id,{type:'node',id},canvas);}
        drag=null;
      });
      canvas.addEventListener('pointercancel',()=>{drag=null;hideSoon();});
      canvas.addEventListener('pointerleave',()=>{if(!drag)hideSoon();});
      canvas.addEventListener('wheel',e=>{if(doc.activeElement!==canvas||e.ctrlKey)return;e.preventDefault();zoom(e.deltaY<0?1.18:1/1.18);},{passive:false});
      canvas.addEventListener('keydown',e=>{let handled=true;
        if(e.key==='+'||e.key==='=')zoom(1.5);else if(e.key==='-')zoom(1/1.5);
        else if(e.key==='ArrowLeft')camera.x-=40/camera.scale;else if(e.key==='ArrowRight')camera.x+=40/camera.scale;
        else if(e.key==='ArrowUp')camera.y-=40/camera.scale;else if(e.key==='ArrowDown')camera.y+=40/camera.scale;else handled=false;
        if(handled){autoFit=false;e.preventDefault();schedule();}
      });
      // The panel is fixed to the viewport, so it never changes the tree's layout.
      // Keep it open while the pointer or keyboard is inside, and remove global
      // listeners when the build or weapon-set view is replaced.
      const life=new AbortController(),signal=life.signal;
      function reposition(e){
        if(e?.target?.nodeType&&popup.contains(e.target))return;
        if(!popup.hidden)positionFloat();
      }
      doc.addEventListener('scroll',reposition,{capture:true,passive:true,signal});
      root.addEventListener('resize',reposition,{signal});
      root.visualViewport?.addEventListener('resize',reposition,{signal});
      root.visualViewport?.addEventListener('scroll',reposition,{signal});
      doc.addEventListener('keydown',e=>{
        if(e.key==='Escape'&&!popup.hidden){e.preventDefault();hideFloat(popup.contains(doc.activeElement));}
      },{signal});
      doc.addEventListener('pointerdown',e=>{
        if(!popup.hidden&&!popup.contains(e.target)&&!canvas.contains(e.target)&&!list.contains(e.target))hideFloat();
      },{capture:true,signal});
      const redrawArt=()=>schedule();
      root.addEventListener('navigator-art-preference',redrawArt,{signal});
      let removalObserver=null,resizeObserver=null;
      function dispose(){
        cancelHide();life.abort();removalObserver?.disconnect();resizeObserver?.disconnect();
        if(frame)cancelAnimationFrame(frame);
      }
      if(typeof MutationObserver!=='undefined'){
        removalObserver=new MutationObserver(()=>{if(!canvas.isConnected)dispose();});
        removalObserver.observe(doc.documentElement,{childList:true,subtree:true});
      }
      resize(true);
      if(typeof ResizeObserver!=='undefined'){
        resizeObserver=new ResizeObserver(()=>{if(!canvas.isConnected){dispose();return;}resize(false);});
        resizeObserver.observe(canvas);
      }
  }
  const api={PIN,LIMIT,cleanText,placeFloat,mountGraph,nodeSymbol,readWeaponSets,matchesNode,parseExport,gitBlobSha,verifiedExport,fetchExport,project,fit,hitTest,reconcile,render};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NavigatorPassiveView=api;
})(typeof window!=='undefined'?window:globalThis);
