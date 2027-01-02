/* Local-only PoB2 code/XML decoding and explicit preview/apply controls. */
(function(root){
  'use strict';
  const MAX_XML=8*1024*1024,MAX_INPUT=12*1024*1024;
  function checkXml(xml){
    if(typeof xml!=='string'||new TextEncoder().encode(xml).byteLength>MAX_XML||
       /<!\s*(DOCTYPE|ENTITY)\b/i.test(xml))throw Error('XML файлът е твърде голям или съдържа забранени декларации.');
    return xml;
  }
  async function decode(value,env=root){
    if(typeof value!=='string'||value.length>MAX_INPUT)throw Error('Входът е твърде голям.');
    const input=value.trim().replace(/^\uFEFF/,'');
    if(!input)throw Error('Постави PoB2 код или XML.');
    if(input.startsWith('<'))return checkXml(input);
    const code=input.replace(/\s/g,'');
    if(!/^[A-Za-z0-9_+/-]+={0,2}$/.test(code)||code.length%4===1)throw Error('Невалиден PoB2 код.');
    if(!env.DecompressionStream||!env.Blob||!env.atob)throw Error('Браузърът не поддържа разчитане на код. Използвай PoB2 XML.');
    try{
      const base=code.replace(/-/g,'+').replace(/_/g,'/');
      const raw=env.atob(base+'='.repeat((4-base.length%4)%4));
      const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));
      const reader=new env.Blob([bytes]).stream().pipeThrough(new env.DecompressionStream('deflate')).getReader();
      const decoder=new TextDecoder('utf-8',{fatal:true}),parts=[];let total=0;
      try{
        for(;;){
          const {done,value:chunk}=await reader.read();if(done)break;
          total+=chunk.byteLength;
          if(total>MAX_XML){await reader.cancel();throw Error('oversized');}
          parts.push(decoder.decode(chunk,{stream:true}));
        }
        parts.push(decoder.decode());
      }finally{reader.releaseLock();}
      return checkXml(parts.join('').replace(/^\uFEFF/,''));
    }catch{throw Error('Невалиден, непълен или твърде голям PoB2 код.');}
  }
  function bind({preview,apply}){
    const doc=root.document,open=doc.getElementById('pobOpen'),bar=doc.getElementById('pobUndoBar');
    const undoButton=doc.getElementById('pobUndo'),dismissUndo=doc.getElementById('pobDismissUndo');
    if(!open||!bar||!undoButton||!dismissUndo)return;
    function el(parent,tag,cls,label){
      const n=doc.createElement(tag);if(cls)n.className=cls;if(label!==undefined)n.textContent=label;parent.append(n);return n;
    }
    const dialog=el(doc.body,'dialog','pob-dialog');dialog.setAttribute('aria-labelledby','pobTitle');
    const title=el(dialog,'h2','','Внос на PoB2 билд');title.id='pobTitle';
    el(dialog,'p','','Постави PoB2 share code или XML. Прегледът остава в браузъра; няма вход в GGG.');
    const label=el(dialog,'label','','Код или XML');const input=el(label,'textarea','pob-input');
    input.rows=5;input.maxLength=MAX_INPUT;input.spellcheck=false;input.autocomplete='off';
    const file=el(dialog,'input','');file.type='file';file.accept='.xml,.txt,application/xml,text/plain';file.hidden=true;
    const actions=el(dialog,'div','pob-actions');
    const fileButton=el(actions,'button','site-action','Избери XML или TXT');fileButton.type='button';
    const check=el(actions,'button','site-action','Преглед');check.type='button';
    const status=el(dialog,'p','pob-status');status.setAttribute('role','status');
    const result=el(dialog,'div','pob-preview');result.hidden=true;
    const footer=el(dialog,'div','pob-actions');
    const cancel=el(footer,'button','site-action','Затвори');cancel.type='button';
    const commit=el(footer,'button','site-action primary','Зареди в текущия профил');commit.type='button';commit.disabled=true;
    let candidate=null,generation=0,undoAction=null;
    function invalidate(){
      generation++;candidate=null;commit.disabled=true;result.hidden=true;result.replaceChildren();status.textContent='';
      check.disabled=false;fileButton.disabled=false;
    }
    function refreshUndo(){
      if(undoAction&&!undoAction.valid()){undoAction=null;}
      bar.hidden=!undoAction;
    }
    open.addEventListener('click',()=>{invalidate();input.value='';file.value='';dialog.showModal();input.focus();});
    cancel.addEventListener('click',()=>dialog.close());
    dialog.addEventListener('close',()=>{invalidate();input.value='';file.value='';open.focus({preventScroll:true});});
    input.addEventListener('input',invalidate);
    fileButton.addEventListener('click',()=>file.click());
    file.addEventListener('change',async()=>{
      const f=file.files?.[0];file.value='';if(!f)return;
      invalidate();const ticket=generation;
      if(f.size>MAX_INPUT){status.textContent='Файлът е твърде голям.';return;}
      try{const value=await f.text();if(ticket!==generation||!dialog.open)return;input.value=value;status.textContent='Файлът е зареден. Натисни „Преглед“.';}
      catch{if(ticket===generation)status.textContent='Файлът не може да бъде прочетен.';}
    });
    check.addEventListener('click',async()=>{
      invalidate();const ticket=generation;check.disabled=true;status.textContent='Проверка на билда…';
      try{
        const xml=await decode(input.value,root);
        const data=await preview(xml);
        if(ticket!==generation||!dialog.open)return;
        candidate={xml,context:data.context};result.replaceChildren();
        el(result,'strong','',data.title||'PoB2 билд');
        el(result,'p','','Текущ профил: '+data.profileName+' · Групи умения: '+(data.skillGroups?.length||0)+' · Предмети: '+(data.gear?.length||0));
        el(result,'p','','Зареждането заменя само билда. Журналът и прогресът остават.');
        result.hidden=false;commit.disabled=false;status.textContent='Прегледът е готов.';
      }catch(e){if(ticket===generation)status.textContent=e.message||'Невалиден PoB2 билд.';}
      finally{if(ticket===generation)check.disabled=false;}
    });
    commit.addEventListener('click',()=>{
      if(!candidate)return;
      try{
        undoAction=apply(candidate.xml,candidate.context);refreshUndo();dialog.close();
      }catch(e){status.textContent=e.message||'Билдът не може да бъде зареден.';}
    });
    undoButton.addEventListener('click',()=>{
      const action=undoAction;undoAction=null;refreshUndo();
      if(action?.valid())action.undo();
    });
    dismissUndo.addEventListener('click',()=>{undoAction=null;refreshUndo();});
    refreshUndo();
    return {refreshUndo};
  }
  const api={MAX_XML,MAX_INPUT,checkXml,decode,bind};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NavigatorPoBImport=api;
})(typeof window!=='undefined'?window:globalThis);
