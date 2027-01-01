"use strict";
function marketRows(doc){
 const end=doc?.next_change_id;
 if(!Number.isSafeInteger(end)||end<3600||end>253402300799||end%3600||
    !Array.isArray(doc.markets)||doc.markets.length>50000)throw Error();
 const valid=s=>typeof s==="string"&&s.trim()&&s.length<=256;
 return doc.markets.map(m=>{
  if(!valid(m?.league)||!Array.isArray(m.market_pair)||m.market_pair.length!==2||
     !m.market_pair.every(valid))throw Error();
  const [a,b]=m.market_pair, x=m.volume_traded?.[a], y=m.volume_traded?.[b];
  if(a===b||![x,y].every(n=>Number.isSafeInteger(n)&&n>=0))throw Error();
  return {end,league:m.league,a,b,x,y};
 });
}
function marketView(){
 const files=$("hours"),league=$("league"),filter=$("pair"),out=$("markets"),info=$("marketInfo");
 let rows=[],generation=0;
 const fmt=new Intl.NumberFormat("bg-BG",{maximumSignificantDigits:6});
 function draw(){
  const terms=filter.value.toLowerCase().trim().split(/\s+/);
  const hits=rows.filter(r=>r.league===league.value&&terms.every(t=>(r.a+" "+r.b).toLowerCase().includes(t)));
  out.replaceChildren();
  info.textContent=rows.length?"Съвпадения · "+hits.length+(hits.length>100?" · показани първите 100":""):"Няма заредени сделки.";
  for(const r of hits.slice(0,100)){
   const card=add(out,"article",""), names=[r.a,r.b].map(n=>n.split("/").pop()||n);
   add(card,"small","До "+new Date(r.end*1000).toISOString().slice(0,16).replace("T"," ")+" UTC");
   add(card,"h3",names.join(" / "));
   add(card,"b",r.x&&r.y?"1 "+names[0]+" ≈ "+fmt.format(r.y/r.x)+" "+names[1]:"Недостатъчен обем");
   add(card,"p","Обем · "+r.x.toLocaleString("bg-BG")+" / "+r.y.toLocaleString("bg-BG"));
   const details=add(card,"details","");
   add(details,"summary","Идентификатори");
   add(details,"p",r.a+" · "+r.b);
  }
 }
 files.onchange=async()=>{
  const selected=Array.from(files.files);
  if(!selected.length)return;
  const ticket=++generation;
  files.value="";
  info.textContent="Проверка на отчетите…";
  try{
   if(selected.length>24||selected.reduce((sum,f)=>sum+f.size,0)>32*1024*1024)throw Error();
   const next=[],hours=new Set();
   for(const file of selected){
    const doc=JSON.parse(await file.text());
    if(ticket!==generation)return;
    const entries=marketRows(doc);
    if(hours.has(doc.next_change_id)||next.length+entries.length>100000)throw Error();
    hours.add(doc.next_change_id);
    next.push(...entries);
   }
   const leagues=[...new Set(next.map(r=>r.league))].sort();
   if(leagues.length>500)throw Error();
   rows=next.sort((a,b)=>b.end-a.end);
   league.replaceChildren();
   for(const name of leagues)add(league,"option",name).value=name;
   filter.value="";draw();
  }catch{
   if(ticket===generation)info.textContent="Неуспешен импорт. Провери формата, размера и повторени часове. Предишните данни са запазени.";
  }
 };
 league.onchange=filter.oninput=draw;
 $("clearMarkets").onclick=()=>{generation++;rows=[];league.replaceChildren();filter.value="";draw()};
}
marketView();
