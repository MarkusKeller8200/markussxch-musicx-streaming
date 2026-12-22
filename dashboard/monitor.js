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
 function show(data){
  const {latest:r,places,series,sessions}=data;
  for(const k of ["Live","Rates","Host","Disk","History","Tracks","Points","Places","Axis"])el(k).replaceChildren();
  const now=Math.floor(Date.now()/1000);
  chart(series,now);
  if(!r){el("Status").textContent="Erste Messung ausstehend · Intervall 30 s";return}
  const stale=now-r.time>90;
  el("Status").textContent=(stale?"Veraltet · ":"Stand ")+date(r.time)+" · alle 30 s";
  if(!r.streams?.length)el("Live").textContent=r.streams?"Keine aktive Quelle":"Icecast nicht erreichbar";
  for(const s of r.streams||[]){
   line("Live",[s.name,s.path].filter(Boolean).join(" · "),(s.listeners??"–")+" Verbindungen · "+rate(s.bitrate),"mtIn");
   line("Live",[s.artist,s.title].filter(Boolean).join(" – ")||"Keine Titeldaten","Peak "+(s.peak??"–")+" · Start "+(s.start?new Date(s.start).toLocaleString("de-CH"):"–"));
  }
  line("Rates","Eingang",rate(r.rates?.[0]),"mtIn");line("Rates","Ausgang",rate(r.rates?.[1]),"mtOut");
  if(!r.rates)line("Rates",r.net?"Zweiter Messpunkt ausstehend":"Docker-Messung nicht verfügbar","");
  gauge("CPU",r.cpu,100,r.cpu==null?"–":r.cpu+" %");
  gauge("Arbeitsspeicher",r.ram,r.memory,size(r.ram)+" / "+size(r.memory));
  gauge("Anwendungslaufwerk",r.disk,r.capacity,size(r.disk)+" / "+size(r.capacity));
  const st=r.storage||{};
  line("Disk","Anwendung",size(st.app));line("Disk","Medienbibliothek",size(st.media));line("Disk","Audiopuffer",size(st.buffer));
  if(!st.containers)line("Disk","Container","Keine Docker-Daten");
  for(const [name,n] of Object.entries(st.containers||{}))line("Disk",name,size(n));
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
  if(location.hash!=="#system")return;
  document.getElementById("heading").textContent="Monitoring";
  const req=controller=new AbortController();
  try{
   const res=await fetch("/api/monitor?hours="+el("Period").value,{signal:req.signal});
   if(!res.ok)throw Error();
   const data=await res.json();
   if(req===controller)show(data);
  }catch{if(!req.signal.aborted)el("Status").textContent="Keine aktuellen Daten · Dashboard-Dienst prüfen"}
 }
 el("Period").onchange=refresh;
 window.addEventListener("hashchange",refresh);
 window.addEventListener("resize",()=>{if(location.hash==="#system")refresh()});
 setInterval(refresh,15000);refresh();
})();
