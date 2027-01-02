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
        kind:n.isKeystone ? 'keystone' : n.isNotable ? 'notable' : n.isJewelSocket ? 'socket' : 'small'});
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
  let cached = null;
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
    function mountGraph(target,graph,ids) {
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
      const detail=el(target,'div','npv-detail','Избери пасив, за да видиш запазените му свойства.');
      detail.setAttribute('aria-live','polite');
      const ctx=canvas.getContext('2d');
      if(!ctx){detail.textContent='Canvas не е достъпен.';return;}
      let width=1,height=1,camera=fit(graph.bounds,1,1),hover=null,selected=null,drag=null,frame=0,autoFit=true;
      const rows=new Map();
      function describe(id) {
        const n=graph.nodes.get(id);if(!n)return;
        detail.replaceChildren();el(detail,'strong','',n.name+' · #'+id);
        for(const s of n.stats)el(detail,'p','',s);
        if(!chosen.has(id))el(detail,'p','npv-muted','Не е взет в избрания комплект.');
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
        if(id!=null)describe(id);else if(selected!=null)describe(selected);
        else detail.textContent='Избери пасив, за да видиш свойствата му.';
        schedule();
      }
      function select(id,scroll=false) {
        if(id==null)return;selected=id;
        for(const [key,row] of rows)row.setAttribute('aria-pressed',String(key===id));
        describe(id);highlight(id,scroll);if(scroll)reveal(id);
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
        const row=el(list,'button','npv-node',n.name+' · '+n.id);row.type='button';row.setAttribute('aria-pressed','false');rows.set(n.id,row);
        row.addEventListener('pointerenter',()=>highlight(n.id));
        row.addEventListener('pointerleave',()=>highlight(selected));
        row.addEventListener('focus',()=>highlight(n.id));
        row.addEventListener('blur',()=>highlight(selected));
        row.addEventListener('click',()=>{select(n.id);autoFit=false;camera.x=n.x;camera.y=n.y;camera.scale=Math.max(camera.scale,fit(graph.bounds,width,height).scale*5);schedule();});
      }
      function schedule(){if(!frame)frame=requestAnimationFrame(()=>{frame=0;draw();});}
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
        if(hover!=null&&graph.nodes.has(hover)){const p=project(graph.nodes.get(hover),camera,width,height);
          ctx.strokeStyle='#fff0ce';ctx.lineWidth=2;ctx.beginPath();ctx.arc(p.x,p.y,7,0,Math.PI*2);ctx.stroke();}
      }
      function resize(first=false) {
        const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight),dpr=globalThis.devicePixelRatio||1;
        if(w===width&&h===height)return;
        width=w;height=h;canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
        if(first||autoFit)camera=fit(graph.bounds,w,h);schedule();
      }
      function zoom(factor){autoFit=false;const base=fit(graph.bounds,width,height).scale;camera.scale=Math.max(base*.7,Math.min(base*100,factor*camera.scale));schedule();}
      plus.addEventListener('click',()=>zoom(1.5));minus.addEventListener('click',()=>zoom(1/1.5));
      reset.addEventListener('click',()=>{autoFit=true;camera=fit(graph.bounds,width,height);schedule();});
      function point(e){const r=canvas.getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top};}
      canvas.addEventListener('pointerdown',e=>{if(e.button!==0)return;canvas.focus({preventScroll:true});const p=point(e);drag={id:e.pointerId,x:p.x,y:p.y,cx:camera.x,cy:camera.y,moved:false};canvas.setPointerCapture(e.pointerId);});
      canvas.addEventListener('pointermove',e=>{const p=point(e);
        if(drag&&drag.id===e.pointerId){const dx=p.x-drag.x,dy=p.y-drag.y;if(Math.abs(dx)+Math.abs(dy)>4)drag.moved=true;
          if(drag.moved){autoFit=false;camera.x=drag.cx-dx/camera.scale;camera.y=drag.cy-dy/camera.scale;schedule();}return;}
        highlight(hitTest(graph.nodes,camera,width,height,p.x,p.y,8),true);
      });
      canvas.addEventListener('pointerup',e=>{if(!drag||drag.id!==e.pointerId)return;const p=point(e);
        if(!drag.moved){const id=hitTest(graph.nodes,camera,width,height,p.x,p.y,8);if(id!=null)select(id,true);}
        drag=null;
      });
      canvas.addEventListener('pointercancel',()=>{drag=null;highlight(selected);});
      canvas.addEventListener('pointerleave',()=>{if(!drag)highlight(selected);});
      canvas.addEventListener('wheel',e=>{if(doc.activeElement!==canvas||e.ctrlKey)return;e.preventDefault();zoom(e.deltaY<0?1.18:1/1.18);},{passive:false});
      canvas.addEventListener('keydown',e=>{let handled=true;
        if(e.key==='+'||e.key==='=')zoom(1.5);else if(e.key==='-')zoom(1/1.5);
        else if(e.key==='ArrowLeft')camera.x-=40/camera.scale;else if(e.key==='ArrowRight')camera.x+=40/camera.scale;
        else if(e.key==='ArrowUp')camera.y-=40/camera.scale;else if(e.key==='ArrowDown')camera.y+=40/camera.scale;else handled=false;
        if(handled){autoFit=false;e.preventDefault();schedule();}
      });
      resize(true);
      if(typeof ResizeObserver!=='undefined'){const observer=new ResizeObserver(()=>{if(!canvas.isConnected){observer.disconnect();return;}resize(false);});observer.observe(canvas);}
    }
  }
  const api={PIN,LIMIT,cleanText,readWeaponSets,matchesNode,parseExport,gitBlobSha,verifiedExport,fetchExport,project,fit,hitTest,reconcile,render};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NavigatorPassiveView=api;
})(typeof window!=='undefined'?window:globalThis);
