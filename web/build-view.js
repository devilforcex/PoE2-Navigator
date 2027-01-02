/* Standalone safe presentation of the saved PoB2 snapshot. No network or live calculations. */
(function(root){
  'use strict';
  const statsMeta={Life:['Живот','heart'],Mana:['Мана','drop'],EnergyShield:['Енергиен щит','shield'],Armour:['Броня','shield'],Evasion:['Укриване','wind'],Spirit:['Дух','spark'],SpiritUnreserved:['Свободен дух','spark'],FireResist:['Огън','flame'],ColdResist:['Студ','snow'],LightningResist:['Мълния','bolt'],ChaosResist:['Хаос','spark'],HitChance:['Точност','target'],Str:['Сила','diamond'],Dex:['Ловкост','diamond'],Int:['Интелект','diamond']};
  const paths={heart:'M12 20 4 12C-1 6 7 1 12 7c5-6 13-1 8 5Z',drop:'M12 2C8 8 5 12 5 15a7 7 0 0 0 14 0c0-3-3-7-7-13Z',shield:'M12 3 21 6v7c0 4-5 7-9 9-4-2-9-5-9-9V6Z',wind:'M3 8h13a4 4 0 1 0-4-4M3 13h17a3 3 0 1 1-3 3M3 18h8',spark:'M12 2 15 9 22 12 15 15 12 22 9 15 2 12 9 9Z',flame:'M12 2c-1 7 7 8 7 13a7 7 0 1 1-14 0c0-4 3-6 4-9 0 4 3 6 3 6 3-3 0-7 0-10Z',snow:'M12 2v20M3 7l18 10M3 17 21 7M8 4l4 4 4-4M8 20l4-4 4 4',bolt:'M14 2 4 14h7l-1 8 10-13h-7Z',target:'M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M8 12a4 4 0 1 0 8 0 4 4 0 1 0-8 0',diamond:'M12 2 22 12 12 22 2 12Z',weapon:'M4 20 18 6M13 5l6-3 3 3-3 6M8 13l4 4M3 21l3-3',helm:'M4 13V9a8 8 0 0 1 16 0v9h-5v-6H9v6H4Z',body:'M8 4 3 7l2 5 3-1v9h8v-9l3 1 2-5-5-3-4 3Z',glove:'M7 12V5h2v7h2V3h2v9h2V5h2v8l2-3 2 2-5 9H8l-5-8 2-2Z',boot:'M7 3h7v10l6 3v5H4v-7l3-3Z',ring:'M12 7a7 7 0 1 0 0 14 7 7 0 1 0 0-14M8 7l4-5 4 5',belt:'M3 8h18v8H3ZM9 8v8m6-8v8m-6-4h6',gem:'M4 8 8 3h8l4 5-8 13Z M4 8h16M8 3l4 18 4-18',jewel:'M12 2 21 8v8l-9 6-9-6V8Z M12 2v20M3 8l9 5 9-5'};
  const itemDetail=typeof module!=='undefined'&&module.exports?require('./item-detail.js'):root.NavigatorItemDetail;
  const text=v=>typeof v==='string'?v:String(v??'');
  const iconKey=v=>text(v).normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase();
  const localIcons=new Map();
  const activeSections=new WeakMap();
  const activeSkills=new WeakMap();
  const sectionTabs=[
    ['equipment','Инвентар'],['skills','Умения'],['tree','Пасивно дърво'],
    ['stats','Показатели'],['notes','Насоки']
  ];
  let viewSequence=0;
  function tabTarget(keys,current,key){
    const i=keys.indexOf(current);
    if(i<0||!keys.length)return null;
    if(key==='Home')return keys[0];
    if(key==='End')return keys[keys.length-1];
    if(key==='ArrowRight')return keys[(i+1)%keys.length];
    if(key==='ArrowLeft')return keys[(i+keys.length-1)%keys.length];
    if(key==='ArrowDown')return keys[(i+1)%keys.length];
    if(key==='ArrowUp')return keys[(i+keys.length-1)%keys.length];
    return null;
  }
  const art=typeof module!=='undefined'&&module.exports?require('./art-catalog.js'):root.NavigatorArt;
  const artPreference='navigator-art-enabled-v1';
  let artEnabled=false, artCatalog=null, artLoad=null, artUpdate=null;
  try {artEnabled=root.localStorage?.getItem(artPreference)==='1';} catch {}
  function saveArtPreference(on){
    try{root.localStorage?.setItem(artPreference,on?'1':'0');}catch{}
    if(root.dispatchEvent&&root.CustomEvent)root.dispatchEvent(new root.CustomEvent('navigator-art-preference',{detail:{enabled:on}}));
  }
  function setArtworkEnabled(on){
    if(artUpdate)return artUpdate(Boolean(on));
    artEnabled=Boolean(on);saveArtPreference(artEnabled);
  }
  function loadArtwork(){
    if(artCatalog)return Promise.resolve(artCatalog);
    if(!artLoad)artLoad=root.fetch('art-catalog.json',{credentials:'same-origin'}).then(r=>{
      if(!r.ok)throw Error('Каталогът не е достъпен.');return r.json();
    }).then(c=>{if(!art?.validCatalog(c))throw Error('Невалиден каталог.');artCatalog=c;return c;})
      .catch(e=>{artLoad=null;throw e;});
    return artLoad;
  }
  function itemDisplay(raw){
    return text(raw).split('\n').filter(l=>!/^Unique ID:/i.test(l.trim())).map(l=>
      l.replace(/\{(?:tags:[^}]*|range:[^}]*|prefix|suffix|implicit|enchant|rune|fractured|crafted)\}/gi,'')
    ).join('\n').trim();
  }
  function slotRank(slot){
    const order=['weapon 1','helmet','weapon 2','off hand','ring 1','body armour','body armor','ring 2','gloves','amulet','boots','belt'];
    const n=order.indexOf(iconKey(slot));return n<0?100:n;
  }
  function imageType(bytes){
    if(bytes.length>=8&&[137,80,78,71,13,10,26,10].every((v,i)=>bytes[i]===v))return 'png';
    if(bytes.length>=3&&bytes[0]===255&&bytes[1]===216&&bytes[2]===255)return 'jpeg';
    if(bytes.length>=12&&String.fromCharCode(...bytes.slice(0,4))==='RIFF'&&String.fromCharCode(...bytes.slice(8,12))==='WEBP')return 'webp';
    return null;
  }
  async function importIcons(files,urls=URL){
    const list=[...files];
    if(list.length>100||list.reduce((n,f)=>n+f.size,0)>16*1024*1024)throw Error('До 100 файла и общо 16 MiB.');
    const pending=new Map();
    try {
      for(const f of list){
        const key=iconKey(f.name.replace(/\.(png|jpe?g|webp)$/i,''));
        if(!key||f.size>512*1024||!imageType(new Uint8Array(await f.slice(0,12).arrayBuffer())))continue;
        if(pending.has(key))urls.revokeObjectURL(pending.get(key));
        pending.set(key,urls.createObjectURL(f));
      }
      if(!pending.size)throw Error('Няма валидни PNG, JPEG или WebP файлове до 512 KiB.');
    }catch(e){for(const url of pending.values())urls.revokeObjectURL(url);throw e;}
    for(const url of localIcons.values())urls.revokeObjectURL(url);
    localIcons.clear();for(const [key,url] of pending)localIcons.set(key,url);
    return localIcons.size;
  }
  function clearIcons(urls=URL){for(const url of localIcons.values())urls.revokeObjectURL(url);localIcons.clear();}
  function slotGlyph(slot){const k=text(slot).toLowerCase();return /weapon|offhand|bow|wand|staff/.test(k)?'weapon':/helmet/.test(k)?'helm':/body|armou?r/.test(k)?'body':/glove/.test(k)?'glove':/boot/.test(k)?'boot':/ring|amulet/.test(k)?'ring':/belt/.test(k)?'belt':/jewel/.test(k)?'jewel':/shield/.test(k)?'shield':'diamond';}
  function slotArea(slot){
    const key=iconKey(slot);
    return {'weapon 1':'weapon','weapon 2':'offhand','off hand':'offhand','helmet':'helmet',
      'body armour':'body','body armor':'body','gloves':'gloves','boots':'boots',
      'amulet':'amulet','ring 1':'ring1','ring 2':'ring2','belt':'belt'}[key]||'';
  }
  // Never place two imported slots in the same visual position. Unknown or
  // ambiguous slots remain available in the separate list.
  function inventoryPlacements(slots){
    const areas=slots.map(slotArea),counts=new Map();
    for(const area of areas)if(area)counts.set(area,(counts.get(area)||0)+1);
    return areas.map(area=>area&&counts.get(area)===1?area:'');
  }
  function normalizedSkills(data){
    const group=(data.skillGroups||[]).filter(g=>Array.isArray(g?.gems)&&g.gems.length);
    if(group.length)return group.map(g=>g.gems.map(x=>({name:text(x?.name),level:x?.level??null})).filter(x=>x.name)).filter(g=>g.length);
    return (data.groups||[]).filter(x=>typeof x==='string').map(g=>g.split(' + ').map(part=>{const m=/(.*?)\s*·\s*(\d{1,2})$/.exec(part);return{name:m?m[1]:part,level:m?Number(m[2]):null};}));
  }
  function skillCards(data){
    const groups=(data.skillGroups||[]).filter(g=>Array.isArray(g?.gems)&&g.gems.some(x=>text(x?.name)));
    if(!groups.length)return normalizedSkills(data).map(gems=>({gems,label:'',slot:'',weaponSets:[]}));
    return groups.slice(0,20).map(g=>({
      label:text(g.label).trim().slice(0,100),slot:text(g.slot).trim().slice(0,100),
      weaponSets:[...new Set((Array.isArray(g.weaponSets)?g.weaponSets:[]).filter(n=>n===1||n===2))],
      gems:g.gems.filter(x=>text(x?.name)).slice(0,32).map(x=>({
        name:text(x.name).slice(0,120),level:x.level??null,
        quality:Number.isInteger(x.quality)&&x.quality>=0&&x.quality<=99?x.quality:null
      }))
    }));
  }
  function reviewSteps(data){
    const steps=[];
    if(Array.isArray(data.gear)&&data.gear.length)steps.push({key:'equipment',label:'Екипировка',hint:'Сравни записаните предмети и сокети.'});
    if(skillCards(data).length)steps.push({key:'skills',label:'Умения',hint:'Прегледай групите и записаните поддръжки.'});
    if(data.passive)steps.push({key:'tree',label:'Пасивно дърво',hint:'Провери избрания запис, без да приемаш ред на вземане.'});
    if(Array.isArray(data.notes)&&data.notes.some(n=>typeof n==='string'&&n.trim()))
      steps.push({key:'notes',label:'Насоки',hint:'Виж всички бележки към текущия преглед.'});
    return steps;
  }
  // These are review prompts, not calculated upgrades or live game state.
  function reviewActions(data,journal=null){
    const cards=[],names={FireResist:'огън',ColdResist:'студ',LightningResist:'мълния'};
    const keys=Object.keys(names),rows=Array.isArray(data.stats)?data.stats:[];
    const values=keys.map(k=>{
      const matches=rows.filter(r=>Array.isArray(r)&&r[0]===k);
      return matches.length===1&&typeof matches[0][1]==='number'&&Number.isFinite(matches[0][1])
        ?{key:k,value:matches[0][1]}:null;
    });
    if(values.every(Boolean)){
      const min=Math.min(...values.map(v=>v.value)),max=Math.max(...values.map(v=>v.value));
      if(min<max){
        const weakest=values.filter(v=>v.value===min).map(v=>names[v.key]).join(' и ');
        const slots=(Array.isArray(data.gear)?data.gear:[]).filter(g=>Array.isArray(g)&&
          ['Helmet','Boots','Body Armour','Gloves'].includes(g[0])&&Array.isArray(g[2])&&g[2].includes('None'))
          .map(g=>g[0]);
        cards.push({key:data.gear?.length?'equipment':'stats',title:'Провери устойчивостта към '+weakest,
          detail:'В запазения билд най-ниската стихийна устойчивост е '+min+'%.'+
            (slots.length?' Има записан свободен сокет: '+slots.join(', ')+'.':' Сравни бонусите на бронята.')});
      }
    }
    for(const hint of (Array.isArray(data.guideSkills)?data.guideSkills:[]).slice(0,2)){
      const missing=Array.isArray(hint?.missing)?hint.missing.filter(x=>typeof x==='string').slice(0,4):[];
      if(typeof hint?.skill!=='string'||!missing.length)continue;
      cards.push({key:'skills',title:'Сравни '+hint.skill.slice(0,100)+' с референтния комплект',
        detail:'В една запазена група не са записани: '+missing.join(' / ')+'. Провери изискванията и свободните сокети.'});
    }
    if(data.passive&&typeof data.guideTree==='string'&&data.guideTree.startsWith('Оставащи възли'))
      cards.push({key:'tree',title:'Провери следващия пасив от референцията',detail:data.guideTree.slice(0,400)});
    if(journal&&typeof journal.title==='string'&&typeof journal.description==='string'){
      const boss=journal.boss&&typeof journal.boss.name==='string'&&typeof journal.boss.bg==='string'
        ?' Бележка за '+journal.boss.name.slice(0,100)+': '+journal.boss.bg.slice(0,400):'';
      cards.push({key:'journal',title:'Избрана задача: '+journal.title.slice(0,120),
        detail:journal.description.slice(0,500)+boss});
    }
    return cards;
  }
  function statRows(data){const map=new Map((data.stats||[]).filter(x=>Array.isArray(x)&&x.length===2));return ['Life','Mana','EnergyShield','Spirit','SpiritUnreserved','Armour','Evasion','FireResist','ColdResist','LightningResist','ChaosResist','HitChance','Str','Dex','Int'].filter(k=>map.has(k)&&map.get(k)!==null&&map.get(k)!==undefined&&String(map.get(k)).trim()!=='').map(k=>({key:k,label:statsMeta[k][0],glyph:statsMeta[k][1],value:text(map.get(k))+(/Resist$|HitChance/.test(k)&&!text(map.get(k)).endsWith('%')?'%':'')}));}
  function runeText(runes){if(runes==null)return 'Няма записани сокети';if(!Array.isArray(runes)||!runes.length)return 'Неизвестна заетост на сокетите';const used=runes.filter(x=>x!=='None');return `${runes.length-used.length}/${runes.length} свободни · ${used.length?used.join(' / '):'без руни'}`;}
  function render(panel,data,options={}){
    artUpdate=null;
    const doc=panel.ownerDocument;
    function el(parent,tag,cls,value){const n=doc.createElement(tag);if(cls)n.className=cls;if(value!==undefined)n.textContent=text(value);parent.append(n);return n;}
    function glyph(parent,glyph){
      const ns='http://www.w3.org/2000/svg',svg=doc.createElementNS(ns,'svg'),path=doc.createElementNS(ns,'path');
      svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('focusable','false');svg.setAttribute('class','nbv-glyph');path.setAttribute('d',paths[glyph]||paths.diamond);svg.append(path);parent.append(svg);
    }
    const drawn=[];
    function paintIcon(binding){
      const {holder,glyphName,key,kind,base}=binding;
      holder.replaceChildren();const local=localIcons.get(iconKey(key));
      const resolved=artEnabled&&artCatalog&&art?(kind==='gem'?art.gem(artCatalog,key):kind==='item'?art.item(artCatalog,key,base):null):null;
      const src=local||(resolved&&art.url(resolved.path));
      if(binding.note)binding.note.textContent=local?'Собствена икона':resolved?.kind==='unique'?'Уникален предмет':resolved?.kind==='base'?'Базов тип':artEnabled&&!resolved?'Няма изображение':'';
      if(src){
        const img=doc.createElement('img');img.className=local?'nbv-local-icon':'nbv-art-image';
        img.alt='';img.decoding='async';img.loading='lazy';img.referrerPolicy='no-referrer';
        img.onerror=()=>{if(img.parentNode===holder){holder.replaceChildren();glyph(holder,glyphName);if(binding.note)binding.note.textContent='Изображението не е достъпно';}};
        img.src=src;holder.append(img);
      }else glyph(holder,glyphName);
    }
    function icon(parent,glyphName,key,kind='',base=''){
      if(!key){glyph(parent,glyphName);return null;}
      const holder=el(parent,'span','nbv-icon'+(kind==='gem'?' nbv-gem-art':kind==='item'?' nbv-gear-art':''));
      holder.dataset.iconKey=key;holder.dataset.glyph=glyphName;holder.setAttribute('aria-hidden','true');
      const binding={holder,glyphName,key,kind,base};drawn.push(binding);paintIcon(binding);return binding;
    }
    panel.replaceChildren();const frame=el(panel,'div','nbv');
    if(!data){const empty=el(frame,'section','nbv-empty');icon(empty,'gem');el(empty,'h2','','Няма импортиран билд');el(empty,'p','','Импортирай Navigator профил с PoB2, за да видиш уменията, екипировката и показателите. Стъпките са в „Помощ“.');return;}
    const skills=skillCards(data),stats=statRows(data),gear=Array.isArray(data.gear)?data.gear:[],notes=Array.isArray(data.notes)?data.notes:[];
    const hero=el(frame,'section','nbv-hero');const stamp=el(hero,'div','nbv-emblem');icon(stamp,'diamond');const info=el(hero,'div','nbv-intro');el(info,'span','nbv-kicker','POB2 · ЗАПАЗЕН БИЛД');el(info,'h2','',data.title||'PoB2');el(info,'p','','Запазен моментен изглед на избрания комплект. Не е статистика от играта в реално време.');const counts=el(hero,'div','nbv-counts');for(const [v,k] of [[data.nodes??'—','пасивни възли'],[skills.length,'групи умения'],[gear.length,'екипирани слота']]){const n=el(counts,'div','');el(n,'strong','',v);el(n,'span','',k);}
    const nav=el(frame,'div','nbv-nav');nav.setAttribute('role','tablist');nav.setAttribute('aria-label','Раздели на билда');
    const panelsHost=el(frame,'div','nbv-panels'), tabs=new Map(),panels=new Map(),headings=new Map();
    let guideHost=null;
    const prefix='nbv-view-'+(++viewSequence)+'-';
    const keys=sectionTabs.map(([key])=>key);
    function activate(key,focusTab=false){
      if(!panels.has(key))return;
      activeSections.set(panel,key);
      for(const [k,p] of panels){p.hidden=k!==key;const b=tabs.get(k);
        b.setAttribute('aria-selected',String(k===key));b.tabIndex=k===key?0:-1;}
      if(key==='notes'&&guideHost)paintGuide();
      if(focusTab)tabs.get(key).focus();
    }
    for(const [key,label] of sectionTabs){
      const b=el(nav,'button','nbv-tab',label);b.type='button';b.id=prefix+'tab-'+key;
      b.setAttribute('role','tab');b.setAttribute('aria-controls',prefix+'panel-'+key);tabs.set(key,b);
      const p=el(panelsHost,'section','nbv-section nbv-tab-panel');p.id=prefix+'panel-'+key;
      p.setAttribute('role','tabpanel');p.setAttribute('aria-labelledby',b.id);p.tabIndex=0;panels.set(key,p);
      b.addEventListener('click',()=>activate(key));
      b.addEventListener('keydown',e=>{const target=tabTarget(keys,key,e.key);
        if(target){e.preventDefault();activate(target,true);}});
    }
    activate(activeSections.get(panel)||'equipment');
    function jump(key){
      activate(key);
      const h=headings.get(key)||panels.get(key)?.querySelector?.('h3');
      if(h){h.focus?.({preventScroll:true});h.scrollIntoView?.({block:'nearest'});}
    }
    function section(key,label,hint){
      const s=panels.get(key),h=el(s,'h3','',label);h.tabIndex=-1;headings.set(key,h);
      if(hint)el(s,'p','nbv-caption',hint);return s;
    }
    const tools=el(frame,'details','nbv-tools');el(tools,'summary','','Изображения и собствени икони');
    const artTools=el(tools,'section','nbv-art-tools');
    el(artTools,'h4','','Игрови изображения');
    el(artTools,'p','','По избор: изображенията за предмети, умения и пасиви се зареждат от CDN на Poe2DB. Заявките разкриват кои икони се показват и IP адреса ти, но не изпращат профила или името на акаунта.');
    const credit=el(artTools,'p','','Изображения: © Grinding Gear Games, през ');
    const source=el(credit,'a','','Poe2DB');source.href='https://poe2db.tw/';source.rel='noopener noreferrer';
    const artButton=el(artTools,'button','nbv-art-toggle','');artButton.type='button';
    const artStatus=el(artTools,'p','nbv-muted','');artStatus.setAttribute('role','status');
    function refreshIcons(){for(const binding of drawn)paintIcon(binding);}
    function reflectArt(){artButton.textContent=artEnabled?'Изключи игровите изображения':'Покажи игровите изображения';
      artButton.setAttribute('aria-pressed',String(artEnabled));
      artStatus.textContent=artEnabled?(artCatalog?'Игровите изображения са включени.':'Зареждане на каталога…'):'Без външни заявки за изображения.';}
    async function applyArt(on,persist=true){
      artEnabled=on;reflectArt();refreshIcons();
      if(!on){if(persist)saveArtPreference(false);return;}
      try{await loadArtwork();if(!artEnabled)return;if(persist)saveArtPreference(true);reflectArt();refreshIcons();}
      catch{if(!artEnabled)return;artEnabled=false;saveArtPreference(false);reflectArt();refreshIcons();artStatus.textContent='Каталогът не се зареди. Опитай отново.';}
    }
    artUpdate=applyArt;
    artButton.addEventListener('click',()=>applyArt(!artEnabled));
    reflectArt();if(artEnabled)applyArt(true,false);
    const iconTools=el(tools,'details','nbv-icon-tools');el(iconTools,'summary','','Собствени икони · само за тази сесия');
    el(iconTools,'p','','Избери разрешени PNG, JPEG или WebP файлове. Името без разширението трябва да съвпада с името на гема или предмета. Нищо не се качва.');
    const input=el(iconTools,'input','');input.type='file';input.multiple=true;input.accept='image/png,image/jpeg,image/webp';input.setAttribute('aria-label','Избери собствени икони');
    const clear=el(iconTools,'button','','Изчисти иконите');clear.type='button';
    const iconStatus=el(iconTools,'p','','Без собствени икони се показват общи символи.');iconStatus.setAttribute('role','status');
    input.addEventListener('change',async()=>{try{const n=await importIcons(input.files);refreshIcons();iconStatus.textContent='Заредени икони: '+n+'. Само в тази сесия.';}catch(e){iconStatus.textContent=e.message;}finally{input.value='';}});
    clear.addEventListener('click',()=>{clearIcons();refreshIcons();iconStatus.textContent='Иконите са изчистени.';});
    const next=section('notes','Насоки','Това са стъпки за преглед, не автоматично установен прогрес в играта.');
    el(next,'h4','','Какво да проверя следващо?');
    guideHost=el(next,'div','nbv-guide');
    function paintGuide(){
      guideHost.replaceChildren();
      const journal=options.getJournal?.()||null;
      const cards=reviewActions(data,typeof options.openJournal==='function'?journal:null);
      if(!cards.length){el(guideHost,'p','nbv-muted','Няма достатъчно данни за конкретна следваща проверка.');return;}
      for(const card of cards){
        const row=el(guideHost,'article','nbv-guide-card');
        el(row,'h4','',card.title);el(row,'p','',card.detail);
        const button=el(row,'button','nbv-jump',card.key==='journal'?'Отвори журнала':'Покажи раздела');
        button.type='button';button.addEventListener('click',()=>card.key==='journal'?options.openJournal():jump(card.key));
      }
    }
    paintGuide();
    el(next,'h4','','Бърз преглед');
    const steps=reviewSteps(data);
    if(!steps.length)el(next,'p','nbv-muted','Няма достатъчно записани данни за насоки.');
    else{
      const list=el(next,'div','nbv-review-steps');
      for(const step of steps){
        const row=el(list,'div','nbv-review-step'),b=el(row,'button','nbv-jump',step.label);b.type='button';
        b.addEventListener('click',()=>jump(step.key));el(row,'span','',step.hint);
      }
    }
    const firstNote=Array.isArray(data.notes)?data.notes.find(n=>typeof n==='string'&&n.trim()):null;
    if(firstNote){el(next,'h4','','Насока от прегледа');el(next,'p','nbv-review-note',firstNote.slice(0,500));}
    const ss=section('stats','Показатели','Стойности от запазения PoB2 файл; липсващите не се изчисляват.');
    const groups=[['Основни',stats.filter(s=>!/Resist$|HitChance|^Str$|^Dex$|^Int$/.test(s.key))],['Устойчивости',stats.filter(s=>/Resist$/.test(s.key))],['Атрибути и точност',stats.filter(s=>/HitChance|^Str$|^Dex$|^Int$/.test(s.key))]];
    for(const [label,rows] of groups){const group=el(ss,'div','nbv-stat-group');el(group,'h4','',label);if(!rows.length){el(group,'p','nbv-muted','Няма запазени стойности.');continue;}const grid=el(group,'div','nbv-stat-grid');for(const st of rows){const c=el(grid,'div','nbv-stat');c.dataset.stat=st.key;icon(c,st.glyph);const t=el(c,'div','');el(t,'span','',st.label);el(t,'strong','',st.value);}}
    const sk=section('skills','Умения и поддръжки','Редът е от импортирания комплект, не е препоръчан приоритет. Показваме само записаните слотове и оръжейни набори.');
    if(!skills.length)el(sk,'p','nbv-muted','Няма запазени групи умения.');
    else{
      const browser=el(sk,'div','nbv-skill-browser');
      const skillNav=el(browser,'div','nbv-skill-nav');skillNav.setAttribute('role','tablist');
      skillNav.setAttribute('aria-label','Групи умения');skillNav.setAttribute('aria-orientation','vertical');
      const skillPanels=el(browser,'div','nbv-skill-panels'),skillTabs=[],skillCardsDOM=[];
      function selectSkill(index,focus=false){
        if(index<0||index>=skills.length)return;
        activeSkills.set(panel,index);
        for(let j=0;j<skills.length;j++){
          skillTabs[j].setAttribute('aria-selected',String(j===index));skillTabs[j].tabIndex=j===index?0:-1;
          skillCardsDOM[j].hidden=j!==index;
        }
        if(focus)skillTabs[index].focus();
      }
      for(const [i,group] of skills.entries()){
        const label=group.label||group.gems[0]?.name||'Група '+(i+1);
        const b=el(skillNav,'button','nbv-skill-tab');b.type='button';b.id=prefix+'skill-tab-'+i;
        b.setAttribute('role','tab');b.setAttribute('aria-controls',prefix+'skill-panel-'+i);
        icon(b,'gem',group.gems[0]?.name,'gem');
        const caption=el(b,'div','');el(caption,'strong','',label);
        if(group.slot)el(caption,'span','',group.slot);
        skillTabs.push(b);
        const card=el(skillPanels,'div','nbv-skill-card');card.id=prefix+'skill-panel-'+i;
        card.setAttribute('role','tabpanel');card.setAttribute('aria-labelledby',b.id);card.tabIndex=0;
        skillCardsDOM.push(card);el(card,'h4','',label);
        b.addEventListener('click',()=>selectSkill(i));
        b.addEventListener('keydown',e=>{const target=tabTarget(skills.map((_,j)=>j),i,e.key);
          if(target!==null){e.preventDefault();selectSkill(target,true);}});
        const meta=[group.slot?'Слот: '+group.slot:'',group.weaponSets.length?'Оръжеен набор: '+group.weaponSets.join(' / '):''].filter(Boolean);
        if(meta.length)el(card,'p','nbv-skill-meta',meta.join(' · '));
        const gemList=el(card,'ul','nbv-gems');
        for(const [j,g] of group.gems.entries()){
          const row=el(gemList,'li',j===0?'nbv-gem nbv-gem-first':'nbv-gem');icon(row,'gem',g.name,'gem');
          const label=el(row,'div','');el(label,'strong','',g.name);
          const info=[g.level!=null&&g.level!==''?'Ниво '+g.level:'Нивото не е записано',
            g.quality!==null&&g.quality!==undefined?'Качество '+g.quality+'%':''];
          el(label,'span','',info.filter(Boolean).join(' · '));
        }
      }
      selectSkill(Math.min(activeSkills.get(panel)||0,skills.length-1));
    }
    const eq=section('equipment','Екипировка и сокети','Избери предмет, за да видиш свойствата и руните му.');
    const items=gear.filter(Array.isArray).map((item,i)=>({slot:text(item[0]),raw:text(item[1]),runes:item[2],i}))
      .sort((a,b)=>slotRank(a.slot)-slotRank(b.slot)||a.i-b.i)
      .map(item=>({...item,detail:itemDetail.parseItem(item.raw,item.runes)}));
    if(!items.length)el(eq,'p','nbv-muted','Няма запазена екипировка.');
    else{
      const areas=inventoryPlacements(items.map(item=>item.slot));
      const useInventory=areas.filter(Boolean).length>=3;
      eq.className+=' nbv-equipment';
      let layoutButtons=[];
      if(useInventory){
        const controls=el(eq,'div','nbv-gear-controls');
        controls.setAttribute('role','group');controls.setAttribute('aria-label','Подредба на екипировката');
        for(const [mode,label] of [['inventory','Инвентар'],['list','Списък']]){
          const b=el(controls,'button','nbv-layout-button',label);b.type='button';
          b.setAttribute('aria-pressed',String(mode==='inventory'));layoutButtons.push([mode,b]);
          b.addEventListener('click',()=>{
            grid.dataset.layout=mode;
            for(const [key,button] of layoutButtons)button.setAttribute('aria-pressed',String(key===mode));
          });
        }
        el(controls,'span','nbv-layout-hint','На тесен екран се показва списък.');
      }
      const grid=el(eq,'div','nbv-gear-grid');
      grid.dataset.layout=useInventory?'inventory':'list';
      let extra=grid;
      if(useInventory&&areas.some(area=>!area)){
        const extraSection=el(eq,'div','nbv-gear-extra-section');
        el(extraSection,'h4','','Други слотове');
        extra=el(extraSection,'div','nbv-gear-grid nbv-gear-extra');
        extra.dataset.layout='list';
      }
      const inspector=el(eq,'dialog','nbv-item-inspector');
      inspector.id='nbv-item-inspector';inspector.hidden=true;
      inspector.setAttribute('aria-labelledby','nbv-item-title');
      const buttons=[];let selected=-1,detailBinding=null;
      function clearDetailIcon(){
        if(detailBinding){const i=drawn.indexOf(detailBinding);if(i>=0)drawn.splice(i,1);detailBinding=null;}
      }
      function dismiss(){
        if(selected<0)return;
        const previous=selected;selected=-1;
        buttons[previous]?.setAttribute('aria-expanded','false');
        if(typeof inspector.close==='function'&&inspector.open)inspector.close();
        else inspector.removeAttribute?.('open');
        inspector.hidden=true;clearDetailIcon();inspector.replaceChildren();buttons[previous]?.focus();
      }
      inspector.addEventListener('cancel',e=>{e.preventDefault();dismiss();});
      inspector.addEventListener('close',()=>{if(!inspector.open&&selected>=0)dismiss();});
      function numeric(parent,value){
        // Keep the entire imported wording, highlighting numbers without interpreting them.
        for(const part of text(value).split(/([+-]?\d+(?:\.\d+)?%?)/g)){
          if(part)el(parent,'span',/^[+-]?\d/.test(part)?'nbv-number':'nbv-inline',part);
        }
      }
      function block(parent,title,cls=''){
        const s=el(parent,'section','nbv-item-section '+cls);el(s,'h4','',title);return s;
      }
      function rows(parent,title,entries){
        if(!entries.length)return;
        const section=block(parent,title),list=el(section,'ul','nbv-item-list');
        for(const row of entries){
          const li=el(list,'li','nbv-value-row');el(li,'span','nbv-value-label',row.label);
          const val=el(li,'strong','nbv-value');numeric(val,row.value);
        }
      }
      function modRows(parent,title,entries){
        if(!entries.length)return;
        const section=block(parent,title),list=el(section,'ul','nbv-item-list');
        for(const row of entries){
          const li=el(list,'li','nbv-mod-row');const body=el(li,'div','nbv-mod-text');numeric(body,row.text);
          const labels=[...row.flags,...row.conditions];
          if(labels.length){const tags=el(li,'div','nbv-mod-tags');for(const label of labels)el(tags,'span','nbv-mod-tag',label);}
        }
      }
      function choose(index){
        if(selected===index){dismiss();return;}
        if(selected>=0)buttons[selected]?.setAttribute('aria-expanded','false');
        selected=index;buttons[index].setAttribute('aria-expanded','true');
        clearDetailIcon();inspector.replaceChildren();inspector.hidden=false;
        const item=items[index],d=item.detail;
        inspector.dataset.rarity=d.rarity.toLowerCase()||'unknown';
        const top=el(inspector,'div','nbv-item-top');
        const artBox=el(top,'div','nbv-item-art');
        detailBinding=icon(artBox,slotGlyph(item.slot),d.name,'item',d.base);
        const heading=el(top,'div','nbv-item-heading');
        el(heading,'span','nbv-slot-label',item.slot||'Слот');
        const title=el(heading,'h3','nbv-item-title',d.name||'Без име');title.id='nbv-item-title';
        if(d.base)el(heading,'p','nbv-item-base',d.base);
        if(d.rarityLabel)el(heading,'span','nbv-rarity',d.rarityLabel);
        const close=el(top,'button','nbv-item-close','Затвори');close.type='button';
        close.addEventListener('click',dismiss);
        const body=el(inspector,'div','nbv-item-body');
        rows(body,'Свойства',d.properties);rows(body,'Изисквания',d.requirements);
        for(const [key,label] of [['implicit','Вградени модификатори'],['rune','Рунически бонуси'],
          ['enchant','Подобрения'],['explicit','Модификатори'],['other','Други модификатори']])
          modRows(body,label,d.modifiers[key]);
        if(d.implicitCount!==null)el(body,'p','nbv-item-hint','PoB посочва '+d.implicitCount+' вградени модификатора. Нетагнатите редове не се класифицират автоматично.');
        if(d.other.length){const s=block(body,'Други редове');const list=el(s,'ul','nbv-item-list');
          for(const line of d.other)el(list,'li','nbv-other-line',line);}
        if(d.flags.length){const s=block(body,'Състояние');for(const flag of d.flags)el(s,'span','nbv-state',flag);}
        const sockets=block(body,'Сокети и руни');
        if(!d.sockets.slots.length)el(sockets,'p','nbv-item-hint',d.sockets.state==='missing'?'Няма записани сокети.':'Заетостта на сокетите е неизвестна.');
        else{
          const socketGrid=el(sockets,'div','nbv-socket-grid');
          for(const [i,socket] of d.sockets.slots.entries()){
            const card=el(socketGrid,'div','nbv-socket');card.dataset.state=socket.name===null?'unknown':socket.name?'filled':'empty';
            glyph(card,'diamond');const label=el(card,'div','nbv-socket-label');
            el(label,'strong','','Сокет '+(i+1)+(socket.type==='J'?' · Jewel':''));
            el(label,'span','',socket.name===null?'Неизвестна заетост':socket.name||'Свободен');
          }
        }
        const original=el(body,'details','nbv-raw-item');el(original,'summary','','Оригинален PoB текст');
        el(original,'pre','nbv-item-text',d.original.slice(0,65536));
        if(d.truncated)el(original,'p','nbv-item-hint','Прегледът е ограничен до 65 536 знака.');
        if(typeof inspector.showModal==='function'&&!inspector.open)inspector.showModal();
        else if(typeof inspector.showModal!=='function')inspector.setAttribute('open','');
        close.focus();
      }
      for(const [i,item] of items.entries()){
        const d=item.detail,name=d.name||'Без име';
        const area=areas[i],parent=useInventory&&!area?extra:grid;
        const card=el(parent,'button','nbv-gear-card');card.type='button';buttons.push(card);
        if(useInventory&&area)card.dataset.slotArea=area;
        card.dataset.rarity=d.rarity.toLowerCase()||'unknown';
        card.setAttribute('aria-controls','nbv-item-inspector');card.setAttribute('aria-expanded','false');
        const binding=icon(card,slotGlyph(item.slot),name,'item',d.base);
        el(card,'span','nbv-slot-label',item.slot||'Слот');el(card,'strong','',name);
        const badge=el(card,'span','nbv-art-tag','');if(binding){binding.note=badge;paintIcon(binding);}
        card.addEventListener('click',()=>choose(i));
      }
    }
    const n=next;el(n,'h4','','Бележки към комплекта');
    if(notes.length){const list=el(n,'ul','nbv-notes');for(const note of notes)el(list,'li','',note);}else el(n,'p','nbv-muted','Няма допълнителни насоки за този комплект.');
    return {treeHost:panels.get('tree')};
  }
  const api={render,artworkEnabled:()=>artEnabled,setArtworkEnabled,tabTarget,normalizedSkills,skillCards,slotGlyph,slotArea,inventoryPlacements,reviewSteps,reviewActions,statRows,runeText,iconKey,imageType,importIcons,clearIcons,itemDisplay,slotRank};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NavigatorBuildView=api;
})(typeof window!=='undefined'?window:globalThis);
