/* Read-only previews of explicitly selected PoB sets. Presets live only in this tab. */
(function(root){
  'use strict';
  const keys=['activeSkillSet','activeItemSet','activeSpec'];
  const labels={activeSkillSet:'Умения',activeItemSet:'Екипировка',activeSpec:'Дърво'};
  const clean=s=>String(s??'').replace(/[\x00-\x1f\x7f]/g,'').trim().slice(0,80);
  function describe(xml){
    const result={};
    for(const [key,parentName,childName] of [
      ['activeSkillSet','Skills','SkillSet'],['activeItemSet','Items','ItemSet'],['activeSpec','Tree','Spec']]){
      const parent=xml.querySelector(':scope > '+parentName);
      const children=[...parent?.querySelectorAll(':scope > '+childName)||[]].slice(0,100);
      const ids=children.map((el,i)=>key==='activeSpec'?String(i+1):el.getAttribute('id')||'');
      const options=[];
      for(let i=0;i<children.length;i++){
        const id=ids[i];if(!/^[1-9]\d{0,4}$/.test(id)||ids.indexOf(id)!==ids.lastIndexOf(id))continue;
        const title=clean(children[i].getAttribute('title')||children[i].getAttribute('name'));
        options.push({value:id,label:title||labels[key]+' · '+id});
      }
      const raw=parent?.getAttribute(key)||'';
      const active=raw ? (options.some(x=>x.value===raw)?raw:'') : (children.length===1&&options.length===1?options[0].value:'');
      result[key]={options,active};
    }
    return result;
  }
  function select(choices,requested){
    const values={};let changed=false;
    for(const key of keys){
      const entry=choices[key]||{options:[],active:''},want=requested?.[key];
      values[key]=typeof want==='string'&&entry.options.some(o=>o.value===want)?want:entry.active;
      if(values[key]!==entry.active)changed=true;
    }
    return {values,changed};
  }
  let sessionXml=null,presets=[];
  function render(panel,xml,choices,selection,onSelect){
    if(xml!==sessionXml){sessionXml=xml;presets=[];}
    if(!keys.some(k=>choices[k]?.options.length>1||(!choices[k]?.active&&choices[k]?.options.length)))return;
    const d=panel.ownerDocument;
    function el(parent,tag,value){const n=d.createElement(tag);if(value!==undefined)n.textContent=value;parent.append(n);return n;}
    const box=d.createElement('section');box.className='nbvar';panel.prepend(box);
    el(box,'h3','Build variants · преглед');
    el(box,'p','Комбинирай само наличните PoB2 комплекти. Изгледът и именуваните варианти важат за тази сесия; оригиналният профил не се променя.');
    const controls=el(box,'div');controls.className='nbvar-controls';const inputs={};
    for(const key of keys){
      if(!choices[key]?.options.length)continue;
      const label=el(controls,'label',labels[key]+' '),s=el(label,'select');inputs[key]=s;
      if(!choices[key].active){const o=el(s,'option','Не е избрано');o.value='';}
      for(const option of choices[key].options){const o=el(s,'option',option.label);o.value=option.value;}
      s.value=selection.values[key]||'';
      s.addEventListener('change',()=>onSelect(Object.fromEntries(keys.map(k=>[k,inputs[k]?.value||selection.values[k]||'']))));
    }
    const row=el(box,'div');row.className='nbvar-controls';
    const preset=el(row,'select');preset.setAttribute('aria-label','Именуван вариант');
    function fill(){
      preset.replaceChildren();const blank=el(preset,'option','Избери вариант');blank.value='';
      presets.forEach((p,i)=>{const o=el(preset,'option',p.name);o.value=String(i);});
    }
    fill();preset.addEventListener('change',()=>{if(preset.value!=='')onSelect(presets[Number(preset.value)].values);});
    const name=el(row,'input');name.type='text';name.maxLength=40;name.placeholder='Име на вариант';name.setAttribute('aria-label','Име на вариант');
    const save=el(row,'button','Запази вариант');save.type='button';
    const reset=el(row,'button','Оригинален комплект');reset.type='button';reset.addEventListener('click',()=>onSelect(null));
    const remove=el(row,'button','Премахни избрания');remove.type='button';
    const status=el(box,'p','');status.setAttribute('role','status');
    save.addEventListener('click',()=>{
      const value=clean(name.value);
      if(!value||value.length>40||presets.some(p=>p.name.toLowerCase()===value.toLowerCase())||presets.length>=20){status.textContent='Въведи уникално име до 40 знака (до 20 варианта).';return;}
      presets.push({name:value,values:{...selection.values}});fill();preset.value=String(presets.length-1);name.value='';status.textContent='Вариантът е запазен за тази сесия.';
    });
    remove.addEventListener('click',()=>{if(preset.value==='')return;presets.splice(Number(preset.value),1);fill();status.textContent='Вариантът е премахнат.';});
    if(selection.changed)status.textContent='Преглед на друг комплект. Запазените показатели не се преизчисляват.';
  }
  const api={keys,describe,select,render,clean};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NavigatorBuildVariants=api;
})(typeof window!=='undefined'?window:globalThis);
