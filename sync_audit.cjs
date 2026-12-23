// Read-only test adapter. Run the same DSP functions as the Studio tests.
"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const {execFileSync}=require("node:child_process");
const source=fs.readFileSync(path.join(__dirname,"dashboard/ui.js"),"utf8");
const sync={};
vm.runInNewContext(source.slice(source.indexOf("function bassTiming("),source.indexOf("const issueInputs=")),sync);
vm.runInNewContext(source.slice(source.indexOf("function energy("),source.indexOf("function locateSong(")),sync);
vm.runInNewContext(source.slice(source.indexOf("function studioGrid("),source.lastIndexOf("setInterval(paintClock")),sync);
const hz=44100;
function buffer(numberOfChannels,length,sampleRate){
 const channels=Array.from({length:numberOfChannels},()=>new Float32Array(length));
 return {numberOfChannels,length,sampleRate,getChannelData:i=>channels[i]};
}
function render({files,analysis,bounds,pair,mode,levelAware=false}){
 const ffmpeg=process.argv[2];
 const skip=Math.max(0,Math.floor(pair.end-130*60/analysis[0].bpm));
 function decode(i,rate,channels,seconds,offset=i?0:skip){
  // Broken MP3 frames can leave holes in timestamps. Count decoded samples in both passes.
  const pcm=execFileSync(ffmpeg,["-nostdin","-v","error","-protocol_whitelist","file",
   "-i",files[i],"-map","0:a:0","-af",`asetpts=N/SR/TB,atrim=start=${offset}:duration=${seconds},asetpts=PTS-STARTPTS`,
   "-ac",String(channels),"-ar",String(rate),"-f","f32le","pipe:1"],
   {maxBuffer:32*1024*1024,timeout:15000,windowsHide:true});
  if(!pcm.length)throw Error("empty audio");
  return new Float32Array(pcm.buffer,pcm.byteOffset,pcm.length/4);
 }
 function envelope(samples,rate){
  // Separate bass filter and 10 ms analysis windows, independent of Studio's attack detector.
  const data=execFileSync(ffmpeg,["-nostdin","-v","error","-protocol_whitelist","pipe","-f","f32le",
   "-ar",String(rate),"-ac","1","-i","pipe:0","-af","aresample=4000,lowpass=f=145,highpass=f=38",
   "-f","s16le","pipe:1"],{input:samples,timeout:10000,windowsHide:true});
  const values=Array(Math.floor(data.length/80)).fill(0);
  for(let i=0;i<values.length*40;i++)values[Math.floor(i/40)]+=Math.abs(data.readInt16LE(i*2));
  return values;
 }
 const a=decode(0,8000,1,pair.end-skip+4),b=decode(1,8000,1,Math.max(48,130*60/analysis[1].bpm));
 const grid=analysis.map((info,i)=>sync.studioGrid(info,{},i?"in":"out"));
 const waves=[a,b].map(samples=>({kicks:sync.kickEnvelope(samples),levels:sync.energy(samples),bass:sync.bassAttacks(samples)}));
 const detected=grid.map((g,i)=>sync.downbeat(waves[i],g,i?"in":pair.end,i?0:skip));
 if(process.argv[3]==="--bars")return {detected};
 const kicks=new Float32Array(skip*200+waves[0].kicks.length);
 kicks.set(waves[0].kicks,skip*200);
 waves[0].kicks=kicks;
 const bass=new Float32Array(skip*100+waves[0].bass.length);
 bass.set(waves[0].bass,skip*100);
 waves[0].bass=bass;
 const scene={...pair,bounds,grid,waves,detected,vocals:analysis.map(a=>a.vocals),
  levelAware:levelAware&&!pair.phraseBars,levelOffset:skip,entryAnalysis:analysis[1]};
 let plan=sync.syncPlan(scene);
 if(process.argv[3]==="--pilot"||process.argv[3]==="--stereo"){
  const ratings=plan.error?[]:sync.syncChoices(scene,plan).map(p=>sync.rateSyncChoice(scene,p));
  const mix=sync.pilotChoice(scene,ratings,mode||"adaptive");
  if(process.argv[3]==="--stereo"){
   if(!mix.warp)return {mode:"none",reason:mix.reason};
   vm.runInNewContext(source.slice(source.indexOf("function levelAt("),source.indexOf("function wirePreview(")),sync);
   const {pcm,measured,mode:verified}=require("./stereo_mix.cjs").renderStereo(mix,decode,sync,buffer,hz,mode);
   const valid=measured.filter(Number.isFinite);
   const check=valid.length<3?"Beatphase unklar":Math.max(...valid.map(Math.abs))+" ms";
   if(verified==="none")return {mode:"none",reason:"Basswechsel verworfen · vor EQ "+check,rejectedPhase:measured};
   const reason=mix.reason+(verified!==mix.bassMode?" · nach Messung weich ("+check+", "+valid.length+"/5)":"");
   return Buffer.concat([Buffer.from(JSON.stringify({mode:verified,reason,fade:mix.fade,measured,
    point:mix.swap.point,returnSeconds:mix.warp.ramp,tail:mix.tail,phase:sync.syncProfile(waves,mix),
    barTimes:mix.barTimes,sourceBars:mix.barTimes.map(t=>mix.warp.at(t)),
    end:mix.end,start:mix.start,resume:mix.start+mix.warp.at(mix.fade+mix.tail)})+"\n"),pcm]);
  }
  return {mode:mix.bassMode,reason:mix.reason,end:mix.end,start:mix.start,fade:mix.fade,
   bass:[sync.bassEnvelope(mix,0),sync.bassEnvelope(mix,1)],bars:mix.barTimes};
 }
 if(plan.error)return {error:plan.error};
 if(process.argv[3]==="--phases")return sync.syncChoices(scene,plan).map(option=>({
  variant:option.variant,a:sync.deckPhases(scene,option,0),b:sync.deckPhases(scene,option,1)
 }));
 let comparison;
 if(process.argv[3]==="--suggest"){
  const ratings=sync.syncChoices(scene,plan).map(p=>sync.rateSyncChoice(scene,p));
  const {pick,reason}=sync.suggestSync(ratings);
  comparison={count:ratings.length,base:ratings[0].peak,reason,selected:pick?.plan.variant,peak:pick?.peak};
  if(pick)plan=pick.plan;
 }
 const seconds=plan.fade+plan.tail;
 const raw=decode(1,hz,2,plan.start+plan.warp.at(seconds)+.2);
 const input=buffer(2,raw.length/2,hz);
 for(let i=0;i<2;i++){
  const ch=input.getChannelData(i);
  for(let j=0;j<ch.length;j++)ch[j]=raw[2*j+i];
 }
 const output=sync.stretchDeck({createBuffer:buffer},input,plan.start,plan.warp,seconds);
 const mono=output.getChannelData(0),right=output.getChannelData(1);
 for(let i=0;i<mono.length;i++)mono[i]=(mono[i]+right[i])*.5;
 return {comparison,forecast:sync.syncProfile(waves,plan),a:envelope(a,8000),b:envelope(b,8000),render:envelope(mono,hz),skip,detected,
  out:plan.end-plan.fade,fade:plan.fade,local:plan.local,estimated:!!plan.estimated};
}
const result=render(JSON.parse(fs.readFileSync(0,"utf8")));
process.stdout.write(Buffer.isBuffer(result)?result:JSON.stringify(result));
