"use strict";
const $ = id => document.getElementById(id);
function meterOptions(toggle,output){
 try{toggle.checked=localStorage.getItem("musicx.levels")==="1"}catch{}
 output.hidden=!toggle.checked;
 toggle.onchange=()=>{
  output.hidden=!toggle.checked;
  try{localStorage.setItem("musicx.levels",toggle.checked?"1":"0")}catch{}
 };
}
meterOptions($("showLevels"),$("levelReadout"));
let nextReadout=0;
const icons = {
 music:"M9 17V5l12-2v12M9 17a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0M21 15a3.5 3 0 1 1-7 0 3.5 3 0 1 1 7 0",
 levels:"M3 9v6M8 4v16M13 7v10M18 3v18M23 10v4",
 time:"M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 6v6l4 2",
 chart:"M3 3v18h18M8 16v-5M13 16V5M18 16V8",
 traffic:"M6 20V4L2 8M6 4l4 4M18 4v16l-4-4M18 20l4-4",
 disk:"M2 13l3-9h14l3 9v7H2zM2 13h20M6 16.5h1M10 16.5h1",
 sliders:"M3 6h4m4 0h10M7 4h4v4H7zM3 17h10m4 0h4M13 15h4v4h-4z",
 check:"M3 12l6 6L21 5",
 code:"M7 6l-6 6 6 6M17 6l6 6-6 6M14 3l-4 18",
 grid:"M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
 phones:"M3 17v-5a9 9 0 0 1 18 0v5M3 14h4v7H5q-2 0-2-2zM21 14h-4v7h2q2 0 2-2z",
 radio:"M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14M8 8a6 6 0 0 0 0 8M16 8a6 6 0 0 1 0 8M10 12a2 2 0 1 1 4 0 2 2 0 1 1-4 0",
 monitor:"M2 3h20v15H2zM12 18v3M8 21h8M4 11h4l2-5 4 9 2-4h4",
 calendar:"M3 5h18v16H3zM7 3v5M17 3v5M3 10h18",
 lock:"M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3",
 play:"M6 4v16l14-8z",stop:"M5 5h14v14H5z",
 volume:"M3 9h4l5-4v14l-5-4H3zM16 8q4 4 0 8M19 5q7 7 0 14",
 mute:"M3 9h4l5-4v14l-5-4H3zM16 9l6 6M16 15l6-6",
 users:"M5 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0M2 21v-2a7 5 0 0 1 14 0v2zM16 4q6 4 0 7M18 15q4 1 4 6",
 server:"M2 3h20v7H2zM2 14h20v7H2zM6 6v1M6 17v1",
 list:"M8 5h13M8 12h13M8 19h13M3 5h1M3 12h1M3 19h1",
 repeat:"M4 10V6h16l-3-3M20 14v4H4l3 3"
};
function icon(name) {
 return '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[name]+'"/></svg>';
}
document.querySelectorAll("i[data-icon]").forEach(el=>el.innerHTML=icon(el.dataset.icon));
function navigation(){
 const links=[...document.querySelectorAll('nav a[href^="#"], aside .versionLink')];
 const current=links.find(a=>a.hash===location.hash)||links[0];
 for(const link of links){
  link.classList.toggle("active",link===current);
  if(link===current)link.setAttribute("aria-current","page");
  else link.removeAttribute("aria-current");
 }
 $("heading").textContent=current.hash==="#releases"?"Versionshinweise":current.textContent.trim();
 const glyph=current.querySelector?.("i[data-icon]");
 if(glyph)$("pageIcon").replaceChildren(glyph.firstElementChild.cloneNode(true));
 const page=current.hash.slice(1);
 document.querySelectorAll("[data-pages]").forEach(el=>el.hidden=!el.dataset.pages.split(" ").includes(page));
 requestAnimationFrame(()=>window.scrollTo(0,0));
}
navigation();
window.addEventListener("hashchange",navigation);
new ResizeObserver(([entry])=>{
 document.documentElement.style.setProperty("--headerSpace",Math.ceil(entry.target.offsetHeight+8)+"px");
}).observe(document.querySelector("main>header"));
const time = date => date.toLocaleTimeString("de-CH",{timeZone:"Europe/Zurich",hour12:false});
function tick(){$("clock").textContent=time(new Date())}
tick();setInterval(tick,1000);
let live=false, active=false, audio;
const historyBars=new Array(112).fill(0);
const wave=$("wave"), paint=wave.getContext("2d");
const bars=["left","right"].map(id=>Array.from({length:28},()=>
 $(id).appendChild(document.createElement("div"))));
for(let i=0;i<=8;i++){
 $("db").appendChild(document.createElement("div")).textContent=-6*i;
}
function draw(){
 const w=wave.width,h=wave.height;
 paint.clearRect(0,0,w,h);
 historyBars.forEach((v,i)=>{
  paint.fillStyle=v? (i<55?"#b59aff":"#32b8f2"):"#475870";
  const length=Math.max(4,v*h), step=w/historyBars.length;
  paint.fillRect(i*step,(h-length)/2,step*.62,length);
 });
}
new ResizeObserver(()=>{wave.width=wave.clientWidth*2;wave.height=140;draw()}).observe(wave);
// Passive MP3 monitor. Decoding never connects to the speakers.
let monitor, signalQueue=[], lastSignal=0, quietSince=0;
function signalStatus(label,state=""){
 $("hint").dataset.state=state;
 $("hint").textContent=label;
}
function resetSignal(label,state){
 signalQueue=[];lastSignal=quietSince=0;
 historyBars.fill(0);draw();
 bars.flat().forEach(el=>el.className="");
 $("levelReadout").textContent="– / –";
 signalStatus(label,state);
}
function peaks(buffer){
 const channels=[0,Math.min(1,buffer.numberOfChannels-1)].map(i=>buffer.getChannelData(i));
 const size=Math.round(buffer.sampleRate/20);
 const rows=[];
 for(let end=buffer.length-2*size;end>=size&&rows.length<10;end-=size){
  rows.unshift(channels.map(ch=>{
   let max=0;
   for(let i=end-size;i<end;i++)max=Math.max(max,Math.abs(ch[i]));
   return 20*Math.log10(max||1e-6);
  }));
 }
 return rows;
}
async function monitorStream(session){
 const ctx=new OfflineAudioContext(2,1,44100);
 const res=await fetch(session.mount,{signal:session.signal});
 if(!res.ok)throw Error();
 const reader=res.body.getReader();
 let tail=new Uint8Array(),pending=0;
 while(!session.signal.aborted){
  const {done,value}=await reader.read();
  if(done)throw Error();
  const block=new Uint8Array(tail.length+value.length);
  block.set(tail);block.set(value,tail.length);
  tail=block.slice(-264000);
  pending+=value.length;
  if(pending<12000||tail.length<24000)continue;
  pending%=12000;
  session.bytes=tail;session.at=Date.now();
  const pcm=await ctx.decodeAudioData(tail.slice(-24000).buffer);
  if(monitor!==session)return;
  signalQueue=signalQueue.concat(peaks(pcm)).slice(-18);
  lastSignal=Date.now();
 }
}
function syncMonitor(){
 const mount=hearingTest()?"/musicx-test.mp3":"/musicx.mp3";
 if(monitor&&monitor.mount!==mount){monitor.abort();monitor=null;resetSignal("Senderwechsel …","")}
 const enabled=live&&!document.hidden&&location.hash!=="#library";
 if(!enabled){
  monitor?.abort();monitor=null;
  resetSignal(live?"Anzeige pausiert":"Kein Signal",live?"":"error");
 }else if(!monitor){
  const session=monitor=new AbortController();
  session.mount=mount;
  session.start=Date.now();signalStatus("Verbinde mit Sender …");
  monitorStream(session).catch(()=>{
   if(monitor!==session)return;
   session.abort();monitor=null;
   resetSignal("Stream unterbrochen","error");
  });
 }
}
setInterval(()=>{
 if(!monitor)return;
 const now=Date.now();
 if(now-(lastSignal||monitor.start)>6000){
  monitor.abort();monitor=null;resetSignal("Keine Audiodaten","error");return;
 }
 const row=signalQueue.shift();
 if(!row)return;
 const peak=Math.max(...row);
 if(peak<-60)quietSince=quietSince||now;else quietSince=0;
 const silent=quietSince&&now-quietSince>=2000;
 signalStatus(silent?"Stille · unter −60 dBFS":"Live-Signal · Icecast",silent?"quiet":"");
 row.forEach((db,j)=>bars[j].forEach((bar,k)=>{
  bar.className=db>=-(k+1)*48/28?(k<4?"hot":"on"):"";
 }));
 if(!$("levelReadout").hidden&&now>=nextReadout){
  $("levelReadout").textContent=row.map(v=>v<-60?"−∞":Math.round(v)).join(" / ");
  nextReadout=now+500;
 }
 historyBars.shift();historyBars.push(Math.max(0,Math.min(1,10**(peak/40))));draw();
},50);
document.addEventListener("visibilitychange",syncMonitor);
window.addEventListener("pagehide",()=>{monitor?.abort();monitor=null;stopMix()});
function miniControl(){
 $("miniPlay").innerHTML=icon(active?"stop":"play");
 $("miniPlay").setAttribute("aria-label",active?"Livestream stoppen":"Livestream vorhören");
 $("miniPlay").classList.toggle("listening",active);
}
miniControl();
$("miniPlay").onclick=()=>$("play").click();
let liveEntry=true,liveRequest=0,releaseLive=null,liveHint="";
let testAvailable=false;
function preferredMount(){
 return testAvailable&&$("preferTest").checked?"/musicx-test.mp3":"/musicx.mp3";
}
function hearingTest(){return !!(active&&audio?.testKey)}
let pendingMount="";
function liveLoading(mount,message=""){
 pendingMount=message?mount:"";
 const busy=!!message;
 for(const id of ["miniPlay","play","channelMain","channelTest"]){
  const selected=id==="channelMain"?mount==="/musicx.mp3":id==="channelTest"?mount==="/musicx-test.mp3":true;
  $(id).setAttribute("aria-busy",String(busy&&selected));
 }
 miniControl();
 if(busy)$("miniPlay").setAttribute("aria-label",message+" · Abbrechen");
 $("play").innerHTML=busy?"Lädt …":active?icon("stop")+"Stoppen":icon("play")+"Vorhören";
 $("play").setAttribute("aria-label",busy?message+" · Abbrechen":active?"Stoppen":"Vorhören");
 $("elapsed").hidden=!busy&&!active;
 $("elapsed").textContent=message;
 liveNotice(message);
}
function previewLoading(run,button){
 run.button=button;
 button.setAttribute("aria-busy","true");
 button.textContent="Lädt …";
 button.title="Laden abbrechen";
}
function previewReady(run){
 if(!run?.button)return;
 run.button.setAttribute("aria-busy","false");
 run.button.textContent="Stopp";
 run.button.title="";
}
function liveNotice(message){
 liveHint=message;
 $("miniArtist").textContent=message||$("artist").textContent;
 $("miniPlay").title=message;
}
function stop(message=""){
 globalThis.studioJingles?.stop();
 liveRequest++;liveEntry=false;
 active=false;liveLoading("");
 if(audio){audio.onerror=null;audio.pause();audio.removeAttribute("src");audio.load();audio=null}
 if(releaseLive){releaseLive();releaseLive=null}
 document.body.classList.remove("playing");
 $("elapsed").hidden=!message;
 $("elapsed").textContent=message;
}
setInterval(()=>{
 if(active&&!pendingMount&&audio&&!audio.paused)$("elapsed").textContent="Vorhören "+clockText(audio.currentTime);
},500);
let previous=50;
function startVolume(){
 $("volume").value=50;
 volume();
}
function volume(){
 const value=Number($("volume").value);
 $("dsVolume").value=value;
 if(globalThis.studioJingles)globalThis.studioJingles.apply();
 else if(audio)audio.volume=value/100;
 if(audition?.output)audition.output.gain.value=value/100;
 $("mute").innerHTML=icon(value?"volume":"mute");
 $("mute").ariaLabel=value?"Stummschalten":"Ton einschalten";
 if(value)previous=value;
}
$("volume").oninput=volume;
$("mute").onclick=()=>{$("volume").value=Number($("volume").value)?0:previous;volume()};
async function playLive(automatic,mount="/musicx.mp3"){
 if(audition){stopMix();if(scene)set("mixMessage",scene.summary)}
 const player=new Audio();
 $("trackaudio").pause();
 audio=player;active=true;startVolume();
 liveLoading(mount,"Puffer wird geladen …");
 try{
  player.onwaiting=()=>{if(audio===player){globalThis.studioJingles?.stop();liveLoading(mount,"Puffer wird geladen …")}};
  player.onplaying=()=>{if(audio===player&&pendingMount)liveLoading(mount)};
  player.onerror=player.onended=()=>{if(audio===player)stop("Stream unterbrochen")};
  if(mount==="/musicx-test.mp3")player.testKey=crypto.randomUUID();
  player.src=mount+(player.testKey?"?listen="+player.testKey:"");
  await player.play();
  if(audio!==player)return;
  if(pendingMount)liveLoading(mount);
  document.body.classList.add("playing");
  $("elapsed").hidden=false;
 }catch(error){
  if(audio!==player)return;
  const blocked=automatic&&error.name==="NotAllowedError";
  stop(blocked?"Zum Vorhören auf Play klicken":"Vorhören fehlgeschlagen");
  if(blocked)liveNotice("Live starten · Play drücken");
 }
}
function otherPreview(){
 return !!audition||!$("trackaudio").paused;
}
async function playbackCommand(action,token){
 const release=action==="release";
 const res=await fetch("/api/playback/"+action,{method:"POST",keepalive:release,
  headers:{"X-MusiCX-Player":token},signal:AbortSignal.timeout(action==="watch"?30000:7000)});
 if(!res.ok)throw Error();
 return await res.json()===true;
}
async function watchLive(token,request){
 try{
  while(request===liveRequest&&active){
   if(!await playbackCommand("watch",token)){
    if(request===liveRequest){stop();liveNotice("Wiedergabe übernommen · Play zum Zurückholen")}
    return;
   }
  }
 }catch{
  if(request===liveRequest){stop();liveNotice("Verbindung verloren · Play zum erneuten Start")}
 }
}
async function requestLive(automatic,mount=preferredMount()){
 const request=++liveRequest,token=crypto.randomUUID();
 liveEntry=false;
 liveLoading(mount,"Verbinde …");
 const release=()=>playbackCommand("release",token).catch(()=>{});
 try{
  const granted=await playbackCommand(automatic?"claim":"take",token);
  if(request!==liveRequest||active||!live||(automatic&&(document.hidden||otherPreview()))){
   if(granted)release();
   if(request===liveRequest)liveLoading("");
   return;
  }
  if(!granted){
   liveLoading("");
   liveNotice(automatic?"Läuft in anderem Tab oder Browser · Play zum Übernehmen":"Übernahme noch nicht möglich · erneut versuchen");
   return;
  }
  releaseLive=release;
  const started=playLive(automatic,mount);
  watchLive(token,request);
  await started;
 }catch{
  release();
  if(request===liveRequest){stop();liveNotice("Wiedergabe nicht verfügbar · erneut versuchen")}
 }
}
function autoLive(){
 if(!liveEntry)return;
 if(!["","#dashboard","#studio"].includes(location.hash)||active||otherPreview()){
  liveEntry=false;return;
 }
 if(live&&!document.hidden)requestLive(true);
}
$("play").onclick=()=>{
 if(active||pendingMount)return stop();
 if(live)requestLive(false);
};
window.addEventListener("hashchange",()=>{
 if(!active){liveRequest++;if(pendingMount)liveLoading("")}
 liveEntry=true;autoLive();
});
document.addEventListener("visibilitychange",autoLive);
window.addEventListener("pagehide",()=>{if(active||pendingMount)stop()});
function set(id,txt,ok=false){
 const el=$(id);el.textContent=txt??"—";el.classList.toggle("ok",ok);
}
// Older dashboard processes can still serve the live status until restarted.
let lastStatus={};
function showLegacyMonitor(){
 if(location.hash!=="#system"||$("system").dataset.telemetry)return;
 $("system").hidden=false;
 $("system").classList.add("legacyMonitor");
 set("heading","Monitoring");
 set("mtStatus","Für Verlauf und Ressourcen den Dashboard-Dienst neu starten.");
 const s=lastStatus;
 set("mtLive",s.live?[s.server_name,"/musicx.mp3",s.title,(s.listeners??"–")+" Verbindungen",s.bitrate+" kbit/s"].filter(Boolean).join(" · "):"Keine aktive Quelle");
}
window.addEventListener("load",showLegacyMonitor);
window.addEventListener("hashchange",showLegacyMonitor);
function testView(raw,player){
 const clock=raw.listenerClock;
 const windows=clock?.windows;
 const data={...raw,testSource:true,current:null,queue:[],mix:null,title:"Zeitabgleich …",artist:"Teststream"};
 if(!windows?.length||clock.start==null)return data;
 const time=()=>clock.start+player.currentTime;
 let index=0;
 while(index+1<windows.length&&time()>=windows[index].zero+windows[index].plan.fade)index++;
 const w=windows[index],p=w.plan,prev=windows[index-1];
 const read=()=>time()-w.zero;
 const prior=prev?.plan;
 const warp=prior?.barTimes?.length>1?tempoWarp(prior.barTimes,prior.sourceBars,prior.returnSeconds):null;
 const position=()=>warp&&time()<prev.zero+prior.fade+prior.returnSeconds?
  prior.start+warp.at(time()-prev.zero):p.end-p.fade+read();
 const samples=p.measured?.filter(Number.isFinite)||[];
 const pair={...p,beats:p.barTimes?(p.barTimes.length-1)*4:0,drift:samples.length?Math.max(...samples.map(Math.abs)):null};
 return {...data,current:w.tracks[0],queue:w.tracks.slice(1),testWindow:w,read,position,
  mix:{pair,analysis:w.analysis[0],nextAnalysis:w.analysis[1],reason:p.reason}};
}
let refreshTimer,requestNumber=0,displayKey="";
async function refresh(){
 clearTimeout(refreshTimer);
 const request=++requestNumber,key=audio?.testKey||"";
 let data={};
 try{data=await (await fetch("/api/status"+(key?"?listen="+key:""),{signal:AbortSignal.timeout(5500),cache:"no-store"})).json()}catch{}
 if(request!==requestNumber)return;
 if(key!==(audio?.testKey||""))return refresh();
 lastStatus=data;
 displayKey=key;
 displayStatus(key?testView(data,audio):data);
 refreshTimer=setTimeout(refresh,key&&data.listenerClock?.start==null?750:5000);
}
function displayStatus(data){
 if(typeof updateModeration==="function")updateModeration(data);
 live=!!data.live;
 const label=data.testSource?"Teststream":data.fallback?"Ersatz · Liquidsoap":data.adaptive?"Hauptstream · Adaptiv":"Hauptstream";
 for(const id of ["sourceBadge","studioSource","air"]){
  set(id,live?label:"Offline");$(id).classList.toggle("testSource",!!data.testSource);
 }
 if(document.readyState==="complete")showLegacyMonitor();
 if(!live&&(active||pendingMount))stop("Quelle nicht verfügbar");
 $("miniPlay").disabled=$("play").disabled=!live;
 $("air").classList.toggle("live",live);
 set("title",live?(data.title||data.server_name||"Livestream"):"Kein Signal");
 set("artist",live?(data.artist||"Lokaler Teststream"):"Quelle nicht verfügbar");
 set("ice",data.online?(data.server||"Erreichbar"):"Nicht erreichbar",data.online);
 set("source",live?"Verbunden":data.online?"Getrennt":"Unbekannt",live);
 set("start",data.stream_start_iso8601?time(new Date(data.stream_start_iso8601)):"—");
 set("listeners",data.listeners);
 set("peak",live?"Spitze "+(data.listener_peak??"—")+" · inkl. Prüfverbindungen":"Keine Live-Daten");
 set("bitrate",data.bitrate?data.bitrate+" kbit/s":"—");
 set("format",data.server_type==="audio/mpeg"?"MP3":data.server_type);
 set("rate",data.samplerate?(data.samplerate/1000).toLocaleString("de-CH")+" kHz"+(Number(data.channels)===2?" · Stereo":""):"—");
 const pilot=live&&data.server_name==="MusiCX Test"&&!data.title;
 set("next",pilot?"Testschleife":"Kein Sendeplan");
 set("description",pilot?"440 Hz und 660 Hz im Wechsel · je 2 Sekunden":"Noch keine Titel aus der Programmplanung empfangen.");
 const song=data.current;
 syncMonitor();syncClock(data);inspect(data);
 const image=song?.cover?"/api/cover/"+song.id:"/symbol.jpg";
 if($("artwork").getAttribute("src")!==image){
   $("artwork").onerror=()=>{$("artwork").onerror=null;$("artwork").src="/symbol.jpg"};
   $("artwork").src=image;
 }
 $("mixinfo").hidden=!song;
 if(song){
   set("title",song.title);set("artist",song.artist);
   set("mixinfo",song.bpm+" BPM · "+song.key);
 }
 testAvailable=!!data.testPair;
 set("miniTitle",$("title").textContent);
 set("miniArtist",live&&liveHint?liveHint:$("artist").textContent);
 autoLive();
 const cover=$("miniCover");
 const miniImage=image;
 if(cover.getAttribute("src")!==miniImage){
  cover.onerror=()=>{cover.onerror=null;cover.src="/symbol.jpg"};
  cover.src=miniImage;
 }
 renderDJ(lastStatus);
 const rotation=data.rotation;
 const minutes=Math.floor((rotation?.ms||0)/60000);
 set("coverageTime",rotation?Math.floor(minutes/60)+" h "+minutes%60+" min":"—");
 set("coverageLabel",rotation?rotation.count+(data.radio?" Titel · vorausgeplant":" Titel · lokale Rotation"):"Noch kein Core-Plan · Ziel 48 h");
 $("upcoming").replaceChildren();
 if(data.queue?.length){
   const [next,...rest]=data.queue;
   set("next",next.title);
   set("description",next.artist+" · "+next.bpm+" BPM · "+next.key);
   for(const t of rest){
     const row=document.createElement("div");
     row.className="row caption";
     row.textContent=t.artist+" – "+t.title+" · "+t.bpm+" BPM · "+t.key;
     $("upcoming").append(row);
   }
 }
}
setInterval(()=>{
 const key=audio?.testKey||"";
 if(key!==displayKey){
  displayKey=key;
  delete lastStatus.listenerClock;
  displayStatus(key?testView(lastStatus,audio):lastStatus);
  refresh();
 }else if(key&&lastStatus.listenerClock){
  const view=testView(lastStatus,audio);
  if(view.testWindow!==studioData?.testWindow)displayStatus(view);
 }
},250);
const modes=document.querySelectorAll("[data-mode]");
let posting=false;
for(const button of modes) button.onclick=async()=>{
 if(posting)return;
 posting=true;
 try{
  const res=await fetch("/api/profile/"+button.dataset.mode,{method:"POST",headers:{"X-MusiCX":"profile"}});
  if(!res.ok)throw Error();
  set("djStatus","Neuer Plan wird vorbereitet …");
 }catch{set("djStatus","Profilwechsel fehlgeschlagen. Senderstatus prüfen.")}
 finally{posting=false}
};
function renderDJ(data){
 const r=data.radio,t=data.current;
 for(const b of modes){
  b.disabled=!r||r.busy||posting;
  b.setAttribute("aria-pressed",String(r?.mode===b.dataset.mode));
 }
 set("djStatus",r?(r.message||"Automatische Ergänzung aktiv · Ziel 48 Stunden"):
  data.rotation?"Vier-Stunden-Rotation · Für Tagesprofile den Radiomodus starten.":"Kein aktives Radioprogramm");
 const stamp=ms=>Math.floor(ms/60000)+":"+String(Math.floor(ms/1000)%60).padStart(2,"0");
 const mix=data.mix, a=mix?.analysis, p=mix?.pair;
 $("smart").hidden=!mix;
 if(mix){
  set("mixTitle",data.engineWindow?({swap:"Basswechsel",blend:"Weicher Basswechsel",none:"Klassisch"}[p.mode])+" · "+p.fade.toFixed(1)+" s":
    p?.beats?"Geplant · "+p.beats+" Beats · "+p.fade.toFixed(1)+" s":"Standardblende · 4 s");
  set("mixCount",(mix.adaptive||0)+" adaptive Übergänge im Plan");
  set("mixTiming",p?.beats?"Blende ab "+stamp((p.end-p.fade)*1000)+" · Ende "+stamp(p.end*1000)+" · Einstieg Folgetitel "+p.start.toFixed(2)+" s":mix.reason||"Kein sicherer Beat-Abgleich für dieses Titelpaar");
  set("mixDetails",a?"Analyse · "+a.source+" · "+a.bpm+" BPM · Intro bis "+stamp(a.intro*1000)+" · "+a.breaks.length+" Breaks · Outro ab "+stamp(a.outro*1000)+(p?.beats?" · Berechnete Tempoabweichung bis "+p.drift+" ms":""):"Audioanalyse ausstehend");
  $("mixLine").replaceChildren(...Array.from({length:a?96:0},(_,i)=>{
    const bar=document.createElement("i"),sec=(i+.5)*a.seconds/96;
    bar.className=sec>=(p?.end??a.seconds)-(p?.fade??4)?"blend":sec<a.intro||sec>=a.outro?"edge":a.breaks.some(([lo,hi])=>lo<=sec&&sec<hi)?"break":"";
    return bar;
  }));
 }
 set("markers",r?[(a?"Beatphase am Anfang "+a.in.phase.toFixed(3)+" s":t.grid?t.grid.source+" · erster Beat "+t.grid.first+" s":"Kein Beatgrid"),
   t.cues.length?"Cues bei "+t.cues.map(stamp).join(" · "):"Keine Cues"].join("   /   "):"");
 $("timeline").replaceChildren(...(r?.preview||data.queue||[]).map((x,i)=>{
  const line=document.createElement("div");
  line.textContent=(r&&!i?"Jetzt":String(r?i:i+1))+" · "+x.artist+" – "+x.title+" · "+x.bpm+" BPM · "+x.key;
  return line;
 }));
}
// Locate the live excerpt in the title using 20 ms log-energy windows.
function energy(samples){
 const out=[];
 for(let i=0;i+160<=samples.length;i+=160){
  let sum=0;
  for(let j=i;j<i+160;j++)sum+=samples[j]*samples[j];
  out.push(Math.log(sum+1e-7));
 }
 return out;
}
function locateSong(full,clip){
 const n=clip.length;
 if(n<150||full.length<n)return null;
 const mean=clip.reduce((s,x)=>s+x,0)/n;
 const q=clip.map(x=>x-mean),norm=q.reduce((s,x)=>s+x*x,0);
 if(norm/n<.02)return null;
 let best=-1,at=0;
 const scores=[];
 for(let i=0;i<=full.length-n;i++){
  let s=0,v=0,dot=0;
  for(let j=0;j<n;j++){const x=full[i+j];s+=x;v+=x*x;dot+=q[j]*x}
  const score=dot/Math.sqrt(Math.max(1e-9,norm*(v-s*s/n)));
  scores.push(score);
  if(score>best){best=score;at=i}
 }
 if(best<.68||scores.some((v,i)=>Math.abs(i-at)>10&&v>best-.035))return null;
 return (at+n)/50;
}
let clockTrack;
const references=new Map();
function reference(id){
 if(!references.has(id)){
  if(references.size>=2)references.delete(references.keys().next().value);
  const loading=(async()=>{
   const res=await fetch("/api/audio/"+id,{signal:AbortSignal.timeout(25000)});
   if(!res.ok)throw Error();
   const ctx=new OfflineAudioContext(1,1,8000);
   const bytes=await res.arrayBuffer();
   const hash=globalThis.crypto?.subtle?.digest("SHA-256",bytes).catch(()=>null);
   const pcm=await ctx.decodeAudioData(bytes);
   const sha=hash?Array.from(new Uint8Array(await hash),v=>v.toString(16).padStart(2,"0")).join(""):"";
   const samples=pcm.getChannelData(0);
   const outline=new Float32Array(Math.ceil(samples.length/80));
   for(let i=0;i<samples.length;i++){
    const k=Math.floor(i/80);
    outline[k]=Math.max(outline[k],Math.abs(samples[i]));
   }
   return {sha,outline,levels:energy(samples),kicks:kickEnvelope(samples),bass:bassAttacks(samples)};
  })();
  references.set(id,loading);
  loading.catch(()=>{if(references.get(id)===loading)references.delete(id)});
 }
 return references.get(id);
}
async function matchLive(track){
 const signal=track.abort.signal;
 track.phase="Lade Referenz";
 const ctx=new OfflineAudioContext(1,1,8000);
 const ref=(await reference(track.id)).levels;
 track.phase="Erfasse Signal";
 while(!signal.aborted&&(!monitor?.bytes||monitor.bytes.length<240000)){
  await new Promise(resolve=>setTimeout(resolve,250));
 }
 if(signal.aborted)return;
 const now=monitor.at;
 track.phase="Vergleiche Signal";
 const samples=(await ctx.decodeAudioData(monitor.bytes.slice().buffer)).getChannelData(0);
 let pos=null;
 for(const shift of [0,80,40,120]){
  pos=locateSong(ref,energy(samples.slice(-72000+shift)));
  if(pos!==null)break;
 }
 if(pos===null)track.phase="Abgleich uneindeutig";
 if(clockTrack===track&&pos!==null){
  track.origin=now-pos*1000;track.matched=true;paintClock();
 }
}
function syncClock(data){
 const t=data.current,p=data.mix?.pair,now=Date.now();
 if(!data.live||!t?.ms){
  clockTrack?.abort.abort();clockTrack=null;$("miniLeft").hidden=$("trackClock").hidden=true;return;
 }
 if(data.testWindow){
  clockTrack?.abort.abort();
  clockTrack={read:data.read,position:data.position,abort:new AbortController(),length:t.ms/1000,end:p.end,fade:p.fade};
  $("trackClock").hidden=false;paintClock();return;
 }
 const key=data.stream_start_iso8601+"/"+t.id;
 if(clockTrack?.key!==key){
  const old=clockTrack;
  old?.abort.abort();
  const known=old?.next===t.id&&now-old.seen<10000&&old.source===data.stream_start_iso8601;
  clockTrack={key,id:t.id,source:data.stream_start_iso8601,abort:new AbortController(),
    origin:known?(old.seen+now)/2-old.cue*1000:null,matched:false,tries:0,retry:0};
 }
 const c=clockTrack;
 Object.assign(c,{seen:now,length:t.ms/1000,end:p?.end??t.ms/1000,fade:p?.fade??4,
   cue:p?.start??0,next:data.queue?.[0]?.id});
 $("trackClock").hidden=false;
 if(monitor&&!c.matched&&c.tries<3&&now>=c.retry&&!c.busy&&data.live&&Number(data.bitrate)===192){
  c.tries++;c.retry=now+22000;c.busy=true;c.abort=new AbortController();
  const timer=setTimeout(()=>c.abort.abort(),20000);
  matchLive(c).catch(()=>{c.phase+=" fehlgeschlagen"}).finally(()=>{clearTimeout(timer);c.busy=false});
 }
 paintClock();
}
function clockText(seconds){
 const s=Math.max(0,Math.floor(seconds));
 return String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0");
}
function paintClock(){
 const c=clockTrack;if(!c)return;
 const pos=c.position?Math.min(c.end,Math.max(0,c.position())):c.origin===null?null:Math.min(c.end,Math.max(0,(Date.now()-c.origin)/1000));
 const mix=c.end-c.fade,active=pos!==null&&pos>=mix;
 set("songLength",clockText(c.length));set("songPosition",pos===null?"–":clockText(pos));
 set("songLeft",pos===null?"–":clockText(Math.ceil(c.end-pos)));
 $("miniLeft").hidden=pos===null;
 if(pos!==null)set("miniLeft","−"+$("songLeft").textContent);
 set("fadeLabel",active?"Im Mix":pos===null?"Mix ab":"Mix in");
 set("fadeIn",clockText(pos===null?mix:Math.ceil((active?c.end:mix)-pos)));
 $("songProgress").style.width=((pos||0)*100/c.end)+"%";
 $("fadeZone").style.width=(100*c.fade/c.end)+"%";
 set("clockSync",c.read?"Teststream · Playerzeit":c.matched?"≈ Live-Abgleich":pos!==null?"≈ Nach Titelwechsel":c.phase||"Warte auf Titelwechsel");
 const when=c.read?Date.now()-c.read()*1000:c.origin+mix*1000;
 set("mixAt",(pos===null?"Ab "+clockText(mix):"Mix ≈ "+time(new Date(when)))+" · "+c.fade.toFixed(1)+" s");
}
let studioData, scene, audition, closeUp=false;
let channelStamp="",channelRunning=false;
try{$("preferTest").checked=localStorage.getItem("musicx.preferTest")==="1"}catch{}
$("preferTest").onchange=()=>{
 const enabled=$("preferTest").checked;
 try{
  localStorage.setItem("musicx.preferTest",enabled?"1":"0");
  set("preferNote",enabled?"Gespeichert · bei inaktivem Testsender startet der Hauptstream.":"Gespeichert · Hauptstream bevorzugt.");
 }catch{set("preferNote","Auswahl gilt nur in diesem Tab.")}
 if(active&&!!hearingTest()!==(enabled&&testAvailable))switchChannel(enabled&&testAvailable);
};
async function channelCall(action,stamp=""){
 const r=await fetch("/api/test-channel/"+action,{method:"POST",headers:{"X-MusiCX":"test-channel","X-Mix-ID":stamp}});
 if(!r.ok)throw Error();
 return r;
}
async function channelStatus(){
 if(location.hash!=="#studio")return;
 try{
  const d=await (await fetch("/api/test-channel",{cache:"no-store"})).json();
  const p=hearingTest()?studioData?.testWindow?.plan:d.plan,c=d.comparison;
  channelRunning=["starting","live","stopping"].includes(d.status);
  channelStamp=c?.stamp||"";
  $("channelPower").textContent=channelRunning?"Testsender stoppen":"Testsender starten";
  $("channelTest").disabled=d.status!=="live";
  for(const id of ["channelA","channelB","channelGood","channelBad"])$(id).disabled=!c;
  const label={off:"Aus",starting:"Startet …",stopping:"Stoppt …",live:"Live",error:"Fehler"}[d.status];
  set("channelLoad",label+(d.core!=null?" · "+d.core+" % eines Kerns · Spitze "+d.peakMiB+" MiB":""));
  const mode={swap:"Basswechsel",blend:"Weicher Basswechsel",none:"Klassisch"};
  set("channelPair",p&&channelRunning?"Test · "+p.titles.join(" → ")+" · "+mode[p.mode]+" · "+p.reason+" · "+p.seconds+" s Berechnung":"Lokaler Testkanal · unabhängig vom Hauptsender");
  const points=c?.measured?.filter(Number.isFinite)||[];
  const quality=points.length?" · vor EQ max. "+Math.max(...points.map(Math.abs))+" ms ("+points.length+"/5)":" · Beatversatz unklar";
  set("channelLast",c?c.titles.join(" → ")+" · "+mode[c.mode]+quality:"Vergleich nach dem ersten Übergang");
 }catch{set("channelLoad","Teststatus nicht erreichbar")}
}
$("channelPower").onclick=async()=>{
 try{await channelCall(channelRunning?"stop":"start");await channelStatus()}
 catch{set("channelNote","Testsender nicht erreichbar")}
};
function switchChannel(test){
 const mount=test?"/musicx-test.mp3":"/musicx.mp3";
 const same=pendingMount===mount||active&&audio?.src.split("?")[0].endsWith(mount);
 if(active||pendingMount)stop();
 if(!same)requestLive(false,mount);
 set("channelNote",same?"Wiedergabe gestoppt":test?"Teststream":"Hauptstream");
}
$("channelMain").onclick=()=>switchChannel(false);
$("channelTest").onclick=()=>switchChannel(true);
for(const [id,key] of [["channelGood","like"],["channelBad","dislike"]])$(id).onclick=async()=>{
 try{await channelCall(key,channelStamp);set("channelNote","Testübergang bewertet")}
 catch{set("channelNote","Vergleich hat gewechselt. Erneut prüfen.")}
};
for(const [id,key] of [["channelA","a"],["channelB","b"]])$(id).onclick=async()=>{
 const same=audition?.compare===key;
 if(audition)stopMix();
 if(same)return;
 if(active||pendingMount)stop();
 const run=audition={compare:key,ctx:new AudioContext(),abort:new AbortController()};
 startVolume();
 previewLoading(run,$(id));
 try{
  const stamp=channelStamp;
  await run.ctx.resume();
  const r=await channelCall(key,stamp);
  const buffer=await run.ctx.decodeAudioData(await r.arrayBuffer());
  if(audition!==run)return;
  const src=run.ctx.createBufferSource();
  src.buffer=buffer;
  run.output=run.ctx.createGain();run.output.gain.value=Number($("volume").value)/100;
  src.connect(run.output);run.output.connect(run.ctx.destination);
  src.onended=()=>{if(audition===run)stopMix()};
  src.start();
  previewReady(run);
  set("channelNote",key==="a"?"A · klassische Referenz mit denselben Mixpunkten":"B · Mitschnitt des Testsenders");
 }catch{if(audition===run){stopMix();set("channelNote","Vergleich derzeit nicht verfügbar")}}
};
window.addEventListener("hashchange",()=>{
 if(audition?.compare)stopMix();
 if(location.hash!=="#studio"&&hearingTest()&&!$("preferTest").checked)stop();
 channelStatus();
});
setInterval(channelStatus,4000);
channelStatus();
let pilotMode="classic";
async function pilotSettings(save=false){
 const select=$("pilotMode"),button=$("pilotSave");
 select.disabled=button.disabled=true;
 try{
  const res=await fetch("/api/mix-policy",{cache:"no-store",signal:AbortSignal.timeout(5000),
   ...(save?{method:"POST",headers:{"Content-Type":"application/json","X-MusiCX":"mix-policy"},
    body:JSON.stringify({mode:select.value})}:{})});
  if(!res.ok)throw Error();
  const mode=(await res.json()).mode;
  pilotMode=["adaptive","prefer"].includes(mode)?mode:"classic";
  $("shadowListen").disabled=false;
  set("pilotStatus",save?"Gespeichert · nur Vorhören":"");
 }catch{
  pilotMode="classic";
  $("shadowListen").disabled=true;
  set("pilotStatus","Einstellung nicht bestätigt · lokal klassisch");
 }
 select.value=pilotMode;
 select.disabled=button.disabled=false;
 if(scene?.ratings)showPilot(scene);
}
$("pilotSave").onclick=()=>pilotSettings(true);
$("pilotMode").onchange=()=>{
 $("shadowListen").disabled=!audition?.shadow;
 set("pilotStatus","Vor dem Test speichern");
};
$("shadowListen").onclick=async()=>{
 if(audition?.shadow){stopMix();return}
 if(audition)stopMix();
 if(active||pendingMount)stop();
 const run=audition={shadow:true,ctx:new AudioContext(),abort:new AbortController()};
 startVolume();
 previewLoading(run,$("shadowListen"));
 set("shadowStatus","Erzeuge MP3 aus dem Sendepuffer …");
 try{
  await run.ctx.resume();
  const res=await fetch("/api/shadow-mix",{method:"POST",headers:{"X-MusiCX":"shadow"},signal:run.abort.signal});
  if(!res.ok)throw Error(res.status);
  const detail=JSON.parse(res.headers.get("X-MusiCX-Mix"));
  const decoded=await run.ctx.decodeAudioData(await res.arrayBuffer());
  if(audition!==run)return;
  const src=run.ctx.createBufferSource();
  src.buffer=decoded;
  run.output=run.ctx.createGain();
  run.output.gain.value=Number($("volume").value)/100;
  src.connect(run.output);run.output.connect(run.ctx.destination);
  src.onended=()=>{if(audition===run)stopMix()};
  src.start();
  previewReady(run);
  const name={none:"Klassisch",swap:"Basswechsel",blend:"Weicher Basswechsel"}[detail.mode];
  const timing=detail.point!=null?" · Wechsel bei Mix +"+detail.point.toFixed(2)+" s":"";
  set("shadowStatus",detail.titles.join(" → ")+" · "+name+timing+" · "+detail.reason);
 }catch(error){
  if(audition!==run)return;
  stopMix();
  set("shadowStatus",error.message==="409"?"Test läuft bereits. Später nochmals versuchen.":"Kein MP3-Test verfügbar. Sendepaar und Decoder prüfen.");
 }
};
window.addEventListener("hashchange",()=>{if(audition?.shadow)stopMix()});
window.addEventListener("focus",()=>{
 if(location.hash==="#studio"&&!$("pilotSave").disabled&&!audition)pilotSettings();
});
pilotSettings();
function mixBounds(a,b,analysis){
 const length=a.ms/1000;
 const named=a.outro_ms/1000;
 const detected=analysis?.outro;
 let limit=null;
 if(named>=12&&named<length)limit=named;
 else if(Math.abs(analysis?.seconds-length)<=1&&detected>=Math.max(12,length*2/3)&&detected<length)limit=detected;
 return {length,second:b.ms/1000,limit};
}
function mixError(draft,bounds){
 const {out,fade,start}=draft;
 if(![out,fade,start].every(Number.isFinite))return "Alle drei Zeiten in Sekunden eingeben.";
 if(fade<1||fade>16)return "Die Blende muss zwischen 1 und 16 Sekunden dauern.";
 if(out<4||out+fade>bounds.length+.00001)return "Deck A braucht vier Sekunden Vorlauf und Platz für die Blende.";
 if(bounds.limit!==null&&out>bounds.limit+.00001)return "Die Blende muss spätestens am Outro beginnen.";
 if(start<0||start+fade+4>bounds.second+.00001)return "Einstieg auf Deck B prüfen. Vier Sekunden Nachlauf freihalten.";
 return "";
}
function mixKey(a,b){
 return ["musicx.mix.v1",a.id,a.ms,b.id,b.ms].join(":");
}
function defaultDraft(plan,bounds){
 const fade=Math.round(Math.min(16,Math.max(1,plan.fade))*1000)/1000;
 const out=Math.min(plan.end-fade,bounds.limit??bounds.length,bounds.length-fade);
 return {out:Math.floor((out+1e-8)*1000)/1000,fade,
  start:Math.round(plan.start*1000)/1000};
}
function mixStatus(text,error=false){
 $("editStatus").textContent=text;
 $("editStatus").dataset.error=String(error);
}
function fillDraft(draft){
 $("editOut").value=draft.out.toFixed(3);
 $("editFade").value=draft.fade.toFixed(3);
 $("editIn").value=draft.start.toFixed(3);
}
function readDraft(){
 return {out:$("editOut").valueAsNumber,fade:$("editFade").valueAsNumber,start:$("editIn").valueAsNumber};
}
function selectMix(custom,save=false){
 const s=scene;
 if(!s)return;
 stopMix();
 const d=readDraft(),error=mixError(d,s.bounds);
 $("usePlan").setAttribute("aria-pressed",String(!custom));
 $("useDraft").setAttribute("aria-pressed",String(custom));
 $("outStamp").textContent=Number.isFinite(d.out)?clockText(d.out)+" · s":"–";
 const delta=Math.round((d.start-s.plan.start)*1000);
 $("inDelta").textContent=Number.isFinite(delta)?(delta>0?"+":"")+delta+" ms":"–";
 s.custom=custom;
 const locked=!s.waves?.every(Boolean)||!!(custom&&error);
 for(const id of ["transition","likeMix","dislikeMix"])$(id).disabled=locked;
 $("feedback").inert=locked;
 $("bassPoint").inert=locked;$("bassManual").inert=locked;$("bassMode").disabled=locked;
 $("listenMix").disabled=!s.waves?.every(Boolean)||!!(custom&&error);
 $("pilotListen").disabled=locked;
 showEntryCompare(locked?null:s);
 if(locked){s.ratings=null;set("pilotReason","")}
 $("syncListen").disabled=true;
 $("syncBeatA").disabled=$("syncBeat").disabled=locked||custom;
 if(s.records)paintBeats(s);
 if(locked){
  s.syncPlan=null;$("phasePanel").hidden=true;
  set("syncInfo","Sync benötigt zwei Wellenformen und gültige Mixpunkte.");
 }
 if(custom&&error){
  mixStatus(error,true);set("mixMessage","Ungültige Eingabe · letzte gültige Darstellung");return;
 }
 if(custom&&save){
  try{
   localStorage.setItem(s.storage,JSON.stringify(d));s.saved=true;
   mixStatus("Für dieses Titelpaar im Browser gespeichert");
  }catch{mixStatus("Nur für diese Ansicht · Speicher nicht verfügbar",true)}
 }else if(custom)mixStatus(s.saved?"Gespeicherte Variante":"Entwurf · Änderungen werden lokal gespeichert");
 else if(s.historyNumber)mixStatus("Mixpunkte aus Messung #"+s.historyNumber);
 else mixStatus(s.saved?"Auto-DJ aktiv · Eigener Mix bleibt gespeichert":"Auto-DJ aktiv · Werte zum Anpassen ändern");
 s.end=custom?d.out+d.fade:s.plan.end;
 s.start=custom?d.start:s.plan.start;
 s.fade=custom?d.fade:s.plan.fade;
 s.summary=custom?"Eigener Mix · nur lokale Vorschau":s.plan.summary;
 set("inspectMode",custom?"Eigener Mix · "+s.fade.toFixed(3)+" s":s.plan.mode);
 set("exitA","A · Blende "+clockText(s.end-s.fade+.00001)+" → "+clockText(s.end));
 set("enterB","B · Einstieg "+s.start.toFixed(3)+" s");
 set("mixMessage",s.summary);updateStyle(s);drawNeedle();
 if(!locked)prepareSync(s);
}
function prepareEditor(s){
 const [a,b]=s.tracks;
 s.storage=mixKey(a,b);
 s.plan={start:s.start,end:s.end,fade:s.fade,summary:s.summary,mode:$("inspectMode").textContent};
 s.bounds=mixBounds(a,b,s.analysis);
 let draft;
 try{
  const saved=JSON.parse(localStorage.getItem(s.storage));
  if(saved&&!mixError(saved,s.bounds)){draft=saved;s.saved=true}
 }catch{}
 fillDraft(draft||defaultDraft(s.plan,s.bounds));
 $("toOutro").disabled=s.bounds.limit===null;
 $("toOutro").textContent=s.bounds.limit===null?"Kein Outro erkannt":"Outro bei "+clockText(s.bounds.limit);
 $("editOut").max=s.bounds.limit??s.bounds.length;
 $("editIn").max=s.bounds.second;
 s.bpm=s.grid[0]?.bpm||a.bpm;
 for(const el of $("beatChoices").querySelectorAll("button")){
  const seconds=60*Number(el.dataset.beats)/s.bpm;
  el.disabled=!Number.isFinite(seconds)||seconds<1||seconds>16;
 }
 $("editMix").disabled=!s.waves.every(Boolean);
 if($("editMix").disabled){$("mixEditor").hidden=true;$("editMix").setAttribute("aria-expanded","false");return}
 selectMix(!s.testWindow&&!!draft&&!$("mixEditor").hidden);
}
$("editMix").onclick=()=>{
 const open=$("mixEditor").hidden;
 $("mixEditor").hidden=!open;
 $("editMix").setAttribute("aria-expanded",String(open));
 if(open&&scene.saved&&!scene.historyNumber)selectMix(true);
 else if(!open)selectMix(false);
};
function restorePlan(){
 if(!scene?.waves?.every(Boolean))return;
 if(scene.historyNumber){
  scene.shift=0;
  applyProbePreset(scene.recordedMode);
 }
 selectMix(false);
}
$("restoreProbe").onclick=$("usePlan").onclick=restorePlan;
$("useDraft").onclick=()=>selectMix(true);
for(const id of ["editOut","editFade","editIn"])$(id).oninput=()=>selectMix(true,true);
for(const el of $("mixEditor").querySelectorAll("[data-field]"))el.onclick=()=>{
 const field=$(el.dataset.field);
 const current=Number.isFinite(field.valueAsNumber)?field.valueAsNumber:0;
 field.value=(current+Number(el.dataset.by)).toFixed(3);
 selectMix(true,true);
};
for(const el of $("beatChoices").querySelectorAll("button"))el.onclick=()=>{
 const fade=60*Number(el.dataset.beats)/scene.bpm;
 $("editFade").value=fade.toFixed(3);
 if($("editOut").valueAsNumber+fade>scene.bounds.length)
  $("editOut").value=(scene.bounds.length-Number($("editFade").value)).toFixed(3);
 selectMix(true,true);
};
$("toOutro").onclick=()=>{
 $("editOut").value=scene.bounds.limit.toFixed(3);
 const space=scene.bounds.length-scene.bounds.limit;
 if($("editFade").valueAsNumber>space)$("editFade").value=space.toFixed(3);
 selectMix(true,true);
};
$("clearMix").onclick=()=>{
 try{localStorage.removeItem(scene.storage)}catch{mixStatus("Speicher nicht verfügbar",true);return}
 scene.saved=false;scene.shift=0;$("transition").value="fade";$("bassMode").value="none";$("bassA").value=$("bassB").value="-24";
 fillDraft(defaultDraft(scene.plan,scene.bounds));
 restorePlan();
};
function gradeFor(ms){
 return !Number.isFinite(ms)?"":Math.abs(ms)<=20?"good":Math.abs(ms)<=40?"check":"poor";
}
function harmony(a,b){
 const parse=k=>/^(1[0-2]|[1-9])([AB])$/.exec(k);
 const x=parse(a),y=parse(b);
 if(!x||!y)return "Tonarten nicht vergleichbar";
 const diff=Math.abs(Number(x[1])-Number(y[1]));
 const compatible=!diff||(x[2]===y[2]&&(diff===1||diff===11));
 return a+" → "+b+(compatible?" · kompatibel":" · gegenhören");
}
function matchProbe(row,s){
 if(!row?.transition||!Array.isArray(row.transition)||row.transition.length!==5)return "Ohne Paarzuordnung";
 const [a,b,end,start,fade]=row.transition;
 if(!s||a!==s.tracks[0].id||b!==s.tracks[1].id)return "Anderes Titelpaar";
 const plan=s.plan||s;
 return end===plan.end&&start===plan.start&&fade===plan.fade?"Passend zum Auto-DJ-Plan":"Gleiches Paar · andere Mixpunkte";
}
function lengthReason(p,mix){
 if(!p?.beats)return mix?.reason||"Standardblende ohne sicheren Beat-Abgleich";
 const label=p.beats+" Beats · "+p.fade.toFixed(2)+" s";
 if(p.beats===32)return label+" · längste Stufe";
 const n=2*p.beats;
 if(p.fade*2>16.00001)return label+" · "+n+" Beats dauern über 16 s";
 // Drift is rounded to ms and represents half the phase change.
 if(4*(p.drift-.5)>105)return label+" · "+n+" Beats überschreiten 105 ms Phasenänderung";
 const a=mix?.analysis,b=mix?.nextAnalysis;
 if(p.fade*2>=Math.min(a?.seconds,b?.seconds)/3)return label+" · "+n+" Beats belegen mindestens ein Drittel eines Titels";
 if(a?.seconds-a?.outro+b?.intro<p.fade*1.2)return label+" · Intro und Outro für "+n+" Beats zu kurz";
 return label+" · längste passende Stufe laut Plan";
}
let latestProbe=null;
function explainMix(s,mix){
 const [a,b]=s.tracks,p=mix?.pair;
 const ms=p?.beats?p.drift:null,grade=gradeFor(ms);
 $("planGrade").dataset.grade=grade;
 $("planGrade").textContent=(s.testSource?"Test vor EQ · ":"Plan · ")+({good:"geringe Abweichung",check:"prüfen",poor:"auffällig"}[grade]||"keine Schätzung");
 const limit=mixBounds(a,b,mix?.analysis).limit;
 const delta=limit===null?null:Math.round((s.end-s.fade-limit)*1000);
 const tempo=a.bpm>0&&b.bpm>0?a.bpm+" → "+b.bpm+" BPM · Δ "+Math.abs(a.bpm-b.bpm).toFixed(1):"Tempo nicht verfügbar";
 const rows=[
  ["Tempo",tempo],
  ["Länge",s.testSource?p.fade.toFixed(2)+" s · "+p.reason:lengthReason(p,mix)],
  ["Mixpunkte",s.historyNumber?"Aus Messprotokoll":p?.cue?"Verbindlicher Cue":
   p?.energyCue?"Energy-Marke · Empfehlung":
   p?.phraseBars?"Geschätzter Phrasenbeginn · A "+p.phraseBars[0]+" / B "+p.phraseBars[1]+" Takte":
   p?.barEstimated?"Geschätzte Takt-Eins":"Automatisch gewählt"],
  ["Outro A",delta===null?"Keine sichere Marke":delta===0?"Start am Outro":(Math.abs(delta)/1000).toFixed(3)+" s "+(delta>0?"nach dem Outro":"vor dem Outro")],
  ["Camelot · ergänzender Hinweis",harmony(a.key,b.key)],
  ["Gesang",vocalLabel(s,s)]
 ];
 $("criteria").replaceChildren(...rows.map(([name,text])=>{
  const box=document.createElement("div"),title=document.createElement("strong");
  if(name==="Outro A"&&delta>0)box.className="lateOutro";
  title.textContent=name;box.append(title,text);return box;
 }));
 if(latestProbe)$("probeMatch").textContent=s.testSource?"Messung des Hauptsenders":matchProbe(latestProbe,s);
}
function probeReading(row){
 const ms=row?.deck_b_ms;
 if(!Number.isSafeInteger(row?.number)||row.number<1)throw Error();
 if(row.reliable!==true||!Number.isFinite(ms))return {grade:"",text:"#"+row.number+" · unsicher"};
 const grade=gradeFor(ms);
 const label={good:"gering",check:"prüfen",poor:"auffällig"}[grade];
 return {grade,text:"#"+row.number+" · B "+(ms>0?"+":"")+ms.toLocaleString("de-CH")+" ms · "+label};
}
function showProbe(row){
 const result=probeReading(row);
 latestProbe=row;$("probeMatch").textContent=scene?.testSource?"Messung des Hauptsenders":matchProbe(row,scene);
 $("probeResult").dataset.grade=result.grade;
 $("probeResult").textContent=result.text;
}
let probeRows=[],probeRevision=0,probeSignature=null,probeRequest=0;
function probeSummary(rows){
 if(!Array.isArray(rows)||rows.length>100)throw Error();
 const values=[];
 let target=null;
 for(const [i,r] of rows.entries()){
  probeReading(r);
  if(r.number!==i+1||typeof r.reliable!=="boolean"||
     (r.reliable?!Number.isFinite(r.deck_b_ms):r.deck_b_ms!==null))throw Error();
  if(r.reliable)values.push(r.deck_b_ms);
  if(Number.isInteger(r.target)&&r.target>=r.number&&r.target<=100)target=r.target;
 }
 values.sort((a,b)=>a-b);
 const mid=Math.floor(values.length/2);
 const median=values.length?(values[mid]+values[Math.floor((values.length-1)/2)])/2:null;
 const worst=values.length?Math.max(Math.abs(values[0]),Math.abs(values.at(-1))):null;
 return {target:target>=rows.length?target:null,valid:values.length,median,worst};
}
function probeModeLabel(mode){
 if(mode==="swap")return "Basswechsel";
 if(mode==="blend")return "Weicher Basswechsel";
 if(mode==="none")return "Klassisch";
 return "";
}
function applyProbePreset(mode){
 const bass=mode==="swap"||mode==="blend";
 $("transition").value=bass?"bass":"fade";
 $("bassMode").value=bass?mode:"none";
}
function probeDetails(row){
 const parts=[];
 const label=probeModeLabel(row.mode);
 if(label)parts.push(label);
 if(Number.isFinite(row.bpm)&&row.bpm>0&&row.bpm<=400)parts.push(row.bpm.toLocaleString("de-CH",{maximumFractionDigits:2})+" BPM");
 if(Number.isInteger(row.beats)&&row.beats>0&&row.beats<=1024)parts.push(row.beats+" Beats");
 return parts.join(" · ");
}
function probePosition(row){
 if(row.reliable!==true||!Number.isFinite(row.deck_b_ms))return null;
 return Math.min(100,Math.max(0,50+row.deck_b_ms*50/60));
}
function probePoints(row){
 const key=row.transition;
 if(!Array.isArray(key)||key.length!==5||!key.slice(0,2).every(id=>typeof id==="string"&&/^[a-f0-9]{24}$/.test(id)))return null;
 const [a,b,end,start,fade]=key;
 if(![end,start,fade].every(Number.isFinite)||end<fade||start<0||fade<1||fade>16.001)return null;
 return {a,b,end,start,fade};
}
function probeReplay(pair,timing,seconds){
 if(!timing||!["swap","blend"].includes(pair.mode))return null;
 const {barTimes:a,sourceBars:b,point,returnSeconds:ramp,tail}=timing;
 if(!Array.isArray(a)||!Array.isArray(b)||a.length!==b.length||a.length<2||a.length>17)return null;
 if(![...a,...b,point,ramp,tail].every(v=>Number.isFinite(v)&&v>=0&&v<=60))return null;
 if(a[0]!==0||b[0]!==0||point<=0||point>=pair.fade||Math.abs(a.at(-1)-pair.fade)>=.0001||
    ramp<=0||tail<ramp||tail>40)return null;
 for(let i=1;i<a.length;i++){
  const dt=a[i]-a[i-1],rate=(b[i]-b[i-1])/dt;
  if(dt<1||dt>5||rate<.75||rate>1.25)return null;
 }
 const warp=tempoWarp(a,b,ramp);
 if(!Number.isFinite(seconds)||pair.start+warp.at(pair.fade+tail)+.05>seconds)return null;
 return {barTimes:a,warp,tail,point};
}
function recordedView(s){
 if(!s?.recording||s.custom)return s;
 const {barTimes,warp,tail}=s.recording;
 return {...s,barTimes,warp,tail,replay:true,
  grid:s.grid.map((grid,i)=>grid?{...grid,first:i?s.start:s.end-s.fade}:grid)};
}
function entryPreview(s,bars){
 if(!s?.historyNumber||!s.recording||s.custom||![4,8,16].includes(bars))return null;
 const bpm=s.grid[1]?.bpm;
 if(!Number.isFinite(bpm)||bpm<65||bpm>200||s.grid[1].weak)return null;
 const start=s.start+bars*240/bpm;
 const {warp,tail}=s.recording;
 if(!(start+warp.at(s.fade+tail)+.05<=s.tracks[1].ms/1000))return null;
 // Keep the measured tempo curve and bass point. Never attach a simulated take to a probe.
 return {...recordedView({...s,start}),entryBars:bars,probe:null};
}
function showEntryCompare(s){
 let visible=false;
 for(const n of [4,8,16]){
  const button=$("entry"+n),view=entryPreview(s,n);
  button.hidden=!view;
  if(!view)continue;
  visible=true;
  button.textContent="+"+n+" Takte · "+view.start.toFixed(2)+" s";
 }
 $("entryCompare").hidden=!visible;
 $("listenMix").textContent=visible?"Basis vorhören":"Mix vorhören";
}
async function openProbe(row){
 const p=probePoints(row);
 if(!p)return;
 const revision=++probeRevision;
 set("probeNote","Lade Titelpaar …");
 try{
  const response=await fetch("/api/probes/"+p.a+"/"+p.b,{signal:AbortSignal.timeout(8000)});
  if(!response.ok)throw Error();
  const [a,b]=await response.json();
  if(revision!==probeRevision||location.hash!=="#studio")return;
  if(a.id!==p.a||b.id!==p.b||!(p.end<=a.ms/1000+.001&&p.start+p.fade<=b.ms/1000+.001))throw Error();
  p.mode=probeMode(row);
  p.probe=row;
  p.recording=probeReplay(p,row.timing,b.ms/1000);
  const timing=p.recording?"Bass bei +"+p.recording.point.toFixed(3)+" s · Rückführung "+p.recording.warp.ramp.toFixed(1)+" s":
   p.mode==="none"?"lokal rekonstruiert":"Näherung ohne aufgezeichneten Tempoverlauf";
  const description="Messung #"+row.number+" · "+(probeModeLabel(p.mode)||"Blendenart fehlt, klassische Vorschau")+" · "+timing;
  inspect({current:a,queue:[b],live:true,mix:{pair:p,analysis:a.analysis,nextAnalysis:b.analysis,
   reason:description}},true,row.number);
  set("probeNote","«Mix vorhören» nutzt die lokalen Titel und Mixpunkte. Der Auto-DJ berechnet eine eigene Variante.");
  $("mixPanel").scrollIntoView({block:"nearest"});
 }catch{if(revision===probeRevision)set("probeNote","Titelpaar oder passende Mixpunkte nicht verfügbar.")}
}
function probeMode(row){
 return ["swap","blend","none"].includes(row.mode)?row.mode:"unknown";
}
function probeModeStats(rows){
 const groups=new Map([["all",rows]]);
 for(const row of rows){
  const key=probeMode(row);
  if(!groups.has(key))groups.set(key,[]);
  groups.get(key).push(row);
 }
 const stats=new Map();
 for(const [mode,items] of groups){
  const offsets=items.filter(r=>r.reliable===true&&Number.isFinite(r.deck_b_ms))
   .map(r=>Math.abs(r.deck_b_ms)).sort((a,b)=>a-b);
  const n=offsets.length;
  const median=n?(offsets[Math.floor((n-1)/2)]+offsets[Math.floor(n/2)])/2:null;
  stats.set(mode,{total:items.length,valid:n,median});
 }
 return stats;
}
function probePhase(row){
 if(!["swap","blend"].includes(row.mode))return null;
 const points=row.beatPhase?.measured,bpm=row.beatPhase?.bpm;
 if(!Array.isArray(points)||points.length!==5||
    !points.every(v=>v===null||(Number.isInteger(v)&&Math.abs(v)<=500)))return null;
 const valid=points.filter(Number.isFinite);
 const peak=valid.length?Math.max(...valid.map(Math.abs)):null;
 const tempo=Array.isArray(bpm)&&bpm.length===2&&bpm.every(v=>Number.isFinite(v)&&v>0&&v<=400)
  ?"A "+bpm[0].toLocaleString("de-CH")+" · B "+bpm[1].toLocaleString("de-CH")+" BPM":"";
 return {points,peak,tempo,count:valid.length,check:valid.length<5||peak>20};
}
function probeLevels(row){
 const v=row.streamDbfs;
 if(row.reliable!==true||!Number.isFinite(row.deck_b_ms)||Math.abs(row.deck_b_ms)>60||
    !Array.isArray(v)||v.length!==3||!v.every(x=>Number.isFinite(x)&&x>=-91&&x<=0))return null;
 const [before,mid,after]=v.map(x=>Math.round(x*10));
 const check=Math.max(before,mid,after)-Math.min(before,mid,after)>40;
 const findings=[];
 const delta=after-before;
 if(Math.abs(delta)>40)findings.push("danach "+(Math.abs(delta)/10).toFixed(1)+" dB "+(delta<0?"leiser":"lauter"));
 if(mid<Math.min(before,after)-40)findings.push("Senke in der Mitte");
 if(mid>Math.max(before,after)+40)findings.push("Spitze in der Mitte");
 const text="Stream vor / Mitte / nach · "+v.map(x=>x.toFixed(1)).join(" / ")+" dBFS RMS"+
   (check?" · Pegel prüfen · "+(findings.join(" · ")||"Schwankung über 4 dB"):"");
 return {text,check};
}
function phaseReadings(phase){
 const panel=document.createElement("details"),summary=document.createElement("summary");
 panel.className="probePhase";
 const peak=phase.peak===null?"unklar":"max. "+phase.peak+" ms";
 summary.textContent=["Beatphase vor EQ",peak,phase.count+"/5 verwertbar",phase.tempo].filter(Boolean).join(" · ");
 summary.dataset.grade=phase.peak>40?"poor":phase.check?"check":"good";
 panel.append(summary);
 const grid=document.createElement("div");
 phase.points.forEach((ms,i)=>{
  const cell=document.createElement("span"),value=document.createElement("b");
  value.textContent=ms===null?"unklar":(ms>0?"+":"")+ms+" ms";
  value.dataset.grade=gradeFor(ms);
  cell.append(["Start","25 %","Mitte","75 %","Ende"][i],value);
  grid.append(cell);
 });
 panel.append(grid);
 return panel;
}
function stepProbeMode(panel,event){
 const keys=["ArrowLeft","ArrowRight","Home","End"];
 if(!keys.includes(event.key)||event.altKey||event.ctrlKey||event.metaKey)return;
 const buttons=Array.from(panel.querySelectorAll("button")).filter(b=>!b.hidden);
 const index=buttons.indexOf(event.target);
 if(index<0)return;
 event.preventDefault();
 const next=event.key==="Home"?0:event.key==="End"?buttons.length-1:
  (index+(event.key==="ArrowRight"?1:-1)+buttons.length)%buttons.length;
 buttons[next].focus();
 buttons[next].click();
}
function updateProbeModes(rows,reset){
 const panel=$("probeModes"),stats=probeModeStats(rows);
 panel.hidden=rows.length===(stats.get("unknown")?.total||0);
 const selected=reset||panel.hidden||!stats.has(panel.dataset.selected)?"all":panel.dataset.selected;
 panel.dataset.selected=selected;
 for(const button of panel.querySelectorAll("button")){
  const mode=button.dataset.mode,stat=stats.get(mode);
  button.hidden=!stat;
  button.setAttribute("aria-pressed",String(selected===mode));
  if(stat)button.querySelector("span").textContent=stat.valid+" / "+stat.total+" · "+
   (stat.median===null?"—":stat.median.toLocaleString("de-CH")+" ms");
 }
 return selected;
}
function renderProbes(rows,manual,reset=false){
 const {target,valid,median,worst}=probeSummary(rows);
 const selected=updateProbeModes(rows,reset);
 $("probeModesHint").hidden=!rows.length||!$("probeModes").hidden;
 set("probeModesHint",manual?"Die Datei enthält keine Angaben zur Blendenart.":
  "Blendenarten fehlen im Live-Verlauf. Über «Messreihe laden» kannst du eine JSONL-Datei mit Blendenarten vergleichen.");
 probeRows=rows;
 $("probeAuto").hidden=!manual;
 if(manual){
  $("resumeProbe").hidden=true;
  set("probeState","Lokale Datei");
 }
 $("probeProgress").hidden=!target;
 if(target){$("probeProgress").max=target;$("probeProgress").value=rows.length}
 set("probeCount",(manual?"Datei · ":"")+rows.length+(target?" von "+target:" Messungen")+
  " · "+valid+" verwertbar"+(median==null?"":" · Median "+median.toLocaleString("de-CH")+" ms"+
  " · Max. Abweichung "+worst.toLocaleString("de-CH")+" ms"));
 if(rows.length){
  showProbe(rows.at(-1));
  if(manual)$("probeResult").textContent+=" · Datei";
 }
 else{
  latestProbe=null;set("probeResult","Keine Messung");set("probeMatch","");$("probeResult").dataset.grade="";
 }
 const list=$("probeRows");
 const expanded=new Set(Array.from(list.querySelectorAll(".probePhase[open]"),el=>el.dataset.key));
 list.replaceChildren();
 for(const row of [...rows].reverse()){
  if(selected!=="all"&&probeMode(row)!==selected)continue;
  const reading=probeReading(row);
  const phase=probePhase(row);
  const levels=probeLevels(row);
  if($("probeFilter").checked&&reading.grade==="good"&&!phase?.check&&!levels?.check)continue;
  const line=document.createElement("div"),label=document.createElement("span");
  label.className="ampel";label.dataset.grade=reading.grade;
  label.textContent=reading.text;
  line.append(label);
  const meter=document.createElement("span"),pos=probePosition(row);
  meter.className="probeMeter";
  meter.setAttribute("aria-hidden","true");
  if(pos!==null){
   meter.dataset.grade=reading.grade;
   meter.style.setProperty("--pos",pos+"%");
   meter.title="Skala von −60 bis +60 ms · grössere Abweichungen am Rand";
  }
  const info=document.createElement("span");
  info.className="probeDetails";
  const p=probePoints(row);
  info.textContent=[probeDetails(row),levels?.text,p?p.fade.toLocaleString("de-CH",{maximumFractionDigits:1})+" s":"Ohne Mixpunkte",
    row.resumed||row.resumed_from?"Fortsetzung":""].filter(Boolean).join(" · ");
  line.append(meter,info);
  if(p){
   const button=document.createElement("button");
   button.textContent="Im Inspector öffnen";
   button.setAttribute("aria-label","Messung "+row.number+" im Inspector öffnen");
   button.onclick=()=>openProbe(row);
   line.append(button);
  }
  if(phase){
   const panel=phaseReadings(phase);
   panel.dataset.key=JSON.stringify([row.number,row.mode,p,phase.points]);
   panel.open=!reset&&expanded.has(panel.dataset.key);
   line.append(panel);
  }
  list.append(line);
 }
 set("probeNote",!rows.length?"Keine Messungen vorhanden.":!list.childElementCount?"Keine passenden Messungen.":"");
}
function probeStateText(status){
 return {waiting:"Messung läuft · Warte auf ersten Titelwechsel …",
  running:"Messung läuft",complete:"Messziel erreicht",idle:"Messung beendet · Ziel unbekannt",
  paused:"Messung unterbrochen",changed:"Streamquelle gewechselt",unavailable:"Streamstatus fehlt",
  invalid:"Reihe nicht fortsetzbar",empty:"Noch keine Messwerte"}[status?.state]||"Status unbekannt";
}
async function refreshProbeState(){
 const button=$("resumeProbe");
 if(button.disabled||$("probeFile").dataset.manual)return;
 try{
  const response=await fetch("/api/probes/status",{cache:"no-store",signal:AbortSignal.timeout(6000)});
  if(!response.ok)throw Error();
  const status=await response.json();
  if(button.disabled||$("probeFile").dataset.manual)return;
  set("probeState",probeStateText(status));
  button.hidden=status.state!=="paused";
  if(!button.hidden)button.textContent="Fortsetzen · "+status.next+" bis "+status.goal;
 }catch{
  if(button.disabled||$("probeFile").dataset.manual)return;
  button.hidden=true;set("probeState","Status unbekannt");
 }
}
$("resumeProbe").onclick=async()=>{
 const button=$("resumeProbe");
 if(button.disabled||button.hidden||$("probeFile").dataset.manual)return;
 button.disabled=true;
 set("probeState","Starte Terminal …");
 try{
  const response=await fetch("/api/probes/resume",{method:"POST",headers:{"X-MusiCX":"resume"},
   signal:AbortSignal.timeout(30000)});
  if(!response.ok)throw Error();
  button.hidden=true;
  if(!$("probeFile").dataset.manual)set("probeState","Messung gestartet");
 }catch{
  if(!$("probeFile").dataset.manual)set("probeState","Start nicht bestätigt · Terminal prüfen");
 }finally{button.disabled=false}
};
async function refreshProbes(){
 if(location.hash!=="#studio"||document.hidden||$("probeFile").dataset.manual)return;
 refreshProbeState();
 const revision=probeRevision,request=++probeRequest;
 try{
  const response=await fetch("/api/probes",{cache:"no-store",signal:AbortSignal.timeout(4000)});
  if(!response.ok)throw Error();
  const rows=await response.json(),signature=JSON.stringify(rows);
  if(revision!==probeRevision||request!==probeRequest||signature===probeSignature)return;
  renderProbes(rows,false);probeSignature=signature;
 }catch{
  if(revision===probeRevision&&request===probeRequest){probeSignature=null;set("probeNote","Aktualisierung fehlgeschlagen. Messreihe als Datei laden.")}
 }
}
$("probeModes").onkeydown=e=>stepProbeMode($("probeModes"),e);
$("probeModes").onclick=e=>{
 const button=e.target.closest("button[data-mode]");
 if(!button)return;
 $("probeModes").dataset.selected=button.dataset.mode;
 renderProbes(probeRows,!!$("probeFile").dataset.manual);
};
$("probeFilter").onchange=()=>renderProbes(probeRows,!!$("probeFile").dataset.manual);
$("probeAuto").onclick=()=>{
 probeRevision++;delete $("probeFile").dataset.manual;probeSignature=null;
 renderProbes([],false);refreshProbes();
};
setInterval(refreshProbes,10000);
window.addEventListener("hashchange",()=>{probeRevision++;refreshProbes()});
refreshProbes();
$("probeFile").onchange=async e=>{
 const file=e.target.files[0];
 if(!file)return;
 e.target.value="";
 const revision=++probeRevision;
 try{
  if(file.size>1024*1024)throw Error();
  const rows=(await file.text()).trim().split(/\r?\n/).map(line=>JSON.parse(line));
  if(revision!==probeRevision)return;
  renderProbes(rows,true,true);e.target.dataset.manual="1";
 }catch{
  if(revision===probeRevision)set("probeNote","Keine gültige Messreihe. Bisherige Auswahl bleibt erhalten.");
 }
};
function bassTiming(s){
 if(s.barTimes?.length>1){
  // Both decks share A's output clock after stretching B.
  const bars=s.barTimes.length-1,center=bars*2;
  const min=1-center,max=center-1,shift=Math.max(min,Math.min(max,Math.round(s.shift||0)));
  const index=center+shift,bar=Math.floor(index/4);
  const beat=(s.barTimes[bar+1]-s.barTimes[bar])/4;
  return {point:s.barTimes[bar]+index%4*beat,shift,min,max,beat};
 }
 const bpm=s.grid[0]?.bpm||s.tracks?.[0]?.bpm;
 const beat=bpm>=40&&bpm<=300?60/bpm:null;
 const middle=s.fade/2,first=s.grid[0]?.first;
 let point=middle;
 if(beat&&Number.isFinite(first)){
  const origin=s.end-s.fade;
  const nearest=first+Math.round((origin+middle-first)/beat)*beat-origin;
  if(nearest>.01&&nearest<s.fade-.01)point=nearest;
 }
 const min=beat?Math.ceil((.01-point)/beat):0,max=beat?Math.floor((s.fade-.01-point)/beat):0;
 const shift=Math.max(min,Math.min(max,s.shift||0));
 return {point:point+shift*(beat||0),shift,min,max,beat};
}
function bassEnvelope(s,i){
 const {point,beat}=s.swap,mode=s.bassMode;
 const depth=mode==="manual"?(i?s.dbB:s.dbA):-24;
 const db=mode==="none"||mode===(i?"out":"in")?0:depth;
 const width=mode==="swap" ? .006 : mode==="blend" ? (beat||.5)/2 : null;
 const left=width===null?0:Math.max(0,point-width);
 const right=width===null?s.fade:Math.min(s.fade,point+width);
 return [[left,i?db:0],[right,i?0:db]];
}
function voteKey(s){
 return [s.storage,"vote",s.style,s.bassMode,...bassEnvelope(s,0).flat(),...bassEnvelope(s,1).flat(),s.end,s.start,s.fade].join(":")+(s.warp?":sync":"");
}
function reviewKey(){return scene.heardKey||voteKey(scene)}
function heardMeasurement(s){
 const r=s.probe;
 if(!r||!s.historyNumber||s.custom||s.pilot||s.shift||s.warp&&!s.replay||
    typeof r.plan_stamp!=="string"||!/^\d{1,24}$/.test(r.plan_stamp)||
    probeMode(r)==="unknown"||s.bassMode!==r.mode||s.style!==(r.mode==="none"?"fade":"bass"))return null;
 const p=probePoints(r);
 if(!p||p.a!==s.tracks[0].id||p.b!==s.tracks[1].id||p.end!==s.end||p.start!==s.start||p.fade!==s.fade)return null;
 const phase=probePhase(r);
 return {number:r.number,mode:r.mode,transition:r.transition,ms:r.reliable?r.deck_b_ms:null,
  phase:phase?{measured:phase.points}:null};
}
function linkHeardProbe(run,t){
 if(!run?.pendingProbe||t==null||t<run.linkAt||scene!==run.owner)return;
 scene.heardProbe=run.pendingProbe;
 run.pendingProbe=null;
 scene.heardKey+=":probe:"+scene.probe.plan_stamp;
 scene.heardLabel="Messung #"+scene.historyNumber+" · verknüpft";
 $("likeMix").disabled=$("dislikeMix").disabled=false;
 vote();
}
const issueInputs=Array.from($("issues").querySelectorAll("input"));
function vote(value){
 const key=reviewKey();
 try{
  let v=localStorage.getItem(key);
  if(value){
   v=value===v?null:value;
   if(v)localStorage.setItem(key,v);else localStorage.removeItem(key);
   if(v!=="dislikeMix")localStorage.removeItem(key+":issues");
  }
  const reasons=(localStorage.getItem(key+":issues")||"").split(",");
  for(const el of issueInputs)el.checked=reasons.includes(el.value);
  for(const id of ["likeMix","dislikeMix"])$(id).setAttribute("aria-pressed",String(v===id));
  $("voteStatus").textContent=[scene.heardLabel,v?"Im Browser gespeichert":""].filter(Boolean).join(" · ");
  if(value&&scene.ratings&&!audition)showPilot(scene);
  $("feedback").hidden=!v;$("issues").hidden=v!=="dislikeMix";
  $("reviewStatus").textContent="Studio-Eintrag je Variante ersetzen";
 }catch{$("feedback").hidden=true;$("voteStatus").textContent="Speicher gesperrt"}
}
function selectedIssues(){
 return issueInputs.filter(el=>el.checked).map(el=>el.value);
}
$("issues").onchange=()=>{
 try{
  localStorage.setItem(reviewKey()+":issues",selectedIssues().join(","));
  $("reviewStatus").textContent="Auswahl im Browser gespeichert";
 }catch{$("reviewStatus").textContent="Speicher gesperrt"}
};
function renderTotals(data){
 const counts=issueInputs.filter(el=>data.reasons[el.value]).map(el=>el.parentElement.textContent+" "+data.reasons[el.value]);
 $("totals").textContent=[data.good+" gelungen",data.bad+" unsauber",...counts].join(" · ");
 const list=$("linkedReviews");
 list.replaceChildren();
 for(const d of data.probes||[]){
  const phase=probePhase({mode:d.mode,beatPhase:d.phase});
  const negative=d.vote==="dislikeMix";
  const flag=negative&&Number.isFinite(d.ms)&&gradeFor(d.ms)==="good"&&phase&&!phase.check&&!d.approximate;
  const line=document.createElement("div"),title=document.createElement("b"),detail=document.createElement("span");
  title.textContent=(negative?"👎":"👍")+" #"+d.number+" · "+probeModeLabel(d.mode)+(d.approximate?" · Näherung":"");
  const reasons=issueInputs.filter(el=>d.reasons.includes(el.value)).map(el=>el.parentElement.textContent.trim());
  detail.textContent=["Start "+(d.ms==null?"unsicher":d.ms+" ms"),
   phase?"Vor EQ "+(phase.peak==null?"unklar":"max. "+phase.peak+" ms")+" ("+phase.count+"/5)":"",
   ...reasons].filter(Boolean).join(" · ");
  if(typeof mixEstimate==="function")detail.textContent+=" · "+mixEstimate(d,data.probes);
  line.append(title,detail);
  if(flag){
   const hint=document.createElement("strong");
   hint.textContent="Nachhören · trotz kleiner Abweichungen negativ bewertet";
   line.append(hint);
  }
  list.append(line);
 }
}
$("reviewStats").ontoggle=async()=>{
 if(!$("reviewStats").open)return;
 try{
  const response=await fetch("/api/reviews",{signal:AbortSignal.timeout(4000)});
  if(!response.ok)throw Error();
  renderTotals(await response.json());
 }catch{$("totals").textContent="Studio-Auswertung nicht erreichbar. Lokale Hörbewertungen bleiben im Browser."}
};
$("saveReview").onclick=async()=>{
 const key=reviewKey(),target=scene;
 const probe=target.heardProbe;
 $("saveReview").disabled=true;
 try{
  const vote=localStorage.getItem(key);
  const reasons=vote==="dislikeMix"?selectedIssues():[];
  const response=await fetch("/api/reviews",{method:"POST",signal:AbortSignal.timeout(5000),
   headers:{"Content-Type":"application/json","X-MusiCX":"review"},body:JSON.stringify({key,vote,reasons,probe})});
  if(!response.ok)throw Error();
  renderTotals(await response.json());
  if(target===scene&&reviewKey()===key&&vote===localStorage.getItem(key)&&reasons.join()===selectedIssues().join())
   $("reviewStatus").textContent=probe?"Mit Messung #"+probe.number+" im Studio gespeichert":"Im Studio gespeichert";
 }catch{
  if(target===scene&&reviewKey()===key)$("reviewStatus").textContent="Studio nicht erreichbar · Bewertung bleibt im Browser";
 }finally{$("saveReview").disabled=false}
};
$("likeMix").onclick=()=>vote("likeMix");
$("dislikeMix").onclick=()=>vote("dislikeMix");
function updateStyle(s){
 s.heardKey=s.heardLabel=s.heardProbe=null;
 s.style=$("transition").value;
 const view=recordedView(s);
 s.swap=bassTiming(view);s.shift=s.swap.shift;
 if(view.replay&&s.shift===0)s.swap.point=s.recording.point;
 s.bassMode=$("bassMode").value;
 for(const id of ["A","B"]){
  s["db"+id]=Number($("bass"+id).value);
  $("db"+id).textContent=s["db"+id]+" dB";
 }
 $("bassManual").hidden=s.bassMode!=="manual";
 $("bassPoint").hidden=!["swap","blend"].includes(s.bassMode);
 $("bassPrev").disabled=s.shift<=s.swap.min;
 $("bassNext").disabled=s.shift>=s.swap.max;
 $("bassTime").textContent="+"+s.swap.point.toFixed(3)+" s";
 $("styleHint").textContent={
  fade:"Lineare Blende · nur Vorschau",
  bass:"Gerundete Lautstärkekurven",
  down:"Deck A verliert die Höhen",
  up:"Deck A verliert die Tiefen",
  echo:"Deck A klingt mit zwei Echos aus"
 }[s.style]+({none:"",cross:" · Bass über volle Länge",in:" · Bass B steigt",out:" · Bass A sinkt",swap:" · 12 ms Wechsel",blend:" · weicher Basswechsel",manual:" · manuelle Basskurven"}[s.bassMode]);
 vote();drawMix();
}
function changeStyle(delta){
 stopMix();
 scene.shift+=delta;
 updateStyle(scene);
 set("mixMessage",scene.summary);
}
$("transition").onchange=()=>{
 $("bassMode").value=$("transition").value==="bass"?"swap":"none";
 scene.shift=0;changeStyle(0);
};
$("bassMode").onchange=()=>changeStyle(0);
$("bassA").oninput=$("bassB").oninput=()=>changeStyle(0);
$("bassPrev").onclick=()=>changeStyle(-1);
$("bassNext").onclick=()=>changeStyle(1);
function levelAt(i,f,bass){
 if(!bass)return i?f:1-f;
 return Math.sin(Math.PI*.5*(i?f:1-f));
}
function wirePreview(ctx,src,output,s,i,at){
 const gain=ctx.createGain(),style=s.style;
 let input=src;
 if(s.bassMode!=="none"){
  const eq=ctx.createBiquadFilter();
  eq.type="lowshelf";eq.frequency.value=150;
  const [[from,a],[to,b]]=bassEnvelope(s,i);
  eq.gain.value=a;
  eq.gain.setValueAtTime(a,at+from);
  eq.gain.linearRampToValueAtTime(b,at+to);
  src.connect(eq);input=eq;
 }
 if(!i&&(style==="up"||style==="down")){
  const eq=ctx.createBiquadFilter(),up=style==="up";
  eq.type=up?"highpass":"lowpass";eq.Q.value=-3;
  eq.frequency.value=up?20:Math.min(20000,ctx.sampleRate*.45);
  eq.frequency.setValueAtTime(eq.frequency.value,at);
  eq.frequency.exponentialRampToValueAtTime(up?4500:180,at+s.fade);
  input.connect(eq);input=eq;
 }
 input.connect(gain);gain.connect(output);
 const bass=style==="bass",steps=bass?64:1;
 gain.gain.setValueAtTime(i?0:1,at);
 for(let j=1;j<=steps;j++)gain.gain.linearRampToValueAtTime(levelAt(i,j/steps,bass),at+s.fade*j/steps);
 if(!i&&style==="echo"){
  for(const n of [1,2]){
   const delay=ctx.createDelay(4),tap=ctx.createGain();
   delay.delayTime.value=n*(s.swap.beat||.5);
   tap.gain.value=0;
   tap.gain.setValueAtTime(0,at);
   tap.gain.linearRampToValueAtTime(n===1?.4:.2,at+s.fade*.75);
   tap.gain.linearRampToValueAtTime(0,at+s.fade);
   input.connect(tap);tap.connect(delay);delay.connect(output);
  }
 }
}
function timeline(fade,zoom,lead=zoom?1.5:8,tail=lead){
 const span=lead+fade+tail;
 return {side:lead,tail,span,fraction:t=>(t+lead)/span};
}
function previewSchedule(end,start,fade,begin,lead,tail=4){
 const fadeAt=begin+lead;
 return [
  {when:begin,offset:end-fade-lead,duration:lead+fade,fadeAt},
  {when:fadeAt,offset:start,duration:fade+tail,fadeAt}
 ];
}
function drawMix(s=scene,canvas=$("mixWaves")){
 if(s===scene&&audition?.view)s=audition.view;
 else if(s===scene&&s?.recording)s=recordedView(s);
 else if(s?.testWindow&&!s.custom&&s===scene){
  const p=s.testWindow.plan;
  s={...s,style:p.mode==="none"?"fade":"bass",bassMode:p.mode,shift:0,barTimes:p.barTimes};
  if(p.barTimes?.length>1){
   s.warp=tempoWarp(p.barTimes,p.sourceBars,p.returnSeconds);
   s.grid=s.grid.map((grid,i)=>grid?{...grid,first:i?s.start:s.end-s.fade}:grid);
  }
  s.swap=bassTiming(s);
 }
 if(!s?.waves||!canvas.clientWidth)return;
 const w=canvas.clientWidth,h=canvas.clientHeight,scale=Math.min(2,window.devicePixelRatio||1);
 canvas.width=w*scale;canvas.height=h*scale;
 const g=canvas.getContext("2d");g.scale(scale,scale);
 const {side,tail,span,fraction}=s.frame||timeline(s.fade,canvas===$("mixWaves")&&closeUp);
 const x=t=>w*fraction(t);
 const line=(a,b,c,d,color)=>{
  g.beginPath();g.moveTo(a,b);g.lineTo(c,d);g.strokeStyle=color;g.stroke();
 };
 g.fillStyle="#52e5c510";g.fillRect(x(0),0,x(s.fade)-x(0),h);
 const lane=(h-30)/2;
 for(let i=0;i<2;i++){
  const y=15+lane*(i+.5),ref=s.waves[i],origin=i?s.start:s.end-s.fade;
  const from=i?0:-side,to=i?s.fade+tail:s.fade;
  const grid=s.grid[i];
  const elapsed=t=>i&&s.warp?s.warp.inverse(t):t;
  if(grid&&grid.bpm>0&&grid.bpm<=300&&Number.isFinite(grid.first)){
   const period=60/grid.bpm;
   let k=Math.ceil((origin+from-grid.first)/period);
   for(;k<=(origin+to*1.25-grid.first)/period;k++){
    const t=elapsed(grid.first+k*period-origin);
    if(t>to)break;
    line(x(t),y-lane*.45,x(t),y+lane*.45,k%4?"#b0c8ea45":"#cadfff99");
    if(k%4===0)line(x(t),y-lane*.45,x(t),y-lane*.35,"white");
   }
  }
  line(0,y,w,y,"#29394c");
  if(ref){
   g.fillStyle=i?"#52dfec":"#c4a5ff";
   const step=w<550?2:3;
   for(let px=Math.ceil(x(from));px<x(to);px+=step){
    const time=px/w*span-side;
    const sample=(origin+(i&&s.warp?s.warp.at(time):time))*100;
    let peak=0;
    for(let k=Math.floor(sample);k<Math.ceil(sample+step/w*span*100);k++)
     peak=Math.max(peak,ref.outline[k]||0);
    const height=Math.min(1,Math.sqrt(peak))*lane*.72;
    g.fillRect(px,y-height/2,step-1,height);
   }
  }
  for(const cue of s.tracks[i].cues||[]){
   const t=elapsed(cue/1000-origin);
   if(t<from||t>to)continue;
   g.fillStyle="#ffbe64";g.fillRect(x(t)-1,y-lane*.45,2,lane*.9);
   g.fillRect(x(t)-1,y-lane*.45,6,4);
  }
  g.lineWidth=1.6;
  const cue=i?s.intro:s.bounds?.limit;
  if(Number.isFinite(cue)&&elapsed(cue-origin)>=from&&elapsed(cue-origin)<=to){
   const px=x(elapsed(cue-origin));
   g.fillStyle=i?"#55baff":"#ff8947";g.fillRect(px-1,y-lane*.45,3,lane*.9);
   g.font="bold 10px Segoe UI";g.textAlign=px>w-65?"right":"left";
   g.fillText(i?"INTRO":"OUTRO",px+(px>w-65?-4:4),y+lane*.44);
  }
  const bass=s.style==="bass";
  g.beginPath();
  for(let j=0;j<=48;j++){
   const px=x(j*s.fade/48),py=y-lane*.41*levelAt(i,j/48,bass);
   if(j)g.lineTo(px,py);else g.moveTo(px,py);
  }
  g.strokeStyle="#ffffffdd";g.stroke();
  if(s.swap&&s.bassMode!=="none"){
   const [[from,a],[to,b]]=bassEnvelope(s,i);
   const dbY=db=>y+lane*(.04-.36*db/36);
   line(x(0),dbY(a),x(from),dbY(a),"#ffb664");
   line(x(from),dbY(a),x(to),dbY(b),"#ffb664");
   line(x(to),dbY(b),x(s.fade),dbY(b),"#ffb664");
  }
  g.lineWidth=1;
 }
 g.font="600 11px Segoe UI, sans-serif";
 if(["swap","blend"].includes(s.bassMode)){
  const px=x(s.swap.point);
  line(px,16,px,h-16,"#ffb664");
  g.fillStyle="#ffb664";g.textAlign="center";
  if(Math.min(px-x(0),x(s.fade)-px)>54)g.fillText("BASS",px,12);
 }
 for(const [t,label] of [[0,"MIX IN"],[s.fade,"MIX OUT"]]){
  line(x(t),17,x(t),h-17,"#52e5c5aa");
  g.textAlign="center";g.fillStyle="#75ebd6";
  g.fillText(label,Math.max(28,Math.min(w-28,x(t))),12);
 }
 g.fillStyle="#afbed4";
 for(let t=-Math.floor(side);t<=s.fade+tail;t+=Math.ceil(span*53/w)){
  if(x(t)>19&&x(t)<w-19)g.fillText((t>0?"+":"")+t+" s",x(t),h-4);
 }
}
new ResizeObserver(()=>drawMix()).observe($("mixWaves"));
function previewTime(run,now){
 if(run.started==null)return null;
 const ctx=run.ctx,stamp=ctx.getOutputTimestamp?.();
 // The audio render thread can be several buffers ahead of the speakers.
 const audible=stamp?.performanceTime>0&&ctx.state==="running"?
  Math.min(ctx.currentTime,stamp.contextTime+Math.max(0,now-stamp.performanceTime)/1000):
  ctx.currentTime-(ctx.baseLatency||0)-(ctx.outputLatency||0);
 return audible-run.started-run.lead;
}
function liveTime(s,player,now){
 if(s.custom||s.pinned)return null;
 if(s.clock?.read)return s.clock.read();
 const origin=s.liveZero??(s.clock?.origin==null?null:s.clock.origin+(s.end-s.fade)*1000);
 if(origin==null)return null;
 let t=(now-origin)/1000;
 if(player&&player.readyState>=2){
  // Estimate the audible live position once, then follow the media clock through stalls.
  if(s.listener?.player!==player||s.listener.origin!==origin){
   const ranges=player.buffered;
   let ahead=0;
   for(let i=0;i<ranges.length;i++){
    if(ranges.start(i)<=player.currentTime&&ranges.end(i)>=player.currentTime)
     ahead=ranges.end(i)-player.currentTime;
   }
   s.listener={player,origin,zero:player.currentTime+ahead-t};
  }
  t=player.currentTime-s.listener.zero;
 }else s.listener=null;
 if(t>=-8&&t<=s.fade+8)s.liveZero=origin;
 return t;
}
function keepInspector(s,run,player,now,zoom){
 if(run?.view)return true;
 if(!s||s.custom)return false;
 const t=liveTime(s,player,now);
 return t!=null&&t>=-8&&t<s.fade+timeline(s.fade,zoom).tail;
}
function drawNeedle(){
 const s=audition?.view||scene;
 if(!s?.waves)return;
 const frame=s.frame||timeline(s.fade,closeUp);
 const t=audition?.view?previewTime(audition,performance.now()):liveTime(s,audio,Date.now());
 if(audition?.pendingProbe)linkHeardProbe(audition,t);
 const pos=t==null?-1:frame.fraction(t);
 const needle=$("needle");
 needle.hidden=pos<0||pos>1;
 const mode=audition?.view?(s.warp?"Sync-Vorschau":"Vorschau"):s.pinned?"Paar festgehalten":needle.hidden?"":"≈ Live";
 if($("mixClock").textContent!==mode)$("mixClock").textContent=mode;
 if(!needle.hidden)needle.style.left="min("+100*pos+"%, calc(100% - 2px))";
 if(scene.pending&&!audition?.view&&(t==null||t>=s.fade+frame.tail||t< -8)){
  scene.pending=false;
  inspect(studioData);
 }
}
function animateInspector(){
 if(!scene)return;
 const current=scene;
 drawNeedle();
 if(scene===current)needleFrame=requestAnimationFrame(animateInspector);
}
let needleFrame;
$("zoomMix").onclick=()=>{
 closeUp=!closeUp;$("zoomMix").setAttribute("aria-pressed",String(closeUp));drawMix();
};
// A browser draft never writes the live rotation or alters a loaded deck.
function queueChange(rows,from,to,track){
 const next=rows.slice();
 if(!Number.isInteger(to)||to<4||to>rows.length)return rows;
 if(track){
  if(!track.id||!Number.isFinite(track.ms)||track.ms<12000||rows.length>=40||rows.some(t=>t.id===track.id))return rows;
  next.splice(to,0,track);
 }else{
  if(!Number.isInteger(from)||from<4||from>=rows.length||from===to)return rows;
  const [item]=next.splice(from,1);
  if(to<rows.length)next.splice(to,0,item);
 }
 return next;
}
function queueTimes(rows,pair){
 let offset=0;
 return rows.map((t,i)=>{
  const at=offset;
  const cue=i===1?(pair?.start??0):0;
  const end=i===0?(pair?.end??t.ms/1000):t.ms/1000;
  const fade=i===rows.length-1?0:i===0?(pair?.fade??4):4;
  offset+=Math.max(0,end-cue-fade);
  return {at,until:offset,fade};
 });
}
function queueRestore(rows,saved){
 if(!Array.isArray(saved?.base)||!Array.isArray(saved.items)||saved.items.length>36)return rows;
 const fixed=rows.slice(0,4),seen=new Set(fixed.map(t=>t.id));
 const rest=[];
 for(const t of saved.items){
  if(!t||!Number.isFinite(t.ms)||t.ms<12000||!/^[a-f0-9]{1,24}$/.test(t.id)||typeof t.title!=="string")return rows;
  if(!seen.has(t.id)){
   rest.push(rows.find(x=>x.id===t.id)||t);seen.add(t.id);
  }
 }
 for(const t of rows.slice(4))if(!seen.has(t.id)&&!saved.base.includes(t.id))rest.push(t);
 return fixed.concat(rest).slice(0,40);
}
const q={rows:[],base:[],undo:[],key:"",signature:"",drag:null};
function qNode(tag,text,cls){
 const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el;
}
function qButton(text,label,fn,disabled=false){
 const b=qNode("button",text);b.title=label;b.setAttribute("aria-label",label);b.onclick=fn;b.disabled=disabled;return b;
}
function qDirty(){
 return q.rows.map(t=>t.id).join()!==q.base.map(t=>t.id).join();
}
function qSave(message){
 try{
  if(qDirty())localStorage.setItem(q.key,JSON.stringify({base:q.base.map(t=>t.id),items:q.rows.slice(4).map(
   ({id,title,artist,ms,bpm,key,cover})=>({id,title,artist,ms,bpm,key,cover}))}));
  else localStorage.removeItem(q.key);
 }catch{message+=" · Speicherung im Browser nicht möglich"}
 set("qStatus",message);
}
function qApply(rows,message,remember=true){
 if(q.busy||!q.base.length||rows===q.rows)return;
 if(audition?.queue)stopMix();
 if(remember){q.undo.push(q.rows);if(q.undo.length>24)q.undo.shift()}
 q.rows=rows;qSave(message);qRender();qSearch();
}
function qClock(){
 const origin=clockTrack&&clockTrack.id===q.rows[0]?.id?clockTrack.origin:null;
 for(const el of $("qRows").querySelectorAll("time[data-at]")){
  const ms=Number(el.dataset.at)*1000;
  el.textContent=origin==null?"+"+clockText(ms/1000):"≈ "+time(new Date(origin+ms));
 }
}
function axisLayout(times,minutes,width){
 const scale=width/(minutes*60);
 return times.map((t,i)=>({
  left:t.at*scale,width:(t.until+t.fade-t.at)*scale,
  fade:t.fade*scale,incoming:(times[i-1]?.fade||0)*scale,lane:i%2
 }));
}
function axisLabel(origin,seconds){
 if(origin==null)return "+"+clockText(seconds);
 const date=new Date(origin+seconds*1000);
 const day=d=>d.toLocaleDateString("de-CH",{timeZone:"Europe/Zurich",day:"2-digit",month:"2-digit"});
 const prefix=day(date)===day(new Date(origin))?"":day(date)+" ";
 return prefix+time(date);
}
const axis={minutes:30,index:0,origin:null,scale:0,follow:true};
function axisPosition(){
 return axis.origin==null?null:Math.max(0,(Date.now()-axis.origin)/1000);
}
function axisCenter(t){
 const view=$("axisViewport");
 view.scrollLeft=Math.max(0,t*axis.scale-view.clientWidth*.28);
}
function axisTick(){
 if($("queue").hidden||$("schedule").hidden||!q.rows.length||!axis.scale)return;
 const pos=axisPosition(),valid=pos!=null&&pos<=axis.times[0].until+axis.times[0].fade;
 $("axisNeedle").hidden=!valid;
 $("axisLive").setAttribute("aria-pressed",String(axis.follow));
 if(valid){
  const x=pos*axis.scale,view=$("axisViewport");
  $("axisNeedle").style.left=x+"px";
  if(axis.follow&&(x<view.scrollLeft||x>view.scrollLeft+view.clientWidth*.85))axisCenter(pos);
 }
 set("axisClock",valid?(clockTrack?.matched?"Live · ":"≈ ")+time(new Date()):"Ab Titelbeginn · Live-Abgleich ausstehend");
}
function axisSelect(index,center=false){
 const t=q.rows[index];
 if(!t)return;
 axis.index=index;axis.id=t.id;
 const span=axis.times[index];
 for(const [i,b] of Array.from($("axisBlocks").children).entries())b.setAttribute("aria-pressed",String(i===index));
 set("axisTitle",t.artist+" – "+t.title);
 const mix=index?axis.times[index-1].fade:0;
 const start=axisLabel(axis.origin,span.at),end=axisLabel(axis.origin,span.until+span.fade);
 set("axisMeta",(index?"≈ ":"")+start+" – "+end+" · "+(t.bpm||"–")+" BPM · "+(t.key||"–")+
  (index?" · Mix hinein "+(index===1&&q.pair?"":"≈ ")+mix.toFixed(1)+" s":" · Live")+(index<4?" · fixiert":""));
 $("axisEarlier").disabled=index<=4;
 $("axisLater").disabled=index<4||index===q.rows.length-1;
 $("axisBack").disabled=index===0;
 $("axisForward").disabled=index===q.rows.length-1;
 $("axisHear").disabled=!index||$("qRows").children[index].querySelector(".qListen")?.disabled;
 $("axisHear").textContent=index&&audition?.queue===$("qRows").children[index].querySelector(".qListen")?"Stopp":"▶ Mix";
 if(center){axis.follow=false;axisCenter(span.at);axisTick()}
}
function drawAxis(){
 if($("queue").hidden||$("schedule").hidden)return;
 const view=$("axisViewport"),w=view.clientWidth;
 if(!w||!q.rows.length)return;
 const times=axis.times=queueTimes(q.rows,q.pair);
 const layout=axisLayout(times,axis.minutes,w);
 axis.scale=w/(axis.minutes*60);
 axis.origin=clockTrack?.id===q.rows[0].id?clockTrack.origin:null;
 const total=times.at(-1).until;
 $("axisCanvas").style.width=Math.max(w,total*axis.scale+15)+"px";
 const step=[5,10,15,30,60,120,300,600,900,1800].find(n=>n*axis.scale>=110)||3600;
 const ticks=[];
 for(let t=0;t<total;t+=step){
  const tick=qNode("div",axisLabel(axis.origin,t),"axisTick");
  tick.style.left=t*axis.scale+"px";ticks.push(tick);
 }
 $("axisTicks").replaceChildren(...ticks);
 $("axisBlocks").replaceChildren(...q.rows.map((t,i)=>{
  const box=layout[i],title=t.artist+" – "+t.title;
  const button=qButton("",(i?"Titel "+i:"Live")+" · "+title,()=>axisSelect(i,true));
  button.className="axisTrack"+(box.lane?" deckB":"");
  button.style.left=box.left+"px";button.style.width=box.width+"px";
  button.append(qNode("span",(i===0?"● LIVE":i<4?"▧ "+i:"⠿ "+i)+" · "+(t.bpm||"–")+" BPM"),
   qNode("b",t.title),qNode("span",t.artist));
  if(i<4)button.classList.add("fixed");
  else qDrag(button,i);
  for(const [size,cls] of [[box.fade,"axisFade"],[box.incoming,"axisFade incomingFade"]]){
   if(!size)continue;
   const cross=qNode("i","",cls);
   cross.style.width=size+"px";button.append(cross);
  }
  return button;
 }));
 const selected=q.rows.findIndex(t=>t.id===axis.id);
 axisSelect(selected<0?0:selected);
 if(axis.follow)axisCenter(axisPosition()||0);
 else axisCenter(times[axis.index].at);
 axisTick();
}
$("axisLive").onclick=()=>{
 axis.follow=true;axisSelect(0);axisCenter(axisPosition()||0);axisTick();
};
$("axisBack").onclick=()=>axisSelect(axis.index-1,true);
$("axisForward").onclick=()=>axisSelect(axis.index+1,true);
$("axisHear").onclick=()=>{
 const b=$("qRows").children[axis.index]?.querySelector(".qListen");
 b?.click();axisSelect(axis.index);
};
function axisMove(by){
 const i=axis.index;
 qApply(queueChange(q.rows,i,i+by),"Titel im Entwurf verschoben");
 axisSelect(axis.index,true);
}
$("axisEarlier").onclick=()=>axisMove(-1);
$("axisLater").onclick=()=>axisMove(1);
for(const b of $("axisZoom").children)b.onclick=()=>{
 axis.minutes=Number(b.dataset.min);
 for(const other of $("axisZoom").children)other.setAttribute("aria-pressed",String(other===b));
 drawAxis();
};
for(const name of ["wheel","touchstart","pointerdown","keydown"])
 $("axisViewport").addEventListener(name,()=>{axis.follow=false;axisTick()},{passive:true});
new ResizeObserver(drawAxis).observe($("axisViewport"));
setInterval(axisTick,500);
function qDrag(row,i){
   row.draggable=true;
   row.ondragstart=e=>{q.drag=i;axis.id=q.rows[i].id;e.dataTransfer.setData("text/plain",String(i));e.dataTransfer.effectAllowed="move"};
   row.ondragend=()=>{q.drag=null;row.classList.remove("over")};
   row.ondragover=e=>{if(q.drag!=null){e.preventDefault();row.classList.add("over")}};
   row.ondragleave=()=>row.classList.remove("over");
   row.ondrop=e=>{
    e.preventDefault();row.classList.remove("over");
    if(q.drag!=null){qApply(queueChange(q.rows,q.drag,i),"Titel verschoben");if(!$("schedule").hidden)axisSelect(i,true)}
    q.drag=null;
   };
}
function qRender(){
 $("weekImport").disabled=q.rows.length<=4;
 const times=queueTimes(q.rows,q.pair);
 $("qPublish").disabled=!qDirty()||!!q.busy||q.rows.length<4;
 $("qReset").disabled=!qDirty();$("qUndo").disabled=!q.undo.length;
 set("qBadge",qDirty()?"Entwurf · lokal":"Live-Plan · Vorschau");
 set("qTotal",q.rows.length?q.rows.length+" Titel · ca. "+clockText(times.at(-1).until)+" ab Titelbeginn":"");
 const entries=q.rows.map((t,i)=>{
  const row=qNode("div","","qRow"),stamp=qNode("time",i?"":"LIVE");
  if(i)stamp.dataset.at=times[i].at;
  const art=qNode(t.cover?"img":"div","","qArt");
  if(t.cover){art.src="/api/cover/"+t.id;art.alt="";art.loading="lazy"}
  const info=qNode("div",""),title=t.artist+" – "+t.title;
  const name=qNode("b",title);name.title=title;
  info.append(name,qNode("span",clockText(t.ms/1000)+" · "+(t.bpm||"–")+" BPM · "+(t.key||"–")+
   (i?" · "+(i===1&&q.pair?"":"≈ ")+times[i-1].fade.toFixed(1)+" s Mix":"")));
  const actions=qNode("div","","qActions");
  const move=to=>qApply(queueChange(q.rows,i,to),"Reihenfolge lokal angepasst");
  if(i<4)actions.append(qNode("em",i?"Fixiert":"Auf Sendung"));
  else{
   qDrag(row,i);
   actions.append(qButton("Zuerst","Erster freier Platz · "+title,()=>move(4),i===4),
    qButton("↑","Nach oben · "+title,()=>move(i-1),i===4),
    qButton("↓","Nach unten · "+title,()=>move(i+1),i===q.rows.length-1),
    qButton("×","Aus Entwurf entfernen · "+title,()=>move(q.rows.length)));
  }
  if(i){
   const a=q.rows[i-1],p=i===1?q.pair:null;
   const end=p?.end??a.ms/1000,fade=p?.fade??4,start=p?.start??0;
   const button=qButton("▶ Mix","Übergang vorhören · "+title,()=>{
    if(audition?.queue===button){stopMix();return}
    if(audition)stopMix();
    playTransition({tracks:[a,t],end,start,fade,style:"fade",bassMode:"none",summary:"Vorschau beendet"},button);
   },end<fade+4||t.ms/1000<start+fade+4);
   button.className="qListen";actions.prepend(button);
   button.addEventListener("click",()=>{if(!$("schedule").hidden)axisSelect(i)});
  }
  row.append(qNode("strong",!i?"●":i<4?String(i):"⠿ "+i),stamp,art,info,actions);
  return row;
 });
 $("qRows").replaceChildren(...entries);qClock();drawAxis();
}
function syncQueue(data){
 const planView=location.hash==="#plan",visible=location.hash==="#queue"||planView;
 const opening=planView&&($("queue").hidden||$("schedule").hidden);
 $("queue").hidden=!visible;
 $("schedule").hidden=!planView;
 if(!visible){if(audition?.queue&&audition.queue!==$("dsListen"))stopMix();return}
 set("queueTitle",planView?"Sendeplan":"Warteschlange");
 $("qSwitch").href=planView?"#queue":"#plan";
 set("qSwitch",planView?"Zur Warteschlange →":"Zeitachse →");
 $("qPublish").hidden=!data?.live||!["MusiCX Radio","MusiCX Smart"].includes(data.server_name)||!data.stream_start_iso8601;
 const base=data?.live?data.radio?.preview:null;
 if(!base?.length||base[0].id!==data.current?.id){
  if(audition?.queue)stopMix();
  $("schedule").hidden=true;
  q.rows=[];q.base=[];q.signature="";q.undo=[];q.drag=null;
  qRender();$("qResults").replaceChildren();set("qStatus","Keine aktive Programmvorschau");return;
 }
 const key="musicx.queue.v1:"+data.stream_start_iso8601;
 const pair=data.mix?.pair;
 const signature=JSON.stringify([key,base.map(t=>t.id),pair?.end,pair?.start,pair?.fade]);
 if(q.signature===signature){
  qClock();
  if(opening||axis.origin!==clockTrack?.origin)drawAxis();
  return;
 }
 if(audition?.queue)stopMix();
 const changed=q.key===key&&q.signature;
 if(q.rows[0]?.id!==base[0].id){axis.follow=true;axis.id=base[0].id}
 q.base=base;q.key=key;q.signature=signature;q.pair=pair;q.undo=[];q.drag=null;
 let saved;
 try{saved=JSON.parse(localStorage.getItem(key))}catch{}
 q.rows=queueRestore(base,saved);
 qSave(changed?"Live-Plan aktualisiert · die ersten vier Positionen sind geschützt":
  qDirty()?"Lokaler Entwurf geladen":"Titel ziehen oder mit den Pfeilen verschieben · +Zeit ab Beginn des laufenden Titels");
 qRender();qSearch();
}
async function qSearch(){
 const input=$("qSearch"),term=input.value.trim().toLowerCase(),box=$("qResults");
 box.replaceChildren();
 if(!term||!q.base.length)return;
 if(!q.library){
  box.textContent="Lade Bibliothek …";
  try{
   q.loading??=fetch("/api/library").then(r=>{if(!r.ok)throw Error();return r.json()});
   q.library=(await q.loading).tracks;
  }catch{q.loading=null;box.textContent="Bibliothek nicht verfügbar";return}
  if(term!==input.value.trim().toLowerCase()||!q.base.length)return;
 }
 const found=q.library.filter(t=>(t.artist+" "+t.title).toLowerCase().includes(term)).slice(0,6);
 box.replaceChildren(...found.map(t=>{
  const row=qNode("div","","qResult"),title=t.artist+" – "+t.title;
  const disabled=queueChange(q.rows,4,4,t)===q.rows;
  const add=to=>{
   input.value="";qApply(queueChange(q.rows,4,to,t),"Titel im Entwurf eingefügt");
  };
  row.append(qNode("span",title+" · "+(t.bpm||"–")+" BPM · "+(t.key||"–")));
  if(disabled)row.append(qNode("em",q.rows.some(x=>x.id===t.id)?"Bereits im Plan":q.rows.length>=40?"Entwurf voll":"Nicht verfügbar"));
  else row.append(qButton("Zuerst","Am ersten freien Platz einfügen · "+title,()=>add(4)),
   qButton("Anhängen","Am Ende einfügen · "+title,()=>add(q.rows.length)));
  return row;
 }));
 if(!found.length)box.textContent="Keine Treffer";
}
$("qSearch").oninput=qSearch;
$("qUndo").onclick=()=>{if(!q.busy&&q.undo.length)qApply(q.undo.pop(),"Änderung rückgängig gemacht",false)};
$("qReset").onclick=()=>qApply(q.base,"Live-Plan wiederhergestellt");
$("qPublish").onclick=async()=>{
 if(q.busy||!qDirty()||q.rows.length<4)return;
 if(!confirm("Reihenfolge ab dem fünften Platz für die laufende Sendung übernehmen?"))return;
 const key=q.key,edit={session:key.slice("musicx.queue.v1:".length),base:q.base.map(t=>t.id),ids:q.rows.map(t=>t.id)};
 q.busy=true;$("qPublish").disabled=true;
 set("qStatus","Sendepuffer wird vorbereitet …");
 try{
  const response=await fetch("/api/queue",{method:"POST",headers:{"Content-Type":"application/json","X-MusiCX":"queue"},body:JSON.stringify(edit)});
  if(!response.ok){
   set("qStatus",response.status===409?"Plan geändert oder beschäftigt. Live-Plan prüfen.":response.status===422?
    "Titel oder Reserve ungeeignet. Laufzeit, Tempo und Tonart prüfen.":"Sendepuffer nicht bestätigt. Zugriff und Speicher prüfen.");
   return;
  }
  if(q.key===key&&q.rows.map(t=>t.id).join()===edit.ids.join()){
   q.undo=[];q.signature="";
   try{localStorage.removeItem(key)}catch{}
  }
  set("qStatus","Sendepuffer aktualisiert. Live-Plan wird neu geladen.");
 }catch{set("qStatus","Keine Bestätigung. Vor dem erneuten Übernehmen den Live-Plan prüfen.")}
 finally{q.busy=false;$("qPublish").disabled=!qDirty()||!q.signature}
};
function stopMix(){
 const run=audition;audition=null;
 if(run?.pendingProbe&&scene===run.owner){
  $("likeMix").disabled=$("dislikeMix").disabled=false;
  vote();
  $("voteStatus").textContent="Vor dem Wechsel gestoppt · keine Messung verknüpft";
 }
 previewReady(run);
 if(run?.compare){
  $("channelA").textContent="A · Klassisch";
  $("channelB").textContent="B · Testmitschnitt";
  set("channelNote","Vergleich beendet");
 }
 if(run?.shadow){
  $("shadowListen").textContent="MP3-Test vorhören";
  if(!run.output)set("shadowStatus","Test abgebrochen");
 }
 if(run?.whole){
  clearInterval(run.timer);$("dsCursor").hidden=true;
  $("dsPlayAll").textContent="▶ Ganzes Set";$("dsPause").disabled=true;$("dsPause").textContent="Pause";
  if(run.weekButton){
   run.weekButton.textContent="▶ Vorhören";
   set("weekPreview","Set-Vorschau gestoppt");
  }else set("dsPosition","Set-Vorschau gestoppt");
 }
 if(run?.queue===$("dsListen")){run.queue.textContent="▶ Mix";set("dsAudio","Vorschau beendet")}
 else if(run?.queue){$("axisHear").textContent="▶ Mix";run.queue.textContent="▶ Mix";set("qStatus","Vorschau beendet")}
 if(run){run.abort.abort();run.ctx.close().catch(()=>{})}
 showEntryCompare(scene?.waves?.every(Boolean)?scene:null);
 $("syncListen").textContent="Sync vorhören";
 $("pilotListen").textContent="Auto-DJ vorhören";
 if(run?.view?.pilot&&scene?.ratings)showPilot(scene);
 for(const button of $("phaseChoices").querySelectorAll("button"))button.disabled=false;
 if(run?.view){
  $("zoomMix").disabled=false;
  $("needle").hidden=true;
  drawMix();
 }
}
// A recording is identified by its bytes, never the title, partner or deck.
function barRecord(s,i){
 const g=s.grid[i],x=i?s.entryAnalysis:s.analysis,sha=s.waves?.[i]?.sha;
 if(!g||g.weak||!x||!sha||!Number.isFinite(g.first)||!Number.isFinite(g.bpm)||!(g.bpm>=65&&g.bpm<=200)||
    !x.in||!x.out||Math.abs(g.bpm-x.bpm)>=.01)return null;
 const profile=[x.bpm,x.in.phase,x.in.quality,x.out.phase,x.out.quality,
  x.studio?.bpm,x.studio?.first,x.studio?.conf,x.downbeat?.first,x.downbeat?.last].map(v=>v??null);
 if(!profile.slice(0,5).every(Number.isFinite))return null;
 const shift=g.confirmed_shift;
 const embedded=!g.estimated&&x[i?"in":"out"].quality>=.26&&Number.isInteger(shift)&&shift>=0&&shift<=3?shift:null;
 return {sha,profile,origin:g.first,bpm:g.bpm,embedded};
}
function compatibleBeat(record,saved){
 if(!record||!saved||saved.sha!==record.sha||saved.bpm!==record.bpm||
    JSON.stringify(saved.profile)!==JSON.stringify(record.profile)||
    !Number.isFinite(saved.origin)||!Number.isInteger(saved.shift)||saved.shift<0||saved.shift>3)return null;
 const beats=(saved.origin-record.origin)*record.bpm/60;
 if(Math.abs(beats-Math.round(beats))*60/record.bpm>.045)return null;
 return ((saved.shift+Math.round(beats))%4+4)%4;
}
function readBeat(r){
 try{return r?compatibleBeat(r,JSON.parse(localStorage.getItem("musicx.eins.v1."+r.sha))):null}
 catch{return null}
}
function restoreBeats(s){
 s.records=[barRecord(s,0),barRecord(s,1)];
 for(const i of [0,1]){
  const n=readBeat(s.records[i])??s.records[i]?.embedded??null;
  s[i?"barShift":"barShiftA"]=n;
  $(i?"syncBeat":"syncBeatA").value=n==null?"auto":String(n);
 }
 paintBeats(s);
}
function paintBeats(s){
 let ready=false;
 for(const i of [0,1]){
  const r=s?.records?.[i],deck=i?"B":"A",saved=readBeat(r);
  const n=i?s?.barShift:s?.barShiftA;
  const locked=!r||s.custom||$(i?"syncBeat":"syncBeatA").disabled;
  $("save"+deck).disabled=locked||n==null||n===saved;
  $("clear"+deck).disabled=locked||saved==null;
  const active=saved??r?.embedded;
  const label=saved!=null?"Bestätigt +"+saved:active!=null?"MP3 +"+active:"Nicht gespeichert";
  $("saved"+deck).textContent=!r?"Keine sichere Zuordnung":s.custom?"Eigene Mixpunkte":
    label+(n==active?"":n==null?" · Automatik":" · Hörprobe +"+n);
  ready||=saved!=null;
 }
 $("gridExport").disabled=!ready;
}
for(const i of [0,1]){
 const d=i?"B":"A";
 for(const save of [true,false])$((save?"save":"clear")+d).onclick=()=>{
  const s=scene,r=s?.records?.[i],shift=i?s?.barShift:s?.barShiftA;
  if(!r||s.custom||(save&&(!Number.isInteger(shift)||shift<0||shift>3)))return;
  const key="musicx.eins.v1."+r.sha;
  try{
   if(save)localStorage.setItem(key,JSON.stringify({...r,shift}));
   else localStorage.removeItem(key);
  }catch{set("gridNotice","Speichern im Browser nicht möglich.");return}
  set("gridNotice",save?"Lokal bestätigt.":"Bestätigung entfernt.");
  if(!save){
   $(i?"syncBeat":"syncBeatA").value=r.embedded==null?"auto":String(r.embedded);
   $("syncBeat").onchange();
  }else prepareSync(s);
  paintBeats(s);
 };
}
$("gridExport").onclick=()=>{
 try{
  const records=[];
  for(let i=0;i<localStorage.length;i++){
   const key=localStorage.key(i);
   if(!/^musicx\.eins\.v1\.[0-9a-f]{64}$/.test(key))continue;
   const r=JSON.parse(localStorage.getItem(key));
   if(r&&key==="musicx.eins.v1."+r.sha&&Array.isArray(r.profile)&&compatibleBeat(r,r)!=null)
    records.push({sha:r.sha,profile:r.profile,origin:r.origin,bpm:r.bpm,shift:r.shift});
  }
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([JSON.stringify({version:1,records})],{type:"application/json"}));
  a.download="musicx-eins.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  set("gridNotice",records.length+" Bestätigungen exportiert.");
 }catch{set("gridNotice","Export nicht möglich. Browserspeicher prüfen.")}
};
$("syncBeatA").onchange=$("syncBeat").onchange=()=>{
 if(!scene||scene.custom)return;
 stopMix();
 scene.barShiftA=$("syncBeatA").value==="auto"?null:Number($("syncBeatA").value);
 scene.barShift=$("syncBeat").value==="auto"?null:Number($("syncBeat").value);
 prepareSync(scene);
 paintBeats(scene);
 set("mixMessage",scene.summary);
};
$("pinMix").onclick=()=>{
 if(!scene)return;
 scene.pinned=!scene.pinned;
 scene.pending=false;
 $("pinMix").textContent=scene.pinned?"Zurück zu Live":"Paar festhalten";
 if(!scene.pinned){
  stopMix();
  set("mixMessage",scene.summary);
  inspect(studioData,true);
 }
};
function beginComparison(sync){
 if(!audition)return true;
 const switchMode=!!audition.view&&(audition.view.entryBars||(audition.view.pilot?"pilot":!audition.view.replay&&!!audition.view.warp))!==sync;
 stopMix();
 set("mixMessage",scene.summary);
 return switchMode;
}
for(const n of [4,8,16])$("entry"+n).onclick=()=>{
 if(!beginComparison(n))return;
 const view=entryPreview(scene,n);
 if(view)playTransition(view);
};
$("pilotListen").onclick=()=>{
 if(!beginComparison("pilot")||!scene?.ratings)return;
 playTransition(showPilot(scene));
};
$("syncListen").onclick=()=>{
 if(!beginComparison(true))return;
 if(scene?.syncPlan){
  const mix={...scene,...scene.syncPlan};
  mix.swap=bassTiming(mix);
  playTransition(mix);
 }
};
$("listenMix").onclick=()=>{
 if(!beginComparison(false))return;
 if(!scene?.waves)return;
 playTransition(recordedView(scene));
};
async function playTransition(s,queue=null){
 const outputId=queue===$("dsListen")?"dsAudio":queue?"qStatus":"mixMessage";
 if(active||pendingMount)stop();
 const side=queue?4:timeline(s.fade,closeUp).side;
 const lead=s.lead??Math.min(side,s.end-s.fade);
 const tail=s.tail??Math.max(0,Math.min(side,s.tracks[1].ms/1000-s.start-s.fade));
 const run=audition={queue,ctx:new AudioContext(),abort:new AbortController(),lead};
 startVolume();
 if(!queue){
  run.view={...s,frame:timeline(s.fade,closeUp,lead,tail)};
  for(const button of $("phaseChoices").querySelectorAll("button"))button.disabled=true;
  $("zoomMix").disabled=true;
  $("needle").hidden=true;
  drawMix();
 }
 previewLoading(run,queue||$(s.entryBars?"entry"+s.entryBars:s.pilot?"pilotListen":s.warp&&!s.replay?"syncListen":"listenMix"));
 set(outputId,"Lade Stereovorschau …");
 try{
  const ctx=run.ctx;
  await ctx.resume();
  const buffers=await Promise.all(s.tracks.map(async track=>{
   const r=await fetch("/api/audio/"+track.id,{signal:run.abort.signal});
   if(!r.ok)throw Error();
   return ctx.decodeAudioData(await r.arrayBuffer());
  }));
  if(audition!==run)return;
  if(s.warp)buffers[1]=stretchDeck(ctx,buffers[1],s.start,s.warp,s.fade+s.tail);
  const begin=run.started=ctx.currentTime+.1;
  const plan=previewSchedule(s.end,s.start,s.fade,begin,lead,tail);
  if(s.warp)plan[1].offset=0;
  run.output=ctx.createGain();run.output.gain.value=Number($("volume").value)/100;
  const headroom=ctx.createGain();
  headroom.gain.value=.55;
  headroom.connect(ctx.destination);run.output.connect(headroom);
  buffers.forEach((buffer,i)=>{
   const {when,offset,duration,fadeAt}=plan[i];
   const src=ctx.createBufferSource();
   src.buffer=buffer;wirePreview(ctx,src,run.output,s,i,fadeAt);
   if(i)src.onended=()=>{
    if(audition!==run)return;
    const left=run.view?s.fade+tail-previewTime(run,performance.now()):0;
    setTimeout(()=>{
     if(audition!==run)return;
     stopMix();
     set(outputId,s.summary);
     if(run.view&&scene&&studioData?.current?.id===scene.tracks[1].id)
      inspect(studioData,true);
    },Math.max(0,left*1000));
   };
   src.start(when,offset,duration);
  });
  previewReady(run);
  if(!queue&&scene){
   scene.heardProbe=null;
   scene.heardKey=voteKey(s)+(s.entryBars?":entry-preview:"+s.entryBars:"");
   scene.heardLabel=s.entryBars?"Hörprobe · B +"+s.entryBars+" Takte":s.pilot?"Auto-DJ · "+s.pilot:s.warp&&!s.replay?"Sync · "+s.variant:"Mix";
   run.pendingProbe=heardMeasurement(s);
   if(run.pendingProbe){
    run.owner=scene;
    run.linkAt=s.bassMode==="none"?s.fade/2:s.swap.point;
    $("likeMix").disabled=$("dislikeMix").disabled=true;
   }
   vote();
   if(run.pendingProbe){
    $("feedback").hidden=true;
    $("voteStatus").textContent="Bewertung ab dem Wechsel möglich";
   }
  }
  set(outputId,s.entryBars?"Hörprobe zu #"+s.historyNumber+" · B +"+s.entryBars+" Takte ab "+s.start.toFixed(2)+" s · Tempoverlauf wie gemessen":
   s.replay?"Messung #"+s.historyNumber+" · aufgezeichneter Tempoverlauf · Rückführung "+s.warp.ramp.toFixed(1)+" s":
   s.warp?"Sync-Hörprobe · "+(s.variant||"Sync-Plan")+" · B folgt A und kehrt über 8 Takte zurück":"Lokale Vorschau · Lautstärke über Now Playing");
 }catch{if(audition===run){stopMix();set(outputId,"Vorschau nicht verfügbar")}}
};
let lyricRequest;
async function loadWords(uid){
 const box=$("studioLyrics");
 if(!box||lyricRequest===uid)return;
 lyricRequest=uid;
 box.hidden=true;
 const out=box.querySelector("pre");
 out.textContent="";
 if(!/^[a-f0-9]{24}$/.test(uid))return;
 try{
  const response=await fetch("/api/lyrics/"+uid,{cache:"no-store"});
  if(!response.ok)throw Error();
  const w=await response.json();
  if(uid!==lyricRequest)return;
  out.textContent=w.text||w.lines?.map(([ms,t])=>Math.floor(ms/60000)+":"+String(Math.floor(ms/1000)%60).padStart(2,"0")+"  "+t).join("\n")||"";
  box.hidden=!out.textContent;
 }catch{if(uid===lyricRequest)lyricRequest=null}
}
function inspect(data,previewFinished=false,historyNumber=null){
 if(!historyNumber){
  syncQueue(data?.testSource?lastStatus:data);
  studioData=data;
  if(typeof loadWords==='function')loadWords(location.hash==='#studio'?data?.current?.id:null);
  if(audition?.compare||audition?.shadow||audition?.view)return;
  if(scene&&!scene.pinned&&!!scene.testSource!==!!data?.testSource){
   cancelAnimationFrame(needleFrame);scene=null;
  }
 }
 const a=data?.current,b=data?.queue?.[0],p=data?.mix?.pair;
 $("inspector").hidden=location.hash!=="#studio";
 if(!historyNumber&&!$("inspector").hidden&&scene?.pinned)return;
 if(!$("inspector").hidden&&scene&&!previewFinished){
  // Icecast can announce B halfway through A → B. Keep A's own clock and both decks.
  if(!scene.testSource&&!scene.custom&&scene.clock?.origin==null&&scene.liveZero==null&&a?.id===scene.tracks[1].id)
   scene.liveZero=Date.now()-scene.fade*500;
  if(keepInspector(scene,audition,audio,Date.now(),closeUp)){
   scene.pending=true;
   return;
  }
 }
 $("pinMix").textContent=historyNumber?"Zurück zu Live":"Paar festhalten";
 $("pinMix").disabled=!data?.live||!a?.ms||!b?.ms||$("inspector").hidden;
 if(data?.mix?.probe&&!$("probeFile").dataset.manual)showProbe(data.mix.probe);
 if($("inspector").hidden||!data?.live||!a?.ms||!b?.ms){
  if(audition&&!audition.queue&&!audition.whole&&!audition.shadow)stopMix();
  cancelAnimationFrame(needleFrame);
  scene=null;$("mixPanel").hidden=true;$("listenMix").disabled=true;$("editMix").disabled=true;
  set("mixMessage","Kein Titelpaar im Sendeplan");set("inspectMode","");return;
 }
 const end=p?.end??a.ms/1000,fade=p?.fade??4,start=p?.start??0;
 const key=JSON.stringify([data.testWindow?.plan.stamp,data.stream_start_iso8601,a.id,b.id,end,fade,start,p?.beats,p?.cue,p?.energyCue,p?.phraseBars,p?.reason,data.mix?.reason,a.outro_ms,data.mix?.analysis?.outro]);
 if(!historyNumber&&!scene?.historyNumber&&scene?.key===key){scene.clock=clockTrack;return}
 stopMix();
 const phase=data.mix?.analysis;
 const next=data.mix?.nextAnalysis;
 const grid=[studioGrid(phase,a,"out"),studioGrid(next,b,"in")];
 if(!grid[1]&&p?.beats&&b.bpm>0){
  grid[1]={bpm:b.bpm,first:start+(fade-p.beats*60/b.bpm)/2,estimated:true};
 }
 const s=scene={key,end,fade,start,grid,tracks:[a,b],intro:next?.intro,shift:0,clock:clockTrack,analysis:phase,pinned:!!historyNumber,historyNumber,
  vocals:[phase?.vocals,next?.vocals],entryAnalysis:next,cue:!!p?.cue,levelAware:!historyNumber&&!p?.phraseBars};
 s.recordedMode=historyNumber?p?.mode:null;
 s.recording=historyNumber?p?.recording:null;
 showEntryCompare(null);
 s.probe=historyNumber?p?.probe:null;
 $("restoreProbe").hidden=!historyNumber;
 $("restoreProbe").disabled=true;
 set("usePlan",historyNumber?"Messung":"Auto-DJ");
 s.testWindow=data.testWindow||data.engineWindow;s.testSource=data.testSource;
 set("planHeading",historyNumber?"Messverlauf · Hörprobe":data.testSource?"Teststream · nächster Übergang":"Auto-DJ · nächster Übergang");
 if(historyNumber){
  $("mixEditor").hidden=true;$("editMix").setAttribute("aria-expanded","false");
 }
 $("mixClock").textContent="";
 cancelAnimationFrame(needleFrame);
 needleFrame=requestAnimationFrame(animateInspector);
 $("syncBeatA").value=$("syncBeat").value="auto";
 $("syncBeatA").disabled=$("syncBeat").disabled=true;
 if(typeof paintBeats==="function"){paintBeats(null);set("gridNotice","")}
 $("syncListen").disabled=true;set("syncInfo","Taktposition wird geprüft …");
 $("pilotListen").disabled=true;set("pilotReason","");
 $("phasePanel").hidden=true;
 explainMix(s,data.mix);$("feedback").hidden=true;$("voteStatus").textContent="";
 applyProbePreset(s.recordedMode);
 $("bassMode").disabled=true;$("bassManual").hidden=true;
 for(const id of ["transition","likeMix","dislikeMix"])$(id).disabled=true;
 $("bassPoint").hidden=true;$("styleHint").textContent="";
 const limit=mixBounds(a,b,phase).limit;
 const warning=limit!==null&&end-fade>limit+.0005?" · nach Outro":"";
 const cueLabel=p?.cue?"Verbindlicher Cue":p?.energyCue?"Energy-Marke · Empfehlung":"Automatische Mixpunkte";
 set("planReason",(p?.beats?p.beats+" Beats · max. "+p.drift+" ms geplant · "+cueLabel:data.mix?.reason||"Standardblende ohne Beat-Abgleich")+warning);
 $("mixPanel").hidden=false;$("listenMix").disabled=true;$("editMix").disabled=true;$("needle").hidden=true;
 $("mixEditor").inert=true;
 $("mixWaves").getContext("2d").clearRect(0,0,$("mixWaves").width,$("mixWaves").height);
 set("inspectMode",(historyNumber?"Messung #"+historyNumber:p?.beats?p.beats+" Beats":"Standardblende")+" · "+fade.toFixed(1)+" s");
 [a,b].forEach((t,i)=>{
  const id=i?"B":"A";
  set("deck"+id,t.artist+" – "+t.title);
  set("meta"+id,t.bpm+" BPM · "+t.key+(grid[i]?.estimated?" · Planraster":grid[i]?"":" · kein Raster"));
 });
 set("exitA","A · Blende "+clockText(end-fade)+" → "+clockText(end));
 set("enterB","B · Einstieg "+start.toFixed(2)+" s");
 set("difference","Δ "+Math.abs(a.bpm-b.bpm).toFixed(1)+" BPM");
 s.summary=p?.beats?"Geplante Beatabweichung bis "+p.drift+" ms · "+cueLabel:
  data.mix?.reason||"Standardblende ohne Beat-Abgleich";
 set("mixMessage","Lade Wellenformen …");
 if(s.testWindow){
  s.summary=({swap:"Basswechsel",blend:"Weicher Basswechsel",none:"Klassisch"}[p.mode])+" · "+p.reason;
  set("planReason",s.summary+(p.drift!=null?" · max. "+p.drift+" ms vor EQ":""));
 }
 Promise.all(s.tracks.map(t=>reference(t.id).catch(()=>null))).then(waves=>{
  if(s!==scene)return;
  s.waves=waves;
  const ready=waves.every(Boolean);
  $("restoreProbe").disabled=!ready;
  $("listenMix").disabled=!ready;
  if(ready&&typeof restoreBeats==="function")restoreBeats(s);
  prepareEditor(s);$("mixEditor").inert=false;
  set("mixMessage",ready?s.summary:"Wellenform unvollständig · Audioquelle prüfen");
  drawMix();
 });
}
window.addEventListener("hashchange",()=>{syncMonitor();inspect(studioData)});

let weeklySet=null,playWeekSet;
function djEffects(data){
 const {style,bassMode,shift,dbA,dbB}=data;
 if(!["fade","bass","down","up","echo"].includes(style)||
    !["none","cross","in","out","swap","blend","manual"].includes(bassMode)||
    !Number.isInteger(shift)||Math.abs(shift)>80||
    ![dbA,dbB].every(v=>Number.isFinite(v)&&v>=-36&&v<=0))throw Error("Ungültige Effekte");
 return {style,bassMode,shift,dbA,dbB};
}
function djExport(rows){
 if(!rows.length||rows.length>500)throw Error("1 bis 500 Titel erforderlich");
 const lines=["#EXTM3U"];
 for(const [i,r] of rows.entries()){
  if(!/^[a-f0-9]{24}$/.test(r.id)||djProblem(rows,i))throw Error("Titel "+(i+1)+" prüfen");
  const m=r.marks;
  const title=[r.artist,r.title].filter(Boolean).join(" - ").replace(/[\u0000-\u001f\u007f]/g," ").trim();
  lines.push("#EXTINF:"+Math.round(r.ms/1000)+","+(title||r.id));
  const marks=["in","out","fade"].filter(k=>m[k]!=null).map(k=>k.toUpperCase()+"="+Number(m[k].toFixed(3)));
  if(marks.length)lines.push("#MUSICX:"+marks.join(","));
  if(["style","bassMode","shift","dbA","dbB"].some(k=>m[k]!=null)){
   const effects=djEffects({style:"fade",bassMode:"none",shift:0,dbA:-24,dbB:-24,...m});
   lines.push("#MUSICX-FX:"+JSON.stringify(effects));
  }
  lines.push(r.id+".mp3");
 }
 const raw=lines.join("\r\n")+"\r\n";
 if(new TextEncoder().encode(raw).length>1048576)throw Error("Set grösser als 1 MiB");
 return raw;
}
function parsePlaylist(raw,origin=""){
 const external=["TagStudioSX","DJ.Studio"].includes(origin);
 let name="";
 const rows=[];
 let label="",marks={},ignored=0,seconds=0;
 for(const [i,part] of raw.replace(/^\uFEFF/,"").split(/\r\n?|\n/).entries()){
  const line=part.trim(),fail=msg=>{throw Error("Zeile "+(i+1)+" · "+msg)};
  if(!line)continue;
  if(/^#PLAYLIST:/i.test(line)){
   name=line.slice(10).trim().slice(0,70);continue;
  }
  if(/^#EXTINF:/i.test(line)){
   if(!line.includes(","))fail("EXTINF ohne Titeltrennzeichen");
   seconds=Number(line.slice(8,line.indexOf(",")));
   label=line.slice(line.indexOf(",")+1).trim();continue;
  }
  if(/^#EXT-X-/i.test(line))fail("Streaming-Playlist nicht unterstützt");
  if(/^#MUSICX-FX:/i.test(line)){
   if("style" in marks)fail("Doppelte Effekte");
   try{Object.assign(marks,djEffects(JSON.parse(line.slice(11))))}
   catch{fail("Ungültige Effekte")}
   continue;
  }
  if(/^#MUSICX:|^#EXTVLCOPT:(start|stop)-time=/i.test(line)){
   const fields=line.slice(line.indexOf(":")+1).replace(/^start-time=/i,"IN=").replace(/^stop-time=/i,"OUT=");
   for(const token of fields.split(",")){
    const m=/^(IN|OUT|FADE)\s*=\s*(\d+(?:\.\d{1,3})?)$/i.exec(token.trim());
    if(!m)fail("Ungültige Mixmarke");
    const key=m[1].toLowerCase(),value=Number(m[2]);
    if(key in marks||value>86400||(key==="fade"&&(value<1||value>16)))fail("Ungültige oder doppelte Mixmarke");
    marks[key]=value;
   }
   continue;
  }
  if(line.startsWith("#")){if(!/^#EXTM3U$/i.test(line))ignored++;continue}
  let path=line.replaceAll("\\","/").replace(/^[a-z]:\//i,"/");
  // External lists are hints only. Discard parent folders before matching.
  if(external&&label&&!path.startsWith("//")&&!/[:?\x00-\x1f]|%[a-f0-9]{2}/i.test(path)){
   const leaf=path.split("/").at(-1);
   if(/\.mp3$/i.test(leaf))path=leaf.replaceAll("#"," ");
  }
  if(path.startsWith("//")||/[:?#\x00-\x1f]|(?:^|\/)\.\.(?:\/|$)|%[a-f0-9]{2}/i.test(path)||!/(?:^|\/)[^/]+\.mp3$/i.test(path))
   fail("Nur lokale MP3-Einträge ohne URLs oder übergeordnete Verzeichnisse");
  if(marks.out!==undefined&&marks.out<=(marks.in??0))fail("Ende muss nach dem Einstieg liegen");
  const stem=path.split("/").at(-1).slice(0,-4);
  rows.push({label:label||stem,stem,marks,seconds});label="";marks={};seconds=0;
  if(rows.length>500)fail("Maximal 500 Titel pro Set");
 }
 if(label||Object.keys(marks).length)throw Error("Titel nach Metadaten fehlt");
 if(!rows.length)throw Error("Keine MP3-Einträge gefunden");
 return {rows,ignored,name};
}
function djImport(raw,origin,fileName,index){
 const data=parsePlaylist(raw,origin);
 const rows=data.rows.map(item=>djAssign(item,djMatch(item,index)));
 const name=data.name||fileName.replace(/\.m3u8?$/i,"").slice(0,70);
 const missing=rows.filter(t=>!t.id&&!t.ambiguous).length;
 const ambiguous=rows.filter(t=>t.ambiguous).length;
 const notes=[(rows.length-missing-ambiguous)+" von "+rows.length+" Titeln zugeordnet"];
 if(missing)notes.push(missing+" fehlen");
 if(ambiguous)notes.push(ambiguous+" mehrdeutig");
 if(data.ignored)notes.push(data.ignored+" unbekannte Kommentarzeilen ignoriert");
 if(origin){
  const marked=rows.filter(t=>["in","out","fade"].some(k=>k in t.marks)).length;
  notes.push(marked+" Titel mit Mixmarken");
  if(marked<rows.length)notes.push("Fehlende Marken verwenden Standardwerte");
  if(origin==="DJ.Studio"){
   const differences=[];
   data.rows.forEach(({seconds},i)=>{
    if(rows[i].id&&Number.isFinite(seconds)&&seconds>0&&Math.abs(seconds-rows[i].ms/1000)>1)
     differences.push(i+1);
   });
   if(differences.length)notes.push("Laufzeit weicht um mehr als 1 s ab bei Position "+differences.join(", "));
   if(rows.every((_,i)=>!djProblem(rows,i)))notes.push("Set mit Blenden: "+Number(djSeconds(rows).toFixed(3))+" s");
   notes.push("Tempoverläufe, Beatgrids und DJ.Studio-Effekte werden nicht übertragen");
  }
 }
 return {doc:{id:"",name,rows},message:notes.join(" · ")};
}
function djKey(value){
 return String(value||"").normalize("NFKC").toLowerCase().replace(/[_\s]+/g," ").replace(/[–—]/g,"-").trim();
}
function djIndex(tracks){
 const index=new Map();
 for(const t of tracks){
  for(const key of new Set([djKey(t.title),djKey(t.artist+" - "+t.title),djKey(t.id)])){
   if(key)index.set(key,index.has(key)?null:t);
  }
 }
 return index;
}
function djMatch(item,index){
 if(/^[a-f0-9]{24}$/.test(item.stem)&&index.has(item.stem))return index.get(item.stem);
 const key=djKey(item.label);
 const t=index.get(key);
 if(t||t===null)return t;
 if(item.label!==item.stem&&key.includes(" - "))return undefined;
 return index.get(djKey(item.stem));
}
function djProblem(rows,i){
 const r=rows[i];
 if(!r.id)return r.ambiguous?"Mehrdeutig":"Titel fehlt";
 if(!(r.ms>0))return "Laufzeit fehlt";
 const m=r.marks,start=m.in??0,end=m.out??r.ms/1000,fade=m.fade??4;
 if(![start,end,fade].every(Number.isFinite)||start<0||end>r.ms/1000||end<=start)return "Einstieg oder Ende ungültig";
 if(fade<1||fade>16)return "Blende muss 1 bis 16 Sekunden dauern";
 const before=i?(rows[i-1].marks.fade??4):0,after=i<rows.length-1?fade:0;
 if(end-start<before+after)return "Zu wenig Platz für die Blenden";
 return "";
}
function djLayout(rows){
 let at=0;
 return rows.map((t,i)=>{
  const offset=t.marks.in??0,duration=(t.marks.out??t.ms/1000)-offset;
  const fade=i+1<rows.length?t.marks.fade??4:0;
  const slot={at,offset,duration,fade};
  at+=duration-fade;
  return slot;
 });
}
function djPair(a,b){
 const m=a.marks;
 const s={tracks:[a,b],grid:[a.grid,b.grid],end:m.out??a.ms/1000,fade:m.fade??4,
  start:b.marks.in??0,style:m.style||"fade",bassMode:m.bassMode||"none",shift:m.shift||0,
  dbA:m.dbA??-24,dbB:m.dbB??-24,summary:"Vorschau beendet"};
 s.swap=bassTiming(s);
 s.lead=Math.max(0,Math.min(4,s.end-s.fade-(m.in??0)));
 s.tail=Math.max(0,Math.min(4,(b.marks.out??b.ms/1000)-s.start-s.fade));
 return s;
}
function djPreset(s){
 return {style:s.style,bassMode:s.bassMode,shift:s.swap.shift,dbA:s.dbA,dbB:s.dbB,fade:s.fade};
}
function djAdjust(rows,i,handle,delta){
 const a=rows[i],b=rows[i+1],s=djPair(a,b);
 const clamp=(v,lo,hi)=>Math.round(Math.max(lo,Math.min(hi,v))*1000)/1000;
 const min=(a.marks.in??0)+(i?(rows[i-1].marks.fade??4):0);
 const max=(b.marks.out??b.ms/1000)-(i+2<rows.length?(b.marks.fade??4):0);
 if(handle==="dsLeft")return [i,"fade",clamp(s.fade-delta,1,Math.min(16,s.end-min,max-s.start))];
 if(handle==="dsRight")return [i,"out",clamp(s.end+delta,min+s.fade,a.ms/1000)];
 return [i+1,"in",clamp(s.start+delta,0,max-s.fade)];
}
function djCompatibility(a,b){
 const tempo=a.bpm>0&&b.bpm>0?"Δ "+Math.abs(a.bpm-b.bpm).toFixed(1)+" BPM":"Tempo unbekannt";
 return tempo+" · "+harmony(a.key,b.key);
}
function djWire(ctx,src,output,rows,layout,i,begin){
 const incoming=i>0,outgoing=i+1<rows.length;
 // A middle deck first fades in, then passes through its own outgoing chain.
 const bus=incoming&&outgoing?ctx.createGain():output;
 if(incoming)wirePreview(ctx,src,bus,djPair(rows[i-1],rows[i]),1,begin+layout[i].at);
 if(outgoing)wirePreview(ctx,incoming?bus:src,output,djPair(rows[i],rows[i+1]),0,begin+layout[i+1].at);
 if(!incoming&&!outgoing)src.connect(output);
 const slot=layout[i];
 src.start(begin+slot.at,slot.offset,slot.duration);
}
function djSeconds(rows){
 return rows.reduce((sum,r,i)=>sum+(r.marks?.out??r.ms/1000)-(r.marks?.in??0)-
  (i===rows.length-1?0:r.marks?.fade??4),0);
}
function djAssign(item,t){
 const marks={...item.marks};
 if(!t)return {label:item.label,marks,missingId:item.id||item.missingId,ambiguous:t===null};
 const {id,artist,title,ms,bpm,key}=t;
 return {id,artist,title,ms,bpm,key,label:artist+" – "+title,marks};
}
function djRestore(data,byId){
 const rows=data.rows.map(r=>{
  const id=r.id||r.missingId;
  return djAssign(r,id?byId.get(id):r.ambiguous?null:undefined);
 });
 return {id:data.id,name:data.name,rows};
}
function djReload(data,byId){
 const restore=entry=>({doc:djRestore(entry.doc,byId),
  pos:Number.isInteger(entry.pos)&&entry.pos>=0&&entry.pos<entry.doc.rows.length?entry.pos:0});
 const undo=data.previous&&Array.isArray(data.previous.doc?.rows)?[restore(data.previous)]:[];
 return {...restore({doc:data,pos:data.pos}),undo};
}
function djPresetValues(values){
 const {fade}=values;
 if(!Number.isFinite(fade)||fade<1||fade>16)throw Error("Ungültige Überblendung");
 return {...djEffects(values),fade};
}
async function djDecode(ctx,row,slot,i,signal){
 signal.throwIfAborted();
 const res=await fetch("/api/audio/"+row.id,{signal});
 if(!res.ok)throw Error("Titel "+(i+1)+" nicht lesbar");
 const bytes=await res.arrayBuffer();
 signal.throwIfAborted();
 const buffer=await ctx.decodeAudioData(bytes);
 signal.throwIfAborted();
 if(buffer.duration+.1<slot.offset+slot.duration)throw Error("Titel "+(i+1)+" kürzer als geplant");
 return buffer;
}
(()=>{
 const storage="musicx.sets.v1",draftKey="musicx.setDraft.v1";
 let catalog,byId,index,version,saved=[],doc={id:"",name:"",rows:[]},pos=0,undo=[],pair=null,ready=false,busy=false;
 const msg=(text,bad=false)=>{$("dsStatus").textContent=text;$("dsStatus").classList.toggle("problem",bad)};
 const current=()=>doc.rows[pos];
 const copy=()=>structuredClone(doc);
 function remember(){
  undo.push({doc:copy(),pos});if(undo.length>15)undo.shift();
 }
 function cache(){
  try{localStorage.setItem(draftKey,JSON.stringify({...doc,pos,previous:undo.at(-1)}))}
  catch{
   try{localStorage.setItem(draftKey,JSON.stringify(doc));msg("Entwurf ohne Rückgängig gespeichert.",true)}
   catch{msg("Entwurf konnte nicht gespeichert werden.",true)}
  }
 }
 const assign=djAssign;
 const restore=data=>djRestore(data,byId);
 function options(){
  const first=qNode("option","Gespeichertes Set öffnen …");first.value="";
  $("dsSaved").replaceChildren(first,...saved.map(x=>{
   const option=qNode("option",x.name+" · "+x.rows.length+" Titel");option.value=x.id;return option;
  }));
  $("dsSaved").value=doc.id;
 }
 function overview(bad){
  const rows=doc.rows,box=$("dsViewport"),strip=$("dsStrip");
  $("dsOverview").hidden=!rows.length;
  $("dsPlayAll").disabled=!!bad||!rows.length||busy;
  box.hidden=!!bad;
  if(!rows.length||bad){set("dsPosition",bad?"Zuerst alle markierten Titel prüfen":"");return}
  const total=djSeconds(rows),layout=djLayout(rows);
  const width=Math.max(box.clientWidth,rows.length*165);
  strip.style.width=width+"px";
  $("dsClips").replaceChildren(...layout.map(({at,fade,duration},i)=>{
   const t=rows[i];
   const block=qButton("",(i+1)+" · "+t.label+" · "+clockText(at),()=>{
    pos=i;render();
   });
   block.className="dsClip";block.style.left=100*at/total+"%";block.style.width=100*duration/total+"%";
   block.setAttribute("aria-pressed",String(i===pos));
   block.append(qNode("span",clockText(at)+" · "+(t.bpm||"–")+" BPM"),(i+1)+" · "+t.title);
   if(fade){
    const area=qNode("i","");area.style.width=100*fade/duration+"%";block.append(area);
   }
   return block;
  }));
  if(!audition?.whole)set("dsPosition",clockText(total)+" · "+rows.length+" Titel");
  const chosen=$("dsClips").children[pos];
  if(chosen&&(chosen.offsetLeft<box.scrollLeft||chosen.offsetLeft+chosen.offsetWidth>box.scrollLeft+box.clientWidth))
   box.scrollLeft=Math.max(0,chosen.offsetLeft-30);
 }
 new ResizeObserver(()=>{if(!$("sets").hidden&&ready)overview(doc.rows.some((r,i)=>djProblem(doc.rows,i)))}).observe($("dsOverview"));
 $("dsVolume").value=$("volume").value;
 $("dsVolume").oninput=()=>{
  $("volume").value=$("dsVolume").value;volume();
 };
 $("dsPause").onclick=async()=>{
  const run=audition;if(!run?.whole)return;
  const pause=run.ctx.state==="running";
  if(pause)await run.ctx.suspend();else await run.ctx.resume();
  if(run===audition)$("dsPause").textContent=pause?"Weiter":"Pause";
 };
 $("dsPlayAll").onclick=()=>playWhole(doc.rows);
 playWeekSet=(songs,button)=>{
  try{return playWhole(weekPreviewRows(songs),button)}
  catch(err){set("weekPreview",err.message)}
 };
 async function playWhole(source,weekButton=null){
  if(audition?.whole&&audition.weekButton===weekButton){stopMix();return}
  if(!source.length||source.some((r,i)=>djProblem(source,i)))return;
  if(audition)stopMix();if(active||pendingMount)stop();
  const rows=structuredClone(source),layout=djLayout(rows),total=djSeconds(rows);
  const position=weekButton?"weekPreview":"dsPosition";
  const ctx=new AudioContext(),run=audition={whole:true,weekButton,ctx,abort:new AbortController()};
  startVolume();
  (weekButton||$("dsPlayAll")).textContent="■ Stopp";set(position,"Lade Set …");
  try{
   await ctx.resume();
   if(run!==audition)return;
   run.output=ctx.createGain();run.output.gain.value=Number($("volume").value)/100;
   const headroom=ctx.createGain();headroom.gain.value=.55;
   run.output.connect(headroom);headroom.connect(ctx.destination);
   const decode=i=>djDecode(ctx,rows[i],layout[i],i,run.abort.signal);
   const first=await Promise.all(rows.slice(0,2).map((_,i)=>decode(i)));
   if(run!==audition)return;
   const begin=ctx.currentTime+.2;
   function schedule(i,buffer){
    const src=ctx.createBufferSource();src.buffer=buffer;
    if(i===rows.length-1)src.onended=()=>{
     if(audition===run){stopMix();set(position,"Set beendet · "+clockText(total))}
    };
    djWire(ctx,src,run.output,rows,layout,i,begin);
   }
   first.forEach((b,i)=>schedule(i,b));first.length=0;
   if(!weekButton){$("dsPause").disabled=false;$("dsCursor").hidden=false}
   let next=2,loading=false,index=0;
   async function tickSet(){
    if(audition!==run)return;
    const elapsed=Math.max(0,ctx.currentTime-begin);
    while(index+1<rows.length&&layout[index+1].at<=elapsed)index++;
    set(position,clockText(elapsed)+" / "+clockText(total)+" · Titel "+(index+1));
    if(!weekButton){
     $("dsCursor").style.left=100*elapsed/total+"%";
     const box=$("dsViewport"),x=$("dsCursor").offsetLeft;
     if(x>box.scrollLeft+box.clientWidth-20)box.scrollLeft=Math.max(0,x-40);
    }
    if(next>=rows.length)return;
    if(elapsed>=layout[next].at){stopMix();set(position,"Nachladen zu langsam · Stopp vor Titel "+(next+1));return}
    if(loading||layout[next].at-elapsed>30)return;
    loading=true;
    try{
     const buffer=await decode(next);
     if(run!==audition)return;
     if(ctx.currentTime>=begin+layout[next].at)throw Error();
     schedule(next,buffer);next++;loading=false;
    }catch{
     if(audition===run){stopMix();set(position,"Titel "+(next+1)+" konnte nicht rechtzeitig geladen werden.")}
    }
   }
   run.timer=setInterval(tickSet,200);tickSet();
  }catch(err){
   if(audition===run){stopMix();set(position,"Set-Vorschau nicht verfügbar · "+err.message)}
  }
 }
 const presetsKey="musicx.transitionPresets.v1";
 let presets=[],drag=null;
 function readPresets(){
  try{
   const data=JSON.parse(localStorage.getItem(presetsKey)||"[]");
   if(!Array.isArray(data))throw Error();
   presets=data;
   const blank=qNode("option","Preset auswählen …");blank.value="";
   $("dsPreset").replaceChildren(blank,...presets.map((item,i)=>{
    const option=qNode("option",item.name);option.value=String(i);return option;
   }));
   $("dsDropPreset").disabled=$("dsApply").disabled=true;
  }catch{msg("Presets konnten nicht geladen werden.",true)}
 }
 for(const [to,from] of [["dsStyle","transition"],["dsBass","bassMode"]]){
  $(to).replaceChildren(...Array.from($(from).options,option=>option.cloneNode(true)));
 }
 function effects(s){
  $("dsStyle").value=s.style;$("dsBass").value=s.bassMode;
  $("dsShift").hidden=!["swap","blend"].includes(s.bassMode);
  $("dsLevels").hidden=s.bassMode!=="manual";
  $("dsDbA").value=s.dbA;$("dsDbB").value=s.dbB;
  $("dsMinus").disabled=s.swap.shift<=s.swap.min;
  $("dsPlus").disabled=s.swap.shift>=s.swap.max;
  set("dsPoint","Bass bei +"+s.swap.point.toFixed(3)+" s");
 }
 function changeEffect(fields){
  if(!pair)return;
  const a=current(),before=a.marks;
  a.marks={...before,...fields};
  if(djProblem(doc.rows,pos)||djProblem(doc.rows,pos+1)){
   a.marks=before;msg("Für diese Blende ist im Titelpaar zu wenig Platz.",true);return;
  }
  const next=a.marks;a.marks=before;remember();a.marks=next;render();msg("Übergang im Entwurf aktualisiert");
 }
 $("dsStyle").onchange=e=>changeEffect({style:e.target.value,bassMode:e.target.value==="bass"?"swap":"none",shift:0});
 $("dsBass").onchange=e=>changeEffect({bassMode:e.target.value});
 for(const [id,n] of [["dsMinus",-1],["dsPlus",1]])$(id).onclick=()=>changeEffect({shift:pair.swap.shift+n});
 for(const id of ["A","B"])$("dsDb"+id).onchange=e=>changeEffect({["db"+id]:Math.max(-36,Math.min(0,Number(e.target.value)))});
 $("dsPreset").onchange=e=>{$("dsDropPreset").disabled=$("dsApply").disabled=e.target.value===""};
 $("dsDropPreset").onclick=()=>{
  const item=presets[Number($("dsPreset").value)];
  if(!item||!$("dsPreset").value)return;
  try{
   const stored=localStorage.getItem(presetsKey);
   if(stored!==JSON.stringify(presets)){readPresets();msg("Liste aktualisiert. Bitte erneut auswählen.",true);return}
   localStorage.setItem(presetsKey,JSON.stringify(presets.filter(x=>x!==item)));
   readPresets();$("dsPresetName").value=item.name;msg("Preset entfernt. Bestehende Übergänge bleiben erhalten.");
  }catch{msg("Preset konnte nicht entfernt werden.",true)}
 };
 $("dsApply").onclick=()=>{
  const value=$("dsPreset").value;
  if(value==="")return;
  try{
   if(localStorage.getItem(presetsKey)!==JSON.stringify(presets)){
    readPresets();msg("Liste aktualisiert. Bitte erneut auswählen.",true);return;
   }
   changeEffect(djPresetValues(presets[Number(value)].values));
  }catch{msg("Vorgabe ungültig oder nicht verfügbar.",true)}
 };
 $("dsStore").onclick=()=>{
  const name=$("dsPresetName").value.trim();
  if(!name||!pair){msg("Preset-Namen und gültiges Titelpaar wählen.",true);return}
  try{
   const data=JSON.parse(localStorage.getItem(presetsKey)||"[]");
   if(data.some(item=>djKey(item.name)===djKey(name))){msg("Preset-Name bereits vergeben.",true);return}
   data.push({name,values:djPreset(pair)});localStorage.setItem(presetsKey,JSON.stringify(data));
   readPresets();$("dsPreset").value=String(data.length-1);$("dsDropPreset").disabled=$("dsApply").disabled=false;
   $("dsPresetName").value="";msg("Preset im Browser gespeichert");
  }catch{msg("Preset nicht gespeichert.",true)}
 };
 function handles(){
  const show=!!pair?.waves;
  for(const id of ["dsLeft","dsRight","dsCue"]){
   const el=$(id);el.hidden=!show;
   if(show){
    const axis=timeline(pair.fade,false);
    el.style.left=100*axis.fraction(id==="dsRight"?pair.fade:0)+"%";
   }
  }
 }
 function markEdit(handle,delta,rows){
  const [i,field,value]=djAdjust(rows,pos,handle,delta);
  doc.rows[i].marks[field]=value;
  const s=djPair(current(),doc.rows[pos+1]);
  s.waves=pair.waves;pair=s;
  $("dsOut").value=s.end;$("dsFade").value=s.fade;
  effects(s);paint();handles();
  set("dsAudio","Blende ab "+(s.end-s.fade).toFixed(3)+" s · Ende A "+s.end.toFixed(3)+" s · Einstieg B "+s.start.toFixed(3)+" s");
 }
 for(const id of ["dsLeft","dsRight","dsCue"]){
  const el=$(id);
  el.onpointerdown=e=>{
   if(!pair?.waves||drag||e.button!==0)return;
   if(audition)stopMix();
   remember();el.setPointerCapture(e.pointerId);
   drag={pointer:e.pointerId,x:e.clientX,unit:timeline(pair.fade,false).span/$("dsWaves").clientWidth,rows:copy().rows};
  };
  el.onpointermove=e=>{
   if(drag?.pointer!==e.pointerId)return;
   markEdit(id,(e.clientX-drag.x)*drag.unit,drag.rows);
   el.style.left=Math.max(0,Math.min($("dsPlot").clientWidth,e.clientX-$("dsPlot").getBoundingClientRect().left))+"px";
  };
  el.onlostpointercapture=e=>{
   if(drag?.pointer!==e.pointerId)return;
   drag=null;list();handles();cache();msg("Mixmarke im Entwurf aktualisiert");
  };
  el.onkeydown=e=>{
   if(!pair?.waves||!["ArrowLeft","ArrowRight"].includes(e.key))return;
   e.preventDefault();if(audition)stopMix();remember();
   markEdit(id,(e.key==="ArrowLeft"?-1:1)*(e.shiftKey ? .005 : .1),doc.rows);
   list();cache();
  };
 }
 function stopPreview(){
  if(audition?.whole||audition?.queue===$("dsListen"))stopMix();
  pair=null;handles();$("dsListen").disabled=true;
  const canvas=$("dsWaves");canvas.getContext("2d").clearRect(0,0,canvas.width,canvas.height);
 }
 function paint(){if(pair?.waves)drawMix(pair,$("dsWaves"))}
 new ResizeObserver(paint).observe($("dsWaves"));
 async function preview(){
  stopPreview();
  const a=current(),b=doc.rows[pos+1];
  $("dsPair").hidden=!a||!b;
  if(!a||!b)return;
  set("dsCompat",a.id&&b.id?djCompatibility(a,b):"Zuordnung ausstehend");
  set("dsA","A · "+a.label);set("dsB","B · "+b.label);
  const invalid=!!(djProblem(doc.rows,pos)||djProblem(doc.rows,pos+1));
  for(const el of $("dsPair").querySelectorAll("select,input,button"))if(!["dsListen","dsApply"].includes(el.id))el.disabled=invalid;
  $("dsDropPreset").disabled=$("dsApply").disabled=invalid||$("dsPreset").value==="";
  if(invalid){
   set("dsAudio","Zuerst beide Titel und Mixmarken prüfen.");return;
  }
  const s=pair=djPair(a,b);
  effects(s);
  set("dsAudio","Lade Wellenformen …");
  const waves=await Promise.all([a,b].map(t=>reference(t.id).catch(()=>null)));
  if(pair!==s)return;
  if(!waves.every(Boolean)){set("dsAudio","Audioquelle nicht verfügbar");return}
  s.waves=waves;paint();handles();$("dsListen").disabled=false;
  set("dsAudio","Blende ab "+(s.end-s.fade).toFixed(3)+" s · Einstieg B "+s.start.toFixed(3)+" s");
 }
 $("dsListen").onclick=()=>{
  if(audition?.queue===$("dsListen")){stopMix();return}
  if(!pair?.waves)return;
  if(audition)stopMix();
  playTransition(pair,$("dsListen"));
 };
 function list(){
  const rows=doc.rows,bad=rows.filter((r,i)=>djProblem(rows,i)).length;
  overview(bad);
  set("dsStats",rows.length+" Titel · "+(bad?bad+" prüfen":clockText(djSeconds(rows))));
  $("dsForget").disabled=!doc.id||!saved.some(s=>s.id===doc.id);
  $("dsSave").disabled=!ready||!doc.name.trim()||!rows.length||busy;
  $("dsCopy").disabled=!ready||busy||!rows.length;
  $("dsExport").disabled=!ready||busy||!!bad||!rows.length;
  $("dsPlan").disabled=$("dsSave").disabled||!!bad||djSeconds(rows)>1439*60;
  $("dsUndo").disabled=!undo.length;
  const box=$("dsRows"),scroll=box.scrollTop,slots=bad?null:djLayout(rows);
  box.replaceChildren(...rows.map((r,i)=>{
   const why=djProblem(rows,i),button=qButton((i+1)+" · "+r.label,"Titel "+(i+1)+" · "+r.label,()=>{pos=i;render()});
   button.className="dsRow"+(why?" problem":"");button.setAttribute("aria-pressed",String(pos===i));
   const start=slots?"ab "+clockText(slots[i].at)+" · ":"";
   button.append(qNode("span",why||start+[clockText(r.ms/1000),(r.bpm||"–")+" BPM",r.key||"–",i<rows.length-1?(r.marks.fade??4)+" s Mix":"Ende"].join(" · ")));
   return button;
  }));
  box.scrollTop=scroll;
  const r=current();
  set("dsError",r?djProblem(rows,pos):"");
 }
 function search(){
  const term=djKey($("dsSearch").value),box=$("dsResults");
  box.replaceChildren();
  if(!ready||!term)return;
  const results=catalog.filter(t=>djKey(t.artist+" "+t.title).includes(term)).slice(0,8);
  if(!results.length)box.textContent="Keine Treffer";
  for(const t of results){
   const replace=!!current()&&!current().id;
   const label=(replace?"Zuordnen · ":"+ ")+t.artist+" – "+t.title+" · "+clockText(t.ms/1000)+" · "+(t.bpm||"–")+" BPM · "+t.id.slice(-5);
   const button=qButton(label,label,()=>{
    remember();
    if(replace)doc.rows[pos]=assign(current(),t);
    else{doc.rows.push(assign({},t));pos=doc.rows.length-1}
    $("dsSearch").value="";render();msg(replace?"Titel zugeordnet":"Titel hinzugefügt");
   },!replace&&doc.rows.length>=500);
   button.className="dsRow";box.append(button);
  }
 }
 function render(){
  pos=Math.min(Math.max(0,pos),Math.max(0,doc.rows.length-1));
  const r=current();
  options();$("dsName").value=doc.name;
  $("dsMarks").disabled=!r?.id;
  $("dsUp").disabled=!r||pos===0;$("dsDown").disabled=!r||pos===doc.rows.length-1;
  $("dsRemove").disabled=!r;
  set("dsTrack",r?r.label:"Titel auswählen");
  set("dsDetail",!r?"Playlist importieren oder Titel über die Suche hinzufügen.":r.id?
    "Länge "+(r.ms/1000).toFixed(3)+" s · Ende inklusive Blende":"Über die Suche einen Bibliothekstitel zuordnen.");
  $("dsIn").value=r?.marks.in??0;$("dsOut").value=r?.marks.out??(r?.id?r.ms/1000:"");
  $("dsFade").value=r?.marks.fade??4;$("dsFade").disabled=pos===doc.rows.length-1;
  list();search();preview();cache();
  const box=$("dsRows"),item=box.children[pos];
  if(item){
   const top=item.getBoundingClientRect().top-box.getBoundingClientRect().top;
   if(top<0||top+item.offsetHeight>box.clientHeight)box.scrollTop+=top;
  }
 }
 $("dsSearch").oninput=search;
 $("dsName").oninput=()=>{doc.name=$("dsName").value;list();cache()};
 for(const field of ["In","Out","Fade"]){
  const el=$("ds"+field);
  el.onfocus=()=>{if(current())remember()};
  el.oninput=()=>{
   const r=current();if(!r)return;
   r.marks[field.toLowerCase()]=Number.isFinite(el.valueAsNumber)?el.valueAsNumber:-1;
   list();preview();cache();msg("Mixmarken im Entwurf geändert");
  };
 }
 function move(step){
  remember();const [row]=doc.rows.splice(pos,1);
  if(step){pos+=step;doc.rows.splice(pos,0,row)}
  render();msg(step?"Reihenfolge geändert":"Titel aus Entwurf entfernt");
 }
 $("dsUp").onclick=()=>move(-1);$("dsDown").onclick=()=>move(1);$("dsRemove").onclick=()=>move(0);
 $("dsUndo").onclick=()=>{if(undo.length){({doc,pos}=undo.pop());render();msg("Änderung rückgängig gemacht")}};
 $("dsNew").onclick=()=>{remember();doc={name:"",rows:[],id:""};pos=0;render();msg("Neuer Entwurf")};
 $("dsSaved").onchange=e=>{
  const item=saved.find(s=>s.id===e.target.value);
  if(item){remember();doc=restore(item);pos=0;render();msg("Set geladen")}
 };
 function save(){
  try{
   if(localStorage.getItem(storage)!==version)throw Error("Sets in einem anderen Tab geändert. Bitte neu laden.");
   const name=doc.name.trim();
   if(saved.some(s=>s.id!==doc.id&&djKey(s.name)===djKey(name)))throw Error("Set-Name bereits vergeben");
   const item={...copy(),id:doc.id||crypto.randomUUID(),name};
   const next=[...saved.filter(s=>s.id!==doc.id),item],raw=JSON.stringify(next);
   localStorage.setItem(storage,raw);saved=next;version=raw;doc.id=item.id;
   cache();options();msg("Set im Browser gespeichert");return true;
  }catch(err){msg("Speichern fehlgeschlagen · "+err.message,true);return false}
 }
 $("dsSave").onclick=save;
 $("dsCopy").onclick=()=>{
  if(!ready||busy||!doc.rows.length)return;
  const base=doc.name.trim()||"DJ-Set",used=new Set(saved.map(s=>djKey(s.name)));
  used.add(djKey(base));
  let name,n=1;
  do{
   const suffix=" – Kopie"+(n===1?"":" "+n);
   name=base.slice(0,70-suffix.length).replace(/[\uD800-\uDBFF]$/,"").trimEnd()+suffix;
   n++;
  }while(used.has(djKey(name)));
  remember();doc={...copy(),id:"",name};render();
  msg("Kopie als Entwurf angelegt · mit «Set speichern» separat sichern");
 };
 $("dsExport").onclick=()=>{
  try{
   const raw=djExport(doc.rows);
   const url=URL.createObjectURL(new Blob([raw],{type:"audio/x-mpegurl;charset=utf-8"}));
   const link=document.createElement("a");link.href=url;
   link.download=(doc.name.trim().replace(/[\\/:*?"<>|\x00-\x1f]/g,"_")||"MusiCX-Set")+".m3u8";
   document.body.append(link);link.click();link.remove();
   setTimeout(()=>URL.revokeObjectURL(url),30000);
   msg("MusiCX-M3U8 · "+doc.rows.length+" Titel mit Mixmarken · ohne Audiodateien");
  }catch(err){msg("Export abgebrochen · "+err.message,true)}
 };
 $("dsForget").onclick=()=>{
  try{
   if(!doc.id||localStorage.getItem(storage)!==version)throw Error();
   const next=saved.filter(s=>s.id!==doc.id),raw=JSON.stringify(next);
   localStorage.setItem(storage,raw);saved=next;version=raw;doc.id="";
   render();msg("Aus der Liste genommen. Der Entwurf bleibt erhalten und kann erneut gespeichert werden.");
  }catch{msg("Liste nicht geändert. Bitte neu laden.",true)}
 };
 $("dsPlan").onclick=()=>{
  if(!save())return;
  weeklySet=weekSetBlock(doc.name,doc.rows);
  location.hash="#week";
 };
 $("dsFile").onchange=async e=>{
  const file=e.target.files[0],origin=$("dsOrigin").value;e.target.value="";
  if(!file||!ready||busy)return;
  busy=true;list();
  try{
   if(!/\.m3u8?$/i.test(file.name)||file.size>1048576)throw Error("M3U oder M3U8 bis 1 MiB wählen");
   const bytes=await file.arrayBuffer();
   let raw;
   try{raw=new TextDecoder("utf-8",{fatal:true}).decode(bytes)}
   catch{if(/\.m3u8$/i.test(file.name))throw Error("M3U8 benötigt UTF-8");raw=new TextDecoder("windows-1252").decode(bytes)}
   const result=djImport(raw,origin,file.name,index);
   remember();doc=result.doc;
   pos=Math.max(0,doc.rows.findIndex((t,i)=>djProblem(doc.rows,i)));
   render();msg(result.message);
  }catch(err){msg("Import abgebrochen · "+err.message,true)}
  finally{busy=false;list()}
 };
 let transfer=null;
 window.appendLibraryTracks=(ids,done)=>{
  transfer={ids,done};
  location.hash="#sets";
 };
 function acceptTracks(){
  if(!transfer)return;
  const {ids,done}=transfer;transfer=null;
  if(busy||doc.rows.length+ids.length>500){
   msg(busy?"Import läuft · Auswahl bleibt erhalten":"Maximal 500 Titel · Auswahl in der Bibliothek verkleinern",true);return;
  }
  const tracks=ids.map(id=>byId.get(id));
  if(tracks.some(t=>!t)){msg("Katalog hat sich geändert · Bibliothek neu laden",true);return}
  remember();pos=doc.rows.length;
  doc.rows.push(...tracks.map(t=>assign({},t)));
  done();
  msg(tracks.length+" Titel angehängt · Rückgängig stellt den bisherigen Entwurf wieder her");
 }
 async function route(){
  const visible=location.hash==="#sets";$("sets").hidden=!visible;
  if(!visible){stopPreview();return}
  readPresets();
  if(ready){acceptTracks();render();return}
  $("sets").inert=true;msg("Lade Musikkatalog …");
  try{
   const res=await fetch("/api/library?sets=1",{signal:AbortSignal.timeout(15000)});
   if(!res.ok)throw Error();
   catalog=(await res.json()).tracks;byId=new Map(catalog.map(t=>[t.id,t]));index=djIndex(catalog);
   version=localStorage.getItem(storage);
   saved=JSON.parse(version??"[]");
   const draft=JSON.parse(localStorage.getItem(draftKey)??"null");
   if(draft)({doc,pos,undo}=djReload(draft,byId));
   ready=true;msg("Bibliothek bereit · "+catalog.length+" Titel");
   if(location.hash==="#sets"){acceptTracks();render()}
   $("sets").inert=false;
  }catch{ready=false;msg("Bibliothek oder lokaler Speicher nicht lesbar. Bitte neu laden.",true)}
 }
 window.addEventListener("hashchange",route);route();
})();

// Weekly rules use Zurich wall-clock minutes. Split at midnight before checking collisions.
function weekParts(rule){
 const slices=[];
 for(const day of rule.days){
  const overnight=rule.end<rule.start;
  slices.push({day,start:rule.start,end:overnight?1440:rule.end,carry:false});
  if(overnight&&rule.end)slices.push({day:(day+1)%7,start:0,end:rule.end,carry:true});
 }
 return slices;
}
function relayValid(r){
 const jingle=t=>t&&typeof t.id==="string"&&/^[a-f0-9]{24}$/.test(t.id)&&Number.isInteger(t.ms)&&t.ms>0&&t.ms<=120000&&typeof t.title==="string";
 const validDay=s=>/^\d{4}-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s;
 return typeof r.url==="string"&&/^https:\/\/[a-z0-9.-]+\.[a-z]+(?:\/[a-zA-Z0-9_./~-]*)?$/.test(r.url)&&
  typeof r.source==="string"&&!!r.source.trim()&&validDay(r.until)&&
  jingle(r.intro)&&jingle(r.outro)&&r.intro.id!==r.outro.id&&
  (r.date===""||(validDay(r.date)&&r.days?.length===1&&r.days[0]===(new Date(r.date).getUTCDay()+6)%7));
}
function relayWindow(r,stamp){
 const start=weekInstant(stamp,r.start)[0],end=weekInstant(stamp,r.end+(r.end<r.start?1440:0))[0];
 if(!Number.isFinite(start)||!Number.isFinite(end)||end<=start)throw Error("Zeitfenster wegen Zeitumstellung ungültig.");
 const from=start-(r.intro?.ms||0),to=end+(r.outro?.ms||0);
 if(r.mode==="relay"&&zurichDay(to-1)>Date.parse(r.until))throw Error("Freigabe vor dem Ende der Sendung abgelaufen.");
 return {from,start,end,to};
}
function relayConflict(a,b){
 // Compare dates directly for one-off events, modulo seven days for weekly series.
 if(!a.date&&!b.date){
  const span=(r,d)=>[d*86400000+r.start*60000-(r.intro?.ms||0),
   d*86400000+(r.end+(r.end<r.start?1440:0))*60000+(r.outro?.ms||0)];
  for(const d of a.days)for(const e of b.days)for(const delta of [-7,0,7]){
   const [x,y]=span(a,d),[u,v]=span(b,e+delta);
   if(x<v&&u<y){
    const t=(Math.max(x,u)+604800000)%604800000;
    return {name:b.name,day:Math.floor(t/86400000),minute:Math.floor(t/60000)%1440};
   }
  }
  return null;
 }
 const anchor=Date.parse(a.date||b.date);
 const ranges=r=>{
  const stamps=r.date?[Date.parse(r.date)]:[-2,-1,0,1,2].map(n=>anchor+n*86400000).filter(day=>r.days.includes((new Date(day).getUTCDay()+6)%7));
  return stamps.flatMap(day=>{
   if(!Number.isInteger(r.start)||!Number.isInteger(r.end))return [];
   const start=weekInstant(day,r.start)[0],end=weekInstant(day,r.end+(r.end<r.start?1440:0))[0];
   if(!Number.isFinite(start)||!Number.isFinite(end))return [];
   return [{from:start-(r.intro?.ms||0),to:end+(r.outro?.ms||0)}];
  });
 };
 const left=ranges(a),right=ranges(b);
 for(const x of left)for(const y of right)if(x.from<y.to&&y.from<x.to){
  const at=Math.max(x.from,y.from),day=zurichDay(at);
  const str=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Zurich",hourCycle:"h23",hour:"2-digit",minute:"2-digit"}).format(at);
  return {name:b.name,day:(new Date(day).getUTCDay()+6)%7,minute:weekMinutes(str)};
 }
 return null;
}
function relayPreview(r,stamp){
 const w=relayWindow(r,stamp);
 const fmt=new Intl.DateTimeFormat("de-CH",{timeZone:"Europe/Zurich",hour:"2-digit",minute:"2-digit",second:"2-digit",hourCycle:"h23"});
 return "Ansage "+fmt.format(w.from)+" · "+r.source+" "+fmt.format(w.start)+"–"+fmt.format(w.end)+" · zurück bis "+fmt.format(w.to)+" · gesamt "+Math.ceil((w.to-w.from)/1000)+" s";
}
function weekConflict(rules,candidate){
 const parts=weekParts(candidate);
 for(const other of rules){
  if(other.id===candidate.id)continue;
  if(other.mode==="relay"||candidate.mode==="relay"){
   const conflict=relayConflict(candidate,other);
   if(conflict)return conflict;
   continue;
  }
  for(const a of parts)for(const b of weekParts(other)){
   if(a.day===b.day&&a.start<b.end&&b.start<a.end)
    return {name:other.name,day:a.day,minute:Math.max(a.start,b.start)};
  }
 }
 return null;
}
function zurichDay(stamp){
 const parts=new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Zurich",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(stamp);
 const num=type=>Number(parts.find(p=>p.type===type).value);
 return Date.UTC(num("year"),num("month")-1,num("day"));
}
function weekInstant(day,minutes){
 const local=day+minutes*60000;
 const fmt=new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/Zurich",hourCycle:"h23",hour:"2-digit",minute:"2-digit"});
 const target=new Date(local).toISOString().slice(11,16);
 // Modern Swiss civil time. The first match is the earlier occurrence in October.
 return [120,60].map(offset=>local-offset*60000).filter(stamp=>fmt.format(stamp)===target);
}
function weekDuration(day,start,end){
 const a=weekInstant(day,start),b=weekInstant(day,end+(end<=start?1440:0));
 if(!a.length||!b.length)return {missing:true};
 return {minutes:(b[0]-a[0])/60000,repeated:a.length>1||b.length>1};
}
function weekPreviewRows(songs){
 const rows=songs.map(t=>({...t,marks:{...t.marks}}));
 if(!rows.length||rows.length>500||rows.some((r,i)=>!/^[a-f0-9]{24}$/.test(r.id)||djProblem(rows,i)))
  throw Error("Titel oder Mixmarken im Set prüfen");
 return rows;
}
function weekExport(rule,day){
 const rows=weekPreviewRows(rule.songs),span=weekDuration(day,rule.start,rule.end);
 if(span.missing||weekReserve(rows,span.minutes)<0)throw Error("Zeitfenster für dieses Datum prüfen");
 const tracks=rows.map((t,i)=>{
  const fade=i+1===rows.length?0:Math.round((t.marks.fade??4)*1000);
  if(fade>15000)throw Error("Der Standalone-Sender unterstützt höchstens 15 Sekunden Blende");
  if(t.marks.style&&t.marks.style!=="fade"||t.marks.bassMode&&t.marks.bassMode!=="none")
   throw Error("Der Standalone-Sender unterstützt hier nur einfache Blenden");
  return {id:t.id,in_ms:Math.round((t.marks.in??0)*1000),out_ms:Math.round((t.marks.out??t.ms/1000)*1000),overlap_next_ms:fade};
 });
 return {format:"musicx-set-1",starts_at:new Date(weekInstant(day,rule.start)[0]).toISOString(),tracks};
}
function weekSetBlock(name,rows){
 return {name:name.trim(),songs:structuredClone(rows)};
}
function weekReserve(songs,minutes){
 const seconds=djSeconds(songs);
 if(!Number.isFinite(seconds)||seconds<=0)return null;
 return minutes*60-Math.round(seconds*1000)/1000;
}
function weekValid(r){
 return r&&typeof r.id==="string"&&typeof r.name==="string"&&r.name.trim().length>0&&
  ["auto","day","club","soft","set","relay"].includes(r.mode)&&(r.mode!=="relay"||relayValid(r))&&typeof r.setName==="string"&&
  (r.mode!=="set"||r.setName.trim().length>0)&&
  [r.start,r.end].every(v=>Number.isInteger(v)&&v>=0&&v<1440)&&r.start!==r.end&&
  Array.isArray(r.days)&&r.days.length>0&&r.days.every(v=>Number.isInteger(v)&&v>=0&&v<7)&&
  Array.isArray(r.songs)&&r.songs.every(t=>t&&typeof t.title==="string"&&Number.isFinite(t.ms)&&t.ms>0);
}
function weekMonday(day){
 return day-((new Date(day).getUTCDay()+6)%7)*86400000;
}
function weekClock(m){
 return String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0");
}
function weekMinutes(value){
 if(!/^\d\d:\d\d$/.test(value))return NaN;
 return Number(value.slice(0,2))*60+Number(value.slice(3));
}

(()=>{
 const names=["Mo","Di","Mi","Do","Fr","Sa","So"],dayMs=86400000;
 const key="musicx.week.v1",form=$("weekForm");
 let monday=weekMonday(zurichDay(Date.now())),rules=[],editing=null,songs=[],undo=null,version;
 const date=(stamp,year=false)=>new Date(stamp).toLocaleDateString("de-CH",{timeZone:"UTC",day:"2-digit",month:"2-digit",...(year?{year:"numeric"}:{})});
 const label=r=>r.mode==="relay"?"Fremdstream · "+r.source:r.mode==="set"?"DJ-Set · "+r.setName:({auto:"Tagesverlauf",soft:"Ruhig · 119 BPM",day:"Tag · 124 BPM",club:"Club · 128 BPM"})[r.mode];
 const status=(msg,error=false)=>{
  $("weekStatus").textContent=msg;$("weekStatus").classList.toggle("weekError",error);
 };
 function load(){
  try{
   const raw=localStorage.getItem(key),items=JSON.parse(raw??"[]");
   if(!Array.isArray(items)||!items.every(weekValid))throw Error();
   rules=items;version=raw;
  }catch{version=undefined;status("Wochenplan nicht lesbar. Speichern gesperrt.",true)}
 }
 function persist(next,message){
  try{
   if(version===undefined||localStorage.getItem(key)!==version){
    status("Plan wurde geändert oder ist nicht lesbar. Bitte Seite neu laden.",true);return false;
   }
   const raw=JSON.stringify(next);
   localStorage.setItem(key,raw);version=raw;undo=rules;rules=next;
   form.hidden=true;status(message);drawWeek();return true;
  }catch{status("Speichern im Browser fehlgeschlagen.",true);return false}
 }
 let catalog=[],clips=[],generation=0,loadIssue="",daily=false;
 const dayKey=stamp=>new Date(stamp).toISOString().slice(0,10);
 const fields=["relayIntro","relayOutro"];
 async function loadRelay(r){
  const id=++generation;
  catalog=[];clips=[];loadIssue="Quellen und Jingles werden geladen …";
  fields.forEach(field=>$(field).replaceChildren(new Option("Bitte wählen","")));
  $("relaySources").replaceChildren();
  try{
   const [sources,library]=await Promise.all(["/api/relay-sources","/api/library"].map(async path=>{
    const response=await fetch(path,{cache:"no-store",signal:AbortSignal.timeout(15000)});
    if(!response.ok)throw Error();
    return response.json();
   }));
   if(id!==generation)return;
   catalog=sources.filter(s=>s.until>=dayKey(zurichDay(Date.now())));
   clips=library.tracks.filter(t=>t.ms>0&&t.ms<=120000&&/^[a-f0-9]{24}$/.test(t.id))
    .map(({id,title,ms})=>({id,title,ms:Math.ceil(ms)}));
   $("relaySources").replaceChildren(...catalog.map(s=>new Option(s.name+" · bis "+s.until,s.url)));
   fields.forEach((field,k)=>{
    const select=$(field);
    for(const t of clips)select.add(new Option(t.title+" · "+(t.ms/1000).toFixed(1)+" s",t.id));
    select.value=(k?r?.outro:r?.intro)?.id||"";
   });
   loadIssue=!catalog.length?"Keine freigegebene Quelle. Studioleitung muss MXT_RELAY_FILE einrichten.":clips.length<2?"Zwei Jingles bis je 120 Sekunden in der Bibliothek erforderlich.":"";
  }catch{if(id===generation)loadIssue="Quellenliste und Bibliothek prüfen. Laden fehlgeschlagen."}
  if(id===generation)check();
 }
 function read(){
  const mode=$("weekMode").value;
  if(mode==="relay"){
   const url=$("relayUrl").value.trim(),source=catalog.find(s=>s.url===url);
   const once=$("relayRepeat").value==="once",date=once?$("relayDate").value:"";
   const [intro,outro]=fields.map(field=>clips.find(t=>t.id===$(field).value));
   return {id:editing||"",name:$("weekName").value.trim(),mode,start:weekMinutes($("weekStart").value),
    end:weekMinutes($("weekEnd").value),days:once?(date?[(new Date(date).getUTCDay()+6)%7]:[]):checks.flatMap((b,i)=>b.checked?[i]:[]),
    date,url,source:source?.name,until:source?.until,intro,outro,songs:[],setName:""};
  }
  return {id:editing||"",name:$("weekName").value.trim(),mode,
   start:weekMinutes($("weekStart").value),end:weekMinutes($("weekEnd").value),
   days:checks.flatMap((box,i)=>box.checked?[i]:[]),
   setName:mode==="set"?$("weekSetName").value.trim():"",
   songs:mode==="set"?songs:[]};
 }
 function check(){
  const r=read(),isSet=r.mode==="set",relay=r.mode==="relay",once=relay&&$("relayRepeat").value==="once";
  $("relayPanel").hidden=!relay;$("relayWhen").hidden=!once;$("weekDays").hidden=once;
  $("weekRepeat").textContent=once?"Einmalig":"Wöchentlich wiederholen";
  $("relayUrl").disabled=!relay;$("relayDate").disabled=!once;
  $("relayHelp").textContent=loadIssue||"Nur freigegebene HTTPS-Adressen. Beide Jingles aus der Bibliothek wählen.";
  $("weekSet").hidden=!isSet;$("weekSetName").required=isSet;
  $("weekSongs").hidden=!songs.length;$("weekSetHelp").hidden=!!songs.length;
  const length=(r.end-r.start+1440)%1440;
  const conflict=Number.isFinite(length)&&length&&r.days.length&&weekConflict(rules,r);
  let issue="";
  if(!r.days.length)issue="Mindestens einen Starttag wählen.";
  else if(!length)issue="Unterschiedliche Start- und Endzeiten eingeben.";
  else if(conflict)issue="Konflikt mit «"+conflict.name+"» am "+names[conflict.day]+" um "+weekClock(conflict.minute)+".";
  let info=length+" min"+(r.end<r.start?" · Ende am Folgetag":"");
  if(isSet&&songs.length){
   const seconds=djSeconds(songs);
   $("weekSetInfo").textContent=songs.length+" Titel · ca. "+clockText(seconds)+" · gespeicherte Titelfolge";
   const reserve=weekReserve(songs,length);
   if(reserve===null)issue=issue||"Spieldauer ungültig. Bitte Mixmarken prüfen.";
   else if(reserve<0)issue=issue||"Für das Set fehlen "+clockText(Math.ceil(-reserve))+". Bitte das Zeitfenster verlängern.";
   else info+=reserve===0?" · Set passt genau":" · Reserve "+clockText(Math.floor(reserve));
  }
  if(relay){
   if(loadIssue)issue=loadIssue;
   else if(!r.source)issue="Freigegebene Stream-URL wählen.";
   else if(!r.intro||!r.outro||r.intro.id===r.outro.id)issue="Zwei verschiedene Pflicht-Jingles wählen.";
   else if(once&&!r.date)issue="Datum wählen.";
   else if(!issue)try{
    const dates=r.date?[Date.parse(r.date)]:r.days.map(d=>monday+d*dayMs);
    info=dates.map(d=>date(d)+" · "+relayPreview(r,d)).join(" / ");
    if(r.end<r.start)info+=" · Ende am Folgetag";
   }catch(err){issue=err.message}
  }
  $("weekCheck").textContent=issue||info;$("weekCheck").classList.toggle("weekError",!!issue);
  $("weekSave").disabled=!!issue||!weekValid(r)||version===undefined;
  return !$("weekSave").disabled;
 }
 const checks=names.map(name=>{
  const day=qNode("label",""),box=qNode("input","");
  box.type="checkbox";day.append(box,name);$("weekDays").append(day);return box;
 });
 function openRule(r,day=0,start=1080,tracks=[]){
  generation++;
  editing=r?.id||null;songs=r?.songs||tracks;
  $("weekEdit").textContent=r?"Sendung bearbeiten":"Neue Sendung";
  $("weekName").value=r?.name||"";
  $("weekMode").value=r?.mode||(songs.length?"set":"auto");
  $("weekSetName").value=r?.setName||"";
  $("relayDate").value=r?.date||dayKey(monday+day*dayMs);
  $("relayRepeat").value=r?.date?"once":"weekly";
  $("relayUrl").value=r?.url||"";
  if(r?.mode==="relay")loadRelay(r);
  $("weekTracks").replaceChildren(...songs.map(t=>qNode("li",t.artist+" – "+t.title)));
  $("weekStart").value=weekClock(r?.start??start);
  const duration=songs.length?Math.ceil(djSeconds(songs)/60):60;
  $("weekEnd").value=weekClock(r?.end??((start+Math.min(1439,duration))%1440));
  checks.forEach((box,i)=>box.checked=r?r.days.includes(i):day===i);
  form.hidden=false;check();$("weekName").focus();
 }
 $("weekMode").onchange=()=>{if($("weekMode").value==="relay")loadRelay();check()};
 function newRelay(once){
  const today=zurichDay(Date.now());
  if(once)monday=weekMonday(today);
  openRule(null,once?(today-monday)/dayMs:0,720);
  $("weekMode").value="relay";$("weekEnd").value="12:05";
  $("relayRepeat").value=once?"once":"weekly";loadRelay();check();
  form.scrollIntoView({block:"nearest"});
 }
 $("weekRelay").onclick=()=>newRelay(false);
 $("dayRelay").onclick=()=>{daily=true;location.hash="#week"};
 form.oninput=check;
 form.onsubmit=async e=>{
  e.preventDefault();if(!check())return;
  const r=read();
  if(r.mode==="relay"){
   const snapshot=JSON.stringify(r),ticket=++generation;
   $("weekSave").disabled=true;
   $("weekCheck").textContent="Prüfe beide Jingles und die Freigabe …";
   try{
    const response=await fetch("/api/relay-sources",{cache:"no-store",signal:AbortSignal.timeout(10000)});
    if(!response.ok||!(await response.json()).some(s=>s.url===r.url&&s.name===r.source&&s.until===r.until))
     throw Error("Quellenfreigabe geändert. Entwurf erneut öffnen.");
    for(const field of ["intro","outro"]){
     const clip=r[field],audio=await fetch("/api/audio/"+clip.id,{signal:AbortSignal.timeout(20000)});
     if(!audio.ok||Number(audio.headers.get("Content-Length"))>10000000)throw Error("Jingle fehlt oder ist grösser als 10 MB.");
     const bytes=await audio.arrayBuffer();
     if(bytes.byteLength>10000000)throw Error("Jingle grösser als 10 MB.");
     const decoded=await new OfflineAudioContext(1,1,8000).decodeAudioData(bytes);
     if(!decoded.getChannelData(0).some(v=>Math.abs(v)>.005)||decoded.duration>120)throw Error("Jingle ist stumm oder zu lang.");
     r[field]={...clip,ms:Math.ceil(decoded.duration*1000)};
    }
    if(ticket!==generation||form.hidden||snapshot!==JSON.stringify(read()))return;
    if(weekConflict(rules,r))throw Error("Die gemessene Jingle-Länge überschneidet sich mit einer Sendung.");
    for(const d of r.days)relayWindow(r,r.date?Date.parse(r.date):monday+d*dayMs);
   }catch(error){
    if(ticket===generation&&!form.hidden){check();$("weekCheck").textContent="Speichern abgebrochen. "+error.message}
    return;
   }
  }
  if(editing&&!rules.some(item=>item.id===editing)){
   status("Die Sendung wurde zwischenzeitlich entfernt. Bitte neu anlegen.",true);return;
  }
  if(!editing)r.id=crypto.randomUUID();
  if(r.date)monday=weekMonday(Date.parse(r.date));
  persist([...rules.filter(x=>x.id!==editing),r],"Sendung als Entwurf gespeichert.");
 };
 $("weekCancel").onclick=()=>{form.hidden=true};
 $("weekAdd").onclick=()=>openRule(null);
 function drawWeek(){
  if(audition?.weekButton)stopMix();
  set("weekPreview","");
  const grid=$("weekGrid"),today=zurichDay(Date.now());
  $("weekRange").textContent=date(monday)+" – "+date(monday+6*dayMs,true);
  const scale=qNode("div","","weekScale");
  for(let hour=0;hour<=24;hour+=2)scale.append(qNode("span",String(hour).padStart(2,"0")));
  grid.replaceChildren(scale);
  const notices=new Set(),lanes=[];
  for(let i=0;i<7;i++){
   const stamp=monday+i*dayMs;
   const row=qNode("div","","weekRow"),lane=qNode("div","","weekLane");
   const tag=qButton(names[i]+" "+date(stamp),"Sendung hinzufügen · "+names[i],()=>openRule(null,i));
   if(stamp===today)tag.className="weekToday";
   const span=weekDuration(stamp,0,0);
   if(span.minutes!==1440)notices.add(names[i]+" "+date(stamp)+" · "+span.minutes/60+" Stunden. Fehlt die Start- oder Endzeit, entfällt die Sendung. Doppelte Zeiten gelten beim ersten Auftreten.");
   lane.onclick=e=>{
    if(e.target!==lane)return;
    const slot=Math.max(0,Math.min(47,Math.floor(e.offsetX/lane.clientWidth*48)));
    openRule(null,i,slot*30);
   };
   lanes.push(lane);row.append(tag,lane);grid.append(row);
  }
  const list=$("weekList");list.replaceChildren();
  if(!rules.length)list.append(qNode("p","Noch keine Sendungen. Wähle einen Tag oder eine freie Stelle im Raster."));
  const ordered=rules.slice().sort((a,b)=>a.days[0]-b.days[0]||a.start-b.start);
  for(const r of ordered){
   const range=weekClock(r.start)+"–"+weekClock(r.end)+(r.end<r.start?" +1":"");
   for(const p of weekParts(r)){
    const stamp=monday+(p.day-(p.carry?1:0))*dayMs;
    if(r.mode==="relay"&&r.date&&Date.parse(r.date)!==stamp)continue;
    const span=weekDuration(stamp,r.start,r.end);
    const title=names[p.day]+" · "+r.name+" · "+range+" · "+label(r);
    const block=qButton(r.name,title,()=>openRule(r));
    block.dataset.profile=r.mode;block.className="weekBlock";
    block.style.left=p.start/14.4+"%";block.style.width=(p.end-p.start)/14.4+"%";
    if(r.mode==="relay"&&!span.missing){try{relayWindow(r,stamp)}catch(err){block.classList.add("weekSkip");notices.add(r.name+" · "+err.message)}}
    if(span.missing){
     block.classList.add("weekSkip");
     notices.add(r.name+" · "+date(stamp)+" entfällt in dieser Vorschau wegen der Zeitumstellung.");
    }else if(span.repeated||span.minutes!==(r.end-r.start+1440)%1440)
     notices.add(r.name+" · "+date(stamp)+" · "+span.minutes+" min tatsächliche Laufzeit.");
    if(!span.missing&&r.mode==="set"&&r.songs.length&&weekReserve(r.songs,span.minutes)<0)
     notices.add(r.name+" · "+date(stamp)+" · Das Set ist länger als das Zeitfenster.");
    lanes[p.day].append(block);
   }
   const line=qNode("div","","qBar weekEntry"),info=qNode("div","");
   info.append(qNode("b",r.name),qNode("div",(r.date?date(Date.parse(r.date),true):r.days.map(i=>names[i]).join(", "))+" · "+range+" · "+label(r)+(r.mode==="set"?" · "+(r.songs.length?r.songs.length+" Titel":"Reservierung"):"")));
   if(r.mode==="relay"){
    for(const [name,clip] of [["Ansage",r.intro],["Rückkehr",r.outro]]){
     if(typeof clip.id!=="string"||!/^[a-f0-9]{24}$/.test(clip.id))continue;
     const listen=document.createElement("audio");
     listen.controls=true;listen.preload="none";
     listen.src="/api/audio/"+encodeURIComponent(clip.id);
     listen.ariaLabel=name==="Ansage"?"Ansage vorhören":"Rückkehr vorhören";
     const box=qNode("details","");box.append(qNode("summary",name+" vorhören · "+clip.title),listen);info.append(box);
    }
    info.append(qNode("div",r.url),qNode("div","Ansage: "+r.intro.title+" · Rückkehr: "+r.outro.title+" · Freigabe bis "+r.until));
   }
   line.dataset.profile=r.mode;
   line.append(info,qButton("Bearbeiten","Bearbeiten · "+r.name,()=>openRule(r)),
    qButton("Entfernen","Entfernen · "+r.name,()=>persist(rules.filter(x=>x.id!==r.id),"Sendung entfernt.")));
   if(r.mode==="set"&&r.songs.length){
    const button=qButton("▶ Vorhören","Gespeichertes Set vorhören · "+r.name,()=>playWeekSet(r.songs,button));
    line.append(button);
    for(const day of r.days){
     const stamp=monday+day*dayMs;
     line.append(qButton("Export "+names[day],"Sendeblock für "+date(stamp)+" exportieren",()=>{
      try{
       const block=weekExport(r,stamp);
       const a=document.createElement("a");
       a.href=URL.createObjectURL(new Blob([JSON.stringify(block)],{type:"application/json"}));
       a.download="musicx-set-"+new Date(stamp).toISOString().slice(0,10)+".json";
       a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
       status("Sendeblock exportiert. Die Übernahme am Controller erfolgt separat.");
      }catch(err){status(err.message,true)}
     }));
    }
   }
   list.append(line);
  }
  $("weekNote").replaceChildren(...Array.from(notices,text=>qNode("div",text)));
  if(undo){
   $("weekStatus").append(" ",qButton("Rückgängig","Letzte Planänderung rückgängig machen",()=>{
    if(persist(undo,"Änderung rückgängig gemacht.")){undo=null;status("Änderung rückgängig gemacht.")}
   }));
  }
 }
 for(const [id,step] of [["weekPrev",-1],["weekNext",1],["weekToday",0]])$(id).onclick=()=>{
  monday=step?monday+step*7*dayMs:weekMonday(zurichDay(Date.now()));
  if(undo)$("weekStatus").querySelector("button")?.remove();
  drawWeek();
 };
 let pending=null;
 $("weekImport").onclick=()=>{
  if(q.rows.length<=4)return;
  pending=q.rows.slice(4).map(({id,artist,title,ms})=>({id,artist,title,ms}));
  location.hash="#week";
 };
 function routeWeek(){
  $("week").hidden=location.hash!=="#week";
  if($("week").hidden){if(audition?.weekButton)stopMix();return}
  const previous=version;
  undo=null;status("");load();drawWeek();
  if(!form.hidden&&previous!==version){
   form.hidden=true;status("Plan in einem anderen Tab geändert. Bitte Sendung erneut öffnen.",true);
  }
  if(daily){daily=false;newRelay(true)}else if(weeklySet){
   const {songs,name}=weeklySet;weeklySet=null;
   openRule(null,0,1080,songs);
   $("weekName").value=name;$("weekSetName").value=name;check();
  }else if(pending){openRule(null,0,1080,pending);pending=null}
  else if(!form.hidden)check();
 }
 window.addEventListener("hashchange",routeWeek);
 routeWeek();
})();

// Studio only. Keep the bar origin separate from the phase modulo one beat.
function studioGrid(analysis,track,edge){
 const tag=analysis?.studio||track.grid;
 const local=analysis?.[edge];
 if(!local)return tag;
 const period=60/analysis.bpm;
 const accent=analysis.downbeat?.[edge==="in"?"first":"last"];
 if(!tag&&local.quality>=.26&&Number.isFinite(accent))
  return {bpm:analysis.bpm,first:accent,estimated:true,accent:true};
 const offset=tag?.first-local.phase;
 if(tag&&Math.abs(tag.bpm-analysis.bpm)<.01&&Math.abs(offset-Math.round(offset/period)*period)<.045)
  return {...tag,first:local.phase+Math.round(offset/period)*period};
 return {bpm:analysis.bpm,first:local.phase,estimated:true,weak:local.quality<.26};
}
function kickEnvelope(samples){
 // 8 kHz mono reference. Low-pass twice and retain 5 ms bass energy rises.
 const bins=new Float32Array(Math.ceil(samples.length/40));
 let a=0,b=0;
 for(let i=0;i<samples.length;i++){
  a+=.105*(samples[i]-a);b+=.105*(a-b);
  bins[Math.floor(i/40)]+=b*b;
 }
 for(let i=bins.length-1;i>=3;i--)bins[i]=Math.max(0,Math.sqrt(bins[i])-Math.sqrt(bins[i-3]));
 return bins;
}
// Compare all four positions independently in two consecutive 16-bar sections.
// A regular kick or alternating kick/snare pattern alone cannot distinguish 1 and 3.
function downbeat(wave,grid,edge,offset=0){
 if(!wave?.levels||!grid||grid.weak||!(grid.bpm>=65&&grid.bpm<=200)||!Number.isFinite(grid.first))return null;
 const beat=60/grid.bpm;
 const start=edge==="in"?Math.ceil(-grid.first/beat):Math.floor((edge-grid.first)/beat)-128;
 const onset=[];
 for(let n=0;n<128;n++){
  const t=grid.first+(start+n)*beat-offset;
  if(t<-.001||t+.22>wave.levels.length/50)return null;
  let low=0,high=0;
  for(let i=Math.max(0,Math.round(t*200)-8);i<=Math.round(t*200)+16;i++)
   low=Math.max(low,wave.kicks[i]||0);
  for(let i=Math.round(t*50);i<Math.round(t*50)+10;i++)
   high+=Math.exp(.5*wave.levels[i])/10;
  onset.push([Math.log1p(low*10),Math.log1p(high)]);
 }
 function winner(from){
  const scores=[0,0,0,0],wins=[0,0,0,0];
  for(let bar=from;bar<from+64;bar+=4){
   const hits=onset.slice(bar,bar+4);
   const avg=[0,1].map(i=>hits.reduce((v,h)=>v+h[i],0)/4);
   if(avg[0]<.18||avg[1]<.1)continue;
   const rank=hits.map(([bass,full],i)=>({i,score:.6*bass/avg[0]+.4*full/avg[1]}))
    .sort((a,b)=>b.score-a.score);
   if(rank[0].score-rank[1].score<.035)continue;
   wins[rank[0].i]++;
   scores[rank[0].i]+=Math.min(.3,rank[0].score-rank[1].score);
  }
  const [top,next]=[0,1,2,3].sort((a,b)=>scores[b]-scores[a]);
  return wins[top]>=6&&wins[top]>=wins[next]+3&&scores[top]>scores[next]*1.6?top:null;
 }
 const first=winner(0),last=winner(64);
 return first===null||first!==last?null:((start+first)%4+4)%4;
}
function barOffsets(kicks,origin,period,bars){
 // Require several agreeing attacks near each bar. Do not follow an isolated snare.
 const offsets=[];
 for(let j=0;j<=bars;j++){
  const hits=[];
  for(let k=Math.max(0,j*4-3);k<Math.min(bars*4+1,j*4+4);k++){
   const pos=(origin+k*period)*200;
   let best=0,index=0;
   for(let n=Math.max(0,Math.round(pos)-14);n<=Math.round(pos)+14;n++){
    if(kicks[n]>best){best=kicks[n];index=n}
   }
   if(best>.025)hits.push((index-pos)/200);
  }
  hits.sort((a,b)=>a-b);
  const median=hits[Math.floor(hits.length/2)];
  if(hits.filter(t=>Math.abs(t-median)<.02).length<3)return null;
  offsets.push(median);
 }
 if(offsets.some((v,i)=>i&&Math.abs(v-offsets[i-1])>.035))return null;
 return offsets;
}
function tempoWarp(a,b,ramp){
 const last=a.length-1,fade=a[last];
 const rate=(b[last]-b[last-1])/(fade-a[last-1]);
 function at(t){
  for(let i=1;i<=last;i++){
   if(t<=a[i])return b[i-1]+(t-a[i-1])*(b[i]-b[i-1])/(a[i]-a[i-1]);
  }
  // Integral of a smoothstep rate, then continue at exactly 1x.
  const x=Math.min(1,(t-fade)/ramp);
  return b[last]+t-fade+(rate-1)*ramp*(x-x**3+.5*x**4);
 }
 function inverse(pos){
  let lo=0,hi=2*pos+1;
  for(let i=0;i<25;i++){
   const mid=(lo+hi)/2;
   if(at(mid)<pos)lo=mid;else hi=mid;
  }
  return (lo+hi)/2;
 }
 return {at,inverse,fade,ramp};
}
function syncPlan(s,earlierA=0,laterB=0){
 const [ga,gb]=s.grid;
 if(![ga,gb].every(g=>g&&g.bpm>=65&&g.bpm<=200&&Number.isFinite(g.first)))
  return {error:"Kein nutzbares Beatgrid für beide Decks."};
 const pa=60/ga.bpm,pb=60/gb.bpm;
 if(Math.abs(pb/pa-1)>.12)return {error:"Tempoabstand über 12 % · Halftime oder Doubletime prüfen."};
 if(!s.custom&&(ga.weak||gb.weak))return {error:"Beat unsicher · unter «Mix anpassen» beide Einsätze auf die Eins setzen."};
 const bars=Math.max(1,Math.min(Math.floor((16+.00001)/(4*pa)),Math.round(s.fade/(4*pa))));
 const limit=Math.min(s.bounds.limit??Infinity,s.bounds.length-bars*4*pa);
 const requested=Math.min(limit,s.end-s.fade);
 // A manual pair of cues explicitly defines both downbeats for this audition.
 const detected=s.detected||[null,null];
 const firstA=ga.first+(s.barShiftA??detected[0]??0)*pa;
 let out=s.custom?s.end-s.fade:firstA+4*pa*Math.floor((requested-firstA+.000001)/(4*pa));
 const firstB=gb.first+(s.barShift??detected[1]??0)*pb;
 let start=s.custom?s.start:firstB+4*pb*Math.max(Math.ceil(-firstB/(4*pb)),Math.round((s.start-firstB)/(4*pb)));
 out-=earlierA*4*pa;
 start+=laterB*4*pb;
 if(out>limit+.00001||out<4||start<0)return {error:"Mixpunkte prüfen · ganze Takte benötigen mehr Platz."};
 const da=barOffsets(s.waves[0].kicks,out,pa,bars),db=barOffsets(s.waves[1].kicks,start,pb,bars);
 const local=!!(da&&db);
 const a=[],b=[];
 for(let j=0;j<=bars;j++){
  a.push(4*j*pa+(local?da[j]-da[0]:0));
  b.push(4*j*pb+(local?db[j]-db[0]:0));
 }
 if(local&&!s.custom){
  const correction=db[0]-da[0];
  if(start+correction>=0)start+=correction;
  else if(out-correction<=limit)out-=correction;
  else return {error:"Deck B benötigt mehr Vorlauf · Mixpunkte manuell setzen."};
 }
 if(out>limit+.00001||out+a[bars]>s.bounds.length+.00001)
  return {error:"Kein Platz für den vollständigen Sync vor dem Titelende · Mixpunkt früher setzen."};
 const warp=tempoWarp(a,b,32*pb),tail=warp.ramp+2;
 if(start+warp.at(warp.fade+tail)+.1>s.bounds.second)return {error:"Deck B ist für die Rückführung zu kurz."};
 return {end:out+warp.fade,start,fade:warp.fade,warp,tail,bars,local,barTimes:a,
  grid:[{...ga,first:out},{...gb,first:start}],estimated:ga.estimated||gb.estimated};
}
// Approximate the audit's 38–145 Hz band at 8 kHz, in 10 ms windows.
function bassAttacks(samples){
 function filter(hz,high){
  const w=2*Math.PI*hz/8000,c=Math.cos(w),alpha=Math.sin(w)/Math.SQRT2;
  const b=(1+(high?c:-c))/2/(1+alpha),a1=-2*c/(1+alpha),a2=(1-alpha)/(1+alpha);
  let x1=0,x2=0,y1=0,y2=0;
  return x=>{
   const y=b*(x+(high?-2:2)*x1+x2)-a1*y1-a2*y2;
   x2=x1;x1=x;y2=y1;y1=y;
   return y;
  };
 }
 const low=filter(145,false),high=filter(38,true);
 const values=new Float32Array(Math.ceil(samples.length/80));
 for(let i=0;i<samples.length;i++)values[Math.floor(i/80)]+=Math.abs(high(low(samples[i])));
 for(let i=values.length-1;i>=3;i--)values[i]=Math.max(0,values[i]-values[i-3]);
 values.fill(0,0,3);
 return values;
}
// Compare repeating bass attacks on the preview clock. No audio is rendered here.
function syncProfile(waves,plan){
 const period=60/plan.grid[0].bpm, bins=Math.round(period*200);
 const origin=plan.end-plan.fade;
 function phase(deck,t){
  const kicks=waves[deck].bass||waves[deck].kicks;
  const rate=waves[deck].bass?100:200;
  const lo=deck?Math.max(0,t-4*period):t-4*period,hi=t+4*period;
  const hist=new Float64Array(bins),cycles=new Map();
  let mass=0;
  // A rise spans 30 ms. Exclude the cut itself and the preceding source audio.
  for(let j=Math.round(lo*200)+6;j<Math.round(hi*200);j++){
   const time=j/200;
   const pos=deck?plan.start+plan.warp.at(time):origin+time;
   const rise=kicks[Math.round(pos*rate)];
   if(!(rise>.025))continue;
   const bin=(Math.round(time/period*bins)%bins+bins)%bins;
   hist[bin]+=rise;mass+=rise;
   cycles.set(j,bin);
  }
  if(!mass)return null;
  const peaks=hist.map((_,i)=>{
   let sum=0;
   for(let d=-4;d<=4;d++)sum+=hist[(i+d+bins)%bins];
   return sum;
  });
  const best=Math.max(...peaks),center=peaks.indexOf(best);
  const distance=i=>(i-center+bins*1.5)%bins-bins*.5;
  if(best<.26*mass||peaks.some((v,i)=>Math.abs(distance(i))>10&&v>=.75*best))return null;
  const hits=new Set();
  for(const [j,i] of cycles)if(Math.abs(distance(i))<=4)hits.add(Math.round(j/200/period-center/bins));
  if(hits.size<3)return null;
  return (center+hist.reduce((n,v,i)=>n+(Math.abs(distance(i))<=4?distance(i)*v:0),0)/best)/bins;
 }
 return [0,.25,.5,.75,1].map(f=>{
  const a=phase(0,f*plan.fade),b=phase(1,f*plan.fade);
  return a==null||b==null?null:Math.round((b-a-Math.round(b-a))*period*1000);
 });
}
function syncWarning(points){
 const labels=["Start","25 %","Mitte","75 %","Ende"];
 const high=points.flatMap((v,i)=>v!=null&&Math.abs(v)>60?[labels[i]]:[]);
 const missing=points.filter(v=>v==null).length;
 if(!high.length&&!missing)return "Bassimpulse an 5 Stellen geschätzt · maximal "+Math.max(...points.map(Math.abs))+" ms Versatz";
 return [high.length?"Versatz über 60 ms geschätzt bei "+high.join(", "):"",
         missing?missing+" von 5 Stellen unklar":""].filter(Boolean).join(" · ");
}
// Source time and original beatgrid stay independent of the preview's tempo map.
function bassPhaseAt(bass,grid,time,evidence={}){
 if(!bass||!grid||grid.weak||!Number.isFinite(grid.first)||!(grid.bpm>=65&&grid.bpm<=200))return null;
 const period=6000/grid.bpm,bins=Math.round(period),radius=Math.round(period*4);
 const lo=Math.max(0,Math.round(time*100)-radius),hi=Math.min(bass.length,Math.round(time*100)+radius);
 if(hi-lo<radius-1)return null;
 const hist=new Float64Array(bins);
 let mass=0;
 for(let i=lo+3;i<hi;i++){
  const rise=bass[i];
  if(!(rise>0))continue;
  hist[Math.round(i/period*bins)%bins]+=rise;
  mass+=rise;
 }
 if(mass<.025)return null;
 const peaks=hist.map((_,i)=>{
  let total=0;
  for(let d=-2;d<=2;d++)total+=hist[(i+d+bins)%bins];
  return total;
 });
 const best=Math.max(...peaks),center=peaks.indexOf(best);
 const distance=i=>Math.min(Math.abs(i-center),bins-Math.abs(i-center));
 if(best<.26*mass)return null;
 const hits=new Set();
 for(let i=lo+3;i<hi;i++){
  if(bass[i]>best*.015&&distance(Math.round(i/period*bins)%bins)<=2)
   hits.add(Math.round(i/period-center/bins));
 }
 if(hits.size<3)return null;
 const delta=(center*period/bins-2-grid.first*100)/period;
 if(peaks.some((v,i)=>distance(i)>5&&v>=best*.85)){
  evidence.ambiguousHalf=Math.abs(delta-Math.round(delta))>=.42;
  return null;
 }
 return Math.round((delta-Math.round(delta))*period*10);
}
function deckPhases(s,plan,deck){
 const grid=s.grid[deck],origin=deck?plan.start:plan.end-plan.fade;
 let run=0,half=false;
 const points=[0,.25,.5,.75,1].map(f=>{
  const time=origin+(deck?plan.warp.at(f*plan.fade):f*plan.fade);
  const evidence={};
  const ms=bassPhaseAt(s.waves[deck].bass,grid,time,evidence);
  const offbeat=ms!=null&&Math.abs(ms)>=.42*60000/grid.bpm;
  run=offbeat?run+1:0;
  if(run>=3)half=true;
  return {ms,tone:evidence.ambiguousHalf?"ambiguous":ms==null?"unknown":offbeat?"offbeat":Math.abs(ms)>60?"check":"normal"};
 });
 return {points,half};
}
function syncChoices(s,base){
 const options=[];
 for(const a of [0,1,4,8])for(const b of [0,1,4,8,16]){
  if(b===16&&(a||!s.levelAware||s.cue||s.custom||s.barShift!=null||s.barShiftA!=null||
     !(s.entryAnalysis?.intro>=16*240/s.grid[1].bpm-.05)))continue;
  const plan=a||b?syncPlan(s,a,b):base;
  if(plan.error)continue;
  const label=n=>n+(n===1?" Takt":" Takte");
  const variant=[a?"A −"+label(a):"",b?"B +"+label(b):""].filter(Boolean).join(" · ")||"Sync-Plan";
  options.push({...plan,variant,earlierA:a,laterB:b});
 }
 return options;
}
function vocalOverlap(s,plan){
 const [a,b]=s.vocals||[];
 function valid(ranges){
  return Array.isArray(ranges)&&ranges.length<=512&&ranges.every((r,i)=>
   Array.isArray(r)&&r.length===2&&r.every(Number.isSafeInteger)&&
   r[0]>=0&&r[0]<r[1]&&(!i||r[0]>=ranges[i-1][1]));
 }
 if(!valid(a?.ranges)||!valid(b?.ranges))return null;
 const out=plan.end-plan.fade;
 const at=t=>1000*(plan.start+(plan.warp?plan.warp.at(t):t));
 let j=0;
 for(const [start,end] of a.ranges){
  const l=Math.max(0,start/1000-out),r=Math.min(plan.fade,end/1000-out);
  if(l>=r)continue;
  const from=at(l),until=at(r);
  while(j<b.ranges.length&&b.ranges[j][1]<=from+.001)j++;
  if(j<b.ranges.length&&b.ranges[j][0]<until-.001)return true;
 }
 return false;
}
function vocalLabel(s,plan){
 const clash=vocalOverlap(s,plan);
 if(clash!==null)return clash?"Gesangsmarken überlappen":"Keine Überschneidung laut Markierungen";
 const hits=(s.vocals||[]).some((v,i)=>{
  const t=i?plan.start:plan.end-plan.fade;
  return v?.onsets?.some(ms=>ms>=1000*t&&ms<1000*(t+plan.fade));
 });
 return hits?"Lyrics im Mixfenster · Überlagerung unklar":"Überlagerung ungeprüft";
}
function levelDelta(s,plan,seconds){
 if(!s.levelAware||s.custom||s.cue||s.barShift!=null||s.barShiftA!=null)return null;
 function power(deck,from,to){
  const values=s.waves?.[deck]?.levels;
  const a=Math.round(from*50),b=Math.round(to*50);
  if(!values||a<0||b>values.length||b-a<75)return null;
  let total=0;
  for(let i=a;i<b;i++)total+=Math.exp(values[i]);
  const mean=total/(b-a)/160;
  return Number.isFinite(mean)&&mean>1e-5?10*Math.log10(mean):null;
 }
 const before=plan.end-plan.fade-(s.levelOffset||0);
 const a=power(0,before-seconds,before);
 const source=t=>plan.start+(plan.warp?plan.warp.at(t):t);
 const b=power(1,source(plan.fade),source(plan.fade+seconds));
 return a==null||b==null?null:b-a;
}
function levelGap(s,plan){
 const delta=levelDelta(s,plan,2);
 return delta==null?null:Math.abs(delta);
}
function safeIntro(s,plan){
 const info=s.entryAnalysis;
 if(!info||!Number.isFinite(info.intro)||plan.start>info.intro+.05||
    !Array.isArray(info.breaks)||![4,8,16].includes(plan.laterB))return false;
 const g=s.grid[1];
 // A tagged grid is checked against five measured bass phases on each deck.
 // An inferred grid additionally needs consistent local attacks and a bar origin.
 if(g.weak||(g.estimated&&(!plan.local||(!g.accent&&s.detected?.[1]==null))))return false;
 if(info.phrase){
  const span=info.phrase.bars*240/g.bpm;
  const pos=plan.start-info.phrase.first;
  if(!(span>0&&Math.abs(pos-Math.round(pos/span)*span)<=.05))return false;
 }
 const until=plan.start+plan.warp.at(plan.fade+8);
 if(info.breaks.some(([l,r])=>l<until&&r>plan.start))return false;
 const lyrics=s.vocals?.[1];
 return !lyrics?.ranges?.some(([l,r])=>r>0&&l<plan.start*1000)&&
  !lyrics?.onsets?.some(ms=>ms<plan.start*1000);
}
function rateSyncChoice(s,plan){
 const deckPoints=[0,1].flatMap(i=>deckPhases(s,plan,i).points);
 const profile=syncProfile(s.waves,plan);
 const peak=profile.every(Number.isFinite)?Math.max(...profile.map(Math.abs)):null;
 const gridPeak=deckPoints.every(p=>Number.isFinite(p.ms))?Math.max(...deckPoints.map(p=>Math.abs(p.ms))):null;
 const delta=levelDelta(s,plan,2);
 return {plan,peak,gridPeak,vocalClash:s.custom||s.cue?null:vocalOverlap(s,plan),
  gap:delta==null?null:Math.abs(delta),delta,longDelta:delta==null?null:levelDelta(s,plan,8),
  introSafe:delta!=null&&safeIntro(s,plan)};
}
function suggestSync(choices){
 const base=choices[0];
 const clear=r=>r.peak!=null&&r.gridPeak!=null&&r.peak<=20&&r.gridPeak<=40&&r.vocalClash!==true;
 function laterEntry(anchor){
  if(anchor.plan.laterB!==0||!(anchor.delta < -4&&anchor.longDelta < -3))return;
  return choices.filter(r=>r.introSafe&&r.plan.earlierA===anchor.plan.earlierA&&
   clear(r)&&r.peak<=anchor.peak+5&&Number.isFinite(r.gap)&&
   r.gap<=Math.min(4,anchor.gap-2)&&Number.isFinite(r.longDelta)&&
   Math.abs(r.longDelta)<=Math.min(3,-anchor.longDelta-1))
   .sort((a,b)=>a.plan.laterB-b.plan.laterB)[0];
 }
 function levelSuggestion(anchor,pick){
  return {pick,levelChoice:true,reason:"Quellpegel · Abstand "+anchor.gap.toFixed(1)+" → "+pick.gap.toFixed(1)+" dB"+
   (pick.introSafe?" · "+pick.plan.variant+" · 8 s geprüft":"")};
 }
 if(base.vocalClash===true){
  const safe=choices.slice(1).filter(r=>r.plan.laterB!==16&&clear(r)&&r.vocalClash===false&&
   (base.peak==null||r.peak<=base.peak+5));
  safe.sort((a,b)=>(a.plan.earlierA+a.plan.laterB)-(b.plan.earlierA+b.plan.laterB)||a.peak-b.peak);
  if(safe.length)return {pick:safe[0],reason:"Gesangsüberschneidung vermeiden · "+safe[0].plan.variant};
  return {reason:"Gesangsüberschneidung · keine belegte Alternative ohne gemeinsamen Gesang."};
 }
 if(clear(base)&&base.gap>4){
  const alternatives=choices.slice(1).filter(r=>clear(r)&&Number.isFinite(r.gap)&&
   r.gap<=4&&r.gap<=base.gap-2&&r.peak<=base.peak+5&&r.plan.earlierA+r.plan.laterB<=2);
  alternatives.sort((a,b)=>a.gap-b.gap||a.peak-b.peak);
  const pick=alternatives[0]||laterEntry(base);
  if(pick)return levelSuggestion(base,pick);
 }
 if(clear(base))return {reason:"Sync-Plan bereits innerhalb der Richtwerte."};
 const candidates=choices.slice(1).filter(r=>r.plan.laterB!==16&&clear(r)).filter(r=>{
  if(base.peak==null)return true;
  if(base.gridPeak==null||base.gridPeak>60)return r.peak<=base.peak+5;
  return r.peak<=base.peak-10;
 });
 if(!candidates.length)return {reason:"Keine ausreichend sichere Alternative. Mixpunkte manuell vergleichen."};
 const best=Math.min(...candidates.map(r=>r.peak));
 const shift=r=>r.plan.earlierA+r.plan.laterB;
 const pick=candidates.filter(r=>r.peak<=best+5)
  .sort((a,b)=>shift(a)-shift(b)||a.peak-b.peak||a.gridPeak-b.gridPeak)[0];
 // First secure the outgoing bar, then compare only entries on that same bar.
 const later=laterEntry(pick);
 if(later&&candidates.includes(later)&&later.peak<=best+5)return levelSuggestion(pick,later);
 return {pick,reason:pick.plan.variant+" · geschätzt maximal "+pick.peak+" ms zwischen den Decks"};
}
function pilotChoice(s,ratings,mode,opinion=()=>null){
 function make(plan,bassMode,pilot,reason){
  const mix={...s,...plan,shift:0,style:bassMode==="none"?"fade":"bass",bassMode,pilot,reason};
  mix.swap=bassTiming(mix);
  return mix;
 }
 const fade=reason=>make({},"none","Klassisch",reason);
 if(!["adaptive","prefer"].includes(mode))return fade("Vorgabe im Adminbereich");
 if(!ratings.length)return fade("Kein sicherer Sync-Plan");
 const suggestion=s.cue||s.custom?{}:suggestSync(ratings);
 const {plan,peak,gridPeak}=suggestion.pick||ratings[0];
 if(!Number.isFinite(peak)||!Number.isFinite(gridPeak)||peak>40||gridPeak>60)
  return fade("Beatphase unklar oder Abweichung zu gross");
 const reason=(suggestion.pick?.introSafe&&suggestion.levelChoice?"Intro":plan.variant)+" · geschätzt max. "+peak+" ms zwischen Decks / "+gridPeak+" ms zum Raster"+
  (suggestion.levelChoice?" · "+suggestion.reason:"");
 const soft=make(plan,"blend","Weicher Basswechsel",reason);
 const softVote=opinion(soft);
 if(peak<=(mode==="prefer"?30:20)&&gridPeak<=40){
  const hard=make(plan,"swap","Basswechsel",reason);
  const hardVote=opinion(hard);
  if(hardVote==="likeMix"||hardVote!=="dislikeMix"&&softVote!=="likeMix")return hard;
  soft.reason+=" · nach Hörbewertung";
 }
 return softVote==="dislikeMix"?fade("Basswechsel laut Hörbewertung ungeeignet"):soft;
}
function showPilot(s){
 const mix=pilotChoice(s,s.ratings,pilotMode,m=>{
  try{return localStorage.getItem(voteKey(m))}catch{return null}
 });
 set("pilotReason",mix.pilot+" · "+mix.reason);
 return mix;
}
function showPhases(s,plan){
 const table=$("phaseGrid"),decks=[0,1].map(i=>deckPhases(s,plan,i));
 const warnings=[];
 table.replaceChildren();
 function cell(tag,text,tone){
  const el=document.createElement(tag);
  el.textContent=text;
  if(tone){el.className="phaseValue";el.dataset.tone=tone}
  table.append(el);
 }
 for(const title of ["","Start","25 %","Mitte","75 %","Ende"])cell("span",title);
 decks.forEach(({points,half},i)=>{
  const name=i?"B":"A";
  cell("b",name);
  if(half)warnings.push("Deck "+name+" · möglicher Gegenschlag (½ Beat)");
  else if(points.some(p=>p.tone==="ambiguous"))warnings.push("Deck "+name+" · ½ Beat möglich, Bassmuster mehrdeutig");
  else if(points.some(p=>p.tone==="offbeat"))warnings.push("Deck "+name+" · einzelne Werte nahe ½ Beat");
  for(const {ms,tone} of points)cell("span",tone==="ambiguous"?"½ ?":ms==null?"–":(ms>0?"+":"")+ms+" ms",tone);
 });
 const unknown=decks.some(d=>d.points.some(p=>p.tone==="unknown"));
 $("phaseStatus").dataset.warn=String(!!warnings.length);
 set("phaseStatus",(warnings.length?warnings.join(" / "):"Schätzung je Deck")+
  (unknown?" · – unklar":""));
 set("phaseTimes","A ab "+(plan.end-plan.fade).toFixed(2)+" s · B ab "+plan.start.toFixed(2)+" s");
}
function prepareSync(s){
 if(!s.detected)s.detected=s.grid.map((grid,i)=>downbeat(s.waves[i],grid,i?"in":s.plan.end));
 const plan=syncPlan(s);
 s.syncPlan=plan.error?null:plan;
 $("syncListen").disabled=!!plan.error;
 $("phasePanel").hidden=!!plan.error;
 if(plan.error){s.ratings=[];showPilot(s);set("syncInfo",plan.error);return}
 const choices=$("phaseChoices"),options=syncChoices(s,plan);
 choices.replaceChildren();
 s.ratings=options.map(option=>rateSyncChoice(s,option));
 showPilot(s);
 const result=s.cue||s.custom?{reason:s.cue?"Verbindlicher Cue · keine automatische Verschiebung":"Eigene Mixpunkte bleiben erhalten"}:suggestSync(s.ratings);
 const suggestion=document.createElement("div");
 suggestion.className="syncSuggestion";
 const message=document.createElement("span");
 message.textContent=(result.pick?"Hörvorschlag · ":"")+result.reason;
 suggestion.append(message);
 const compare=document.createElement("button");
 compare.type="button";
 if(result.pick)suggestion.append(compare);
 function choose(option){
  if(scene!==s||audition?.view)return;
  selectSyncPlan(s,option);
  if(result.pick){
   const selected=option===result.pick.plan;
   compare.textContent=selected?"Zurück zum Sync-Plan":"Vorschlag auswählen";
   compare.onclick=()=>choose(selected?options[0]:result.pick.plan);
  }
  for(const button of choices.querySelectorAll("button[data-deck]")){
   const {deck,value}=button.dataset;
   button.setAttribute("aria-pressed",String(option[deck]===Number(value)));
   const next=options.find(p=>deck==="earlierA"?p.earlierA===Number(value)&&p.laterB===option.laterB:
    p.laterB===Number(value)&&p.earlierA===option.earlierA);
   button.hidden=!next;
   button.onclick=()=>choose(next);
  }
 }
 for(const [deck,title] of [["earlierA","A früher"],["laterB","B später"]]){
  const group=document.createElement("div");
  group.setAttribute("role","group");group.setAttribute("aria-label",title);
  group.append(title);
  for(const n of [0,1,4,8,16]){
   if(n===16&&!options.some(p=>p[deck]===16))continue;
   const button=document.createElement("button");
   button.type="button";button.textContent=n===0?"Plan":n+(n===1?" Takt":" Takte");
   button.dataset.deck=deck;button.dataset.value=String(n);group.append(button);
  }
  choices.append(group);
 }
 choices.append(suggestion);
 choose(options[0]);
}
function selectSyncPlan(s,plan){
 s.syncPlan=plan;
 showPhases(s,plan);
 const [a,b]=plan.grid;
 const origin=s.custom?"Eins per Mixpunkt":s.detected.map((n,i)=>{
  const manual=i?s.barShift:s.barShiftA;
  return (i?"B ":"A ")+(manual!=null?(s.records&&readBeat(s.records[i])===manual?"bestätigt +":s.records?.[i]?.embedded===manual?"MP3 +":"Hörprobe +")+manual:n==null?
   (s.grid[i].accent?"Eins aus Audio geschätzt":"Eins unklar, Raster"):"Eins geschätzt +"+n);
 }).join(" · ");
 set("syncInfo","Hörprobe · B "+b.bpm+" → "+a.bpm+" BPM für "+plan.bars+(plan.bars===1?" Takt":" Takte")+" · zurück über 8 Takte · "+origin+
  (plan.local?" · lokale Drift berücksichtigt":" · konstantes Raster, Drift unklar"));
 const profile=syncProfile(s.waves,plan);
 const hint=document.createElement("strong");
 hint.textContent="Sync-Schätzung · "+syncWarning(profile);
 hint.style.display="block";
 if(profile.some(v=>v==null||Math.abs(v)>60))hint.style.color="#ffc477";
 $("syncInfo").append(hint);
}
function stretchDeck(ctx,buffer,start,warp,seconds){
 // Waveform similarity overlap-add. One shared displacement keeps stereo coherent.
 const hz=buffer.sampleRate,n=Math.round(seconds*hz);
 const hop=Math.round(.025*hz),overlap=Math.round(.012*hz),search=Math.round(.006*hz);
 const result=ctx.createBuffer(buffer.numberOfChannels,n,hz);
 const src=[],dst=[];
 for(let c=0;c<buffer.numberOfChannels;c++){
  src.push(buffer.getChannelData(c));dst.push(result.getChannelData(c));
 }
 for(let out=0;out<n;out+=hop){
  const target=Math.round((start+warp.at(out/hz))*hz);
  const count=Math.min(n-out,hop+overlap);
  if(target<0||target+count>buffer.length)throw Error("Deck B zu kurz");
  let pos=target;
  if(out&&count>=overlap){
   let best=Infinity;
   function score(at){
    if(at<0||at+count>buffer.length)return;
    let cost=0;
    for(let j=0;j<overlap;j+=8){
     for(let c=0;c<src.length;c++)cost+=(src[c][at+j]-dst[c][out+j])**2;
    }
    cost+=.00001*((target-at)/search)**2;
    if(cost<best){best=cost;pos=at}
   }
   score(target);
   for(let d=-search;d<=search;d+=6)score(target+d);
   const coarse=pos;
   for(let d=-5;d<=5;d++)score(coarse+d);
  }
  for(let c=0;c<src.length;c++){
   for(let j=0;j<count;j++){
    const f=out?Math.min(1,j/overlap):1;
    dst[c][out+j]=src[c][pos+j]*f+dst[c][out+j]*(1-f);
   }
  }
 }
 return result;
}
setInterval(paintClock,500);
refresh();

async function serviceVersions(){
 if(location.hash!=="#info")return;
 const box=document.getElementById("versions");
 try{
  const r=await fetch("/api/status",{cache:"no-store",signal:AbortSignal.timeout(4500)});
  const s=(await r.json()).services||{};
  box.textContent="Core · "+(s.core||"nicht gemeldet")+" | Sender · "+(s.sender||"nicht gemeldet");
  if(s.sender&&Date.now()>s.next_at+15000)box.textContent+=" · Letzter Senderstand ist veraltet";
 }catch{box.textContent="Dienstversionen zurzeit nicht erreichbar."}
}
window.addEventListener("hashchange",serviceVersions);
serviceVersions();

;(()=>{
 const dialog=document.getElementById("helpDialog");
 if(!dialog)return;
 const get=id=>document.getElementById("help"+id);
 const topics=[...dialog.querySelectorAll("[data-help]")];
 const query=get("Query");
 const match=(topic,key)=>topic.dataset.help.split(" ").includes(key);
 function filterHelp(){
  const words=query.value.trim().toLocaleLowerCase("de-CH").split(/\s+/);
  let count=0;
  for(const topic of topics){
   const content=topic.textContent.toLocaleLowerCase("de-CH");
   topic.hidden=!words.every(word=>content.includes(word));
   if(!topic.hidden)count++;
   topic.open=!!words[0]&&!topic.hidden;
  }
  get("Hits").textContent=count?count+" Themen":"Keine Treffer. Versuche ein anderes Wort.";
 }
 function showHelp(key){
  query.value="";
  filterHelp();
  const active=topics.find(topic=>match(topic,key));
  if(active){active.open=true;dialog.insertBefore(active,dialog.querySelector("[data-help]"))}
  dialog.showModal();
  dialog.scrollTop=0;
  get("Close").focus();
 }
 document.getElementById("quickHelp").onclick=()=>showHelp(location.hash.slice(1)||"dashboard");
 for(const button of document.querySelectorAll("[data-open-help]"))button.onclick=()=>showHelp(button.dataset.openHelp);
 get("Close").onclick=()=>dialog.close();
 query.oninput=filterHelp;
 get("Prepare").onclick=()=>{
  const value=id=>get(id).value.trim();
  get("Preview").value=[value("Kind"),value("Version"),"Funktion: "+value("Feature"),
   "Aktuell: "+value("Actual"),"Gewünscht: "+value("Expected")].join("\n\n");
  get("Status").textContent="Vorschau erstellt. Bitte vor dem Kopieren prüfen.";
 };
 get("Copy").onclick=async()=>{
  const preview=get("Preview");
  if(!preview.value.trim()){get("Status").textContent="Erstelle zuerst die Vorschau.";return}
  try{
   await navigator.clipboard.writeText(preview.value);
   get("Status").textContent="Bericht kopiert.";
  }catch{
   preview.focus();preview.select();
   get("Status").textContent="Text markiert. Bitte manuell kopieren.";
  }
 };
 const key=new URLSearchParams(location.search).get("hilfe");
 if(key&&topics.some(topic=>match(topic,key)))showHelp(key);
})();

// Editorial preview only. Never change the player or send text to a service.
function moderationPlan(data){
 const song=data?.queue?.[0],pair=data?.mix?.pair;
 const clean=value=>typeof value==="string"?value.replace(/\s+/g," ").trim():"";
 const artist=clean(song?.artist),title=clean(song?.title);
 if(!data?.live||!data.current?.id||!song?.id)return {error:"Warte auf den nächsten Titel im Live-Programm."};
 if([artist,title].some(v=>!v||/^(unbekannt|unknown|unknown artist|unbekannter interpret|[-–—])$/i.test(v)))
  return {error:"Titel oder Interpret fehlt. Die Musik läuft ohne Ansage weiter."};
 const text="Jetzt kommt «"+title+"» von "+artist+".";
 const marks=data.mix?.nextAnalysis?.vocals;
 const key=JSON.stringify([!!data.testSource,data.stream_start_iso8601,data.current.id,song.id,song.ms,
  text,pair?.start,pair?.fade,pair?.end,pair?.barTimes,pair?.sourceBars,pair?.returnSeconds,marks]);
 const draft={key,text};
 if(!Number.isFinite(pair?.start)||pair.start<0||!Number.isFinite(pair.fade)||pair.fade<0||
    !Number.isFinite(pair.end)||pair.end<pair.fade||!Number.isSafeInteger(song.ms)||song.ms<=0)
  return {...draft,error:"Kein bestätigter Übergang."};
 const ranges=marks?.ranges,lines=marks?.onsets;
 let first;
 if(Array.isArray(ranges)&&ranges.length&&ranges.every((r,i)=>Array.isArray(r)&&r.length===2&&
    r.every(Number.isSafeInteger)&&r[0]>=(i?ranges[i-1][1]:0)&&r[0]<r[1]&&r[1]<=song.ms))
  first=ranges[0][0];
 else if(ranges==null&&Array.isArray(lines)&&lines.length&&lines.every((t,i)=>
    Number.isSafeInteger(t)&&t>=(i?lines[i-1]:0)&&t<=song.ms))first=lines[0];
 else return {...draft,error:"Keine verlässliche Gesangsmarke."};
 let until=first/1000-pair.start;
 if(pair.barTimes?.length||pair.sourceBars?.length){
  const {barTimes:a,sourceBars:b,returnSeconds:r}=pair;
  const valid=v=>Array.isArray(v)&&v.length>1&&v[0]===0&&v.every((t,i)=>Number.isFinite(t)&&(!i||t>v[i-1]));
  if(!valid(a)||!valid(b)||a.length!==b.length||Math.abs(a.at(-1)-pair.fade)>.01||!Number.isFinite(r)||r<=0)
   return {...draft,error:"Tempoverlauf unklar."};
  for(let i=1;i<a.length;i++){
   const rate=(b[i]-b[i-1])/(a[i]-a[i-1]);
   if(rate<.75||rate>1.25)return {...draft,error:"Tempoverlauf unklar."};
  }
  if(until>0)until=tempoWarp(a,b,r).inverse(until);
 }
 // Start after the crossfade and reserve one full second before the first vocal.
 const seconds=Math.floor((until-pair.fade-1)*10)/10;
 if(!Number.isFinite(seconds)||seconds<=0)return {...draft,error:"Nach der Blende bleibt kein Platz vor dem Gesang."};
 return {...draft,seconds};
}

function setupModeration(){
 const panel=$("mcPanel");
 if(!panel||document.body.classList.contains("portal-user"))return;
 const editor=$("mcText"),preview=$("mcPreview"),approve=$("mcApprove"),note=$("mcNote");
 let plan={},reviewed="",approved="";
 function render(){
  const value=editor.value.trim();
  const duration=Math.ceil(10*Math.max(value.length/12,value.split(/\s+/).length/2.2))/10;
  const error=plan.error||(!value?"Text fehlt.":value.length>240?"Bitte auf 240 Zeichen kürzen.":
   duration>plan.seconds?"Bitte die Ansage kürzen.":"");
  const timing=plan.seconds?"Nach der Blende "+plan.seconds.toFixed(1)+" s frei · Sprechzeit ca. "+duration.toFixed(1)+" s. ":"";
  preview.textContent=reviewed;
  preview.hidden=!reviewed;
  $("mcReview").disabled=!plan.key||!value;
  approve.disabled=!!error||!reviewed||reviewed!==value;
  $("mcSave").disabled=!approved||approved!==value||!!error;
  approve.textContent=approved?"Freigabe zurückziehen":"Text freigeben";
  note.textContent=timing+(error||(approved?"Text lokal freigegeben.":reviewed?"Bereit zur Freigabe.":"Bitte Vorschau prüfen."));
  note.classList.toggle("approved",!!approved);
  if(typeof invalidateDesk==="function")invalidateDesk();
 }
 function reset(){reviewed=approved="";render()}
 editor.oninput=reset;
 $("mcSave").onclick=()=>{
  if(!approved||approved!==editor.value.trim()||$("mcSave").disabled)return;
  try{
   const link=document.createElement("a");
   link.download="Titelansage.txt";
   link.href=URL.createObjectURL(new Blob([approved+"\n"],{type:"text/plain;charset=utf-8"}));
   setTimeout(()=>URL.revokeObjectURL(link.href),30000);
   link.click();
  }catch{note.textContent="Speichern fehlgeschlagen. Kopiere den Text aus der Vorschau."}
 };
 $("mcReview").onclick=()=>{reviewed=editor.value.trim();approved="";render()};
 approve.onclick=()=>{
  if(!approve.disabled&&reviewed===editor.value.trim())approved=approved?"":reviewed;
  render();
 };
 return data=>{
  let next;
  try{next=moderationPlan(data)}catch{next={error:"Plan nicht lesbar. Musik läuft weiter."}}
  if(next.key===plan.key&&next.error===plan.error)return;
  plan=next;
  editor.disabled=!plan.key;
  editor.value=plan.text||"";
  reset();
 };
}
// End editorial preview
const updateModeration=typeof window!=="undefined"?setupModeration():null;

// Editorial tools for the local pilot. No broadcast or remote synthesis.
function bulletin(input,now){
 const {kind,place,copy,source,stamp,zone,delay,track}=input;
 if(kind==="track"){
  if(!track)throw Error("Zuerst die Titelansage oben prüfen und freigeben.");
  return {text:track};
 }
 if(kind==="clock"){
  if(!Number.isInteger(delay)||delay<1||delay>3600)throw Error("Bitte 1 bis 3600 Sekunden wählen.");
  return {text:"Zeitansage · "+zone+" · "+delay+" Sekunden nach dem Start"};
 }
 if(!["weather","news"].includes(kind)||!copy||copy.length>600)throw Error("Bitte die Meldung eintragen.");
 const weather=kind==="weather";
 if(weather&&!place)throw Error("Bitte den Ort eintragen.");
 const expires=stamp+(weather?2:6)*3600000;
 if(!Number.isFinite(stamp)||stamp>now||now>=expires)throw Error("Datenstand fehlt, liegt in der Zukunft oder ist zu alt.");
 if(!weather){
  let url;
  try{url=new URL(source)}catch{}
  if(url?.protocol!=="https:"||url.username||url.password||!input.trust)
   throw Error("Eine geprüfte HTTPS-Quelle ist erforderlich.");
 }
 const date=new Date(stamp).toLocaleString("de-CH",{dateStyle:"short",timeStyle:"short"});
 return {text:(weather?"Das Wetter für "+place+". ":"Nachrichten. ")+copy,
  info:"Stand "+date+(weather?"":" · "+source),expires};
}
function clockCopy(now,target,zone){
 if(now<target||now-target>2000)throw Error("Zeitfenster verpasst. Ansage verworfen.");
 const [h,m]=new Intl.DateTimeFormat("de-CH",{timeZone:zone,hour:"2-digit",minute:"2-digit",hourCycle:"h23"})
  .formatToParts(new Date(now)).filter(p=>p.type==="hour"||p.type==="minute").map(p=>Number(p.value));
 return "Es ist "+h+" Uhr"+(m?" "+m:"")+".";
}
function setupDesk(){
 const synth=window.speechSynthesis,voice=$("edVoice"),status=$("edStatus"),show=$("edShow");
 let plan=null,approved=false,timer=null,expiry=null,utterance=null;
 const profiles=new Map();
 try{
  for(const [name,id] of JSON.parse(localStorage.getItem("musicx:shows:v1")||"[]"))
   if(typeof name==="string"&&typeof id==="string")profiles.set(name,id);
 }catch{}
 function refreshVoices(){
  const id=profiles.get(show.value.trim())||"";
  voice.replaceChildren(new Option("Stimme wählen",""));
  for(const v of synth?.getVoices()||[]){
   if(v.localService)voice.add(new Option(v.name+" · "+v.lang,v.voiceURI));
  }
  voice.value=id;
  if(!voice.value)status.textContent=id?"Gespeicherte Stimme fehlt. Bitte neu wählen.":
   voice.options.length===1?"Keine lokale Stimme verfügbar.":"Stimme für diese Sendung wählen.";
 }
 function stop(){
  clearTimeout(timer);timer=null;
  if(utterance){utterance=null;synth.cancel()}
 }
 function reset(message=""){
  stop();clearTimeout(expiry);plan=null;approved=false;
  $("edPreview").hidden=true;$("edPreview").textContent="";
  $("edApprove").textContent="Freigeben";
  $("edApprove").disabled=$("edPlay").disabled=true;
  status.textContent=message;
 }
 function select(){
  reset();
  const k=$("edKind").value;
  for(const [id,kinds] of Object.entries({PlaceLabel:["weather"],DateLabel:["weather","news"],
    Sources:["news"],CopyLabel:["news","weather"],ZoneLabel:["clock"],DelayLabel:["clock"]}))
   $("ed"+id).hidden=!kinds.includes(k);
  $("edTrust").checked=false;
  $("edCopy").value="";
  $("edPlay").textContent=k==="clock"?"Zeitprobe planen":"Probe starten";
  $("edHint").textContent={weather:"Manuelle Wetterdaten · höchstens zwei Stunden alt.",
   news:"Quelle und Text manuell prüfen · höchstens sechs Stunden alt. Kein automatischer Abruf.",
   track:"Übernimmt den oben freigegebenen Moderationstext.",
   clock:"Die Uhrzeit wird beim Start der Ansage berechnet. Dieser Tab muss offen und sichtbar bleiben."}[k];
 }
 function read(){
  return {kind:$("edKind").value,copy:$("edCopy").value.trim(),place:$("edPlace").value.trim(),
   source:$("edSource").value.trim(),trust:$("edTrust").checked,stamp:Date.parse($("edDate").value),
   zone:$("edZone").value,delay:Number($("edDelay").value),track:$("mcSave").disabled?"":$("mcText").value.trim(),
   show:show.value.trim(),voice:voice.value};
 }
 function guard(fn){
  try{fn()}catch(e){reset(e.message||"Probe nicht möglich.")}
 }
 function speak(text,target=null){
  const v=synth?.getVoices().find(v=>v.localService&&v.voiceURI===voice.value);
  if(!v)throw Error("Keine lokale Stimme gewählt oder Stimme nicht mehr verfügbar.");
  if(document.hidden||synth.speaking||synth.pending||synth.paused)throw Error("Sprachausgabe nicht bereit.");
  const u=new SpeechSynthesisUtterance(text);
  u.voice=v;u.lang=v.lang;utterance=u;
  const deadline=target==null?plan?.expires:target+2001;
  u.onstart=()=>{
   if(u!==utterance)return;
   if(deadline&&Date.now()>=deadline){reset("Zeitfenster verpasst.");return}
   status.textContent="Hörprobe läuft · "+text;
  };
  u.onend=()=>{if(u===utterance){utterance=null;status.textContent="Hörprobe beendet."}};
  u.onerror=()=>{if(u===utterance)reset("Stimme nicht verfügbar.")};
  synth.speak(u);
 }
 function check(){
  const current=read();
  if(!plan||plan.key!==JSON.stringify(current))throw Error("Bitte erneut prüfen.");
  return bulletin(current,Date.now());
 }
 $("edListen").onclick=()=>guard(()=>{stop();speak("Willkommen bei Music Extreme. Hier ist "+show.value.trim()+".")});
 $("edStop").onclick=()=>{stop();status.textContent="Gestoppt."};
 $("edReview").onclick=()=>guard(()=>{
  reset();
  const input=read();
  if(!input.show)throw Error("Sendung fehlt.");
  plan={...bulletin(input,Date.now()),key:JSON.stringify(input)};
  $("edPreview").textContent=[input.show,plan.info,plan.text].filter(Boolean).join("\n");
  $("edPreview").hidden=false;$("edApprove").disabled=false;
  if(plan.expires)expiry=setTimeout(()=>reset("Meldung veraltet."),Math.max(0,plan.expires-Date.now()));
 });
 $("edApprove").onclick=()=>guard(()=>{
  check();stop();approved=!approved;
  $("edApprove").textContent=approved?"Freigabe zurückziehen":"Freigeben";
  $("edPlay").disabled=!approved;
  status.textContent=approved?"Für die lokale Probe freigegeben.":"Freigabe zurückgezogen.";
 });
 $("edPlay").onclick=()=>guard(()=>{
  if(!approved)return;
  stop();
  const item=check(),input=read();
  if(!synth?.getVoices().some(v=>v.localService&&v.voiceURI===voice.value))throw Error("Lokale Stimme fehlt.");
  if(input.kind!=="clock"){speak(item.text);return}
  const target=Date.now()+input.delay*1000;
  status.textContent="Geplant für "+new Date(target).toLocaleTimeString("de-CH",{timeZone:input.zone})+" · "+input.zone;
  timer=setTimeout(()=>guard(()=>{
   if(!approved)return;
   check();speak(clockCopy(Date.now(),target,input.zone),target);
  }),input.delay*1000);
 });
 $("edKind").onchange=select;
 for(const id of ["Place","Date","Copy","Source","Trust","Zone","Delay"])
  $("ed"+id).oninput=()=>{if(id==="Source")$("edTrust").checked=false;reset()};
 show.oninput=()=>{reset();refreshVoices()};
 function names(){$("edShows").replaceChildren(...Array.from(profiles.keys(),name=>new Option(name,name)))}
 voice.onchange=()=>{
  reset();
  if(!show.value.trim()){status.textContent="Bitte zuerst eine Sendung benennen.";return}
  profiles.set(show.value.trim(),voice.value);names();
  try{localStorage.setItem("musicx:shows:v1",JSON.stringify([...profiles]))}
  catch{status.textContent="Zuordnung nur in diesem Tab gespeichert."}
 };
 synth?.addEventListener("voiceschanged",refreshVoices);
 document.addEventListener("visibilitychange",()=>{if(document.hidden&&(timer||utterance))reset("Probe beim Tabwechsel beendet.")});
 window.addEventListener("pagehide",stop);
 window.addEventListener("hashchange",()=>{if(timer||utterance)reset("Probe beim Seitenwechsel beendet.")});
 select();names();refreshVoices();
 return ()=>{if(plan&&$("edKind").value==="track")reset("Titelansage geändert.")};
}
function artistGap(rows,song){
 const norm=v=>String(v||"").trim().toLowerCase();
 return !!norm(song.artist)&&!rows.some(t=>t.id===song.id||
  (norm(t.artist)===norm(song.artist)&&norm(t.title)===norm(song.title)))&&
  !rows.slice(-3).some(t=>norm(t.artist)===norm(song.artist));
}
function musicIdeas(catalog,fixed,theme,mood,count,offset){
 const term=theme.trim().toLowerCase();
 const pool=catalog.filter(t=>{
  const bpm=Number(t.bpm);
  return t?.id&&t.title&&t.artist&&Number.isFinite(t.ms)&&t.ms>=12000&&
   [t.genre,t.artist,t.title].some(v=>String(v||"").toLowerCase().includes(term))&&
   (!mood||(Number.isFinite(bpm)&&bpm>0&&(mood==="slow"?bpm<100:mood==="medium"?bpm>=100&&bpm<125:bpm>=125)));
 });
 const rows=fixed.slice();
 for(let n=0;n<count;n++){
  let found=false;
  for(let i=0;i<pool.length;i++){
   const song=pool[(i+offset)%pool.length];
   if(!artistGap(rows,song))continue;
   rows.push(song);found=true;break;
  }
  if(!found)break;
 }
 return rows.slice(fixed.length);
}
function setupIdeas(){
 let draft=[],base="",rotation=0,revision=0;
 const signature=()=>JSON.stringify([q.signature,q.rows.map(t=>t.id)]);
 function render(){
  const rows=q.rows.slice(0,4);
  let valid=!!draft.length&&base===signature();
  $("edList").replaceChildren(...draft.map((t,i)=>{
   const ok=artistGap(rows,t);
   if(!ok)valid=false;
   rows.push(t);
   const row=qNode("li",t.artist+" – "+t.title+" · "+(t.bpm||"–")+" BPM"+(ok?"":" · Abstand zu kurz"));
   row.append(qButton("↑","Nach oben",()=>{[draft[i-1],draft[i]]=[t,draft[i-1]];render()},!i),
    qButton("↓","Nach unten",()=>{[draft[i+1],draft[i]]=[t,draft[i+1]];render()},i===draft.length-1),
    qButton("×","Aus Vorschlag entfernen",()=>{draft.splice(i,1);render()}));
   return row;
  }));
  $("edTake").disabled=!valid;
  $("edResult").textContent=!draft.length?"Keine passenden Titel.":valid?draft.length+" Titel · Abstand geprüft":"Reihenfolge oder Plan prüfen.";
 }
 function clear(message){
  revision++;draft=[];base="";$("edList").replaceChildren();$("edTake").disabled=true;
  $("edResult").textContent=message;
 }
 for(const id of ["edTheme","edMood","edCount"])$(id).oninput=()=>clear("Bitte neu vorschlagen.");
 $("edSuggest").onclick=async()=>{
  clear("Lade Bibliothek …");
  const request=revision,key=signature(),count=Number($("edCount").value);
  if(!Number.isInteger(count)||count<1||count>12)return clear("Bitte 1 bis 12 Titel wählen.");
  if(q.rows.length<4)return clear("Warte auf vier feste Titel im Sendeplan.");
  try{
   if(!q.library){
    const response=await fetch("/api/library",{signal:AbortSignal.timeout(8000)});
    if(!response.ok)throw Error();
    const catalog=await response.json();
    if(!Array.isArray(catalog.tracks))throw Error();
    q.library=catalog.tracks;
   }
   if(request!==revision)return;
   if(key!==signature())return clear("Plan geändert. Bitte neu vorschlagen.");
   base=key;
   draft=musicIdeas(q.library,q.rows.slice(0,4),$("edTheme").value,$("edMood").value,count,rotation);
   rotation+=Math.max(1,draft.length);
   render();
  }catch{if(request===revision)clear("Bibliothek nicht verfügbar.")}
 };
 $("edTake").onclick=()=>{
  if(q.busy||base!==signature())return clear("Plan geändert. Bitte neu vorschlagen.");
  let rows=q.rows.slice(0,4);
  for(const song of draft){
   if(!artistGap(rows,song))return clear("Abstand zu kurz.");
   const next=queueChange(rows,null,rows.length,song);
   if(next===rows)return clear("Titel nicht mehr verfügbar.");
   rows=next;
  }
  if(draft.length){qApply(rows,"Themenstrecke im Entwurf");clear("Im Entwurf · noch nicht gesendet.")}
 };
}
// Leave the current example out of this local nearest-neighbour vote.
function mixEstimate(item,history){
 function features(d){
  const points=d.phase?.measured;
  if(d.approximate||!Number.isFinite(d.ms)||!Array.isArray(points)||points.length!==5||
    !points.every(Number.isFinite)||!["swap","blend"].includes(d.mode))return null;
  return [Math.abs(d.ms),Math.max(...points.map(Math.abs)),points.reduce((s,x)=>s+Math.abs(x),0)/5];
 }
 const x=features(item);
 if(!x)return "Unsicher · Messung unvollständig oder angenähert";
 const candidates=[];
 for(const d of history){
  if(d===item||d.number===item.number||d.mode!==item.mode||!["likeMix","dislikeMix"].includes(d.vote))continue;
  const y=features(d);
  if(!y)continue;
  const distance=Math.hypot(...y.map((v,i)=>x[i]-v));
  if(distance<=30)candidates.push({distance,good:d.vote==="likeMix"});
 }
 const nearest=candidates.sort((a,b)=>a.distance-b.distance).slice(0,5);
 const matches=nearest.filter(n=>n.good).length;
 const label=Math.abs(item.ms)<=20?"gering":Math.abs(item.ms)<=40?"prüfen":"auffällig";
 const prefix="Messwert "+label+" · ";
 if(nearest.length<3||Math.max(matches,nearest.length-matches)/nearest.length<.75)
  return prefix+"unsicher · "+nearest.length+" ähnliche Hörurteile";
 const good=matches>nearest.length/2;
 return prefix+"Prognose "+(good?"gelungen":"unsauber")+" ("+matches+"/"+nearest.length+" positiv) · "+
  (good===(item.vote==="likeMix")?"wie gehört":"abweichend vom Hörurteil");
}
function setupEditorial(){
 if(!$("edDesk")||document.body.classList.contains("portal-user"))return;
 setupIdeas();
 return setupDesk();
}
// End local editorial tools
const invalidateDesk=typeof window!=="undefined"?setupEditorial():null;

// Jingle audition affects only the current browser player.
function setupStudioJingles(){
 const panel=$("jingleLab");
 if(!panel||document.body.classList.contains("portal-user"))return;
 const bank=$("jlBank"),duck=$("jlDuck"),intro=$("jlIntro"),outro=$("jlOutro"),end=$("jlStop");
 const note=message=>$("jlStatus").textContent=message;
 let pairs=[],run=null,level=1,frame=0,loaded=false,manual=false;
 const master=()=>Number($("volume").value)/100;
 function apply(){
  if(audio)audio.volume=master()*level;
  if(run?.gain)run.gain.gain.value=master();
 }
 function fade(to,instant=false){
  cancelAnimationFrame(frame);
  const from=level,start=performance.now();
  function step(){
   const t=instant?1:Math.min(1,(performance.now()-start)/85);
   level=t===1?to:from+(to-from)*t;
   apply();
   if(t<1)frame=requestAnimationFrame(step);
  }
  step();
 }
 function buttons(){
  intro.disabled=outro.disabled=!pairs.length;
  end.disabled=!run;
  for(const b of [intro,outro])b.setAttribute("aria-pressed",String(run?.button===b));
 }
 function finish(message="Hörprobe beendet.",instant=false){
  const old=run;
  run=null;
  if(old){
   old.abort.abort();
   if(old.source){old.source.onended=null;try{old.source.stop()}catch{}}
   old.ctx.close().catch(()=>{});
   note(message);
  }
  if(old||level!==1||instant)fade(1,instant);
  buttons();
 }
 function adjust(){
  $("jlDb").textContent=duck.value+" dB";
  if(run?.source)fade(10**(-Number(duck.value)/20));
 }
 function fill(list){
  finish();
  pairs=list;
  bank.replaceChildren();
  for(const pair of list)bank.add(new Option(pair.name,String(bank.options.length)));
  if(!list.length)bank.add(new Option("Kein Jingle-Paar gefunden",""));
  bank.disabled=!list.length;
  const radio=list.findIndex(p=>p.name==="DE - Radio - Holden");
  if(radio>=0)bank.selectedIndex=radio;
  buttons();
  note(list.length?"Musik im Player starten und eine Ansage wählen.":"Wähle den Ordner Jingles mit intro.wav und outro.wav pro Paar.");
 }
 async function discover(){
  if(location.hash!=="#studio"){finish("Hörprobe beendet.",true);return}
  if(loaded||manual)return;
  loaded=true;
  try{
   const res=await fetch("/api/studio-jingles",{signal:AbortSignal.timeout(5000)});
   if(!res.ok)throw Error();
   const items=await res.json();
   if(!manual)fill(items.filter(p=>/^(default|[a-f0-9]{64})$/.test(p.id)&&typeof p.name==="string"));
  }catch{if(!manual)fill([])}
 }
 $("jlPick").onclick=()=>$("jlFiles").click();
 $("jlFiles").onchange=event=>{
  const folders=new Map();
  for(const file of event.target.files){
   const match=/^(intro|outro)\.wav$/i.exec(file.name);
   if(!match||file.size>22000000)continue;
   const name=file.webkitRelativePath.split("/").slice(0,-1).join("/");
   if(!folders.has(name))folders.set(name,{name:name.split("/").pop()||"Hauptordner"});
   folders.get(name)[match[1].toLowerCase()]=file;
  }
  manual=true;
  fill([...folders.values()].filter(p=>p.intro&&p.outro).sort((a,b)=>a.name.localeCompare(b.name)));
  event.target.value="";
 };
 async function preview(side,button){
  finish("",true);
  if(!active||!audio||audio.paused||pendingMount){
   note("Starte zuerst den Hauptstream oder den Teststream im Sendervergleich.");return;
  }
  if(!master()){note("Schalte den Ton im Player ein.");return}
  const pair=pairs[bank.selectedIndex],player=audio;
  if(!pair)return;
  let ctx;
  try{ctx=new AudioContext()}catch{note("Dieser Browser unterstützt die Hörprobe nicht.");return}
  const current=run={ctx,button,abort:new AbortController()};
  buttons();
  note("Ansage wird geladen …");
  try{
   await ctx.resume();
   if(run!==current)return;
   let bytes;
   if(pair.id){
    const res=await fetch("/api/studio-jingles/"+pair.id+"/"+side+".wav",
      {signal:AbortSignal.any([current.abort.signal,AbortSignal.timeout(10000)])});
    if(!res.ok)throw Error();
    bytes=await res.arrayBuffer();
   }else bytes=await pair[side].arrayBuffer();
   if(run!==current)return;
   const buffer=await ctx.decodeAudioData(bytes);
   if(run!==current)return;
   if(!buffer.duration||buffer.duration>120||audio!==player||player.paused||pendingMount)throw Error();
   const source=current.source=ctx.createBufferSource();
   source.buffer=buffer;
   current.gain=ctx.createGain();
   source.connect(current.gain).connect(ctx.destination);
   source.onended=()=>{if(run===current)finish()};
   adjust();
   source.start();
   note((side==="intro"?"Startansage":"Rückkehr")+" · "+pair.name+" · nur hier hörbar");
  }catch{if(run===current)finish("Hörprobe fehlgeschlagen. Prüfe den Stream und die beiden WAV-Dateien.",true)}
 }
 duck.oninput=adjust;
 bank.onchange=()=>finish();
 intro.onclick=()=>preview("intro",intro);
 outro.onclick=()=>preview("outro",outro);
 end.onclick=()=>finish();
 window.addEventListener("hashchange",discover);
 window.addEventListener("pagehide",()=>finish("Hörprobe beendet.",true));
 document.addEventListener("visibilitychange",()=>{if(document.hidden)finish("Hörprobe beendet.",true)});
 globalThis.studioJingles={apply,stop:()=>finish("Hörprobe beendet.",true)};
 discover();
}
if(typeof window!=="undefined")setupStudioJingles();
