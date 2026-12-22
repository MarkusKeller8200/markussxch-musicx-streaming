"use strict";
(()=>{
 const el=id=>document.getElementById(id);
 const fmt=n=>n.toLocaleString("de-CH");
 const compare=new Intl.Collator("de-CH",{numeric:true,sensitivity:"base"}).compare;
 const player=el("trackaudio");
 player.volume=.5;
 let all=[], matches=[], page=0, loaded=false;
 const size=30;
 let selection=[],busy=false,available=false;
 const corrections={title:"Titel eintragen",artist:"Interpret eintragen",bpm:"BPM prüfen (65–200)",
  key:"Tonart ergänzen oder korrigieren",beatgrid:"Beatgrid prüfen und einbetten",outro:"Outro-Cue setzen und einbetten"};
 const labels={red:"Stammdaten prüfen",yellow:"Auto-DJ eingeschränkt",green:"Auto-DJ-Basisdaten vollständig"};
 function quality(t){
  if(t.check){
   const box=document.createElement("details"),q=t.check;
   box.className="quality";box.dataset.grade=q.grade;
   box.append(cell("summary","",(t.imported?"Import · ":"")+labels[q.grade]));
   const hints=q.missing.map(k=>corrections[k]).filter(Boolean);
   box.append(cell("p","",[q.grid?"Beatgrid aus "+q.grid:"Kein lesbares Beatgrid",q.cues+" Cues",
    "Bestätigte Takt-Eins noch nicht auslesbar"].join(" · ")));
   if(hints.length)box.append(cell("p","","TagStudio · "+hints.join(" · ")));
   return box;
  }
  const button=cell("button","quality","ID3 prüfen");
  button.disabled=!available;
  button.onclick=async()=>{
   button.disabled=true;button.textContent="Prüfe …";
   try{
    const response=await fetch("/api/library/"+t.id+"/quality",{signal:AbortSignal.timeout(20000)});
    if(!response.ok)throw Error();
    t.check=await response.json();
    const report=quality(t);report.open=true;button.replaceWith(report);
   }catch{button.disabled=false;button.textContent="Nicht lesbar · erneut prüfen"}
  };
  return button;
 }
 function selectFiles(files){
  if(busy||!available)return;
  selection=Array.from(files);
  el("importReport").replaceChildren();
  el("sendMP3").hidden=!selection.length;
  el("importStatus").textContent=selection.length?selection.length+" ausgewählt · "+selection.slice(0,3).map(f=>f.name).join(", ")+(selection.length>3?" …":""):"";
 }
 const drop=el("dropMP3");
 el("pickMP3").onclick=()=>el("importFiles").click();
 el("importFiles").onchange=e=>{selectFiles(e.target.files);e.target.value=""};
 drop.ondragover=e=>{e.preventDefault();if(available&&!busy)drop.classList.add("dragging")};
 drop.ondragleave=()=>drop.classList.remove("dragging");
 drop.ondrop=e=>{e.preventDefault();drop.classList.remove("dragging");selectFiles(e.dataTransfer.files)};
 async function upload(file){
  if(!/\.mp3$/i.test(file.name))throw Error("Nur MP3-Dateien");
  if(!file.size||file.size>64*1024*1024)throw Error("Datei leer oder grösser als 64 MiB");
  const response=await fetch("/api/imports",{method:"POST",body:file,signal:AbortSignal.timeout(90000),
   headers:{"Content-Type":"audio/mpeg","X-MusiCX":"import"}});
  if(!response.ok)throw Error(({409:"Bereits vorhanden · identische Datei",422:"ID3v2 oder MP3-Audio nicht lesbar",
   429:"Anderer Import läuft",503:"Speicher oder Originaldatei nicht erreichbar"})[response.status]||"Import fehlgeschlagen");
  return response.json();
 }
 el("sendMP3").onclick=async()=>{
  if(busy||!selection.length)return;
  busy=true;
  const progress=el("importProgress"),status=el("importStatus");
  el("sendMP3").hidden=true;el("pickMP3").disabled=el("refresh").disabled=true;
  progress.hidden=false;progress.value=0;progress.max=selection.length;
  let saved=0;
  for(const file of selection){
   status.textContent="Prüfe "+(progress.value+1)+" von "+selection.length+" · "+file.name;
   const line=cell("div","",file.name+" · ");
   try{
    const t=await upload(file);
    saved++;line.append("Importiert",quality(t));
   }catch(err){
    line.dataset.grade="red";
    line.append(err.name==="Error"?err.message:"Verbindung unterbrochen · Katalog prüfen");
   }
   el("importReport").append(line);progress.value++;
  }
  status.textContent=saved+" von "+selection.length+" importiert";
  selection=[];progress.hidden=true;
  if(saved){
   controls.forEach(id=>el(id).value="");el("onlyImports").checked=true;
   await reload();
  }
  busy=false;el("pickMP3").disabled=!available;el("refresh").disabled=false;
 };
 const controls=["search","genre","key","minbpm","maxbpm"];
 const normal=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 function end(){
  player.pause();player.removeAttribute("src");player.load();el("preview").hidden=true;
 }
 function preview(track){
  if(active)stop();
  if(audition)stopMix();
  el("preview").hidden=false;
  el("previewtitle").textContent=(track.artist||"Interpret fehlt")+" · "+(track.title||"Titel fehlt");
  el("previewstatus").textContent="Nur lokal · keine Ausstrahlung";
  player.src="/api/audio/"+track.id;
  player.volume=.5;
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
   label.append(cell("b","",t.title||"Titel fehlt"),cell("div","caption",[t.artist,t.album].filter(Boolean).join(" · ")),quality(t));
   const btn=cell("button","listen","");btn.innerHTML=icon("play");
   btn.title="Vorhören: "+(t.title||"Titel fehlt");btn.setAttribute("aria-label",btn.title);
   btn.onclick=()=>preview(t);
   row.append(cover,label,cell("div","genre",t.genre||"—"),cell("div","bpm",t.bpm?fmt(t.bpm)+" BPM":"—"),cell("div","key",t.key||"—"),cell("div","year",t.year||"—"),btn);
   list.append(row);
  }
 }
 function filter(){
  const [query,genre,key,min,max]=controls.map(id=>el(id).value.trim());
  const terms=normal(query).split(/\s+/);
  const order=el("order").value;
  matches=all.filter(t=>(!el("onlyImports").checked||t.imported)&&(!genre||genre===t.genre)&&(!key||key===t.key)&&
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
   const inbox=await fetch("/api/imports").catch(()=>null);
   available=!!inbox?.ok;
   const imports=available?await inbox.json():{tracks:[],skipped:0};
   if(!available){
    el("importStatus").textContent="MP3-Import nicht verfügbar. Bei älteren Diensten ist ein Dashboard-Neustart nötig.";
    el("onlyImports").checked=false;
   }
   el("onlyImports").disabled=!available;
   el("pickMP3").disabled=busy||!available;
   el("importCount").textContent="("+imports.tracks.length+")";
   all=[...imports.tracks,...data.tracks];loaded=true;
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
   el("libraryTotals").textContent=fmt(all.length)+" Titel · "+fmt(Math.round(bytes/1e7)/100)+" GB";
   data.skipped+=imports.skipped;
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
  if(visible){if(!loaded)reload()}
  else end();
 }
 controls.concat("order").forEach(id=>el(id).oninput=filter);
 el("onlyImports").onchange=filter;
 el("clear").onclick=()=>{controls.forEach(id=>el(id).value="");el("onlyImports").checked=false;filter()};
 el("refresh").onclick=reload;
 el("endpreview").onclick=end;
 for(const [id,step] of [["previous",-1],["forward",1]])el(id).onclick=()=>{
  page+=step;render();el("results").scrollIntoView({block:"center"});
 };
 window.addEventListener("hashchange",route);
 route();
})();
