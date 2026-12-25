"use strict";
(()=>{
 const el=id=>document.getElementById(id);
 const fmt=n=>n.toLocaleString("de-CH");
 const compare=new Intl.Collator("de-CH",{numeric:true,sensitivity:"base"}).compare;
 const player=el("trackaudio");
 player.volume=.5;
 let all=[], matches=[], page=0, loaded=false;
 const size=30;
 const picked=new Set();
 const visibleTracks=()=>matches.slice(page*size,(page+1)*size);
 function updatePicked(){
  el("setCount").textContent=picked.size?picked.size+" / 500 · in Auswahlreihenfolge":"Titel für ein DJ-Set auswählen";
  el("clearSetSelection").disabled=el("appendSet").disabled=!picked.size;
  el("selectPage").disabled=picked.size>=500||!visibleTracks().some(t=>!t.imported&&!picked.has(t.id));
 }
 el("selectPage").onclick=()=>{
  for(const t of visibleTracks())if(!t.imported&&picked.size<500)picked.add(t.id);
  render();
 };
 el("clearSetSelection").onclick=()=>{picked.clear();render()};
 el("appendSet").onclick=()=>{
  if(!picked.size)return;
  if(!window.appendLibraryTracks){el("setCount").textContent="Bitte Dashboard neu laden";return}
  window.appendLibraryTracks([...picked],()=>{picked.clear();render()});
 };
 let selection=[],busy=false,available=false;
 const corrections={title:"Titel eintragen",artist:"Interpret eintragen",bpm:"BPM prüfen (65–200)",
  key:"Tonart ergänzen oder korrigieren",beatgrid:"Beatgrid prüfen und einbetten",outro:"Outro-Cue setzen und einbetten"};
 const labels={red:"Stammdaten prüfen",yellow:"Auto-DJ eingeschränkt",green:"Auto-DJ-Basisdaten vollständig",error:"Lesefehler"};
 corrections.unreadable="Dateizugriff, ID3v2 und MP3-Audio prüfen";
 corrections.changed="Katalog nach Dateiänderung neu einlesen";
 let grade="all",checking=false,stopRequested=false;
 const gradeButtons=el("qualityGrades").querySelectorAll("button");
 const needsWork=t=>t.check&&t.check.grade!=="green";
 function csvCell(value){
  let s=String(value??"").replace(/[\r\n\t]/g," ");
  if(/^\s*[=+@-]/.test(s))s="'"+s;
  return '"'+s.replaceAll('"','""')+'"';
 }
 function correctionCsv(tracks){
  const rows=[["MusiCX-ID","Quelle","Interpret","Titel","BPM","Tonart","Status","Felder","Korrekturen"]];
  for(const t of tracks.filter(needsWork)){
   const q=t.check;
   rows.push([t.id,t.imported?"Import":"Katalog",t.artist,t.title,t.bpm,t.key,labels[q.grade],
    q.missing.join(", "),q.missing.map(k=>corrections[k]).join(" · ")]);
  }
  return "\uFEFF"+rows.map(row=>row.map(csvCell).join(";")).join("\r\n")+"\r\n";
 }
 el("exportIssues").onclick=()=>{
  const link=document.createElement("a");
  const url=URL.createObjectURL(new Blob([correctionCsv(matches)],{type:"text/csv;charset=utf-8"}));
  link.href=url;link.download="MusiCX-TagStudio-Korrekturen.csv";link.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
 };
 const audioState=t=>t.analysis?.audioCheck?.status||"pending";
 const audioIssue=t=>["warning","unreadable"].includes(audioState(t));
 function qualitySelection(rows){
  const audio=el("audioFilter").value;
  if(audio)rows=rows.filter(t=>audio==="issues"?audioIssue(t):audioState(t)===audio);
  const field=el("qualityField").value;
  const filtered=field?rows.filter(t=>t.check?.missing.includes(field)):rows;
  const counts={all:filtered.length,pending:0,green:0,yellow:0,red:0,error:0};
  for(const t of filtered)counts[t.check?.grade||"pending"]++;
  for(const button of gradeButtons){
   const key=button.dataset.grade;
   button.querySelector("b").textContent=fmt(counts[key]);
   button.setAttribute("aria-pressed",String(key===grade));
  }
  el("qualityCoverage").textContent=fmt(counts.all-counts.pending-counts.error)+" von "+fmt(counts.all)+" geprüft";
  return grade==="all"?filtered:filtered.filter(t=>(t.check?.grade||"pending")===grade);
 }
 function qualityActions(){
  const count=matches.filter(needsWork).length;
  el("exportIssues").disabled=checking||!count;
  el("exportIssues").textContent="TagStudio · CSV ("+fmt(count)+")";
  const pending=matches.filter(t=>!t.imported&&(!t.check||t.check.grade==="error")).length;
  el("checkSelection").textContent="Offene prüfen ("+fmt(pending)+")";
  el("checkSelection").disabled=!available||checking||busy||!pending;
  const open=matches.filter(t=>audioState(t)==="pending").length;
  el("analyseSelection").textContent="Audio prüfen ("+fmt(open)+")";
  el("analyseSelection").disabled=!available||checking||busy||!open;
  el("analysisCount").textContent=available?"Audioanalyse · "+fmt(matches.length-open)+" von "+fmt(matches.length)+
   " Treffern · "+fmt(matches.filter(audioIssue).length)+" auffällig · bis 30 Min. pro Titel":
   "Audioprüfung nicht verfügbar · Dashboard-Dienst beim nächsten regulären Start aktualisieren.";
  el("audioFilter").disabled=!available;
 }
 function resetQuality(){
  grade="all";el("qualityField").value="";el("audioFilter").value="";
 }
 for(const button of gradeButtons)button.onclick=()=>{grade=button.dataset.grade;filter()};
 el("qualityField").onchange=()=>{grade="all";filter()};
 el("audioFilter").onchange=()=>filter();
 el("stopChecks").onclick=()=>{
  stopRequested=true;el("stopChecks").disabled=true;
  el("qualityStatus").textContent="Aktueller Durchgang wird abgeschlossen …";
 };
 async function analyse(t){
  const url="/api/library/analyse/"+(t.imported?"import/":"catalog/")+t.id;
  const res=await fetch(url,{method:"POST",headers:{"X-MusiCX":"analyse"},signal:AbortSignal.timeout(60000)});
  if(res.status===422)return null;
  if(!res.ok)throw Error();
  const result=await res.json();
  if(!result.audioCheck)throw Error("dashboard-update");
  return result;
 }
 el("checkSelection").onclick=()=>runChecks(false);
 el("analyseSelection").onclick=()=>runChecks(true);
 async function runChecks(audio,rows=matches){
  if(checking||busy||!available)return;
  const queue=rows.filter(t=>audio?audioState(t)==="pending":!t.imported&&(!t.check||t.check.grade==="error"));
  if(!queue.length)return;
  checking=true;stopRequested=false;
  const progress=el("qualityProgress"),status=el("qualityStatus");
  progress.max=queue.length;progress.value=0;progress.hidden=false;
  progress.setAttribute("aria-label",audio?"Fortschritt der Audioanalyse":"Fortschritt der ID3-Prüfung");
  el("stopChecks").hidden=false;el("stopChecks").disabled=false;
  el("refresh").disabled=el("sendMP3").disabled=el("pickMP3").disabled=true;
  qualityActions();render();
  let done=0,failed=0,flagged=0;
  const totals=()=>fmt(done)+" von "+fmt(queue.length)+" bearbeitet"+(audio?" · "+flagged+" auffällig":"")+" · "+failed+" Fehler";
  const operation=audio?"Audioanalyse":"ID3-Prüfung";
  status.textContent=operation+" · "+fmt(queue.length)+" Titel der aktuellen Auswahl …";
  try{
   while(done<queue.length&&!stopRequested){
    const group=queue.slice(done,done+(audio?1:8));
    if(audio){
     const t=group[0];
     t.analysis=await analyse(t);
     t.audioError=!t.analysis;
     if(!t.analysis)failed++;
     if(audioIssue(t))flagged++;
     if(rows.length===1)t.audioOpen=true;
    }else{
     const res=await fetch("/api/library/quality?ids="+group.map(t=>t.id).join(","),{signal:AbortSignal.timeout(60000)});
     if(!res.ok)throw Error();
     const checks=await res.json();
     for(const t of group){
      if(!checks[t.id])throw Error();
      t.check=checks[t.id];if(t.check.grade==="error")failed++;
     }
    }
    done+=group.length;progress.value=done;
    status.textContent=operation+" · "+totals();
    if(done<queue.length&&!stopRequested)await new Promise(resolve=>setTimeout(resolve,audio?500:100));
   }
   status.textContent=(done===queue.length?"Abgeschlossen":"Gestoppt")+" · "+totals();
  }catch(err){
   status.textContent=err.message==="dashboard-update"?"Audioprüfung nach dem nächsten Dashboard-Neustart verfügbar.":
    operation+" unterbrochen · "+fmt(done)+" bearbeitet. Offene Titel erneut prüfen.";
  }finally{
   checking=false;progress.hidden=true;el("stopChecks").hidden=true;
   el("refresh").disabled=el("sendMP3").disabled=el("pickMP3").disabled=false;
   filter(!audio);
  }
 }
 function audioQuality(t){
  const a=t.analysis;
  if(!a?.audioCheck){
   const button=cell("button","quality audioCheck",t.audioError?"Audio prüfen · erneut versuchen":a?"Audioprüfung nachholen":"Audio prüfen");
   button.disabled=checking||!available;
   button.onclick=()=>runChecks(true,[t]);
   return button;
  }
  const stamp=sec=>sec==null?"unklar":Math.floor(sec/60)+":"+String(Math.floor(sec%60)).padStart(2,"0")+"."+String(Math.round(sec*1000)%1000).padStart(3,"0");
  const box=document.createElement("details"),grid=a.grid;
  box.className="quality audioEstimate";box.open=!!t.audioOpen;
  box.ontoggle=()=>{t.audioOpen=box.open};
  if(audioIssue(t)){
   const check=a.audioCheck,unreadable=check.status==="unreadable";
   const summary=cell("summary","",unreadable?"Audio · nicht lesbar":"Audio · Warnung");
   summary.dataset.grade=unreadable?"red":"yellow";box.append(summary);
   const reasons={header:"MP3-Frame ohne gültigen Header",decoder:"Fehler beim Decodieren",
    duration:"Laufzeit weicht um "+(check.deltaMs/1000).toFixed(2)+" s ab",
    silent:"Kein Audiosignal",signal:"Signal für die Analyse nicht ausreichend",
    unreadable:"Keine Audiodaten decodiert"};
   box.append(cell("p","",check.issues.map(key=>reasons[key]).join(" · ")));
   box.append(cell("p","","Originaldatei prüfen · keine automatische Sperre"));
   return box;
  }
  box.append(cell("summary","","Audio ohne Befund · "+(a.audioCheck.decodedMs<30000?"zu kurz für Beat-Analyse":
   grid?(grid.stable?"Beatgrid geschätzt":"Beatphase weicht ab"):"Beat unsicher")));
  if(a.audioCheck.decodedMs<30000){
   box.append(cell("p","","Beat-Analyse ab 30 Sekunden"));
   return box;
  }
  box.append(cell("p","","Intro "+stamp(a.intro)+" · Outro "+stamp(a.outro)+" · "+(a.bpm?fmt(a.bpm)+" BPM ("+(a.tempoSource==="id3"?"ID3":"geschätzt")+")":"Tempo unklar")));
  if(grid)box.append(cell("p","","Beatphase Anfang / Ende "+fmt(Math.round(grid.first*1000))+" / "+fmt(Math.round(grid.last*1000))+" ms · Differenz "+fmt(grid.driftMs)+" ms"));
  box.append(cell("p","",a.downbeat?
   "Takt-Eins geschätzt · "+(a.downbeat.method==="bass"?"Bassakzente":"Abschnittswechsel")+
   " · Rasterbeginn "+stamp(a.downbeat.first)+" · unbestätigt":
   "Aus dem Audiosignal geschätzt · Takt-Eins unklar"));
  if(a.phrase)box.append(cell("p","","Phrase geschätzt · "+a.phrase.bars+" Takte · Rasterbeginn "+stamp(a.phrase.first)));
  return box;
 }
 function quality(t){
  if(t.check){
   const box=document.createElement("details"),q=t.check;
   box.className="quality";box.dataset.grade=q.grade;
   box.append(cell("summary","",(t.imported?"Import · ":"")+labels[q.grade]));
   const hints=q.missing.map(k=>corrections[k]).filter(Boolean);
   if(q.grade!=="error")box.append(cell("p","",[q.grid?"Beatgrid aus "+q.grid:"Kein lesbares Beatgrid",q.cues+" Cues",
    "Bestätigte Takt-Eins noch nicht auslesbar"].join(" · ")));
   if(hints.length)box.append(cell("p","",(q.grade==="error"?"":"TagStudio · ")+hints.join(" · ")));
   if(t.expanded)box.open=true;
   box.ontoggle=()=>{t.expanded=box.open};
   return box;
  }
  const button=cell("button","quality","ID3 prüfen");
  button.disabled=!available||checking;
  button.onclick=async()=>{
   button.disabled=true;button.textContent="Prüfe …";
   try{
    const response=await fetch("/api/library/"+t.id+"/quality",{signal:AbortSignal.timeout(20000)});
    if(!response.ok)throw Error();
    t.check=await response.json();
    t.expanded=true;filter(false);
   }catch{button.disabled=false;button.textContent="Nicht lesbar · erneut prüfen"}
  };
  return button;
 }
 function selectFiles(files){
  if(busy||checking||!available)return;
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
  const zip=/\.zip$/i.test(file.name);
  if(!zip&&!/\.mp3$/i.test(file.name))throw Error("Nur MP3 oder ZIP");
  if(!file.size||file.size>64*1024*1024)throw Error("Datei leer oder grösser als 64 MiB");
  const response=await fetch("/api/imports",{method:"POST",body:file,signal:AbortSignal.timeout(90000),
   headers:{"Content-Type":zip?"application/zip":"audio/mpeg","X-MusiCX":"import"}});
  if(!response.ok)throw Error(({401:"Bitte erneut anmelden",403:"Keine Berechtigung für den Import",409:"Bereits vorhanden · identische Datei",422:zip?"ZIP beschädigt, geschützt, zu gross oder ohne MP3":"ID3v2 oder MP3-Audio nicht lesbar",
   429:"Anderer Import läuft",503:"Speicher oder Originaldatei nicht erreichbar"})[response.status]||"Import fehlgeschlagen");
  return response.json();
 }
 el("sendMP3").onclick=async()=>{
  if(busy||checking||!selection.length)return;
  busy=true;qualityActions();
  const progress=el("importProgress"),status=el("importStatus");
  el("sendMP3").hidden=true;el("pickMP3").disabled=el("refresh").disabled=true;
  progress.hidden=false;progress.value=0;progress.max=selection.length;
  let saved=0;
  for(const file of selection){
   status.textContent="Prüfe "+(progress.value+1)+" von "+selection.length+" · "+file.name;
   const line=cell("div","",file.name+" · ");
   try{
    const result=await upload(file);
    if(result.results){
     for(const item of result.results){
      const detail=cell("div","",item.name+" · ");
      if(item.track){saved++;detail.append("Importiert",quality(item.track))}
      else detail.append(item.error);
      line.append(detail);
     }
     if(result.skipped)line.append(result.skipped+" weitere Dateien übersprungen");
    }else{
    const t=result;
    saved++;line.append("Importiert",quality(t));
    status.textContent="Audioanalyse · "+file.name;
    try{
     t.analysis=await analyse(t);
     line.append(t.analysis?audioQuality(t):"Audioanalyse nicht möglich");
    }catch{line.append("Audioanalyse ausstehend · in der Bibliothek nachholen")}
    }
   }catch(err){
    line.dataset.grade="red";
    line.append(err.name==="Error"?err.message:"Verbindung unterbrochen · Katalog prüfen");
   }
   el("importReport").append(line);progress.value++;
  }
  status.textContent=saved+" Titel importiert · "+selection.length+" Dateien geprüft";
  selection=[];progress.hidden=true;
  if(saved){
   controls.forEach(id=>el(id).value="");resetQuality();el("onlyImports").checked=true;
   await reload();
  }
  busy=false;el("pickMP3").disabled=!available;el("refresh").disabled=false;qualityActions();
 };
 const controls=["search","genre","key","minbpm","maxbpm"];
 const normal=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
 let lyricRequest=0;
 function clearLyrics(){
  lyricRequest++;
  player.ontimeupdate=player.onseeked=null;
  el("trackLyrics").hidden=true;
  el("lyricText").replaceChildren();
 }
 async function loadLyrics(track){
  clearLyrics();
  const request=lyricRequest,box=el("trackLyrics"),body=el("lyricText");
  try{
   const res=await fetch("/api/lyrics/"+track.id,{signal:AbortSignal.timeout(5000)});
   if(!res.ok)return;
   const data=await res.json();
   if(request!==lyricRequest)return;
   if(data.lines?.length){
    const parts=data.lines.map(([,text])=>cell("span","",text));
    body.replaceChildren(...parts);
    let activeIndex=-1;
    player.ontimeupdate=player.onseeked=()=>{
     const ms=player.currentTime*1000;
     let lo=0,hi=parts.length;
     while(lo<hi){
      const mid=(lo+hi)>>1;
      if(data.lines[mid][0]<=ms)lo=mid+1;else hi=mid;
     }
     if(lo-1===activeIndex)return;
     parts[activeIndex]?.removeAttribute("aria-current");
     activeIndex=lo-1;
     const part=parts[activeIndex];
     if(!part)return;
     part.setAttribute("aria-current","true");
     if(box.open)body.scrollTop+=part.getBoundingClientRect().top-body.getBoundingClientRect().top-body.clientHeight/3;
    };
    player.ontimeupdate();
   }else if(data.text)body.textContent=data.text;
   else return;
   box.hidden=false;
  }catch{ /* Missing lyrics must never interrupt playback. */ }
 }
 function end(){
  clearLyrics();
  player.pause();player.removeAttribute("src");player.load();el("preview").hidden=true;
 }
 function preview(track){
  if(active)stop();
  if(audition)stopMix();
  el("preview").hidden=false;
  el("previewtitle").textContent=(track.artist||"Interpret fehlt")+" · "+(track.title||"Titel fehlt");
  el("previewstatus").textContent="Nur lokal · keine Ausstrahlung";
  player.src="/api/audio/"+track.id;
  loadLyrics(track);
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
  updatePicked();
  const order=new Map([...picked].map((id,i)=>[id,i+1]));
  for(const t of visibleTracks()){
   const row=document.createElement("article");row.className="song";
   const cover=new Image();cover.loading="lazy";cover.alt="";
   cover.onerror=()=>{cover.onerror=null;cover.src="/symbol.jpg"};
   cover.src=t.cover?"/api/cover/"+t.id:"/symbol.jpg";
   const label=document.createElement("div");
   label.append(cell("b","",t.title||"Titel fehlt"),cell("div","caption",[t.artist,t.album].filter(Boolean).join(" · ")),quality(t),audioQuality(t));
   if(t.analysis?.audioCheck?.coverWarning){
    const notice=cell("span","quality","Cover prüfen");
    notice.dataset.grade="yellow";label.append(notice);
   }
   if(!t.imported){
    const selected=order.has(t.id);
    row.dataset.picked=String(selected);
    const pick=cell("button","setPick",selected?"✓ "+order.get(t.id)+" · DJ-Set":"+ DJ-Set");
    pick.setAttribute("aria-pressed",String(selected));
    pick.setAttribute("aria-label","Für DJ-Set auswählen · "+t.artist+" – "+t.title);
    pick.disabled=!selected&&picked.size>=500;
    pick.onclick=()=>{
     if(selected)picked.delete(t.id);else picked.add(t.id);
     render();
     el("songs").querySelectorAll?.(".setPick")[visibleTracks().filter(x=>!x.imported).indexOf(t)]?.focus({preventScroll:true});
    };
    label.append(pick);
   }
   const btn=cell("button","listen","");btn.innerHTML=icon("play");
   btn.title="Vorhören: "+(t.title||"Titel fehlt");btn.setAttribute("aria-label",btn.title);
   btn.onclick=()=>preview(t);
   row.append(cover,label,cell("div","genre",t.genre||"—"),cell("div","bpm",t.bpm?fmt(t.bpm)+" BPM":"—"),cell("div","key",t.key||"—"),cell("div","year",t.year||"—"),btn);
   list.append(row);
  }
 }
 function filter(resetPage=true){
  const [query,genre,key,min,max]=controls.map(id=>el(id).value.trim());
  const terms=normal(query).split(/\s+/);
  const order=el("order").value;
  matches=all.filter(t=>(!el("onlyImports").checked||t.imported)&&(!genre||genre===t.genre)&&(!key||key===t.key)&&
    (!min||t.bpm>=Number(min))&&(!max||(t.bpm&&t.bpm<=Number(max)))&&terms.every(term=>t.index.includes(term)));
  matches=qualitySelection(matches);
  matches.sort((a,b)=>(order==="year"?compare(b.year,a.year):compare(a[order]??"",b[order]??""))||compare(a.title,b.title));
  if(resetPage)page=0;
  qualityActions();render();
 }
 async function reload(){
  el("refresh").disabled=true;
  try{
   const res=await fetch("/api/library?quality=1");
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
   el("coverage").textContent=fmt(all.filter(t=>t.cover).length)+" Cover · "+(el("genre").options.length-1)+" Genres · "+data.skipped+" übersprungen"+(imports.analysisUnavailable?" · Analyse-Speicher nicht lesbar":"");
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
 el("clear").onclick=()=>{controls.forEach(id=>el(id).value="");resetQuality();el("onlyImports").checked=false;filter()};
 el("refresh").onclick=reload;
 el("endpreview").onclick=end;
 for(const [id,step] of [["previous",-1],["forward",1]])el(id).onclick=()=>{
  page+=step;render();el("results").scrollIntoView({block:"center"});
 };
 window.addEventListener("hashchange",route);
 route();
})();
