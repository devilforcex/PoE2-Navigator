/* Read-only presentation of user-imported PoB item text. Never calculate affixes. */
(function(root){
  'use strict';
  const rarityNames={NORMAL:'Обикновен',MAGIC:'Магически',RARE:'Рядък',UNIQUE:'Уникален',RELIC:'Реликва',QUEST:'Куестов'};
  const propertyNames={
    'Quality':'Качество','Armour':'Броня','Evasion':'Укриване','Energy Shield':'Енергиен щит',
    'Runic Ward':'Рунна защита','Spirit':'Дух','Physical Damage':'Физически щети',
    'Elemental Damage':'Стихийни щети','Chaos Damage':'Хаос щети',
    'Critical Hit Chance':'Шанс за критичен удар','Critical Hit Range':'Диапазон за критичен удар',
    'Attacks per Second':'Атаки в секунда','Weapon Range':'Обхват',
    'Block Chance':'Шанс за блок','Charm Slots':'Слотове за талисмани',
    'Item Level':'Ниво на предмета','Radius':'Радиус','Limited to':'Ограничение'
  };
  const requirementNames={'LevelReq':'Ниво','StrReq':'Сила','DexReq':'Ловкост','IntReq':'Интелект',
    'Level':'Ниво','Str':'Сила','Dex':'Ловкост','Int':'Интелект',
    'Strength':'Сила','Dexterity':'Ловкост','Intelligence':'Интелект'};
  const flagNames={implicit:'Вграден',rune:'Руна',enchant:'Подобрение',prefix:'Префикс',suffix:'Суфикс',
    crafted:'Изработен',fractured:'Фрактуриран',desecrated:'Осквернен',mutated:'Мутирал',
    custom:'Персонален',disabled:'Изключен',unscalable:'Без мащабиране'};
  const stateNames={'Corrupted':'Покварен','Twice Corrupted':'Двойно покварен','Mirrored':'Огледален',
    'Sanctified':'Осветен','Unidentified':'Неидентифициран'};
  const technical=/^(?:Unique ID|Base Type Id|League|Unreleased|Crafted|Prefix|Suffix|Version|Selected Version|Base Variant|Selected Variant(?: Group)?|Has Alt Variant(?: Two| Three| Four| Five)?|Selected Alt Variant(?: Two| Three| Four| Five)?|Allow Duplicate Variants|Catalyst|CatalystQuality|Cluster Jewel Skill|Cluster Jewel Node Count|Talisman Tier):/i;
  const text=v=>typeof v==='string'?v:'';
  function tagged(line){
    const flags=[],conditions=[];let rest=line,match;
    while((match=/^\{([^{}]{1,160})\}/.exec(rest))){
      const tag=match[1],key=tag.split(':',1)[0].toLowerCase();
      if(Object.hasOwn(flagNames,key)&&tag.toLowerCase()===key)flags.push(key);
      else if(['variant','version','group','base'].includes(key)&&tag.includes(':'))
        conditions.push(tag);
      else if(!['tags','range','corruptedrange'].includes(key))break;
      rest=rest.slice(match[0].length);
    }
    return {text:rest.trim(),flags:[...new Set(flags)],conditions};
  }
  function socketInfo(lines,runes){
    const rows=lines.filter(x=>/^Sockets:/i.test(x));
    const types=rows.length===1?rows[0].slice(rows[0].indexOf(':')+1).trim().split(/\s+/):[];
    const validTypes=types.length>0&&types.length<=12&&types.every(t=>/^[SJ]$/.test(t));
    const validRunes=Array.isArray(runes)&&runes.length>0&&runes.length<=12&&
      runes.every(r=>typeof r==='string'&&r.length>0&&r.length<=120);
    if(validRunes&&(!rows.length||(validTypes&&types.every(t=>t==='S')&&types.length===runes.length)))
      return {state:'known',slots:runes.map(r=>({type:'S',name:r==='None'?'':r}))};
    if(validTypes)return {state:'unknown',slots:types.map(type=>({type,name:null}))};
    if(rows.length||Array.isArray(runes))return {state:'unknown',slots:[]};
    return {state:'missing',slots:[]};
  }
  function parseItem(raw,runes){
    const original=text(raw),lines=original.slice(0,65536).split(/\r?\n/).map(x=>x.trim())
      .filter(x=>x&&x!=='--------');
    let i=0,rarity='',itemClass='';
    if(/^Item Class:/i.test(lines[i]||''))itemClass=lines[i++].replace(/^Item Class:\s*/i,'');
    if(/^Rarity:/i.test(lines[i]||'')){
      const r=lines[i++].replace(/^Rarity:\s*/i,'').toUpperCase();
      if(Object.hasOwn(rarityNames,r))rarity=r;
    }
    const name=lines[i++]||'';
    const candidate=lines[i]||'';
    const looksLikeBase=candidate&&!/[{}:]/.test(candidate)&&!/^[-+\d]/.test(candidate)&&
      !/^(?:Adds|Grants|Gain|Cannot|Can|You|Your|Enemies|Minions|Socketed|Increased|Reduced|More|Less|Unaffected|Unaffected|Requires)\b/i.test(candidate)&&
      !Object.hasOwn(stateNames,candidate);
    const base=looksLikeBase&&(!rarity||['RARE','UNIQUE','RELIC','QUEST'].includes(rarity))?lines[i++]:'';
    const properties=[],requirements=[],flags=[],other=[];
    const modifiers={implicit:[],rune:[],enchant:[],explicit:[],other:[]};
    let phase='properties',implicitCount=null;
    for(;i<lines.length;i++){
      const line=lines[i];
      if(/^Sockets:|^Rune:/i.test(line)||technical.test(line))continue;
      if(Object.hasOwn(stateNames,line)){flags.push(stateNames[line]);continue;}
      const count=/^Implicits:\s*(\d{1,3})$/i.exec(line);
      if(count){implicitCount=Number(count[1]);phase='mods';continue;}
      if(/^Requirements:$/i.test(line)){phase='requirements';continue;}
      const pair=/^([A-Za-z][A-Za-z ]*):\s*(.+)$/.exec(line);
      if(pair&&Object.hasOwn(requirementNames,pair[1])){
        requirements.push({label:requirementNames[pair[1]],value:pair[2]});continue;
      }
      if(pair&&Object.hasOwn(propertyNames,pair[1])){
        properties.push({label:propertyNames[pair[1]],value:pair[2]});continue;
      }
      const parsed=tagged(line);
      if(!parsed.text)continue;
      if(phase==='mods'||parsed.flags.length||parsed.conditions.length){
        const f=parsed.flags;
        const kind=f.includes('rune')?'rune':f.includes('enchant')?'enchant':f.includes('implicit')?'implicit':
          f.some(k=>['prefix','suffix','crafted','fractured','desecrated','mutated'].includes(k))?'explicit':'other';
        modifiers[kind].push({text:parsed.text,flags:f.map(k=>flagNames[k]),conditions:parsed.conditions});
      }else other.push(line);
    }
    return {name,base,rarity,rarityLabel:rarityNames[rarity]||'',itemClass,properties,requirements,
      modifiers,flags,other,implicitCount,sockets:socketInfo(lines,runes),original,
      truncated:original.length>65536};
  }
  const api={parseItem,tagged,socketInfo};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NavigatorItemDetail=api;
})(typeof window!=='undefined'?window:globalThis);
