// Stereo low shelf (RBJ, slope 1). Keep filter state across gain changes.
"use strict";
function shelf(rate,curve){
 const [[start,from],[end,to]]=curve;
 const angle=2*Math.PI*150/rate,c=Math.cos(angle),s=Math.sin(angle);
 let last,b0,b1,b2,a1,a2;
 const z1=[0,0],z2=[0,0];
 return (x,ch,t)=>{
  const db=t<=start?from:t>=end?to:from+(to-from)*(t-start)/(end-start);
  if(last!==db){
   last=db;
   const a=10**(db/40),p=a+1,m=a-1,k=Math.sqrt(2*a)*s,d=p+m*c+k;
   b0=a*(p-m*c+k)/d;b1=2*a*(m-p*c)/d;b2=a*(p-m*c-k)/d;
   a1=-2*(m+p*c)/d;a2=(p+m*c-k)/d;
  }
  const y=b0*x+z1[ch];
  z1[ch]=b1*x-a1*y+z2[ch];z2[ch]=b2*x-a2*y;
  return y;
 };
}

function verifiedMode(mode,points,policy){
 const valid=points.filter(Number.isFinite);
 const peak=Math.max(...valid.map(Math.abs));
 if(valid.length<3||peak>40)return "none";
 if(peak>(policy==="prefer"?30:20)||valid.length<5)return "blend";
 return mode;
}

function renderStereo(mix,decode,sync,buffer,hz,policy){
 const lead=Math.min(4,mix.end-mix.fade),duration=lead+mix.fade+mix.tail;
 if(!(lead>=0&&mix.fade>0&&duration<=60))throw Error("invalid window");
 const a=decode(0,hz,2,lead+mix.fade+.1,mix.end-mix.fade-lead);
 const seconds=mix.fade+mix.tail;
 const raw=decode(1,hz,2,mix.warp.at(seconds)+.2,mix.start);
 const input=buffer(2,raw.length/2,hz);
 for(let ch=0;ch<2;ch++){
  const dest=input.getChannelData(ch);
  for(let i=0;i<dest.length;i++)dest[i]=raw[2*i+ch];
 }
 const b=sync.stretchDeck({createBuffer:buffer},input,0,mix.warp,seconds);
 // End on the original source clock, independent of the last WSOLA search offset.
 const resume=Math.round(mix.warp.at(seconds)*hz);
 for(let ch=0;ch<2;ch++){
  const dst=b.getChannelData(ch),src=input.getChannelData(ch);
  for(let j=1;j<=hz/5;j++){
   const weight=Math.min(1,2-10*j/hz);
   dst[b.length-j]+=weight*(src[resume-j]-dst[b.length-j]);
  }
 }
 const first=Math.round(lead*hz),last=Math.round((lead+mix.fade)*hz);
 if(a.length<2*last)throw Error("short A");
 // Check the rendered decks before EQ, while both bass signals are still measurable.
 const decks=[0,1].map(deck=>{
  const samples=new Float32Array(Math.floor((deck?b.length:last)*8000/hz));
  for(let i=0;i<samples.length;i++){
   const j=Math.floor(i*hz/8000);
   samples[i]=deck?(b.getChannelData(0)[j]+b.getChannelData(1)[j])/2:(a[2*j]+a[2*j+1])/2;
  }
  return {bass:sync.bassAttacks(samples)};
 });
 const measured=sync.syncProfile(decks,{...mix,end:lead+mix.fade,start:0,warp:{at:t=>t}});
 const mode=verifiedMode(mix.bassMode,measured,policy);
 if(mode==="none")return {mode,measured};
 const eq=[0,1].map(i=>shelf(hz,sync.bassEnvelope({...mix,bassMode:mode},i)));
 const out=new Float32Array(2*(first+b.length));
 for(let i=0;i<out.length/2;i++){
  const t=(i-first)/hz,f=Math.max(0,Math.min(1,t/mix.fade));
  const ga=sync.levelAt(0,f,true),gb=sync.levelAt(1,f,true);
  for(let ch=0;ch<2;ch++){
   const left=i<last?eq[0](a[2*i+ch],ch,t)*ga:0;
   const right=i>=first?eq[1](b.getChannelData(ch)[i-first],ch,t)*gb:0;
   const y=.55*(left+right);
   if(!Number.isFinite(y)||Math.abs(y)>1)throw Error("invalid peak");
   out[2*i+ch]=y;
  }
 }
 return {pcm:Buffer.from(out.buffer),measured,mode};
}
module.exports={renderStereo,shelf,verifiedMode};
