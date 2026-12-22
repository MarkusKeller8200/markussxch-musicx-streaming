"use strict";
const $ = id => document.getElementById(id);
const icons = {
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
document.querySelectorAll("i").forEach(el=>el.innerHTML=icon(el.dataset.icon));
function navigation(){
 document.querySelectorAll("nav a").forEach(a=>a.classList.toggle("active",a.hash===(location.hash||"#dashboard")));
}
navigation();
window.addEventListener("hashchange",navigation);
const time = date => date.toLocaleTimeString("de-CH",{timeZone:"Europe/Zurich",hour12:false});
function tick(){$("clock").textContent=time(new Date())}
tick();setInterval(tick,1000);
let live=false, active=false, ctx, audio, analysers, frame;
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
const samples=new Float32Array(2048);
let last=0;
function analyse(now){
 if(!active)return;
 if(now-last>48){
  last=now;
  let level=0;
  analysers.forEach((a,j)=>{
   a.getFloatTimeDomainData(samples);
   let peak=0;
   for(const x of samples)peak=Math.max(peak,Math.abs(x));
   const db=20*Math.log10(peak||1e-6);
   level=Math.max(level,Math.min(1,(db+48)/48));
   bars[j].forEach((bar,k)=>bar.className=db>=-(k+1)*48/28?(k<4?"hot":"on"):"");
  });
  historyBars.shift();historyBars.push(level);draw();
  const elapsed=Math.floor(audio.currentTime);
  $("elapsed").textContent=[Math.floor(elapsed/60),elapsed%60].map(x=>String(x).padStart(2,"0")).join(":");
 }
 frame=requestAnimationFrame(analyse);
}
function stop(message="Vorhören starten für Live-Pegel"){
 active=false;cancelAnimationFrame(frame);
 if(audio){audio.onerror=null;audio.pause();audio.removeAttribute("src");audio.load();audio=null}
 if(ctx){ctx.close();ctx=null}
 document.body.classList.remove("playing");
 $("play").innerHTML=icon("play")+"Vorhören";
 $("hint").textContent=message;
 $("elapsed").textContent="00:00";
 bars.flat().forEach(el=>el.className="");historyBars.fill(0);draw();
}
let previous=12;
function volume(){
 const value=Number($("volume").value);
 if(audio)audio.volume=value/100;
 $("mute").innerHTML=icon(value?"volume":"mute");
 $("mute").ariaLabel=value?"Stummschalten":"Ton einschalten";
 if(value)previous=value;
}
$("volume").oninput=volume;
$("mute").onclick=()=>{$("volume").value=Number($("volume").value)?0:previous;volume()};
$("play").onclick=async()=>{
 if(active)return stop();
 if(!live)return;
 const player=new Audio();
 audio=player;active=true;volume();
 $("play").innerHTML=icon("stop")+"Stoppen";
 $("hint").textContent="Verbinde …";
 try{
  ctx=new AudioContext();
  const input=ctx.createMediaElementSource(player);
  const split=ctx.createChannelSplitter(2);
  input.connect(split);input.connect(ctx.destination);
  analysers=[0,1].map(i=>{const a=ctx.createAnalyser();split.connect(a,i);return a});
  player.onerror=player.onended=()=>{if(audio===player)stop("Stream unterbrochen")};
  player.src="/musicx.mp3";
  await Promise.all([ctx.resume(),player.play()]);
  if(audio!==player)return;
  document.body.classList.add("playing");
  $("hint").textContent="Live-Pegel · Vorhördauer";
  frame=requestAnimationFrame(analyse);
 }catch{if(audio===player)stop("Vorhören fehlgeschlagen")}
};
window.addEventListener("pagehide",()=>{if(active)stop()});
function set(id,txt,ok=false){
 const el=$(id);el.textContent=txt??"—";el.classList.toggle("ok",ok);
}
async function refresh(){
 let data={};
 try{data=await (await fetch("/api/status",{signal:AbortSignal.timeout(5500)})).json()}catch{}
 live=!!data.live;
 if(!live&&active)stop("Quelle nicht verfügbar");
 $("play").disabled=!live;
 set("air",live?"ON AIR":"OFFLINE");$("air").classList.toggle("live",live);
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
 set("description",pilot?"440 Hz und 660 Hz im Wechsel · je 2 Sekunden":"Noch keine Titel von MusiCX Core empfangen.");
 const song=data.current;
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
 renderDJ(data);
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
 setTimeout(refresh,5000);
}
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
  data.rotation?"Vier-Stunden-Rotation · Für Tagesprofile MusiCX Radio starten.":"Kein aktives Radioprogramm");
 const stamp=ms=>Math.floor(ms/60000)+":"+String(Math.floor(ms/1000)%60).padStart(2,"0");
 const mix=data.mix, a=mix?.analysis, p=mix?.pair;
 $("smart").hidden=!mix;
 if(mix){
  set("mixTitle",p?.beats?"Geplant · "+p.beats+" Beats · "+p.fade.toFixed(1)+" s":"Standardblende · 4 s");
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
refresh();
