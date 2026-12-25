(()=>{
 document.getElementById("system").dataset.telemetry="1";
 const el=id=>document.getElementById("mt"+id);
 const date=t=>new Date(t*1000).toLocaleString("de-CH",{day:"2-digit",month:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"});
 const size=x=>x==null?"–":x>1e9?(x/1e9).toFixed(2)+" GB":x>1e6?(x/1e6).toFixed(1)+" MB":Math.ceil(x/1000)+" kB";
 const rate=x=>x==null?"–":x.toLocaleString("de-CH")+" kbit/s";
 function line(id,label,value,color){
  const row=document.createElement("div"),key=document.createElement("span"),v=document.createElement("strong");
  row.className="mtRow";key.textContent=label;v.textContent=value;
  if(color)v.className=color;
  row.append(key,v);el(id).append(row);
 }
 function gauge(label,used,total,desc){
  line("Host",label,desc);
  const meter=document.createElement("progress");meter.max=100;
  meter.setAttribute("aria-label",label);
  if(used!=null&&total)meter.value=100*used/total;
  else meter.hidden=true;
  el("Host").append(meter);
 }
 function chart(series,end){
  const canvas=el("Traffic"),w=canvas.clientWidth,h=150,d=devicePixelRatio||1;
  canvas.width=w*d;canvas.height=h*d;
  const c=canvas.getContext("2d");c.scale(d,d);
  const span=Number(el("Period").value)*3600,start=end-span;
  const top=Math.max(1,...series.flatMap(r=>[r[1],r[2]]).filter(Number.isFinite));
  c.fillStyle="#9cafc5";c.font="11px system-ui";
  for(let i=0;i<=4;i++){
   const y=12+32*i;c.fillText(Math.round(top*(1-i/4)),0,y+4);
   c.fillStyle="#354459";c.fillRect(46,y,w-46,1);c.fillStyle="#9cafc5";
  }
  for(const col of [1,2]){
   c.strokeStyle=col===1?"#52e5c5":"#b59aff";c.lineWidth=1.8;c.beginPath();
   let last=0;
   for(const r of series){
    if(r[col]==null){last=0;continue}
    const x=46+(w-47)*(r[0]-start)/span,y=140-128*r[col]/top;
    if(r[0]-last>90)c.moveTo(x,y);else c.lineTo(x,y);
    last=r[0];
   }
   c.stroke();
  }
  el("Axis").textContent=date(start)+" – "+date(end)+" · kbit/s";
 }
 const localKey="musicx.traffic.preview";
 const volume=n=>n==null?"–":n===0?"0 MB":n<1e6?(n/1000).toFixed(1)+" kB":n<1e9?(n/1e6).toFixed(2)+" MB":(n/1e9).toLocaleString("de-CH",{maximumFractionDigits:3})+" GB";
 function estimate(series,start){
  const totals={down:0,up:0,seconds:0,start,first:null};
  for(let i=1;i<series.length;i++){
   const [t,rx,tx]=series[i],dt=t-series[i-1][0];
   if(t<=start||dt>90||dt<=0||rx==null||tx==null)continue;
   const sec=Math.min(dt,t-start);
   totals.first??=t-sec;totals.seconds+=sec;
   totals.down+=rx*125*sec;totals.up+=tx*125*sec;
  }
  return totals;
 }
 function preview(data,hours){
  const now=new Date(),month=new Date(now.getFullYear(),now.getMonth(),1);
  let settings={limitGB:0,mode:"both",source:"icecast"};
  try{settings=JSON.parse(localStorage.getItem(localKey))||settings}catch{}
  return {settings,legacy:true,month:estimate(data.series,month.getTime()/1000),
   period:estimate(data.series,Math.floor(Date.now()/1000)-hours*3600),
   label:month.getFullYear()+"-"+String(month.getMonth()+1).padStart(2,"0")};
 }
 function allowance(month,settings){
  const used=settings.mode==="up"?month.up:settings.mode==="down"?month.down:month.up+month.down;
  const cap=settings.limitGB*1e9;
  return {used,cap,remaining:cap-used,percent:cap?100*used/cap:null};
 }
 function budget(data){
  const {settings,month,period,label,legacy}=data.traffic;
  const src=settings.source==="host"?"Server · "+(data.latest?.nic||"keine Schnittstelle"):"Icecast";
  const {used,cap,remaining,percent}=allowance(month,settings);
  const mode={both:"Upload + Download",up:"Upload",down:"Download"}[settings.mode];
  const partial=!month.seconds||month.seconds<Math.floor(Date.now()/1000)-month.start-90;
  const bar=el("Bar");
  el("Summary").replaceChildren();el("Month").textContent=label.split("-").reverse().join(".")+" · "+src;
  const pair=x=>x.seconds?"↑ "+volume(x.up)+" Upload · ↓ "+volume(x.down)+" Download":"Keine Messwerte";
  line("Summary",el("Period").selectedOptions[0].textContent,pair(period));
  line("Summary","Kalendermonat",pair(month));
  const total=data.traffic.total;
  if(total)line("Summary","Total seit "+date(total.first),pair(total));
  bar.hidden=!cap||!month.seconds;
  if(month.seconds){
   let text=volume(used);
   if(cap){
    const pct=percent>0&&percent<.1?"< 0.1":percent.toFixed(1);
    text+=" von "+volume(cap)+" · "+pct+" % · "+(partial?"≈ ":"")+volume(Math.abs(remaining))+(remaining<0?" über Limit":" frei");
    bar.value=Math.min(100,percent);bar.className=percent>=100?"over":percent>=80?"warn":"";
   }else text+=" · Kein Limit gesetzt";
   line("Summary","Angerechnet · "+mode,text);
  }
  const notes=[];
  if(legacy)notes.push("Vorschau aus maximal 7 Tagen. Dashboard-Dienst neu starten für dauerhafte Monatswerte und Systemdaten.");
  if(partial&&month.first)notes.push("Unvollständig · erfasst ab "+date(month.first)+". Fehlende Daten können den Rest zu hoch erscheinen lassen.");
  if(settings.source==="icecast")notes.push("Nur Containerverkehr, inklusive interner Zugriffe.");
  else notes.push("Netzwerkschnittstelle des Hosts. Die Provider-Abrechnung kann abweichen.");
  el("Note").textContent=notes.join(" ");
 }
 let localOnly=false;
 function admin(data){
  const {settings,legacy}=data.traffic;
  localOnly=!!legacy;
  el("Limit").value=settings.limitGB;
  el("Mode").value=settings.mode;
  el("Source").value=settings.source;
  el("Source").querySelector('[value="host"]').disabled=!data.latest?.nic&&settings.source!=="host";
  el("Save").disabled=false;
  el("Feedback").textContent=legacy?"Vorschau · Einstellungen gelten nur in diesem Browser. Nach dem Dashboard-Neustart erneut speichern.":data.latest?.nic?"Server-Schnittstelle · "+data.latest.nic:"Linux-Netzwerkschnittstelle nicht verfügbar.";
  if(!legacy){
   try{
    const draft=JSON.parse(localStorage.getItem(localKey));
    if(draft&&!settings.limitGB){
     el("Limit").value=draft.limitGB;el("Mode").value=draft.mode;
     if(draft.source==="icecast"||(draft.source==="host"&&data.latest?.nic))el("Source").value=draft.source;
     else if(draft.source==="host"){
      el("Feedback").textContent="Gespeicherte Netzwerkquelle fehlt. Bitte Messquelle neu wählen.";
      el("Source").value="";
      return;
     }
     el("Feedback").textContent="Lokale Vorschau geladen. Zum Übernehmen auf dem Server speichern.";
    }
   }catch{}
  }
 }
 el("Form").onsubmit=async event=>{
  event.preventDefault();
  const settings={limitGB:el("Limit").valueAsNumber,mode:el("Mode").value,source:el("Source").value};
  if(!Number.isFinite(settings.limitGB)||settings.limitGB<0||settings.limitGB>100000000||
     !["up","down","both"].includes(settings.mode)||!["icecast","host"].includes(settings.source)){
   el("Feedback").textContent="Bitte Monatslimit, Zählrichtung und Messquelle prüfen.";
   return;
  }
  el("Save").disabled=true;
  try{
   if(localOnly)localStorage.setItem(localKey,JSON.stringify(settings));
   else{
    const res=await fetch("/api/traffic",{method:"POST",headers:{"Content-Type":"application/json","X-MusiCX":"traffic"},body:JSON.stringify(settings)});
    if(!res.ok)throw Error();
    try{localStorage.removeItem(localKey)}catch{}
   }
   el("Feedback").textContent=localOnly?"Im Browser gespeichert · nach Neustart im Admin-Bereich bestätigen.":"Auf dem Dashboard-Server gespeichert.";
  }catch{el("Feedback").textContent="Speichern fehlgeschlagen. Eingabe und Dienst prüfen."}
  finally{el("Save").disabled=false}
 };
 function machine(sys){
  const box=el("Specs");
  box.replaceChildren();
  if(!sys){
   box.textContent="Älterer Dashboard-Dienst. Systemdaten fehlen. ";
   const link=document.createElement("a");
   link.href="#admin";
   link.textContent="Dashboard-Neustart prüfen";
   link.onclick=()=>{focusServices=true};
   box.append(link);
   return;
  }
  line("Specs","Betriebssystem",sys.os);
  line("Specs","Architektur",sys.arch||"Nicht gemeldet");
  line("Specs","Physische CPU-Kerne",sys.cores??"Nicht gemeldet");
  line("Specs","Logische Prozessoren",sys.logical??"Nicht gemeldet");
 }
 function resources(r){
  gauge("CPU-Last",r.cpu,100,r.cpu==null?"–":r.cpu+" %");
  const ram=n=>(n/1073741824).toFixed(1)+" GiB";
  const summary=(used,total,free,format)=>used==null||!total?"–":
   format(used)+" belegt · "+format(total)+" gesamt · "+(free==null?"Verfügbarkeit unbekannt":format(free)+" verfügbar");
  gauge("Arbeitsspeicher",r.ram,r.memory,summary(r.ram,r.memory,r.memory-r.ram,ram));
  gauge("Anwendungslaufwerk",r.disk,r.capacity,summary(r.disk,r.capacity,r.diskFree,size));
  const st=r.storage||{};
  line("Disk","Anwendung",size(st.app));line("Disk","Medienbibliothek",size(st.media));line("Disk","Audiopuffer",size(st.buffer));
  if(!st.containers)line("Disk","Container","Keine Docker-Daten");
  for(const [name,n] of Object.entries(st.containers||{}))line("Disk","Container · "+name,size(n));
 }
 function testReport(r){
  for(const id of ["Quality","Compute","LoadBars","LoadCaption","MixHistory"])el(id).replaceChildren();
  if(!r){el("TestStatus").textContent="Keine Auswertung verfügbar";return}
  const fmt=(n,unit)=>n==null?"–":n.toLocaleString("de-CH")+unit;
  const share=n=>r.completed?n+" / "+r.completed+" · "+fmt(Math.round(1000*n/r.completed)/10," %"):"–";
  const status={live:"Live",off:"Aus",starting:"Startet",stopping:"Stoppt",error:"Fehler"}[r.status];
  el("TestStatus").textContent=status+" · letzte "+r.hours+" h · "+r.completed+" abgeschlossene Übergänge"+
   (r.unmatched?" · "+r.unmatched+" ohne Plandaten":"")+(r.logError?" · Protokollierung gestört":"");
  line("Quality","Basswechsel · direkt / weich",(r.modes.swap||0)+" / "+(r.modes.blend||0));
  line("Quality","Klassisch · davon Rückfälle",(r.modes.none||0)+" · "+r.fallback);
  line("Quality","Vollständig gemessen · vor EQ",share(r.full));
  line("Quality","Max. Versatz je Mix · Median / Spitze",fmt(r.median," ms")+" / "+fmt(r.peak," ms"));
  line("Quality","Über 40 ms · vollständige Messungen",r.full?r.over40+" / "+r.full:"–");
  line("Compute","CPU-Zeit je Berechnung · Ø",fmt(r.cpuSeconds," s"));
  line("Compute","CPU · Ø / Spitze je Kern",fmt(r.meanCore," %")+" / "+fmt(r.maxCore," %"));
  line("Compute","Speicher · Spitze",fmt(r.peakMiB," MiB"));
  line("Compute","Technische Ersatzblenden",share(r.failures));
  line("Compute","Protokollierte Prozessfehler",r.errors);
  const scale=Math.max(100,r.maxCore||0),step=r.hours*3600/r.buckets.length;
  r.buckets.forEach((v,i)=>{
   const bar=document.createElement("span");
   bar.title=date(r.until-(r.buckets.length-i)*step)+" · "+(v==null?"Keine Daten":fmt(v," %"));
   if(v==null)bar.className="empty";else bar.style.height=100*v/scale+"%";
   el("LoadBars").append(bar);
  });
  el("LoadCaption").textContent="CPU · Spitze je "+fmt(step/60," min")+" · Skala bis "+scale+
   " % eines logischen Kerns · Grau ohne Daten · erfasst "+Math.floor(r.covered/3600)+" h "+
   Math.floor(r.covered%3600/60)+" min "+r.covered%60+" s von "+r.hours+" h";
  if(!r.recent.length)el("MixHistory").textContent="Noch keine bestätigten Übergänge.";
  for(const m of r.recent){
   const name={swap:"Direkt",blend:"Weich",none:"Klassisch"}[m.mode];
   line("MixHistory",date(m.time)+" · "+m.titles.join(" → "),name+" · "+fmt(m.ms," ms")+" ("+m.points+"/5)"+
    (m.vote==="like"?" 👍":m.vote==="dislike"?" 👎":""));
   const detail=document.createElement("small");
   detail.textContent=m.reason+" · CPU "+fmt(m.cpu," s");
   el("MixHistory").lastElementChild.firstElementChild.append(detail);
  }
 }
 function liveReport(r){
  const labels={absent:"Noch keine Messreihe",running:"Messung läuft",passed:"Bestanden",
   failed:"Nicht bestanden",stale:"Messung unterbrochen",fallback:"Ersatzquelle aktiv",
   missing:"Messwert fehlt",unavailable:"Protokoll nicht lesbar"};
  el("RunDetails").replaceChildren();
  el("RunState").textContent=r?labels[r.state]||"Unbekannt":"Nach Dashboard-Neustart verfügbar";
  el("RunProgress").hidden=!r?.samples;
  if(!r?.samples)return;
  el("RunProgress").value=r.seconds;
  const duration=s=>Math.floor(s/3600)+" h "+Math.floor(s%3600/60)+" min";
  line("RunDetails",duration(r.seconds)+" von 48 h",r.samples+" Messpunkte");
  line("RunDetails",r.last.engine||"Letzte Messung",date(r.last.time));
  line("RunDetails","Fehlwerte · Zeitlücken · Ersatzmessungen",[r.missing,r.gaps,r.fallback].join(" · "));
  if(r.resumes)line("RunDetails","Fortsetzungen nach Prozessabbruch",r.resumes);
  line("RunDetails","Kleinster Programmpuffer",r.min_ms?duration(r.min_ms/1000):"–");
  const reasons={status_error:"Icecast nicht erreichbar",mount_missing:"Stream fehlt",
   title_unmatched:"Titel nicht zugeordnet",rotation_unavailable:"Sendeplan fehlt",
   mix_missing:"Mixdaten fehlen",start_missing:"Startzeit fehlt"};
  if(r.state==="missing")line("RunDetails","Letzter Fehler",reasons[r.last.reason]||"Messwert fehlt");
 }
 function show(data){
  liveReport(data.liveCheck);
  testReport(data.testChannel);
  machine(data.traffic.system);
  budget(data);
  const {latest:r,places,series,sessions}=data;
  for(const k of ["Live","Rates","Host","Disk","History","Tracks","Points","Places","Axis"])el(k).replaceChildren();
  const now=Math.floor(Date.now()/1000);
  chart(series,now);
  const signals={sound:"Ton erkannt",quiet:"Kurze leise Phase",silent:"Warnung · mindestens 10 s Stille",
   checking:"Audio wird geprüft",undecodable:"Warnung · Audiodaten nicht lesbar",
   reconnecting:"Verbindung unterbrochen",offline:"Warnung · Stream nicht erreichbar",
   stopped:"Prüfung beendet",stale:"Prüfwert veraltet"};
  if(data.signal)line("Live","Lokale Signalprüfung",signals[data.signal]||"Unbekannt");
  if(data.audience){
   for(const [key,label] of [["player","Player-Verbindungen"],["probes","Interne Prüfverbindungen"]]){
    const a=data.audience[key];
    line("Live",label,a.latest+" zuletzt · Ø "+a.mean+" · Spitze "+a.peak);
   }
  }
  if(!r){el("Status").textContent="Erste Messung ausstehend · Intervall 30 s";return}
  const stale=now-r.time>90;
  el("Status").textContent=(stale?"Veraltet · ":"Stand ")+date(r.time)+" · alle 30 s";
  if(!r.streams?.length)line("Live","Quelle",r.streams?"Keine aktive Quelle":"Icecast nicht erreichbar");
  for(const s of r.streams||[]){
   line("Live",[s.name,s.path].filter(Boolean).join(" · "),(s.listeners??"–")+" Verbindungen · "+rate(s.bitrate),"mtIn");
   line("Live",[s.artist,s.title].filter(Boolean).join(" – ")||"Keine Titeldaten","Peak "+(s.peak??"–")+" · Start "+(s.start?new Date(s.start).toLocaleString("de-CH"):"–"));
  }
  line("Rates","Eingang",rate(r.rates?.[0]),"mtIn");line("Rates","Ausgang",rate(r.rates?.[1]),"mtOut");
  if(!r.rates)line("Rates",r.net?"Zweiter Messpunkt ausstehend":"Docker-Messung nicht verfügbar","");
  resources(r);
  for(const [place,lat,lon,n] of places){
   line("Places",place,n);
   if(lat==null)continue;
   const p=document.createElementNS("http://www.w3.org/2000/svg","circle");
   for(const [k,v] of Object.entries({cx:180+lon,cy:90-lat,r:Math.min(10,2+Math.sqrt(n)),fill:"#52e5c5"}))p.setAttribute(k,v);
   el("Points").append(p);
  }
  if(!places.length)el("Places").textContent="Keine aktiven Player-Verbindungen";
  for(const s of sessions)line("History",s.path+" · "+date(s.begin)+" – "+(!stale&&s.end===r.time?"jetzt":date(s.end)),"Peak "+s.peak);
  if(!sessions.length)el("History").textContent="Noch keine Streams im Zeitraum";
  for(const track of data.tracks)line("Tracks",track.title,date(track.time)+" · "+track.path);
  if(!data.tracks.length)el("Tracks").textContent="Keine Titelinformationen im Zeitraum";
 }
 let controller;
 async function refresh(){
  controller?.abort();
  document.getElementById("system").hidden=location.hash!=="#system";
  const editing=location.hash==="#admin";
  if(!editing&&location.hash!=="#system")return;
  if(editing)el("Save").disabled=true;
  const req=controller=new AbortController();
  try{
   const res=await fetch("/api/monitor?hours="+el("Period").value,{signal:req.signal});
   if(!res.ok)throw Error();
   const data=await res.json();
   if(!data.traffic){
    const hours=Number(el("Period").value);
    const more=hours===168||editing?data:await (await fetch("/api/monitor?hours=168",{signal:req.signal})).json();
    data.traffic=preview(more,hours);
   }
   if(req===controller){if(editing)admin(data);else show(data)}
  }catch{if(!req.signal.aborted)el(editing?"Feedback":"Status").textContent="Keine aktuellen Daten · Dashboard-Dienst prüfen"}
 }
 el("Period").onchange=refresh;
 const services=["Dashboard","Player"];
 const labels={managed:"Überwacht",external:"Manuell gestartet",offline:"Inaktiv",pending:"Neustart läuft …",failed:"Startproblem · watchdog.log prüfen"};
 let sending=false,requestId=0,focusServices=false,disconnected=false;
 async function checkServices(){
  if(location.hash!=="#admin"||sending)return;
  if(focusServices){
   focusServices=false;
   requestAnimationFrame(()=>requestAnimationFrame(()=>{
    if(location.hash==="#admin"){el("Services").focus();el("Services").scrollIntoView({block:"center"})}
   }));
  }
  const id=++requestId;
  try{
   const response=await fetch("/api/services",{signal:AbortSignal.timeout(3500)});
   if(!response.ok)throw Error();
   const data=await response.json();
   if(id!==requestId)return;
   el("Block").hidden=!data.dashboardBlock;
   el("Block").textContent=data.dashboardBlock||"";
   el("Guard").textContent=(disconnected?"Verbindung wiederhergestellt · ":"")+(data.active?"Watchdog aktiv · bis zu drei automatische Startversuche in fünf Minuten":"Watchdog inaktiv · Restart-Dashboard.cmd nur in einer Sendepause ausführen");
   disconnected=false;
   for(const name of services){
    const status=data[name.toLowerCase()];
    el(name+"State").textContent=!data.active&&status==="managed"?"Ohne Überwachung":labels[status]||"Unbekannt";
    el(name).disabled=!data.active||status!=="managed"||Object.values(data).includes("pending")||
     (name==="Dashboard"&&!!data.dashboardBlock);
   }
  }catch{
   if(id!==requestId)return;
   disconnected=true;
   el("Guard").textContent="Dienst nicht erreichbar oder veraltet. Verbindung wird erneut geprüft. Restart-Dashboard.cmd nur in einer Sendepause ausführen.";
   for(const name of services){el(name).disabled=true;el(name+"State").textContent="–"}
  }
 }
 for(const name of services)el(name).onclick=async()=>{
  if(sending||el(name).disabled||!confirm(name+" neu starten? Die Verbindung wird kurz unterbrochen. Ungespeicherte Änderungen bitte vorher speichern."))return;
  sending=true;requestId++;
  for(const n of services)el(n).disabled=true;
  el(name+"State").textContent="Neustart angefordert …";
  try{
   const res=await fetch("/api/services/"+name.toLowerCase()+"/restart",{method:"POST",headers:{"X-MusiCX":"restart"},signal:AbortSignal.timeout(5000)});
   if(!res.ok){el("Guard").textContent="Neustart abgelehnt. Dienststatus wird erneut geprüft.";return}
  }catch{el(name+"State").textContent="Verbindung wird geprüft …"}
  finally{sending=false}
 };
 window.addEventListener("hashchange",checkServices);
 setInterval(checkServices,4000);checkServices();
 window.addEventListener("hashchange",refresh);
 window.addEventListener("resize",()=>{if(location.hash==="#system")refresh()});
 setInterval(()=>{if(location.hash==="#system")refresh()},15000);refresh();
})();
