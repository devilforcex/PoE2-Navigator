"use strict";
(() => {
  const panel=$("syncPanel"), status=$("syncStatus"), select=$("syncProfiles");
  let cloudId=null, cloudVersion=0, cloudDocument=null, busy=false;
  async function rpc(action,input={}){
    const res=await fetch("/api/sync",{method:"POST",headers:{"Content-Type":"application/json"},
      credentials:"same-origin",cache:"no-store",body:JSON.stringify({action,...input})});
    if(!res.ok){
      const err=Error(res.status===401?"Влез със Steam.":res.status===409?"Конфликт. Зареди актуалния профил и сравни промените.":"Синхронизацията временно е недостъпна.");
      err.status=res.status;throw err;
    }
    return res.json();
  }
  async function act(fn){
    if(busy)return;
    busy=true;for(const x of panel.querySelectorAll("button"))x.disabled=true;
    try{await fn()}catch(err){status.textContent=err.message||"Неуспешна синхронизация."}
    finally{busy=false;for(const x of panel.querySelectorAll("button"))x.disabled=false;}
  }
  async function list(){
    const out=await rpc("list");
    select.replaceChildren();
    for(const p of out.profiles||[]){
      const option=document.createElement("option");option.value=p.id;
      option.textContent=p.name+" · v"+p.version;select.append(option);
    }
    status.textContent=select.length+" профила в облака.";
  }
  $("syncList").onclick=()=>act(list);
  const initialDocument=doc;
  function pristine(){
    return doc===initialDocument && !dirty && doc.name==="Нов герой" && !doc.build &&
      !doc.progress.active.length && !doc.progress.done.length && !doc.progress.altars &&
      !doc.progress.only_active && doc.progress.selected===catalog[0].id;
  }
  async function loadSelected(automatic=false){
    if(!select.value || (automatic && !pristine()))return;
    if(!automatic && !confirm("Да заредя ли облачния профил? Текущият преглед ще бъде заменен."))return;
    if(dirty&&!confirm("Има незапазени промени. Да продължа ли?"))return;
    const {profile}=await rpc("get",{id:select.value});
    // A user may have edited the page while an automatic read was in flight.
    if(automatic && !pristine())return;
    const next=profile.document,data=validate(next);
    doc=next;cloudDocument=doc;cloudId=profile.id;cloudVersion=profile.version;
    previous=null;dirty=false;$("query").value="";$("filter").selectedIndex=next.progress.only_active?1:0;
    buildView(data);render();status.textContent="Зареден облачен профил v"+cloudVersion+".";
  }
  $("syncLoad").onclick=()=>act(()=>loadSelected());
  document.addEventListener("navigator-session",event=>{
    const signedIn=Boolean(event.detail?.signedIn);
    panel.hidden=!signedIn;
    cloudId=null;cloudVersion=0;cloudDocument=null;
    select.replaceChildren();$("pairCode").textContent="";status.textContent="";
    if(signedIn)act(async()=>{
      await list();
      if(select.length===1 && pristine())await loadSelected(true);
    });
  });
  async function save(isNew){
    if(!confirm("Да запиша ли името, прогреса и внесения билд в личния облачен профил?"))return;
    if(!isNew && (!cloudId||cloudDocument!==doc)){
      status.textContent="Първо зареди облачния профил или избери „Нов облачен профил“.";return;
    }
    validate(doc);
    const id=isNew?crypto.randomUUID():cloudId,expectedVersion=isNew?0:cloudVersion;
    const {profile}=await rpc("put",{id,expectedVersion,document:doc});
    cloudId=profile.id;cloudVersion=profile.version;cloudDocument=doc;
    status.textContent="Записан облачен профил v"+cloudVersion+".";
  }
  $("syncSave").onclick=()=>act(()=>save(false));
  $("syncNew").onclick=()=>act(()=>save(true));
  $("syncPair").onclick=()=>act(async()=>{
    const r=await rpc("pair_create");$("pairCode").textContent=r.code;
    status.textContent="Кодът е еднократен и важи 10 минути. Въведи го само в Navigator.";
  });
  $("syncRevoke").onclick=()=>act(async()=>{
    if(!confirm("Да прекратя ли достъпа на всички свързани устройства?"))return;
    await rpc("revoke_devices");$("pairCode").textContent="";status.textContent="Достъпът на устройствата е прекратен.";
  });
})();
