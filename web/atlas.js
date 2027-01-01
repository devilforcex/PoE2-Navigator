"use strict";
const $=id=>document.getElementById(id), ids=new Set(catalog.map(q=>q.id));
let doc={format:"poe2-navigator-profile",version:1,name:"Нов герой",build:null,progress:{active:[],done:[],selected:catalog[0].id,only_active:false,altars:0}}, previous, dirty=false;
const state=q=>doc.progress.done.includes(q.id)?2:doc.progress.active.includes(q.id)?1:3;
const labels=["","Активен","Завършен","Неизвестен"];
function add(parent,tag,text){const el=document.createElement(tag);el.textContent=text;parent.append(el);return el}
function click(parent,text,fn){const b=add(parent,"button",text);b.onclick=fn;return b}
function edit(fn){previous=structuredClone(doc.progress);fn(doc.progress);dirty=true;render()}
$("act").onchange=()=>{
 const rows=catalog.filter(q=>q.act===Number($("act").value));
 $("query").value="";$("filter").selectedIndex=0;
 edit(p=>p.selected=(rows.find(q=>p.active.includes(q.id))||rows.find(q=>!p.done.includes(q.id))||rows[0]).id);
};
function list(){
 const root=$("list");root.replaceChildren();
 const term=$("query").value.toLowerCase().trim(),filter=$("filter").selectedIndex;
 for(const q of catalog){
  if(q.act!==Number($("act").value))continue;
  if((filter&&state(q)!==filter)||!(q.title+" "+q.area+" "+q.bg).toLowerCase().includes(term))continue;
  const b=click(root,q.title,()=>edit(p=>p.selected=q.id));
  b.classList.toggle("on",q.id===doc.progress.selected);
  add(b,"span",q.area+" · "+labels[state(q)]);
 }
 if(!root.childElementCount)add(root,"p","Няма съвпадения. Промени филтъра или търсенето.");
}
function render(){
 const p=doc.progress,d=$("detail");
 $("name").textContent=doc.name;
 const act=catalog.find(q=>q.id===p.selected).act;
 $("act").value=act;
 const rows=catalog.filter(q=>q.act===act),done=rows.filter(q=>p.done.includes(q.id)).length;
 $("subtitle").textContent=(doc.build?"PoB2 · ":"")+rows.filter(q=>p.active.includes(q.id)).length+" активни"+(act===1?" · "+p.altars+"/3 олтара във Freythorn":"");
 $("bar").max=rows.length;$("bar").value=done;
 $("total").textContent=done+" от "+rows.length+" завършени записа";
 list();d.replaceChildren();
 const settings=add(d,"label","");
 const activeOnly=add(settings,"input","");activeOnly.type="checkbox";activeOnly.checked=p.only_active;
 settings.append(" F7 в Navigator · само активни");
 activeOnly.onchange=()=>edit(x=>x.only_active=activeOnly.checked);
 add(d,"hr","");
 const q=catalog.find(v=>v.id===p.selected);
 if(!$("list").querySelector("button.on")){
  add(d,"p","Избери задача от списъка или промени филтъра.");
  if(previous)click(d,"Отмени последната промяна",()=>{doc.progress=previous;previous=null;render()});
  $("save").textContent=dirty?"Запази JSON *":"Запази JSON";
  return;
 }
 add(d,"small",q.area+" · "+labels[state(q)]);add(d,"h2",q.title);add(d,"p",q.bg);
 if(q.manual_targets)for(const [name,note] of Object.entries(q.manual_targets)){
  add(d,"b",name);add(d,"p",note.bg);
 }
 if(q.boss){add(d,"b",q.boss.name);add(d,"p",q.boss.bg)}
 if(q.id==="altars"){const r=add(d,"div","Олтари");r.className="row";for(let n=0;n<=3;n++)click(r,(p.altars===n?"✓ ":"")+n,()=>edit(x=>x.altars=n))}
 add(d,"hr","");const r=add(d,"div","");r.className="row";
 for(const i of [1,2,3])click(r,labels[i],()=>edit(x=>{
  for(const key of ["done","active"])x[key]=x[key].filter(id=>id!==q.id);
  if(i<3)x[i===1?"active":"done"].push(q.id);
 })).disabled=i===state(q);
 if(previous)click(d,"Отмени последната промяна",()=>{doc.progress=previous;previous=null;render()});
 $("save").textContent=dirty?"Запази JSON *":"Запази JSON";
}
function savedStats(meta){
 const result=new Map(),keys=["Life","Mana","SpiritUnreserved","EnergyShield","Armour","Evasion","Str","Dex","Int","HitChance","FireResist","ColdResist","LightningResist","ChaosResist"];
 for(const row of meta.querySelectorAll(":scope > PlayerStat")){
  const key=row.getAttribute("stat"),raw=row.getAttribute("value")||"";
  if(!keys.includes(key))continue;
  const value=Number(raw);
  if(!/^-?\d{1,10}(?:\.\d{1,12})?$/.test(raw)||(result.has(key)&&result.get(key)!==value))result.set(key,null);
  else result.set(key,value);
 }
 return keys.filter(k=>result.get(k)!=null).map(k=>[k,result.get(k)]);
}
function passiveTree(spec){
 const raw=spec?.getAttribute("nodes");
 if(raw==null||raw.length>65536)return null;
 const ids=raw.trim()?raw.split(",").map(x=>x.trim()):[];
 const nodes=new Set(ids.map(Number));
 if(nodes.size!==ids.length||ids.some(x=>!/^\d{1,10}$/.test(x)))return null;
 return {nodes,version:spec.getAttribute("treeVersion"),specialised:[...spec.children].some(el=>el.tagName.startsWith("WeaponSet"))};
}
function routeOptions(tree){
 if(!tree||tree.specialised||!["0_4","0_5","1_0"].includes(tree.version))return [];
 const options=[];
 for(const {anchor,steps,name,bg} of ranger.routes){
  if(!tree.nodes.has(anchor))continue;
  const i=steps.findIndex(([id])=>!tree.nodes.has(id));
  if(i<0||steps.slice(i).some(([id])=>tree.nodes.has(id)))continue;
  const [id,bonus]=steps[i];
  options.push(bg+" · "+name+" · остават "+(steps.length-i)+". Провери #"+id+" · "+bonus);
 }
 return options;
}
function route(tree){
 if(!tree||!["0_4","0_5","1_0"].includes(tree.version))return "Липсва проверена версия на дървото за Precision Salvo.";
 if(tree.specialised)return "Провери пътя до Precision Salvo за всеки оръжеен комплект в PoB2.";
 const path=[63888,9275,5704,62166,19337],next=path.findIndex(n=>!tree.nodes.has(n));
 if(next===-1)return "Precision Salvo е взет в избраното дърво.";
 if(next===0||path.slice(next).some(n=>tree.nodes.has(n)))return "Няма потвърден последователен път до Precision Salvo.";
 const label=next===4?"Precision Salvo · +8% Projectile Speed, +6% Attack Speed, +12% Accuracy Rating":"Accuracy and Attack Speed · +2% Attack Speed, +5% Accuracy Rating";
 return "Оставащи възли до Precision Salvo · "+(path.length-next)+". Провери "+label+" (#"+path[next]+").";
}
function sockets(text){
 const lines=text.split("\n").map(line=>line.trim());
 const slots=lines.filter(line=>line.startsWith("Sockets:"));
 const runes=lines.filter(line=>line.startsWith("Rune:")).map(line=>line.slice(5).trim());
 if(!slots.length&&!runes.length)return null;
 if(slots.length!==1||!runes.length||runes.length>12||runes.some(name=>!name||name.length>120))return [];
 const types=slots[0].slice(8).trim().split(/\s+/);
 return types.length===runes.length&&types.every(type=>type==="S")?runes:[];
}
function parseBuild(xml){
 if(typeof xml!=="string"||xml.length>8388608||/<!DOCTYPE|<!ENTITY/i.test(xml))throw Error();
 const root=new DOMParser().parseFromString(xml,"application/xml").documentElement;
 const meta=root.querySelector(":scope > Build");
 if(root.tagName!=="PathOfBuilding2"||!meta)throw Error();
 const get=(el,key)=>el?.getAttribute(key)||"";
 const active=(tag,set,key)=>{
  const parent=root.querySelector(":scope > "+tag),sets=[...parent?.querySelectorAll(":scope > "+set)||[]];
  const id=get(parent,key),matches=id?sets.filter(el=>get(el,"id")===id):sets;
  return matches.length===1?matches[0]:null;
 };
 const skills=active("Skills","SkillSet","activeSkillSet"),items=active("Items","ItemSet","activeItemSet");
 const tree=root.querySelector(":scope > Tree"),idx=get(tree,"activeSpec");
 const spec=/^[1-9]\d{0,4}$/.test(idx)?tree.querySelectorAll(":scope > Spec")[Number(idx)-1]:null;
 const passive=passiveTree(spec),stats=savedStats(meta);
 const groups=[],gear=[],names=new Map(),links=[],notes=[];
 const enabled=el=>!["false","0"].includes(get(el,"enabled").toLowerCase());
 for(const skill of skills?.querySelectorAll("Skill")||[]){
  if(!enabled(skill)||["true","1"].includes(get(skill,"removed").toLowerCase()))continue;
  const gems=[...skill.querySelectorAll("Gem")].filter(g=>enabled(g)&&get(g,"nameSpec").trim());
  if(!gems.length)continue;
  links.push(gems.map(g=>get(g,"nameSpec").trim()));
  if(links.length>20)break;
  groups.push(gems.map(g=>get(g,"nameSpec").trim()+(/^[1-9]\d?$/.test(get(g,"level"))?" · "+get(g,"level"):"")).join(" + "));
 }
 if(links.length>20)notes.push("Показани са само първите 20 групи. Провери пълния комплект в PoB2.");
 else if(get(meta,"className").toLowerCase()==="ranger"&&links.some(group=>group.includes("Lightning Arrow"))){
  notes.push(route(passive),...routeOptions(passive));
  const level=Number(get(meta,"level"));
  if(Number.isInteger(level)&&level>0&&level<=100)notes.push(level<=15?"Провери първо нивото и поддръжките на Lightning Arrow.":"Провери Lightning Rod за босове и сравни лъка си в Navigator.");
  for(const [skill,supports] of Object.entries(reference)){
   const matches=links.filter(group=>group.includes(skill));
   if(!matches.length&&skill==="Lightning Rod")notes.push("Lightning Rod липсва в избрания комплект. Провери дали можеш да го добавиш за босове.");
   for(const group of matches){
    const missing=supports.filter(name=>!group.includes(name));
    if(missing.length)notes.push(skill+" · сравни с "+missing.join(" / "));
   }
  }
  notes.push("Сравнението е по имена. Провери сокетите и изискванията преди смяна.");
 }
 const duplicates=new Set(),occupied=new Map();
 for(const item of root.querySelectorAll(":scope > Items > Item, :scope > Items > ItemSet > Item")){
  if(item.parentElement.tagName==="ItemSet"&&item.parentElement!==items)continue;
  if(!get(item,"id"))continue;
  if(names.has(get(item,"id")))duplicates.add(get(item,"id"));
  names.set(get(item,"id"),item.textContent.trim().replace(/^Rarity:.*\n/,"").trim());
 }
 for(const slot of items?.querySelectorAll("Slot")||[]){
  const id=get(slot,"itemId"),text=names.get(id),label=get(slot,"name");
  if(!text)continue;
  if(occupied.has(label)){occupied.get(label)[2]=[];continue}
  const entry=[label,text,duplicates.has(id)?[]:sockets(text)];
  occupied.set(label,entry);gear.push(entry);
 }
 const available=gear.filter(([slot,,runes])=>["Helmet","Boots","Body Armour","Gloves"].includes(slot)&&runes?.includes("None")).map(entry=>entry[0]);
 const elements=stats.filter(([key])=>["FireResist","ColdResist","LightningResist"].includes(key));
 if(elements.length===3){
  const min=Math.min(...elements.map(pair=>pair[1])),weak=elements.filter(pair=>pair[1]===min);
  if(weak.length<3)notes.push("Най-ниска стихийна устойчивост · "+weak.map(pair=>pair[0]).join(" / ")+" ("+min+"%). Провери този бонус при смяна на броня и прегледай свободните сокети.");
  if(weak.length<3&&available.length){
   const options={FireResist:"Lesser Desert Rune",ColdResist:"Lesser Glacial Rune",LightningResist:"Lesser Storm Rune"};
   notes.push("Свободен сокет · "+available.join(", ")+". Провери "+weak.map(pair=>options[pair[0]]).join(" / ")+" за най-ниската устойчивост. Потвърди бонуса и изискванията в играта.");
  }
 }
 return {title:[get(meta,"className"),get(meta,"ascendClassName"),get(meta,"level")].filter(Boolean).join(" · "),nodes:passive?.nodes.size??"—",groups,gear,notes,stats};
}
function buildView(data){
 const panel=$("build");panel.replaceChildren();const a=add(panel,"article","");
 if(!data){add(a,"h2","Няма импортиран билд");add(a,"p","Импортирай профил с PoB2 от Navigator. В раздел „Помощ“ ще намериш стъпките.");return}
 add(a,"h2",data.title||"PoB2");add(a,"p","Пасивни възли в избраното дърво · "+data.nodes);
 if(data.stats.length){
  add(a,"b","Запазени показатели в PoB2");
  const grid=add(a,"div","");grid.style.cssText="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0";
  for(const [key,value] of data.stats){
   const card=add(grid,"div","");card.style.cssText="background:#1b3031;border-radius:8px;padding:14px";
   add(card,"span",key);add(card,"strong",value+(/Resist$|HitChance/.test(key)?"%":""));
  }
 }
 if(data.notes.length){add(a,"b","Препоръки по избрания комплект");for(const note of data.notes)add(a,"p",note);add(a,"hr","")}
 add(a,"b","Активни групи умения");for(const group of data.groups)add(a,"p",group);
 if(!data.groups.length)add(a,"p","Липсват данни за уменията.");
 add(a,"hr","");add(a,"b","Екипировка и сокети");
 for(const [slot,text,runes] of data.gear){
  const details=add(a,"details","");
  add(details,"summary",slot+" · "+text.split("\n")[0]);
  add(details,"p",text).style.whiteSpace="pre-wrap";
  if(runes){
   const used=runes.filter(name=>name!=="None");
   add(a,"span",runes.length? (runes.length-used.length)+"/"+runes.length+" свободни сокета"+(used.length?" · "+used.join(", "):""):"Неясна заетост на сокетите");
  }
 }
 if(!data.gear.length)add(a,"p","Липсват данни за екипировката.");
}
function validate(obj){
 const p=obj.progress;
 if(obj.format!=="poe2-navigator-profile"||obj.version!==1||typeof obj.name!=="string"||!obj.name.trim()||obj.name.length>64||/[\x00-\x1f\x7f]/.test(obj.name)||!ids.has(p.selected)||!Number.isInteger(p.altars)||p.altars<0||p.altars>3||typeof p.only_active!=="boolean")throw Error();
 if(!Array.isArray(p.active)||!Array.isArray(p.done))throw Error();
 const all=[...p.active,...p.done];if(all.some(id=>!ids.has(id))||new Set(all).size!==all.length)throw Error();
 return obj.build==null?null:parseBuild(obj.build.xml);
}
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
 const file=e.target.files[0];if(!file)return;e.target.value="";
 try{
  if(file.size>16777216)throw Error();
  const next=JSON.parse(await file.text()),data=validate(next);
  if(dirty&&!confirm("Да заменя ли незапазените промени?"))return;
  doc=next;previous=null;dirty=false;$("query").value="";$("filter").selectedIndex=next.progress.only_active?1:0;
  $("msg").textContent="";buildView(data);render();
 }catch{$("msg").textContent="Провери файла. Нужен е валиден JSON профил от Navigator до 16 MB."}
};
function exportProfile(){
 const text=JSON.stringify(doc);
 if(new Blob([text]).size>16777216){
  $("msg").textContent="Профилът надхвърля 16 MB. Намали размера на билда преди експорт.";
  return null;
 }
 return text;
}
$("inspect").onclick=()=>{
 const text=exportProfile();if(!text)return;
 $("json").value=text;$("export").showModal();
};
$("select").onclick=()=>$("json").select();
$("export").onclose=()=>{$("json").value=""};
$("save").onclick=()=>{
 const text=exportProfile();if(!text)return;
 const link=document.createElement("a");link.href=URL.createObjectURL(new Blob([text],{type:"application/json"}));
 link.download="navigator-profile.json";link.click();setTimeout(()=>URL.revokeObjectURL(link.href),10000);dirty=false;render();
};
$("query").oninput=render;$("filter").onchange=render;
const tabs={journal:"quests",hero:"build",exchange:"market",faq:"help"};
for(const id in tabs)$(id).onclick=()=>{for(const key in tabs){$(key).classList.toggle("on",key===id);$(tabs[key]).hidden=key!==id}};
window.addEventListener("beforeunload",e=>{if(dirty){e.preventDefault();e.returnValue=true}});
buildView(null);render();
