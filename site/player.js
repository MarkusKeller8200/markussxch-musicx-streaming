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
function stop(text="Live hören"){
 const a=player;
 player=null;meter=null;cancelAnimationFrame(raf);
 if(a){a.pause();a.removeAttribute("src");a.load()}
 if(ctx){ctx.close();ctx=null}
 document.body.classList.remove("playing");
 $("play").ariaLabel="Live hören";$("state").textContent=text;draw();
}
$("play").onclick=async()=>{
 if(player)return stop();
 const a=player=new Audio();
 volume();$("state").textContent="Verbinde …";
 $("play").ariaLabel="Stoppen";document.body.classList.add("playing");
 try{
  if(window.AudioContext){
   ctx=new AudioContext();
   meter=ctx.createAnalyser();meter.fftSize=512;
   ctx.createMediaElementSource(a).connect(meter);meter.connect(ctx.destination);
   await ctx.resume();
  }
  if(a!==player)return;
  a.onerror=a.onended=()=>{if(a===player)stop("Neu verbinden")};
  a.onwaiting=()=>{if(a===player)$("state").textContent="Puffern …"};
  a.onplaying=()=>{if(a===player)$("state").textContent="Live hören · aktiv"};
  a.src="/musicx.mp3";
  await a.play();
  if(a===player){cancelAnimationFrame(raf);draw()}
 }catch{if(a===player)stop("Erneut starten")}
};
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
async function refresh(){
 let s={};
 try{const response=await fetch("/now",{cache:"no-store"});s=await response.json()}catch{}
 if(!s.live||s.title!==words.title||s.artist!==words.artist){words={};showWords(null)}
 document.body.classList.toggle("offline",!s.live);
 timing=s.live&&s.timing?{...s.timing,at:performance.now()}:null;
 paintTime();
 $("live").textContent=s.live?"LIVE RADIO":"OFFLINE";
 $("title").textContent=s.title||$("stationName").textContent||"MusiCXtream Radio";
 $("artist").textContent=s.artist||(s.live?$("stationName").textContent||"Live Radio":"Der Sender ist gerade nicht erreichbar");
 $("rate").textContent=s.bitrate?s.bitrate+" kbit/s":"";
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
   if(w.title===s.title&&w.artist===s.artist)words=w;
  }catch{}
 }
 paintTime();
 setTimeout(refresh,3000);
}
refresh();
if(!embed){
 const frame=document.createElement("iframe");
 frame.title="MusiCXtream Live Radio";frame.src=location.origin+"/embed";
 frame.width="100%";frame.height="192";frame.setAttribute("style","border:0;border-radius:16px");
 const code=frame.outerHTML;
 frame.removeAttribute("style");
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
