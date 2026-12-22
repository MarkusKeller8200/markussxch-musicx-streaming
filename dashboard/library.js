"use strict";
(()=>{
 const el=id=>document.getElementById(id);
 const fmt=n=>n.toLocaleString("de-CH");
 const compare=new Intl.Collator("de-CH",{numeric:true,sensitivity:"base"}).compare;
 const player=el("trackaudio");
 player.volume=.12;
 let all=[], matches=[], page=0, loaded=false;
 const size=30;
 const controls=["search","genre","key","minbpm","maxbpm"];
 const normal=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 function end(){
  player.pause();player.removeAttribute("src");player.load();el("preview").hidden=true;
 }
 function preview(track){
  if(active)stop();
  el("preview").hidden=false;
  el("previewtitle").textContent=track.artist+" · "+track.title;
  el("previewstatus").textContent="Nur lokal · keine Ausstrahlung";
  player.src="/api/audio/"+track.id;
  player.play().catch(err=>{
   if(err.name!=="AbortError")el("previewstatus").textContent="Datei nicht verfügbar · Katalog neu einlesen";
  });
  el("preview").scrollIntoView({block:"nearest"});
 }
 function cell(tag,cls,text){
  const node=document.createElement(tag);
  node.className=cls;node.textContent=text;node.title=text;return node;
 }
 function render(){
  const last=Math.max(1,Math.ceil(matches.length/size));
  page=Math.min(page,last-1);
  el("page").textContent=String(page+1)+" / "+last;
  el("previous").disabled=page===0;
  el("forward").disabled=page+1>=last;
  el("results").textContent=fmt(matches.length)+" Treffer";
  const list=el("songs");list.replaceChildren();
  if(!matches.length)list.append(cell("p","caption",all.length?"Keine passenden Titel. Filter anpassen oder zurücksetzen.":"Noch kein Katalog. Import mit python music_library.py und dem MP3-Ordner starten."));
  for(const t of matches.slice(page*size,(page+1)*size)){
   const row=document.createElement("article");row.className="song";
   const cover=new Image();cover.loading="lazy";cover.alt="";
   cover.onerror=()=>{cover.onerror=null;cover.src="/symbol.jpg"};
   cover.src=t.cover?"/api/cover/"+t.id:"/symbol.jpg";
   const label=document.createElement("div");
   label.append(cell("b","",t.title),cell("div","caption",[t.artist,t.album].filter(Boolean).join(" · ")));
   const btn=cell("button","listen","");btn.innerHTML=icon("play");
   btn.title="Vorhören: "+t.title;btn.setAttribute("aria-label",btn.title);
   btn.onclick=()=>preview(t);
   row.append(cover,label,cell("div","genre",t.genre||"—"),cell("div","bpm",t.bpm?fmt(t.bpm)+" BPM":"—"),cell("div","key",t.key||"—"),cell("div","year",t.year||"—"),btn);
   list.append(row);
  }
 }
 function filter(){
  const [query,genre,key,min,max]=controls.map(id=>el(id).value.trim());
  const terms=normal(query).split(/\s+/);
  const order=el("order").value;
  matches=all.filter(t=>(!genre||genre===t.genre)&&(!key||key===t.key)&&
    (!min||t.bpm>=Number(min))&&(!max||(t.bpm&&t.bpm<=Number(max)))&&terms.every(term=>t.index.includes(term)));
  matches.sort((a,b)=>(order==="year"?compare(b.year,a.year):compare(a[order]??"",b[order]??""))||compare(a.title,b.title));
  page=0;render();
 }
 async function reload(){
  el("refresh").disabled=true;
  try{
   const res=await fetch("/api/library");
   if(!res.ok)throw new Error();
   const data=await res.json();
   all=data.tracks;loaded=true;
   let bytes=0;
   for(const t of all){
    bytes+=t.size;
    t.index=normal([t.title,t.artist,t.album,t.year,t.genre,t.key,t.bpm].join(" "));
   }
   for(const k of ["genre","key"]){
    const select=el(k), value=select.value;
    select.options.length=1;
    const opts=[...new Set(all.map(t=>t[k]).filter(Boolean))].sort(compare);
    for(const v of opts)select.add(new Option(v,v));
    if(opts.includes(value))select.value=value;
   }
   el("totals").textContent=fmt(all.length)+" Titel · "+fmt(Math.round(bytes/1e7)/100)+" GB";
   el("coverage").textContent=fmt(all.filter(t=>t.cover).length)+" Cover · "+(el("genre").options.length-1)+" Genres · "+data.skipped+" übersprungen";
   filter();
  }catch{
   el("coverage").textContent="Katalog nicht erreichbar. Dashboard mit python dashboard.py neu starten.";
  }finally{el("refresh").disabled=false}
 }
 function route(){
  const visible=location.hash==="#library";
  document.body.classList.toggle("library",visible);
  el("library").hidden=!visible;
  el("heading").textContent=visible?"Musikbibliothek":({"#studio":"Live Studio","#plan":"Sendeplan","#queue":"Warteschlange","#week":"Wochenplan","#sets":"DJ-Sets"}[location.hash]||"Dashboard");
  if(visible){if(active)stop();if(!loaded)reload();window.scrollTo(0,0)}
  else{end();if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView()}
 }
 controls.concat("order").forEach(id=>el(id).oninput=filter);
 el("clear").onclick=()=>{controls.forEach(id=>el(id).value="");filter()};
 el("refresh").onclick=reload;
 el("endpreview").onclick=end;
 for(const [id,step] of [["previous",-1],["forward",1]])el(id).onclick=()=>{
  page+=step;render();el("results").scrollIntoView({block:"center"});
 };
 window.addEventListener("hashchange",route);
 route();
})();
