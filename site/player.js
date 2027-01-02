"use strict";
const $=id=>document.getElementById(id);
const embed=location.pathname==="/embed";
document.body.classList.toggle("embed",embed);
const reduced=matchMedia("(prefers-reduced-motion:reduce)");
function size(canvas){
 const d=Math.min(devicePixelRatio,2),w=canvas.clientWidth,h=canvas.clientHeight;
 canvas.width=w*d;canvas.height=h*d;
 const c=canvas.getContext("2d");c.scale(d,d);return [c,w,h];
}
function gradient(c,w){
 const g=c.createLinearGradient(0,0,w,0);
 g.addColorStop(0,"#c291ff");g.addColorStop(.5,"#897eff");g.addColorStop(1,"#46dcff");
 return g;
}
function ribbons(){
 if(embed)return;
 const [c,w,h]=size($("ribbons"));
 c.strokeStyle=gradient(c,w);
 for(let j=0;j<70;j++){
  const n=j/69;
  c.beginPath();
  for(let i=0;i<=320;i++){
   const x=i/320,y=.406+.102*Math.sin(x*8+1.3*n)+.05*Math.cos(x*13-2*n)+(n-.5)*.21*Math.sin(5*x+.5);
   c.lineTo(x*w,y*h);
  }
  c.globalAlpha=.08+.3*Math.pow(Math.sin(Math.PI*n),5);
  c.lineWidth=.8;c.stroke();
 }
}
new ResizeObserver(ribbons).observe(document.body);
let player,ctx,meter,raf,last=0,oldVolume=25;
const freq=new Uint8Array(256);
function draw(now=0){
 const wave=$("wave"),c=wave.getContext("2d"),w=wave.width,h=wave.height;
 if(player&&!reduced.matches)raf=requestAnimationFrame(draw);
 if(now&&now-last<48)return;
 last=now;
 c.clearRect(0,0,w,h);
 if(meter)meter.getByteFrequencyData(freq);
 c.fillStyle=gradient(c,w);
 const count=Math.max(12,Math.floor(wave.clientWidth/5));
 for(let i=0;i<count;i++){
  const v=meter?freq[Math.floor(Math.pow(i/count,1.8)*170)]/255:
    .12+.63*Math.abs(Math.sin(i*41)*Math.cos(.22*i));
  const bar=h*(.08+v*.9);
  c.fillRect(i*w/count,(h-bar)/2,Math.max(1,.53*w/count),bar);
 }
}
new ResizeObserver(()=>{const w=$("wave");w.width=w.clientWidth*2;w.height=w.clientHeight*2;cancelAnimationFrame(raf);draw()}).observe($("wave"));
function volume(){
 const v=Number($("level").value);
 if(player){player.volume=v/100;player.muted=!v}
 if(v)oldVolume=v;
 $("mute").ariaLabel=v?"Stummschalten":"Ton einschalten";
 $("sound").setAttribute("d",v?"M16 8q4 4 0 8m3-11q7 7 0 14":"m16 9 6 6m0-6-6 6");
}
$("level").oninput=volume;
$("mute").onclick=()=>{$("level").value=+$("level").value?0:oldVolume;volume()};
let retryTimer,stallTimer,retries=0,wanted=false,metadataKey="";
function mediaState(value){
 try{if(navigator.mediaSession)navigator.mediaSession.playbackState=value}catch{}
}
function clearTitle(){
 metadataKey="";
 try{if(navigator.mediaSession)navigator.mediaSession.metadata=null}catch{}
}
function mediaTitle(s){
 if(!s.live)return clearTitle();
 if(!navigator.mediaSession||!player)return;
 const title=$("title").textContent,artist=$("artist").textContent;
 const key=JSON.stringify([title,artist,s.cover]);
 if(key===metadataKey)return;
 try{
  const src=/^[a-f0-9]{24}$/.test(s.cover)?"/cover/"+s.cover:"/symbol.jpg";
  navigator.mediaSession.metadata=new MediaMetadata({title,artist,artwork:[{src}]});
  metadataKey=key;
 }catch{}
}
function disconnect(){
 clearTimeout(retryTimer);clearTimeout(stallTimer);stallTimer=null;
 clearTitle();
 const a=player;
 player=null;meter=null;cancelAnimationFrame(raf);
 if(a){a.pause();a.removeAttribute("src");a.load()}
 if(ctx){ctx.close();ctx=null}
}
function stop(text="Live hören"){
 wanted=false;retries=0;disconnect();
 mediaState("none");
 document.body.classList.remove("playing");
 $("play").ariaLabel="Live hören";$("state").textContent=text;draw();
}
function retry(){
 if(!wanted)return;
 disconnect();mediaState("paused");
 if(navigator.onLine===false){$("state").textContent="Offline · warte auf Netz";return}
 if(retries>=3)return stop("Erneut starten");
 const delay=2**retries++*10000;
 $("state").textContent="Neu verbinden · "+retries+"/3";
 retryTimer=setTimeout(()=>{if(wanted)startListening()},delay);
}
function stalled(a){
 if(a!==player||stallTimer!=null)return;
 const at=a.currentTime;
 stallTimer=setTimeout(()=>{
  stallTimer=null;
  if(a!==player)return;
  if(a.currentTime===at)retry();
  else stalled(a);
 },10000);
}
async function startListening(){
 if(player)return;
 wanted=true;
 document.body.classList.add("playing");$("play").ariaLabel="Stoppen";
 if(navigator.onLine===false)return retry();
 const a=player=new Audio();
 volume();$("state").textContent="Verbinde …";
 try{
  if(window.AudioContext){
   ctx=new AudioContext();
   meter=ctx.createAnalyser();meter.fftSize=512;
   ctx.createMediaElementSource(a).connect(meter);meter.connect(ctx.destination);
   await ctx.resume();
  }
  if(a!==player)return;
  a.onerror=a.onended=()=>{if(a===player)retry()};
  a.onwaiting=a.onstalled=()=>{if(a===player){$("state").textContent="Puffern …";stalled(a)}};
  a.onplaying=()=>{
   if(a!==player)return;
   clearTimeout(stallTimer);stallTimer=null;
   mediaState("playing");$("state").textContent="Live hören · aktiv";
  };
  a.ontimeupdate=()=>{if(a===player&&a.currentTime>=15)retries=0};
  a.src="/musicx.mp3";
  stalled(a);
  await a.play();
  if(a===player){cancelAnimationFrame(raf);draw()}
 }catch(error){
  if(a!==player)return;
  if(error?.name==="NotAllowedError")stop("Zum Starten tippen");
  else retry();
 }
}
$("play").onclick=()=>wanted?stop():startListening();
window.addEventListener("offline",()=>{if(wanted)retry()});
window.addEventListener("online",()=>{if(wanted&&!player){clearTimeout(retryTimer);startListening()}});
if(navigator.mediaSession){
 for(const action of ["play","pause","stop"]){
  try{navigator.mediaSession.setActionHandler(action,action==="play"?()=>{clearTimeout(retryTimer);startListening()}:()=>stop())}catch{}
 }
}
window.addEventListener("pagehide",()=>stop());

let art;
let timing;
function stamp(seconds){
 const s=Math.max(0,Math.floor(seconds));
 return String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0");
}
let words = {};
function showWords(pos){
 const el=$("words");
 let line=words.text||"";
 if(words.lines && pos!=null && player && !player.paused){
  for(const [ms,text] of words.lines){
   if(ms>pos*1000)break;
   line=text;
  }
 }
 el.hidden=!line;
 if(el.textContent!==line)el.textContent=line;
}
function paintTime(){
 if(!timing)showWords(null);
 $("times").hidden=!timing;
 if(!timing)return;
 const t=timing,mix=t.end-t.fade;
 const buffered=player?.buffered;
 const lag=buffered?.length?Math.max(0,buffered.end(buffered.length-1)-player.currentTime):0;
 const pos=t.position==null?null:Math.max(0,Math.min(t.end,t.position+(performance.now()-t.at)/1000-lag));
 showWords(pos);
 $("duration").textContent=(pos===null?"–":stamp(pos))+" / "+stamp(t.length);
 $("remaining").textContent=pos===null?"":"Rest "+stamp(Math.ceil(t.end-pos));
 $("countdown").textContent=(pos===null?"Mix ab "+stamp(mix):pos>=mix?"Im Mix":"Mix in ≈ "+stamp(Math.ceil(mix-pos)))+" · "+t.fade.toFixed(1)+" s";
}
setInterval(paintTime,500);
let refreshTimer,refreshId=0;
async function refresh(){
 clearTimeout(refreshTimer);
 const id=++refreshId;
 const controller=new AbortController();
 const timeout=setTimeout(()=>controller.abort(),8000);
 let s={};
 try{
  const response=await fetch("/now",{cache:"no-store",signal:controller.signal});
  if(response.ok)s=await response.json()||{};
 }catch{}finally{clearTimeout(timeout)}
 if(id!==refreshId)return;
 if(!s.live||s.title!==words.title||s.artist!==words.artist){words={};showWords(null)}
 document.body.classList.toggle("offline",!s.live);
 timing=s.live&&s.timing?{...s.timing,at:performance.now()}:null;
 paintTime();
 $("live").textContent=s.live?"LIVE RADIO":"OFFLINE";
 $("title").textContent=s.title||$("stationName").textContent||"MusiCXtream Radio";
 $("artist").textContent=s.artist||(s.live?$("stationName").textContent||"Live Radio":"Der Sender ist gerade nicht erreichbar");
 $("rate").textContent=s.bitrate?s.bitrate+" kbit/s":"";
 mediaTitle(s);
 if(s.cover!==art){
  art=s.cover;
  $("cover").onerror=()=>{$("cover").onerror=null;$("cover").src="/symbol.jpg";art=null};
  $("cover").src=art?"/cover/"+art:"/symbol.jpg";
 }
 words={};
 if(!embed && s.live){
  try{
   const r=await fetch("/lyrics",{cache:"no-store",signal:AbortSignal.timeout(2500)});
   const w=await r.json();
   if(id===refreshId&&w.title===s.title&&w.artist===s.artist)words=w;
  }catch{}
 }
 paintTime();
 if(id!==refreshId)return;
 refreshTimer=setTimeout(refresh,3000);
}
window.addEventListener("online",refresh);
refresh();
if(!embed){
 const frame=document.createElement("iframe");
 frame.title="MusiCXtream Live Radio";frame.src=location.origin+"/embed";
 frame.width="100%";frame.height="192";frame.setAttribute("style","border:0;border-radius:16px");
 frame.setAttribute("allow","autoplay 'none'");
 frame.referrerPolicy="no-referrer";
 const code=frame.outerHTML;
 frame.removeAttribute("style");
 $("previewWidth").onchange=()=>{
  $("preview").style.maxWidth=$("previewWidth").value;
 };
 $("code").onclick=()=>{
  $("dialog").showModal();$("html").value=code;
  $("preview").replaceChildren(frame);
 };
 $("close").onclick=()=>$("dialog").close();
 $("dialog").onclose=()=>{$("preview").replaceChildren()};
 async function copy(value,button){
  const label=button.innerHTML;
  try{
   await navigator.clipboard.writeText(value);
   button.textContent="Kopiert ✓";
   setTimeout(()=>button.innerHTML=label,1600);
  }catch{window.prompt("Zum Kopieren markieren",value)}
 }
 $("copy").onclick=()=>copy(code,$("copy"));
 $("share").onclick=()=>copy(location.origin+"/",$("share"));
}
