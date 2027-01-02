// Run with node --test tests/studio.test.cjs. No server or music files required.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.join(__dirname,"../dashboard/ui.js"),"utf8");
const studio = {TextEncoder,structuredClone};
test("test channel follows the buffered listener across prefetch, pause and mix out",()=>{
 const ctx={};
 for(const name of ["testView","liveTime","tempoWarp"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 const player={currentTime:3},raw={current:{id:"main"},queue:[{}]};
 assert.equal(ctx.testView(raw,player).current,null);
 const first={tracks:[{id:"a"},{id:"b"}],analysis:[],zero:24,
  plan:{fade:8,end:100,start:2,barTimes:[0,8],sourceBars:[0,8.4],returnSeconds:16}};
 const next={tracks:[{id:"b"},{id:"c"}],analysis:[],zero:204,plan:{fade:4,end:187}};
 raw.listenerClock={start:21,windows:[first,next]};
 const a=ctx.testView(raw,player);
 assert.equal(a.current.id,"a");
 assert.equal(a.position(),92);
 assert.equal(ctx.liveTime({clock:a},player,99999),0);
 player.currentTime=11;
 const b=ctx.testView(raw,player);
 assert.equal(b.current.id,"b");
 assert.equal(b.queue[0].id,"c");
 assert.equal(b.position(),10.4);
 assert.equal(ctx.liveTime({clock:a},player,123456),8);
 assert.equal(raw.current.id,"main");
});
test("rendered beats can veto a forecast but never promote a softer choice",()=>{
 const {verifiedMode}=require("../stereo_mix.cjs");
 const mode=(points,policy)=>verifiedMode("swap",points,policy);
 assert.equal(mode([-50,-60,-58,-58,-56]),"none");
 assert.equal(mode([0,-7,-6,-6,-6]),"swap");
 assert.equal(mode([0,0,-21,0,0]),"blend");
 assert.equal(mode([0,0,-30,0,0],"prefer"),"swap");
 assert.equal(mode([0,0,40,0,0],"prefer"),"blend");
 assert.equal(mode([0,0,41,0,0],"prefer"),"none");
 assert.equal(mode([0,null,0,null,0]),"blend");
 assert.equal(mode([0,null,NaN,null,0]),"none");
 assert.equal(verifiedMode("blend",[0,0,0,0,0]),"blend");
});
test("stereo bass exchange suppresses lows independently without cutting treble",()=>{
 const {shelf}=require("../stereo_mix.cjs");
 function rms(freq,curve){
  const eq=shelf(44100,curve);
  let before=0,after=0;
  for(let i=0;i<44100;i++){
   const t=i/44100,y=eq(Math.sin(2*Math.PI*freq*t),0,t);
   if(eq(0,1,t)!==0)assert.fail("channel leakage");
   if(t>.2&&t<.4)before+=y*y;
   if(t>.7&&t<.9)after+=y*y;
  }
  return Math.sqrt(after/before);
 }
 const cut=[[.494,0],[.506,-24]];
 assert.ok(rms(50,cut)<.1);
 assert.ok(rms(50,[[.25,-24],[.75,0]])>7);
 assert.ok(Math.abs(1-rms(1500,cut))<.01);
});
const sync={};
vm.runInNewContext(source.slice(source.indexOf("function bassTiming("),source.indexOf("const issueInputs=")),sync);
vm.runInNewContext(source.slice(source.indexOf("function studioGrid("),source.lastIndexOf("setInterval(paintClock")),sync);
function accents(hit){
 const kicks=new Float32Array(128*100),levels=Array(128*25).fill(-2);
 for(let i=0;i<128;i++)kicks[i*100]=hit(i)?1:.15;
 return {kicks,levels};
}
test("accent estimates respect all four phases and the excerpt origin",()=>{
 const g={first:0,bpm:120};
 for(let n=0;n<4;n++){
  const wave=accents(i=>i%4===n);
  assert.equal(sync.downbeat(wave,g,"in"),n);
  assert.equal(sync.downbeat(wave,g,64.5,.5),(n+1)%4);
 }
});
test("quieter level change requires a clear nearby alternative and no manual cue",()=>{
 const a=Array(300).fill(Math.log(1.6)),b=Array(600).fill(Math.log(.16));
 const s={levelAware:true,waves:[{levels:a},{levels:b}],levelOffset:80};
 const plan={end:90,fade:6,start:0,earlierA:0,laterB:0,warp:{at:t=>t*1.1}};
 b.fill(Math.log(1.6),300,330);
 assert.ok(Math.abs(sync.levelGap(s,plan)-10)<.001);
 assert.equal(sync.levelGap({...s,cue:true},plan),null);
 assert.equal(sync.levelGap({...s,custom:true},plan),null);
 assert.equal(sync.levelGap({...s,levelOffset:84},plan),null);
 const base={plan,peak:9,gridPeak:8,gap:10};
 const alt={...base,gap:2,plan:{...plan,laterB:1}};
 assert.equal(sync.suggestSync([base,alt]).pick,alt);
 for(const changes of [{peak:19},{gridPeak:41},{vocalClash:true},{gap:null},{gap:5},{plan:{earlierA:4,laterB:0}}])
  assert.equal(sync.suggestSync([base,{...alt,...changes}]).pick,undefined);
 b.fill(-16);
 assert.equal(sync.levelGap(s,plan),null);
});
test("late intro needs two sustained improvements and a verified grid",()=>{
 const s={...syncScene(120),levelAware:true,entryAnalysis:{intro:36,breaks:[]}};
 const plans=sync.syncChoices(s,sync.syncPlan(s));
 const at=n=>plans.find(p=>p.earlierA===0&&p.laterB===n);
 assert.ok(at(16));
 assert.equal(plans.filter(p=>p.laterB===16).length,1);
 s.waves[0].levels=Array(9000).fill(Math.log(1.6));
 s.waves[1].levels=Array(9000).fill(Math.log(.16));
 const rating=n=>{
  const p=at(n),delta=sync.levelDelta(s,p,2);
  return {plan:p,peak:10,gridPeak:10,delta,gap:Math.abs(delta),longDelta:sync.levelDelta(s,p,8),
   introSafe:sync.safeIntro(s,p)};
 };
 const choose=()=>sync.suggestSync([rating(0),rating(4),rating(8),rating(16)]).pick;
 const begin=Math.round((at(16).start+at(16).fade)*50);
 s.waves[1].levels.fill(Math.log(1.6),begin,begin+100);
 assert.equal(choose(),undefined);
 s.waves[1].levels.fill(Math.log(1.6),begin);
 assert.equal(choose().plan,at(16));
 s.entryAnalysis.phrase={bars:8,first:at(0).start};
 assert.equal(choose().plan,at(16));
 s.entryAnalysis.phrase.first+=2;
 assert.equal(choose(),undefined);
 delete s.entryAnalysis.phrase;
 for(const patch of [{cue:true},{custom:true},{barShift:0},{barShiftA:0},{levelAware:false},
  {vocals:[null,{onsets:[1000]}]},{vocals:[null,{ranges:[[0,2000]]}]},
  {entryAnalysis:{intro:30,breaks:[]}},{entryAnalysis:{intro:36,breaks:[[35,39]]}}]){
  const saved={...s};Object.assign(s,patch);
  assert.equal(choose(),undefined);
  for(const k of Object.keys(patch))s[k]=saved[k];
 }
 const base=rating(0),late=rating(16);
 for(const patch of [{peak:16},{gridPeak:41},{vocalClash:true},{longDelta:null},{introSafe:false}])
  assert.equal(sync.suggestSync([base,{...late,...patch}]).pick,undefined);
 assert.equal(sync.suggestSync([{...base,delta:10},late]).pick,undefined);
 assert.equal(sync.suggestSync([{...base,peak:50},late]).pick,undefined);
});
test("vocal ranges follow the warp, lyric hints never move a mix",()=>{
 const s={vocals:[{ranges:[[91000,92000]]},{ranges:[[3200,3600]]}]};
 const plan={end:100,start:2,fade:10,variant:"A",earlierA:0,laterB:0};
 assert.equal(sync.vocalOverlap(s,plan),true);
 assert.equal(sync.vocalOverlap(s,{...plan,warp:{at:t=>t*2}}),false);
 const base={plan,peak:10,gridPeak:9,vocalClash:true};
 const safe={...base,vocalClash:false,plan:{...plan,variant:"B",laterB:1}};
 assert.equal(sync.suggestSync([base,safe]).pick,safe);
 assert.equal(sync.suggestSync([base,{...safe,peak:30}]).pick,undefined);
 s.vocals[1]={ranges:[]};
 assert.equal(sync.vocalOverlap(s,plan),false);
 s.vocals[1]={onsets:[3200]};
 assert.equal(sync.vocalOverlap(s,plan),null);
 assert.match(sync.vocalLabel(s,plan),/unklar/);
});
test("audio bar origins are local to each edge and respect explicit grids",()=>{
 const a={bpm:120,downbeat:{first:1.02,last:1.04},in:{phase:.02,quality:.7},out:{phase:.04,quality:.7}};
 assert.equal(sync.studioGrid(a,{},"in").first,1.02);
 assert.equal(sync.studioGrid(a,{},"out").first,1.04);
 assert.equal(sync.studioGrid(a,{grid:{first:.52,bpm:120}},"in").first,.52);
 a.in.quality=.1;
 assert.equal(sync.studioGrid(a,{},"in").weak,true);
});
test("uniform, alternating and contradictory accents cannot confirm a downbeat",()=>{
 for(const hits of [()=>true,i=>i%2===0,i=>i%4===(i<64?0:2)])
  assert.equal(sync.downbeat(accents(hits),{first:0,bpm:120},"in"),null);
});
test("independent manual A and B positions take priority over estimates",()=>{
 const s=syncScene(120);
 s.detected=[2,2];
 const estimated=sync.syncPlan(s);
 s.barShiftA=0;
 const manualA=sync.syncPlan(s);
 assert.equal(manualA.start,estimated.start);
 assert.ok(Math.abs(Math.abs(manualA.end-estimated.end)-1)<1e-6);
 s.barShift=0;
 const manualB=sync.syncPlan(s);
 assert.equal(manualB.end,manualA.end);
 assert.ok(Math.abs(Math.abs(manualB.start-manualA.start)-1)<1e-6);
});
function syncScene(bpm){
 const grid=[120,bpm].map(bpm=>sync.studioGrid({bpm,out:{phase:.02,quality:.8},studio:{first:1.02,bpm}},{},"out"));
 return {grid,waves:grid.map(()=>({kicks:new Float32Array(40000)})),bounds:{length:180,second:180,limit:168},start:.02,end:176.02,fade:8};
}
test("deck phases mark repeated half beats but leave silence and ambiguous pulses open",()=>{
 const s=syncScene(120),plan=sync.syncPlan(s);
 for(const [i,wave] of s.waves.entries()){
  wave.bass=new Float32Array(20000);
  for(let j=4;j<wave.bass.length;j+=50)wave.bass[j+(i?0:25)]=1;
 }
 const a=sync.deckPhases(s,plan,0),b=sync.deckPhases(s,plan,1);
 assert.equal(a.half,true);
 assert.equal(b.half,false);
 assert.ok(a.points.every(p=>p.tone==="offbeat"));
 assert.ok(b.points.every(p=>Math.abs(p.ms)<=20));
 for(let j=4;j<s.waves[0].bass.length;j+=50)s.waves[0].bass[j]=1;
 assert.ok(sync.deckPhases(s,plan,0).points.every(p=>p.ms===null));
 s.waves[0].bass.fill(0);
 assert.equal(sync.bassPhaseAt(s.waves[0].bass,s.grid[0],20),null);
 assert.equal(sync.bassPhaseAt(s.waves[1].bass,{...s.grid[1],weak:true},20),null);
});
test("whole-bar variations combine on separate tempo grids and leave the original untouched",()=>{
 for(const bpm of [116,124]){
  const s=syncScene(bpm),base=sync.syncPlan(s),options=sync.syncChoices(s,base);
  assert.equal(options.length,16);
  assert.equal(options[0].variant,"Sync-Plan");
  for(const p of options){
   assert.ok(Math.abs(base.end-p.end-p.earlierA*2)<1e-6);
   assert.ok(Math.abs(p.start-base.start-p.laterB*240/bpm)<1e-6);
   assert.equal(p.fade,base.fade);
   assert.ok(p.end-p.fade<=s.bounds.limit);
  }
  assert.equal(s.start,.02);assert.equal(s.end,176.02);
 }
});
test("variants cannot cross the lead-in, outro or tempo return bounds",()=>{
 const s=syncScene(120);
 s.custom=true;s.end=14;s.start=1;s.bounds.limit=6;s.bounds.second=29;
 const plan=sync.syncPlan(s);
 assert.ok(!plan.error);
 const choices=sync.syncChoices(s,plan);
 assert.equal(choices.length,2);
 assert.ok(choices.every(p=>p.earlierA<=1&&p.laterB===0));
 s.bounds.limit=5;
 assert.ok(sync.syncPlan(s).error);
});
test("a good plan stays selected and missing candidate measurements never imply zero",()=>{
 const base={plan:{},peak:20,gridPeak:40};
 const other={plan:{earlierA:1,laterB:0},peak:2,gridPeak:12};
 assert.equal(sync.suggestSync([base,other]).pick,undefined);
 const bad={...base,peak:105};
 for(const override of [{peak:null},{gridPeak:null},{peak:21},{gridPeak:41}]){
  assert.equal(sync.suggestSync([bad,{...other,...override}]).pick,undefined);
 }
 const s=syncScene(120),p=sync.syncPlan(s);
 const rating=sync.rateSyncChoice(s,p);
 assert.equal(rating.peak,null);assert.equal(rating.gridPeak,null);
});
test("suggestions favour small cue moves within 5 ms and require a meaningful improvement",()=>{
 const base={plan:{},peak:25,gridPeak:25};
 const near={plan:{earlierA:1,laterB:0,variant:"near"},peak:14,gridPeak:15};
 const far={plan:{earlierA:4,laterB:4,variant:"far"},peak:9,gridPeak:5};
 assert.equal(sync.suggestSync([base,far,near]).pick,near);
 assert.equal(sync.suggestSync([base,far,{...near,peak:15}]).pick,far);
 assert.equal(sync.suggestSync([base,{...near,peak:16}]).pick,undefined);
 assert.equal(sync.suggestSync([{...base,peak:null},near]).pick,near);
 assert.equal(sync.suggestSync([{...base,peak:10,gridPeak:236},near]).pick,near);
 assert.equal(sync.suggestSync([{...base,peak:1,gridPeak:236},near]).pick,undefined);
 assert.equal(sync.suggestSync([{...base,peak:1,gridPeak:null},near]).pick,undefined);
});
test("a phase repair on A keeps that bar when improving the entry on B",()=>{
 const base={plan:{earlierA:0,laterB:0},peak:null,gridPeak:50};
 const anchor={plan:{earlierA:4,laterB:0},peak:10,gridPeak:10,gap:8.8,delta:-8.8,longDelta:-8};
 const late={plan:{earlierA:4,laterB:4,variant:"A -4 / B +4"},peak:13,gridPeak:10,
  gap:.8,delta:.8,longDelta:.3,introSafe:true};
 const result=sync.suggestSync([base,anchor,late]);
 assert.equal(result.pick,late);
 assert.equal(result.levelChoice,true);
 for(const patch of [{plan:{earlierA:8,laterB:4}},{peak:16},{introSafe:false},{longDelta:4},{vocalClash:true}])
  assert.equal(sync.suggestSync([base,anchor,{...late,...patch}]).pick,anchor);
});
test("automatic phase alternatives respect fixed cues and manual edits",()=>{
 const s=syncScene(120),plan={...sync.syncPlan(s),variant:"Basis",earlierA:0,laterB:0};
 const ratings=[{plan,peak:35,gridPeak:10},{plan:{...plan,start:9,laterB:4},peak:10,gridPeak:10}];
 for(const flags of [{cue:true},{custom:true}]){
  assert.equal(sync.pilotChoice({...s,...flags},ratings,"prefer").start,plan.start);
 }
 assert.equal(sync.pilotChoice({...s,cue:false,energyCue:true},ratings,"prefer").start,9);
});
test("pilot defaults to classic and only exchanges bass with reliable evidence",()=>{
 const s=syncScene(120),plan={...sync.syncPlan(s),variant:"Basis"};
 const choose=(peak,gridPeak,mode="adaptive",vote)=>sync.pilotChoice(s,[{peak,gridPeak,plan}],mode,vote);
 assert.equal(choose(0,0,"classic").bassMode,"none");
 assert.equal(choose(20,40).bassMode,"swap");
 assert.equal(choose(21,40).bassMode,"blend");
 assert.equal(choose(30,40,"prefer").bassMode,"swap");
 assert.equal(choose(31,40,"prefer").bassMode,"blend");
 assert.equal(choose(25,41,"prefer").bassMode,"blend");
 assert.equal(choose(null,10,"prefer").bassMode,"none");
 assert.equal(choose(40,60).bassMode,"blend");
 for(const [a,b] of [[null,0],[1,null],[41,40],[20,61]]){
  const fallback=choose(a,b);
  assert.equal(fallback.bassMode,"none");assert.equal(fallback.warp,undefined);
  assert.equal(fallback.start,s.start);
 }
 assert.equal(choose(1,2,"adaptive",m=>m.bassMode==="swap"?"dislikeMix":null).bassMode,"blend");
 assert.equal(choose(1,2,"adaptive",m=>m.bassMode==="blend"?"likeMix":null).bassMode,"blend");
 assert.equal(choose(1,2,"adaptive",()=>"dislikeMix").bassMode,"none");
 assert.equal(choose(35,40,"adaptive",()=>"dislikeMix").bassMode,"none");
 const mix=choose(1,2);
 assert.notEqual(sync.voteKey(mix),sync.voteKey({...mix,warp:null}));
 assert.equal(mix.warp,plan.warp);
});
test("inspector offers an opt-in comparison and restores both original mix points",()=>{
 const s=syncScene(120);
 s.detected=[null,null];
 const node=()=>({dataset:{},style:{},children:[],append(...xs){this.children.push(...xs)},
  replaceChildren(){this.children=[]},setAttribute(k,v){this[k]=v},
  querySelectorAll(){return this.children.flatMap(g=>g.children).filter(b=>b.dataset?.deck)}});
 const nodes={},ctx={scene:s,audition:null,pilotMode:"adaptive",bassTiming:sync.bassTiming,document:{createElement:node},
  $:id=>nodes[id]??=node(),set:(id,v)=>{ctx.$(id).textContent=v}};
 vm.runInNewContext(source.slice(source.indexOf("function studioGrid("),source.lastIndexOf("setInterval(paintClock")),ctx);
 ctx.rateSyncChoice=(_,plan)=>({plan,peak:plan.earlierA===4&&plan.laterB===1?10:80,gridPeak:15});
 ctx.prepareSync(s);
 assert.match(nodes.pilotReason.textContent,/Basswechsel.*A −4 Takte.*B \+1 Takt/);
 const initial=s.syncPlan;
 const button=nodes.phaseChoices.children.at(-1).children.at(-1);
 assert.equal(initial.earlierA,0);assert.equal(initial.laterB,0);
 assert.equal(button.textContent,"Vorschlag auswählen");
 button.onclick();
 assert.equal(s.syncPlan.earlierA,4);assert.equal(s.syncPlan.laterB,1);
 assert.equal(button.textContent,"Zurück zum Sync-Plan");
 assert.equal(ctx.audition,null);
 button.onclick();
 assert.equal(s.syncPlan,initial);
});
test("sync preserves a two-beat bar offset and respects outro",()=>{
 const s=syncScene(120),p=sync.syncPlan(s);
 assert.equal(p.bars,4);
 assert.ok(Math.abs(p.end-p.fade-167.02)<1e-6);
 assert.equal(p.start,1.02);
 assert.equal(p.local,false);
 s.barShift=2;
 const shifted=sync.syncPlan(s);
 assert.ok(Math.abs(Math.abs(shifted.start-p.start)-1)<1e-6);
 assert.equal(shifted.end,p.end);
 assert.ok(sync.syncPlan(syncScene(180)).error);
});
test("sync matches faster and slower decks then smoothly returns to 1x",()=>{
 for(const bpm of [116,124]){
  const s=syncScene(bpm);
  s.grid[1]={bpm,first:.15};
  const {warp:w}=sync.syncPlan(s);
  for(let i=0;i<=16;i++)assert.ok(Math.abs(w.at(i*.5)-i*60/bpm)<1e-7);
  const speed=t=>(w.at(t+.0001)-w.at(t))/.0001;
  assert.ok(Math.abs(speed(w.fade)-120/bpm)<1e-6);
  assert.ok(Math.abs(speed(w.fade+w.ramp/2)-(1+120/bpm)/2)<1e-5);
  assert.ok(Math.abs(speed(w.fade+w.ramp)-1)<1e-6);
  assert.ok(Math.abs(w.inverse(w.at(10))-10)<1e-5);
 }
});
test("sync follows a measured tempo change and rejects sparse kicks",()=>{
 const s=syncScene(120);
 for(let k=0;k<=16;k++){
  s.waves[0].kicks[33404+k*100]=1;
  s.waves[1].kicks[204+k*100+Math.round(k/2)]=1;
 }
 const p=sync.syncPlan(s);
 assert.equal(p.local,true);
 assert.ok(p.warp.at(8)>8.025);
 s.waves[0].kicks.fill(0);
 assert.equal(sync.syncPlan(s).local,false);
});
test("preview profile uses actual mix points and maps B to the tempo of A",()=>{
 for(const bpm of [116,120,124]){
  const s=syncScene(bpm),p=sync.syncPlan(s);
  const [a,b]=s.waves.map(w=>w.kicks);
  for(let n=-8;n<28;n++){
   a[Math.round((p.end-p.fade+n*.5)*200)]=1;
   if(n>=0)b[Math.round((p.start+p.warp.at(n*.5))*200)]=1;
  }
  const profile=sync.syncProfile(s.waves,p);
  assert.ok(profile.every(v=>v!=null&&Math.abs(v)<=5),String(profile));
  p.start+=.1;
  assert.ok(sync.syncProfile(s.waves,p).every(v=>v<-85&&v>-115));
  b.fill(0);
  assert.ok(sync.syncProfile(s.waves,p).every(v=>v===null));
 }
});
test("8 kHz bass analysis finds offset in audio, not a silent passage",()=>{
 const samples=new Float32Array(8000*20);
 for(let k=0;k<40;k++){
  for(let n=0;n<640;n++)samples[k*4000+n]=.7*Math.sin(2*Math.PI*80*n/8000);
 }
 const bass=sync.bassAttacks(samples);
 const plan={fade:8,end:12,start:.4,grid:[{bpm:120}],warp:{at:t=>t}};
 const profile=sync.syncProfile([{bass},{bass}],plan);
 assert.ok(profile.every(v=>v!=null&&Math.abs(v-100)<=10),String(profile));
 const silence=sync.bassAttacks(new Float32Array(samples.length));
 assert.ok(sync.syncProfile([{bass},{bass:silence}],plan).every(v=>v===null));
});
test("profile rejects isolated or equally strong alternating attacks",()=>{
 const s=syncScene(120),p=sync.syncPlan(s);
 const [a,b]=s.waves.map(w=>w.kicks);
 for(let n=0;n<24;n++)a[33404+n*100]=1;
 b[204]=1;
 assert.ok(sync.syncProfile(s.waves,p).every(v=>v===null));
 for(let n=0;n<48;n++)b[204+n*50]=1;
 assert.ok(sync.syncProfile(s.waves,p).every(v=>v===null));
});
test("estimated warning identifies edges and uncertainty independently",()=>{
 assert.match(sync.syncWarning([61,0,-62,null,100]),/Start, Mitte, Ende.*1 von 5 Stellen unklar/);
 assert.match(sync.syncWarning([-60,10,0,0,5]),/maximal 60 ms/);
 assert.doesNotMatch(sync.syncWarning([null,0,0,0,0]),/maximal/);
});
function makeBuffer(n,length,sampleRate){
 const channels=Array.from({length:n},()=>new Float32Array(length));
 return {numberOfChannels:n,length,sampleRate,getChannelData:i=>channels[i]};
}
test("stereo stretch preserves tone pitch and channel relationship",()=>{
 const hz=12000,source=makeBuffer(2,hz*6,hz);
 for(let i=0;i<source.length;i++){
  source.getChannelData(0)[i]=Math.sin(2*Math.PI*440*i/hz);
  source.getChannelData(1)[i]=-source.getChannelData(0)[i];
 }
 for(const stretch of [.96,1.04]){
  const w=sync.tempoWarp([0,2],[0,2*stretch],2);
  const result=sync.stretchDeck({createBuffer:makeBuffer},source,0,w,5);
  const left=result.getChannelData(0),right=result.getChannelData(1);
  let crossings=0;
  for(let i=1;i<left.length;i++){
   assert.ok(Math.abs(left[i]+right[i])<1e-6);
   if(left[i]>0&&left[i-1]<=0)crossings++;
  }
  assert.ok(Math.abs(crossings/5-440)<1);
 }
});
test("studio dropdowns retain labels and native keyboard controls",()=>{
 const html=fs.readFileSync(path.join(__dirname,"../dashboard/index.html"),"utf8");
 for(const [id,value] of [["transition","bass"],["bassMode","swap"]]){
  const field=html.split('<label for="'+id+'">')[1].split("</div>")[0];
  assert.ok(field.includes('<select id="'+id+'" disabled>'));
  assert.ok(field.includes('<option value="'+value+'">'));
 }
});
test("monitor separates reported cores, available space and container storage",()=>{
 const monitor=fs.readFileSync(path.join(__dirname,"../dashboard/monitor.js"),"utf8");
 const rows={},gauges={},box={replaceChildren(){}};
 const ctx={el:()=>box,line:(_,label,value)=>rows[label]=value,
  gauge:(label,used,total,description)=>gauges[label]=description};
 vm.runInNewContext(monitor.slice(monitor.indexOf("const size="),monitor.indexOf("const rate="))+
  monitor.slice(monitor.indexOf("function machine("),monitor.indexOf("function testReport(")),ctx);
 ctx.machine({os:"Linux",arch:"arm64",logical:8,cores:null});
 assert.equal(rows.Betriebssystem,"Linux");
 assert.equal(rows.Architektur,"arm64");
 assert.equal(rows["Physische CPU-Kerne"],"Nicht gemeldet");
 assert.equal(rows["Logische Prozessoren"],8);
 ctx.resources({cpu:0,ram:2**30,memory:4*2**30,disk:6e9,capacity:10e9,diskFree:3e9,
  storage:{app:2000,media:4000,buffer:3000,containers:{icecast:1000}}});
 assert.equal(gauges["CPU-Last"],"0 %");
 assert.equal(gauges.Arbeitsspeicher,"1.0 GiB belegt · 4.0 GiB gesamt · 3.0 GiB verfügbar");
 assert.equal(gauges.Anwendungslaufwerk,"6.00 GB belegt · 10.00 GB gesamt · 3.00 GB verfügbar");
 assert.equal(rows["Container · icecast"],"1 kB");
 assert.equal(rows.Anwendung,"2 kB");
 assert.equal(rows.Medienbibliothek,"4 kB");
 ctx.resources({disk:6e9,capacity:10e9});
 assert.match(gauges.Anwendungslaufwerk,/Verfügbarkeit unbekannt/);
 assert.equal(gauges.Arbeitsspeicher,"–");
 assert.equal(rows.Container,"Keine Docker-Daten");
});
test("service controls require confirmation, respect blockers and reconnect",async()=>{
 const monitor=fs.readFileSync(path.join(__dirname,"../dashboard/monitor.js"),"utf8");
 const elements={},el=id=>elements[id]??={};
 let data={active:true,dashboard:"managed",player:"managed",dashboardBlock:"Testsender aktiv"};
 const posts=[];
 const ctx={el,location:{hash:"#admin"},AbortSignal,confirm:()=>false,
  fetch:async(url,options)=>{
   if(options.method==="POST"){posts.push(url);return {ok:true}}
   if(!data)throw Error();
   return {ok:true,json:async()=>data};
  }};
 vm.runInNewContext(monitor.slice(monitor.indexOf("const services="),monitor.indexOf('window.addEventListener("hashchange",checkServices)')),ctx);
 await ctx.checkServices();
 assert.equal(el("Dashboard").disabled,true);
 assert.equal(el("Block").textContent,"Testsender aktiv");
 assert.equal(el("Player").disabled,false);
 await el("Player").onclick();
 assert.deepEqual(posts,[]);
 ctx.confirm=()=>true;
 await el("Dashboard").onclick();
 await Promise.all([el("Player").onclick(),el("Player").onclick()]);
 assert.deepEqual(posts,["/api/services/player/restart"]);
 data=null;
 await ctx.checkServices();
 assert.equal(el("Player").disabled,true);
 data={active:true,dashboard:"managed",player:"external"};
 await ctx.checkServices();
 assert.match(el("Guard").textContent,/wiederhergestellt/);
 assert.equal(el("Player").disabled,true);
 assert.equal(el("Dashboard").disabled,false);
 data.player="pending";
 await ctx.checkServices();
 assert.equal(el("Dashboard").disabled,true);
});
test("legacy monitoring offers an admin link without requesting a restart",()=>{
 const monitor=fs.readFileSync(path.join(__dirname,"../dashboard/monitor.js"),"utf8");
 let link;
 const ctx={document:{createElement:()=>({})},el:()=>({replaceChildren(){},append(a){link=a}})};
 vm.runInNewContext(monitor.slice(monitor.indexOf("function machine("),monitor.indexOf("function resources(")),ctx);
 ctx.machine(null);
 assert.equal(link.href,"#admin");
 link.onclick();
 assert.equal(ctx.focusServices,true);
});
test("admin restores the original network source and rejects an unavailable one",async()=>{
 const monitor=fs.readFileSync(path.join(__dirname,"../dashboard/monitor.js"),"utf8");
 const elements={},el=id=>elements[id]??={querySelector:()=>({})};
 const ctx={el,localKey:"preview",localStorage:{getItem:()=>JSON.stringify({limitGB:12,mode:"up",source:"host"})}};
 vm.runInNewContext(monitor.slice(monitor.indexOf("function admin("),monitor.indexOf("function machine(")),ctx);
 const traffic={settings:{limitGB:0,mode:"both",source:"icecast"}};
 ctx.admin({traffic,latest:{nic:"eth0"}});
 assert.equal(el("Source").value,"host");
 ctx.admin({traffic,latest:{}});
 assert.equal(el("Source").value,"");
 el("Limit").valueAsNumber=12;
 await el("Form").onsubmit({preventDefault(){}});
 assert.match(el("Feedback").textContent,/Messquelle prüfen/);
});
test("traffic accounting distinguishes directions and reports excess",()=>{
 const monitor=fs.readFileSync(path.join(__dirname,"../dashboard/monitor.js"),"utf8");
 const ctx={};
 vm.runInNewContext(monitor.slice(monitor.indexOf("function allowance("),monitor.indexOf("function budget(")),ctx);
 const month={up:800000000,down:400000000};
 assert.equal(ctx.allowance(month,{limitGB:1,mode:"both"}).remaining,-200000000);
 assert.equal(ctx.allowance(month,{limitGB:1,mode:"up"}).percent,80);
 assert.equal(ctx.allowance(month,{limitGB:1,mode:"down"}).percent,40);
 assert.equal(ctx.allowance(month,{limitGB:0,mode:"both"}).percent,null);
});
test("mini player renders the same direct SVG on load and after stopping",()=>{
 const button={setAttribute(){},classList:{toggle(){}}};
 const ctx={active:false,$:()=>button,icon:name=>"<svg>"+name+"</svg>"};
 vm.runInNewContext(source.slice(source.indexOf("function miniControl("),source.indexOf('$("miniPlay").onclick')),ctx);
 assert.equal(button.innerHTML,"<svg>play</svg>");
 ctx.active=true;
 ctx.miniControl();
 assert.equal(button.innerHTML,"<svg>stop</svg>");
 ctx.active=false;
 ctx.miniControl();
 assert.equal(button.innerHTML,"<svg>play</svg>");
});
test("menu title and content follow the active page",()=>{
 const html=fs.readFileSync(path.join(__dirname,"../dashboard/index.html"),"utf8");
 const links=Array.from(html.match(/<nav[\s\S]*?<\/nav>/)[0].matchAll(/href="(#\w+)"[^>]*><i[^>]*><\/i>([^<]+)/g),
  ([,hash,textContent])=>({hash,textContent,classList:{toggle(){}},setAttribute(){},removeAttribute(){}}));
 const panels=Array.from(html.matchAll(/<[^>]*data-pages="([^"]+)"[^>]*>/g),
  ([tag,pages])=>({tag,dataset:{pages}}));
 const heading={},location={hash:""};
 const ctx={location,document:{querySelectorAll:q=>q.startsWith("nav")?links:panels},
  $:()=>heading,requestAnimationFrame(){}};
 const start=source.indexOf("function navigation(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 assert.equal(links.length,12);
 for(const link of links){
  location.hash=link.hash;
  ctx.navigation();
  assert.equal(heading.textContent,link.textContent);
  for(const [id,page] of Object.entries({nowPlaying:"dashboard",upNext:"dashboard",stream:"stream",autodj:"autodj",qRows:"queue"})){
   assert.equal(panels.find(p=>p.tag.includes('id="'+id+'"')).hidden,link.hash!=="#"+page);
  }
 }
 assert.match(html,/id="miniHome" href="#dashboard"/);
});
test("meter numbers start hidden and remember the local preference",()=>{
 const data=new Map(),toggle={},output={};
 const ctx={localStorage:{getItem:k=>data.get(k),setItem:(k,v)=>data.set(k,v)}};
 const start=source.indexOf("function meterOptions(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 ctx.meterOptions(toggle,output);
 assert.equal(output.hidden,true);
 toggle.checked=true;toggle.onchange();
 assert.equal(output.hidden,false);
 const restored={};ctx.meterOptions(restored,output);
 assert.equal(restored.checked,true);
 restored.checked=false;restored.onchange();assert.equal(output.hidden,true);
});
for (const name of ["relayValid","relayWindow","relayConflict","relayPreview","weekExport","weekPreviewRows","djImport","weekSetBlock","weekReserve","djAssign","djRestore","djReload","djPresetValues","djLayout","djPair","djPreset","djAdjust","djCompatibility","djWire","djEffects","djExport","parsePlaylist","djKey","djIndex","djMatch","djProblem","djSeconds","weekParts","weekConflict","weekValid","weekInstant","weekDuration","weekMonday","zurichDay","weekClock","weekMinutes",
                    "axisLayout","axisLabel","queueChange","queueTimes","queueRestore","peaks","timeline","previewSchedule","previewTime","liveTime","keepInspector","energy","locateSong","mixBounds","mixError","mixKey","defaultDraft",
                    "probeReading","gradeFor","matchProbe","harmony","lengthReason","bassTiming","bassEnvelope","levelAt","voteKey","wirePreview"]) {
  const start = source.indexOf("function "+name+"(");
  assert.notEqual(start,-1);
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),studio);
}

for(const name of ["probeSummary","probePoints","probeModeLabel","probeDetails","probePosition","probeMode","probeModeStats"]){
 const start=source.indexOf("function "+name+"(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),studio);
}
test("probe meter preserves direction, clips at 60 ms and leaves uncertain readings blank",()=>{
 for(const [deck_b_ms,pos] of [[-110,0],[-30,25],[0,50],[30,75],[61,100]]){
  assert.equal(studio.probePosition({reliable:true,deck_b_ms}),pos);
 }
 assert.equal(studio.probePosition({reliable:false,deck_b_ms:0}),null);
 assert.equal(studio.probeSummary([]).worst,null);
 assert.equal(studio.probeSummary([{number:1,reliable:true,deck_b_ms:-86}]).worst,86);
 assert.equal(studio.probeDetails({mode:"swap",beats:32,bpm:128}),"Basswechsel · 128 BPM · 32 Beats");
 assert.equal(studio.probeDetails({mode:"none",beats:0}),"Klassisch");
 assert.equal(studio.probeDetails({mode:"blend"}),"Weicher Basswechsel");
 assert.equal(studio.probeDetails({mode:"constructor",beats:-4,bpm:"128"}),"");
});
test("inspector opens recorded bass modes, restores after edits and clears them on return to live",async()=>{
 const els={},$=id=>els[id]??={dataset:{},setAttribute(){},getContext:()=>({clearRect(){}})};
 const ctx={...studio,$,set:(id,text)=>$(id).textContent=text,scene:null,clockTrack:null,
  location:{hash:"#studio"},needleFrame:0,requestAnimationFrame:()=>0,cancelAnimationFrame(){},
  animateInspector(){},studioGrid:()=>null,explainMix(){},mixBounds:()=>({limit:null}),
  stopMix(){},clockText:String,reference:async()=>[1],prepareEditor(){},drawMix(){},
  syncQueue(){},audition:null,selectMix(custom){assert.equal(custom,false)}};
 for(const name of ["applyProbePreset","restorePlan","entryPreview","showEntryCompare","inspect"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 const data={current:{id:"a",ms:200000,bpm:120},queue:[{id:"b",ms:210000,bpm:120}],
  live:true,mix:{pair:{end:180,start:0,fade:8},reason:"test"}};
 for(const mode of ["swap","blend","none","unknown","manual","swap"]){
  data.mix.pair.mode=mode;
  ctx.inspect(data,true,1);
  await new Promise(resolve=>setImmediate(resolve));
  const bass=mode==="swap"||mode==="blend";
  assert.equal($("transition").value,bass?"bass":"fade");
  assert.equal($("bassMode").value,bass?mode:"none");
  assert.equal($("restoreProbe").disabled,false);
  ctx.scene.shift=2;$("bassMode").value="cross";
  ctx.restorePlan();
  assert.equal(ctx.scene.shift,0);
  assert.equal($("bassMode").value,bass?mode:"none");
 }
 ctx.scene.pinned=false;
 ctx.inspect(data,true);
 assert.equal($("restoreProbe").hidden,true);
 assert.equal($("bassMode").value,"none");
 assert.equal($("transition").value,"fade");
});
test("probe playback reproduces renderer clocks, point and ramp without changing a custom mix",()=>{
 const els={},$=id=>els[id]??={value:"swap"};
 const ctx={...studio,$,vote(){},drawMix(){}};
 for(const name of ["tempoWarp","probeReplay","recordedView","entryPreview","showEntryCompare","updateStyle"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 const pair={mode:"swap",fade:4,end:180,start:1};
 const timing={barTimes:[0,2,4],sourceBars:[0,2.03,4.05],point:2.01,returnSeconds:16,tail:18};
 const recording=ctx.probeReplay(pair,timing,200);
 const s={...pair,recording,grid:[{bpm:120,first:.3},{bpm:119,first:.2}],shift:0};
 $("transition").value="bass";
 ctx.updateStyle(s);
 const view=ctx.recordedView(s);
 assert.equal(view.swap.point,2.01);
 assert.equal(view.warp.at(2),2.03);
 assert.equal(view.warp.at(4),4.05);
 assert.ok(Math.abs(view.warp.at(22)-22.13)<1e-8);
 assert.ok(Math.abs(view.warp.at(22)-view.warp.at(21)-1)<1e-8);
 assert.equal(view.tail,18);
 assert.equal(view.grid[1].first,1);
 assert.equal(s.grid[1].first,.2);
 Object.assign(s,{historyNumber:10,probe:{number:10},tracks:[{}, {ms:50000}]});
 ctx.showEntryCompare(s);
 assert.equal($("entryCompare").hidden,false);
 assert.equal($("entry16").hidden,true);
 assert.equal($("entry8").hidden,false);
 const later=ctx.entryPreview(s,4);
 assert.equal(later.start,1+960/119);
 assert.equal(later.grid[1].first,later.start);
 assert.equal(later.warp,recording.warp);
 assert.equal(later.swap.point,view.swap.point);
 assert.equal(later.probe,null);
 assert.equal(s.probe.number,10);
 assert.equal(s.start,1);
 assert.equal(ctx.entryPreview(s,16),null);
 assert.equal(ctx.entryPreview(s,2),null);
 assert.equal(ctx.entryPreview({...s,recording:null},4),null);
 assert.equal(ctx.entryPreview({...s,historyNumber:null},4),null);
 assert.equal(ctx.entryPreview({...s,grid:[null,{bpm:119,weak:true}]},4),null);
 s.custom=true;
 ctx.showEntryCompare(s);
 assert.equal($("entryCompare").hidden,true);
 ctx.updateStyle(s);
 assert.equal(ctx.recordedView(s).warp,undefined);
 assert.notEqual(s.swap.point,2.01);
 assert.equal(ctx.probeReplay(pair,timing,10),null);
 assert.equal(ctx.probeReplay({...pair,mode:"none"},timing,200),null);
 for(const change of [{point:4},{sourceBars:[0,2]},{barTimes:[0,0,4]},{tail:100},{returnSeconds:0},{point:"2"}]){
  assert.equal(ctx.probeReplay(pair,{...timing,...change},200),null);
 }
});
test("only the original measured preview links a vote after the audible switch",()=>{
 const a="a".repeat(24),b="b".repeat(24);
 const probe={number:4,mode:"swap",plan_stamp:"123",transition:[a,b,175,.1,8],
  reliable:false,deck_b_ms:null,beatPhase:{measured:[1,2,3,4,5]}};
 const s={probe,historyNumber:4,tracks:[{id:a},{id:b}],end:175,start:.1,fade:8,style:"bass",
  bassMode:"swap",warp:{},replay:true,heardKey:"variant"};
 let votes=0;
 const ctx={...studio,scene:s,vote:()=>votes++,$:()=>({})};
 for(const name of ["probePhase","heardMeasurement","linkHeardProbe"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 for(const edit of [{custom:true},{shift:1},{pilot:"auto"},{replay:false},{bassMode:"blend"},
  {end:174},{tracks:[{id:b},{id:a}]},{probe:{...probe,plan_stamp:undefined}}]){
  assert.equal(ctx.heardMeasurement({...s,...edit}),null);
 }
 const run={owner:s,linkAt:4,pendingProbe:ctx.heardMeasurement(s)};
 assert.equal(run.pendingProbe.ms,null);
 ctx.linkHeardProbe(run,3.99);
 ctx.linkHeardProbe({...run,owner:{}},5);
 assert.equal(votes,0);
 ctx.linkHeardProbe(run,4);
 ctx.linkHeardProbe(run,5);
 assert.equal(votes,1);
 assert.equal(s.heardKey,"variant:probe:123");
 assert.equal(s.heardProbe.number,4);
});
test("review flags require a negative vote and complete small offsets",()=>{
 const element=()=>({children:[],replaceChildren(){this.children=[]},append(...nodes){this.children.push(...nodes)}});
 const list=element(),ctx={...studio,issueInputs:[],document:{createElement:element},$:()=>list};
 for(const name of ["probePhase","renderTotals"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 const d={number:1,vote:"dislikeMix",mode:"swap",ms:0,phase:{measured:[2,-3,0,1,4]},reasons:[]};
 const probes=[d,{...d,vote:"likeMix"},{...d,ms:null},{...d,approximate:true},
  {...d,phase:{measured:[2,-3,null,1,4]}},{...d,ms:25}];
 ctx.renderTotals({good:1,bad:5,probes});
 assert.match(list.children[0].children[2].textContent,/Nachhören/);
 assert.ok(list.children.slice(1).every(line=>line.children.length===2));
 assert.match(list.children[2].children[1].textContent,/Start unsicher/);
});
test("mode comparison uses absolute offsets without cancelling early and late starts",()=>{
 const stats=studio.probeModeStats([
  {mode:"swap",reliable:true,deck_b_ms:-30},{mode:"swap",reliable:true,deck_b_ms:10},
  {mode:"none",reliable:false,deck_b_ms:null},{mode:"swap",reliable:false,deck_b_ms:null},
  {mode:"blend",reliable:true,deck_b_ms:0},{mode:"unexpected",reliable:true,deck_b_ms:8}
 ]);
 assert.deepEqual({...stats.get("swap")},{total:3,valid:2,median:20});
 assert.equal(stats.get("none").median,null);
 assert.equal(stats.get("blend").median,0);
 assert.equal(stats.get("unknown").total,1);
 assert.equal(stats.get("all").median,9);
});
test("history renders old and new data, retaining context when filtered",()=>{
 const element=()=>({dataset:{},style:{setProperty(k,v){this[k]=v}},children:[],
  setAttribute(k,v){this[k]=v},append(...nodes){this.children.push(...nodes)},
  replaceChildren(){this.children=[]},get childElementCount(){return this.children.length}});
 const els={},$=id=>els[id]??=element();
 const buttons=["all","swap","blend","none","unknown"].map(mode=>{
  const button=element(),span=element();
  button.dataset.mode=mode;button.querySelector=()=>span;
  return button;
 });
 $("probeModes").querySelectorAll=()=>buttons;
 $("probeRows").querySelectorAll=()=>underTestPanels();
 const underTestPanels=()=>$("probeRows").children.flatMap(line=>line.children.filter(c=>c.open));
 const ctx={...studio,$,document:{createElement:element},set:(id,text)=>$(id).textContent=text,showProbe(){}};
 const start=source.indexOf("function probePhase(");
 vm.runInNewContext(source.slice(start,source.indexOf("function probeStateText(",start)),ctx);
 const rows=[{number:1,reliable:true,deck_b_ms:0},{number:2,reliable:false,deck_b_ms:null},
  {number:3,reliable:true,deck_b_ms:-82,mode:"blend",transition:["a".repeat(24),"b".repeat(24),180,0,16]}];
 ctx.renderProbes(rows,true);
 const list=$("probeRows");
 assert.equal(list.childElementCount,3);
 assert.equal(list.children[0].children[1].style["--pos"],"0%");
 assert.equal(list.children[0].children[2].textContent,"Weicher Basswechsel · 16 s");
 assert.equal(list.children[1].children[1].dataset.grade,undefined);
 assert.equal(list.children[2].children[1].style["--pos"],"50%");
 assert.equal(ctx.probeLevels({...rows[1],streamDbfs:[-15,-15,-9]}),null);
 assert.equal(ctx.probeLevels({...rows[0],streamDbfs:[-15,0,1]}),null);
 assert.equal(ctx.probeLevels({...rows[0],streamDbfs:[-15,-11,-15]}).check,false);
 const levels=streamDbfs=>ctx.probeLevels({...rows[0],streamDbfs});
 assert.equal(levels([-16.1,-20.1,-17]).check,false);
 assert.match(levels([-16.5,-20.4,-24.2]).text,/danach 7.7 dB leiser/);
 assert.match(levels([-23,-19,-17]).text,/danach 6.0 dB lauter/);
 assert.match(levels([-16,-22,-17]).text,/Senke/);
 assert.match(levels([-16,-10,-17]).text,/Spitze/);
 assert.match(levels([-16,-21,-19]).text,/Schwankung/);
 $("probeFilter").checked=true;
 ctx.renderProbes([{...rows[0],streamDbfs:[-15,-9,-15]}],true);
 assert.match(list.children[0].children[2].textContent,/Pegel prüfen/);
 ctx.renderProbes(rows,true);
 assert.equal(list.childElementCount,2);
 assert.match($("probeCount").textContent,/Max. Abweichung 82 ms/);
 assert.equal(buttons[1].hidden,true);
 assert.equal(buttons[2].querySelector().textContent,"1 / 1 · 82 ms");
 $("probeModes").dataset.selected="unknown";
 ctx.renderProbes(rows,true);
 assert.equal(list.childElementCount,1);
 assert.equal(buttons[4]["aria-pressed"],"true");
 ctx.renderProbes(rows,true,true);
 assert.equal(buttons[0]["aria-pressed"],"true");
 assert.equal(list.childElementCount,2);
 ctx.renderProbes(rows.slice(0,2),true);
 assert.equal($("probeModes").hidden,true);
 assert.equal($("probeModesHint").hidden,false);
 assert.match($("probeModesHint").textContent,/Datei enthält/);
 ctx.renderProbes([],false);
 assert.equal($("probeModesHint").hidden,true);
 assert.equal(list.childElementCount,0);
 assert.doesNotMatch($("probeCount").textContent,/Abweichung/);
 const beatPhase={bpm:[127,129],measured:[-6,-5,null,-2,-1]};
 const row={number:1,mode:"swap",reliable:true,deck_b_ms:0,beatPhase};
 ctx.renderProbes([row],true);
 assert.equal(list.childElementCount,1);
 const panel=list.children[0].children.at(-1);
 assert.match(panel.children[0].textContent,/max. 6 ms · 4\/5 verwertbar · A 127 · B 129 BPM/);
 assert.equal(panel.children[1].children[2].children[1].textContent,"unklar");
 panel.open=true;
 ctx.renderProbes([row,{number:2,reliable:false,deck_b_ms:null}],true);
 assert.equal(list.children[1].children.at(-1).open,true);
 ctx.renderProbes([row],true,true);
 assert.equal(list.children[0].children.at(-1).open,false);
 assert.equal(ctx.probePhase({...row,mode:"none"}),null);
 assert.equal(ctx.probePhase({...row,beatPhase:{measured:[1,2,3,true,4]}}),null);
 beatPhase.measured=[0,0,0,0,20];
 ctx.renderProbes([row],true);
 assert.equal(list.childElementCount,0);
 beatPhase.measured[4]=-21;
 ctx.renderProbes([row],true);
 assert.equal(list.childElementCount,1);
});
test("history counts unreliable rows but excludes them from the median",()=>{
 const rows=[-24.5,null,3.5,36.5,16.5].map((v,i)=>({number:i+1,reliable:v!=null,deck_b_ms:v}));
 assert.equal(studio.probeSummary(rows).target,null);
 rows[4].target=10;
 const result=studio.probeSummary(rows);
 assert.equal(result.worst,36.5);
 assert.equal(result.valid,4);assert.equal(result.median,10);assert.equal(result.target,10);
 assert.throws(()=>studio.probeSummary(rows.slice(1)));
 assert.throws(()=>studio.probeSummary([{number:1,reliable:true,deck_b_ms:null}]));
});
test("only complete historical mix points can open an audition",()=>{
 const a="a".repeat(24),b="b".repeat(24);
 const points=studio.probePoints({transition:[a,b,180,.05,16]});
 assert.equal(points.start,.05);assert.equal(points.a,a);
 for(const transition of [null,["../",b,180,0,8],[a,b,3,0,8],[a,b,180,-1,8],[a,b,180,0,19]])
  assert.equal(studio.probePoints({transition}),null);
});
const queue = Array.from("abcdef",id=>({id,title:id,ms:200000}));
const mixRows=()=>queue.slice(0,3).map((t,i)=>({...t,bpm:120,key:"8A",marks:{in:2,out:22,fade:i===0?8:4}}));
test("each set source starts once and middle decks overlap at both ends",()=>{
  const rows=mixRows(),slots=studio.djLayout(rows),starts=[];
  assert.equal(slots[2].at+slots[2].duration,studio.djSeconds(rows));
  const gain=()=>({gain:{setValueAtTime(){},linearRampToValueAtTime(){}},connect(){}});
  for(let i=0;i<3;i++){
    const src={connect(){},start(...args){starts.push(args)}};
    studio.djWire({createGain:gain},src,gain(),rows,slots,i,10);
  }
  assert.deepEqual(starts,[[10,2,20],[22,2,20],[38,2,20]]);
});
test("waveform handles respect adjacent fades and source limits",()=>{
  const rows=mixRows();
  assert.equal(studio.djAdjust(rows,0,"dsLeft",-100)[2],16);
  assert.equal(studio.djAdjust(rows,0,"dsLeft",100)[2],1);
  assert.equal(studio.djAdjust(rows,1,"dsRight",-100)[2],14);
  assert.equal(studio.djAdjust(rows,0,"dsRight",300)[2],200);
  assert.equal(studio.djAdjust(rows,0,"dsCue",80)[2],10);
  assert.equal(studio.djAdjust(rows,0,"dsCue",.005)[2],2.005);
});
test("presets retain effects without source cues and recalculate bass timing",()=>{
  const rows=mixRows();
  Object.assign(rows[0].marks,{style:"bass",bassMode:"swap",shift:1});
  const preset=studio.djPreset(studio.djPair(rows[0],rows[1]));
  assert.ok(!("in" in preset||"out" in preset));
  Object.assign(rows[1].marks,studio.djPresetValues({...preset,in:9,out:11}));
  assert.equal(rows[1].marks.in,2);
  assert.equal(rows[1].marks.out,22);
  assert.throws(()=>studio.djPresetValues({...preset,fade:17}),/Überblendung/);
  rows[1].bpm=100;
  const next=studio.djPair(rows[1],rows[2]);
  assert.equal(next.swap.point,4.6);
  assert.equal(next.bassMode,"swap");
  assert.match(studio.djCompatibility(rows[0],rows[1]),/20.0 BPM/);
  assert.match(studio.djCompatibility({},{}),/nicht vergleichbar/);
});
test("marked fixture yields the exact duration used for weekly scheduling",()=>{
  const data=studio.parsePlaylist(fs.readFileSync(path.join(__dirname,"fixtures/set-marked.m3u8"),"utf8"));
  assert.equal(studio.djSeconds(data.rows),362);
  assert.equal(studio.djProblem(data.rows,0),"Titel fehlt");
});
test("M3U8 preserves order, duplicate items, numeric cues and VLC times",()=>{
  const data=studio.parsePlaylist("\uFEFF#EXTM3U\r\n#EXTINF:123,Duo – Nacht\r\n#MUSICX:IN=0.125,OUT=111,FADE=8\r\nC:\\Music\\Song.mp3\r\n#EXTVLCOPT:start-time=3\n#EXTVLCOPT:stop-time=99\nSong.mp3\nSong.mp3");
  assert.equal(data.rows.length,3);
  assert.equal(data.rows[0].label,"Duo – Nacht");
  assert.equal(data.rows[0].marks.in,.125);
  assert.equal(data.rows[1].marks.out,99);
  assert.equal(data.rows[2].marks.out,undefined);
  assert.equal(data.rows[0].stem,"Song");
  assert.equal(JSON.stringify(data).includes("Music\\"),false);
});
test("library lyric cursor follows seeking and ignores a late reply after a switch",async()=>{
 const script=fs.readFileSync(path.join(__dirname,"../dashboard/library.js"),"utf8");
 const nodes={},el=id=>nodes[id]??={replaceChildren(...a){this.items=a}};
 const cell=(_,cls,text)=>({text,setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}});
 const player={currentTime:2};
 let reply;
 const ctx={player,el,cell,AbortSignal,fetch:async url=>({ok:true,json:()=>url.endsWith("a")?
  new Promise(resolve=>reply=resolve):{lines:[[100,"<tag>"],[1300,"two"]]}})};
 vm.runInNewContext(script.slice(script.indexOf(" let lyricRequest="),script.indexOf(" function end()")),ctx);
 const slow=ctx.loadLyrics({id:"a"});
 await new Promise(resolve=>setImmediate(resolve));
 await ctx.loadLyrics({id:"b"});
 reply({text:"stale"});await slow;
 const [a,b]=el("lyricText").items;
 assert.equal(b["aria-current"],"true");
 player.currentTime=.4;player.onseeked();
 assert.equal(a.text,"<tag>");
 assert.equal(a["aria-current"],"true");
 assert.equal(b["aria-current"],undefined);
 assert.equal(el("lyricText").textContent,undefined);
 ctx.clearLyrics();
 assert.equal(player.ontimeupdate,null);
 assert.equal(el("trackLyrics").hidden,true);
});

test("appending from the library preserves the existing DJ draft and is undoable",async()=>{
 const node=()=>({value:"",style:{},options:[],children:[],classList:{toggle(){}},
  setAttribute(){},append(){},replaceChildren(...a){this.children=a},
  getBoundingClientRect:()=>({top:0}),getContext:()=>({clearRect(){}})});
 const nodes={},$=id=>nodes[id]??=node(),tracks=["a","b"].map(id=>({id,title:id,artist:"DJ",ms:60000}));
 const draft="musicx.setDraft.v1",data={[draft]:JSON.stringify({name:"Nacht",id:"",rows:[{id:"a",marks:{in:2,out:55,fade:6}}]})};
 let route;
 let seq=0;
 const ctx={...studio,$,qNode:(_,textContent)=>({...node(),textContent}),qButton:()=>({...node(),append(el){this.children.push(el)}}),
  crypto:{randomUUID:()=>String(++seq)},clockText:String,set(){},audition:null,
  window:{addEventListener:(_,cb)=>route=cb},location:{hash:"#library"},structuredClone,AbortSignal,
  ResizeObserver:class{observe(){}},fetch:async()=>({ok:true,json:async()=>({tracks})}),
  localStorage:{getItem:k=>data[k]??null,setItem:(k,v)=>data[k]=v}};
 const start=source.lastIndexOf("(()=>{",source.indexOf('const storage="musicx.sets.v1"'));
 vm.runInNewContext(source.slice(start,source.indexOf("// Weekly rules",start)),ctx);
 let accepted=0;
 ctx.window.appendLibraryTracks(["b"],()=>accepted++);
 await route();
 assert.equal(accepted,1);
 const rows=()=>JSON.parse(data[draft]).rows;
 assert.deepEqual(rows().map(t=>t.id),["a","b"]);
 assert.equal(rows()[0].marks.fade,6);
 const second=()=>$("dsRows").children[1].children[0].textContent;
 assert.match(second(),/^ab 47 ·/);
 $("dsIn").onfocus();
 $("dsIn").valueAsNumber=61;$("dsIn").oninput();
 assert.doesNotMatch(second(),/^ab /);
 $("dsUndo").onclick();
 assert.match(second(),/^ab 47 ·/);
 assert.equal($("dsSave").onclick(),true);
 $("dsCopy").onclick();
 assert.equal(JSON.parse(data[draft]).id,"");
 assert.equal(JSON.parse(data[draft]).name,"Nacht – Kopie");
 assert.equal($("dsSave").onclick(),true);
 const sets=()=>JSON.parse(data["musicx.sets.v1"]);
 assert.deepEqual(sets().map(s=>s.id),["1","2"]);
 assert.deepEqual(sets()[0].rows,sets()[1].rows);
 $("dsUndo").onclick();
 assert.equal(JSON.parse(data[draft]).id,"1");
 $("dsCopy").onclick();
 assert.equal(JSON.parse(data[draft]).name,"Nacht – Kopie 2");
 $("dsUndo").onclick();
 $("dsUndo").onclick();
 assert.deepEqual(rows().map(t=>t.id),["a"]);
 assert.equal(JSON.parse(data[draft]).name,"Nacht");
 ctx.window.appendLibraryTracks(Array(500).fill("a"),()=>accepted++);
 await route();
 assert.equal(accepted,1);
 assert.equal(rows().length,1);
});

test("MusiCX M3U8 roundtrip preserves duplicate titles, order, precise times and bass",()=>{
 const a={id:"a".repeat(24),ms:123456,title:"Zürich, 夜",artist:"Bär",path:"private/path",
  marks:{in:.123,out:114.567,fade:7.375,style:"bass",bassMode:"swap",shift:-1,dbA:-24,dbB:-18}};
 const b={...a,id:"b".repeat(24),marks:{}};
 const raw=studio.djExport([a,b,a]),index=studio.djIndex([a,b]);
 assert.match(raw,/Zürich, 夜/);
 assert.ok(!raw.includes("private"));
 const {rows,ignored}=studio.parsePlaylist(raw);
 assert.equal(ignored,0);
 assert.deepEqual(Array.from(rows,r=>studio.djMatch(r,index).id),[a.id,b.id,a.id]);
 assert.deepEqual({...rows[0].marks},a.marks);
 assert.equal(studio.djSeconds(rows.map(t=>({...t,ms:a.ms}))),studio.djSeconds([a,b,a]));
 assert.throws(()=>studio.djExport([{...a,ms:null}]));
 assert.throws(()=>studio.parsePlaylist(raw.replace('"shift":-1','"shift":999')));
 assert.equal(studio.parsePlaylist(studio.djExport([{...a,title:"X\n#MUSICX:IN=12"}])).rows.length,1);
});
test("ambiguous titles and missing entries need manual matching",()=>{
  const songs=[{artist:"Duo",title:"Nacht",id:"a"},{artist:"Trio",title:"Nacht",id:"b"}];
  const index=studio.djIndex(songs);
  const {rows}=studio.parsePlaylist("Duo_-_Nacht.mp3\nNacht.mp3\nFehlt.mp3\nb.mp3");
  assert.equal(studio.djMatch(rows[0],index),songs[0]);
  assert.equal(studio.djMatch(rows[1],index),null);
  assert.equal(studio.djMatch(rows[2],index),undefined);
  assert.equal(studio.djMatch(rows[3],index),songs[1]);
  assert.equal(studio.djMatch({label:"Anderer Interpret - Nacht",stem:"b"},index),undefined);
});
test("playlist rejects URLs, traversal, unsupported media and invalid marks",()=>{
  for(const input of ["https://example.org/file.mp3","//host/file.mp3","file:///test.mp3","../a.mp3","x\\..\\a.mp3","x.mp4","#EXT-X-STREAM-INF:1\nx.mp3","#MUSICX:IN=-2\nx.mp3","#MUSICX:FADE=18\nx.mp3","#MUSICX:IN=4,OUT=2\nx.mp3","#MUSICX:OUT=8"])
    assert.throws(()=>studio.parsePlaylist(input));
});
test("effective set duration subtracts each overlap once and validates both decks",()=>{
  const songs=queue.slice(0,2).map(t=>({...t,marks:{in:2,out:180,fade:8}}));
  assert.equal(studio.djSeconds(songs),348);
  assert.equal(studio.djSeconds(queue.slice(0,2)),396);
  assert.equal(studio.djProblem(songs,0),"");
  songs[1].marks.out=9;assert.ok(studio.djProblem(songs,1));
  songs[0].marks.out=201;assert.ok(studio.djProblem(songs,0));
});
const sunday={id:"a",name:"Night",mode:"club",start:1380,end:60,days:[6],setName:"",songs:[]};
test("Sunday overnight overlaps Monday but touching boundaries and self edits are allowed",()=>{
  const monday={...sunday,id:"b",start:30,end:120,days:[0,2]};
  assert.equal(studio.weekConflict([sunday],monday).minute,30);
  assert.equal(studio.weekConflict([monday],sunday).day,0);
  assert.equal(studio.weekConflict([sunday],{...monday,start:60}),null);
  assert.equal(studio.weekConflict([sunday],sunday),null);
  assert.equal(studio.weekParts({...sunday,end:0}).length,1);
});
test("relay planning saves, edits and reloads both forms with measured audio",async()=>{
 const catalog=[{name:"Studio",url:"https://news.radio.example/live",until:"2099-12-31"}];
 const tracks=["a","b"].map(c=>({id:c.repeat(24),title:`<Titel & ${c}>`,ms:4000}));
 let raw=null,serial=0,silent=true;
 const node=()=>({value:"",dataset:{},style:{},classList:{toggle(){},add(){}},
  append(){},add(){},replaceChildren(){},setAttribute(){},scrollIntoView(){},focus(){}});
 function mount(){
  const nodes={},buttons={},$=id=>nodes[id]??=node();
  $("weekForm").hidden=true;
  const audio=[],summaries=[];
  const ctx={$,audio,summaries,document:{createElement(tag){assert.equal(tag,"audio");const el=node();audio.push(el);return el}},
   qNode(tag,text){if(tag==="summary")summaries.push(text);return node()},qButton:(label,title,click)=>{buttons[title]=click;return node()},
   window:{addEventListener:(_,fn)=>ctx.route=fn},location:{hash:"#plan"},buttons,
   localStorage:{getItem:()=>raw,setItem:(_,data)=>raw=data},weeklySet:null,audition:null,
   crypto:{randomUUID:()=>String(++serial)},set(){},Option:class{},AbortSignal,
   OfflineAudioContext:class{async decodeAudioData(){return {duration:5,getChannelData:()=>[silent?0:.1]}}},
   fetch:async path=>{
    assert.match(path,/^\/api\/(relay-sources|library|audio\/[ab]{24})$/);
    return {ok:true,json:async()=>path.endsWith("library")?{tracks}:catalog,
     headers:{get:()=>42},arrayBuffer:async()=>new ArrayBuffer(42)};
   }};
  const start=source.indexOf("function weekParts(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n})();",source.indexOf(" routeWeek();",start))+6),ctx);
  return ctx;
 }
 const tick=()=>new Promise(resolve=>setImmediate(resolve));
 for(const daily of [true,false]){
  let ctx=mount(),$=ctx.$;
  if(daily)$("dayRelay").onclick();else ctx.location.hash="#week";
  ctx.route();
  if(!daily)$("weekRelay").onclick();
  await tick();
  const name=daily?"Einmal":"Serie";
  $("weekName").value=name;
  $("weekStart").value=daily?"10:00":"11:00";
  $("weekEnd").value=daily?"10:05":"11:05";
  $("relayUrl").value=catalog[0].url;
  $("relayIntro").value=tracks[0].id;
  $("weekForm").oninput();
  assert.ok($("weekSave").disabled);
  $("relayOutro").value=tracks[1].id;
  const submit=()=>$("weekForm").onsubmit({preventDefault(){}});
  if(daily){await submit();assert.equal(raw,null);assert.match($("weekCheck").textContent,/stumm/);silent=false}
  await submit();
  assert.ok($("weekForm").hidden,$("weekCheck").textContent);
  ctx=mount();$=ctx.$;ctx.location.hash="#week";ctx.route();
  assert.deepEqual(ctx.audio.slice(0,2).map(a=>a.ariaLabel),["Ansage vorhören","Rückkehr vorhören"]);
  assert.deepEqual(ctx.audio.slice(0,2).map(a=>a.src),tracks.map(t=>"/api/audio/"+t.id));
  assert.equal(ctx.summaries[0],"Ansage vorhören · <Titel & a>");
  ctx.buttons["Bearbeiten · "+name]();await tick();
  assert.equal($("relayRepeat").value,daily?"once":"weekly");
  assert.equal($("relayUrl").value,catalog[0].url);
  assert.equal($("relayOutro").value,tracks[1].id);
  $("weekName").value=name+" neu";
  await submit();
  const next=mount();next.location.hash="#week";next.route();
  assert.ok(next.buttons["Bearbeiten · "+name+" neu"]);
 }
 assert.deepEqual(JSON.parse(raw).map(r=>[!!r.date,r.intro.ms,r.outro.ms]),[[true,5000,5000],[false,5000,5000]]);
});

test("relay planning preserves single dates, approval and both local jingles",()=>{
 const clip={id:"a".repeat(24),title:"Start",ms:5000};
 const event={id:"e",name:"Nachrichten",mode:"relay",source:"Studio",url:"https://news.radio.example/live",
  until:"2027-02-01",date:"2027-01-04",days:[0],start:720,end:725,intro:clip,outro:{...clip,id:"b".repeat(24)},songs:[],setName:""};
 const stored=JSON.parse(JSON.stringify(event));
 assert.ok(studio.weekValid(stored));
 for(const update of [{intro:null},{intro:{...clip,id:[clip.id]}},{intro:{...clip,id:"../other"}},{outro:clip},{days:[2]},{date:"2027-02-31"},{until:""},{url:"https://a@news.radio.example/"}])
  assert.ok(!studio.weekValid({...stored,...update}));
 const day=Date.parse(event.date);
 const span=studio.relayWindow(stored,day);
 assert.equal(new Date(span.from).toISOString(),"2027-01-04T10:59:55.000Z");
 assert.equal(span.to-span.from,310000);
 assert.throws(()=>studio.relayWindow(stored,Date.parse("2027-02-08")),/Freigabe/);
 assert.throws(()=>studio.relayWindow({...event,start:150,end:190},Date.parse("2026-03-29")),/Zeitumstellung/);
 assert.equal(new Date(studio.relayWindow({...event,start:150,end:190},Date.parse("2026-10-25")).start).toISOString(),"2026-10-25T00:30:00.000Z");
 const other={id:"b",name:"Set",days:[0],start:725,end:800};
 for(const date of [event.date,""]){
  const item={...event,date};
  assert.ok(studio.weekConflict([other],item));
  assert.ok(studio.weekConflict([item],other));
  assert.equal(studio.weekConflict([{...other,start:726}],item),null);
  assert.ok(studio.weekConflict([{...other,start:600,end:720}],item));
  assert.ok(studio.weekConflict([{...other,days:[6],start:1380,end:0}],{...item,start:0,end:5}));
  assert.ok(studio.weekConflict([{...other,days:[1],start:0,end:60}],{...item,start:1435,end:0}));
 }
 assert.equal(studio.weekConflict([{...event,id:"f",date:"2027-01-11"}],event),null);
});

test("weekly series validate times, start days, profiles and set names",()=>{
  assert.ok(studio.weekValid(sunday));
  for(const change of [{start:60},{days:[]},{days:[7]},{mode:"other"},{mode:"set"},{end:1440}])
    assert.ok(!studio.weekValid({...sunday,...change}));
  assert.ok(studio.weekValid({...sunday,mode:"set",setName:"Test",songs:queue}));
  assert.equal(studio.weekClock(studio.weekMinutes("09:05")),"09:05");
});
test("Swiss daylight saving skips missing times and chooses the first repeated hour",()=>{
  const spring=Date.UTC(2027,2,28),fall=Date.UTC(2027,9,31);
  assert.equal(studio.weekDuration(spring,0,0).minutes,1380);
  assert.ok(studio.weekDuration(spring,150,180).missing);
  assert.ok(studio.weekDuration(spring-86400000,1380,150).missing);
  assert.equal(studio.weekDuration(spring,60,240).minutes,120);
  assert.equal(studio.weekDuration(fall,0,0).minutes,1500);
  assert.equal(studio.weekDuration(fall,150,210).minutes,120);
  assert.equal(studio.weekInstant(fall,150)[0],Date.UTC(2027,9,31,0,30));
});
test("Zurich week starts on local Monday across year boundary",()=>{
  assert.equal(studio.weekMonday(studio.zurichDay(Date.UTC(2027,0,3,23,15))),Date.UTC(2027,0,4));
  assert.equal(studio.weekMonday(Date.UTC(2027,0,1)),Date.UTC(2026,11,28));
});
test("alternate lanes overlap by the outgoing fade at every zoom",()=>{
  const times=studio.queueTimes(queue,{end:185,fade:8.0679,start:.1});
  for(const minutes of [2,15,30,60]){
    const boxes=studio.axisLayout(times,minutes,900);
    for(let i=1;i<boxes.length;i++){
      const prev=boxes[i-1],curr=boxes[i];
      assert.notEqual(prev.lane,curr.lane);
      assert.equal(prev.fade,curr.incoming);
      assert.ok(Math.abs(prev.left+prev.width-curr.left-curr.incoming)<1e-8);
    }
    assert.equal(boxes.at(-1).fade,0);
    assert.equal(boxes[0].incoming,0);
  }
});

test("Zurich midnight shows the new date and unsynced times stay relative",()=>{
  studio.time=d=>d.toLocaleTimeString("de-CH",{timeZone:"Europe/Zurich",hour12:false});
  studio.clockText=()=> "01:00";
  const start=Date.parse("2026-12-31T22:59:30Z");
  assert.equal(studio.axisLabel(null,60),"+01:00");
  assert.equal(studio.axisLabel(start,0),"23:59:30");
  assert.match(studio.axisLabel(start,60),/^01\.01\.? 00:00:30$/);
});
test("studio drafts protect the live track and three announced slots",()=>{
  for(let i=0;i<4;i++){
    assert.equal(studio.queueChange(queue,i,5),queue);
    assert.equal(studio.queueChange(queue,4,i),queue);
    assert.equal(studio.queueChange(queue,i,queue.length),queue);
  }
  const moved=studio.queueChange(queue,5,4);
  assert.equal(moved.map(t=>t.id).join(""),"abcdfe");
  assert.equal(studio.queueChange(moved,4,6).length,5);
  assert.equal(studio.queueChange(queue,4,4,queue[3]),queue);
  assert.equal(studio.queueChange(queue,4,4,{id:"11",ms:180000})[4].id,"11");
  assert.equal(queue[4].id,"e");
});

test("queue times account for the first cue, overlap and last track",()=>{
  const t=studio.queueTimes(queue.slice(0,3),{end:190,fade:8,start:2});
  assert.equal(t[1].at,182);
  assert.equal(t[2].at,376);
  assert.equal(t[2].until,576);
});

test("draft refresh adopts newly protected tracks without duplicates",()=>{
  const saved={base:queue.map(t=>t.id),items:[queue[5],queue[4]]};
  const next=queue.slice(1).concat({id:"10",ms:200000,title:"new"});
  assert.equal(studio.queueRestore(next,saved).map(t=>t.id).join(""),"bcdef10");
  assert.equal(studio.queueRestore(queue,{...saved,items:[queue[4]]}).length,5);
  assert.equal(studio.queueRestore(queue,{items:[null]}),queue);
});

test("bass swap snaps to deck A and stays inside the fade",()=>{
  const s={end:100,fade:8,grid:[{first:.05,bpm:120}],shift:1};
  assert.ok(Math.abs(studio.bassTiming(s).point-4.55)<1e-8);
  assert.ok(studio.bassTiming({...s,shift:-100}).point>0);
  assert.ok(studio.bassTiming({...s,shift:100}).point<8);
  assert.equal(studio.bassTiming({...s,grid:[],tracks:[{}]}).point,4);
});

test("bass envelopes keep the incoming and outgoing controls independent",()=>{
  const s={fade:8,swap:{beat:.5,point:4},dbA:-12,dbB:-30};
  for(const [mode,a,b,width] of [["none",0,0,8],["in",0,-24,8],["out",-24,0,8],
   ["cross",-24,-24,8],["swap",-24,-24,.012],["blend",-24,-24,.5],["manual",-12,-30,8]]){
    s.bassMode=mode;
    const left=studio.bassEnvelope(s,0),right=studio.bassEnvelope(s,1);
    assert.equal(left[1][1],a);assert.equal(right[0][1],b);
    assert.equal(left[0][1],0);assert.equal(right[1][1],0);
    assert.ok(Math.abs(left[1][0]-left[0][0]-width)<1e-7);
  }
  assert.notEqual(studio.voteKey(s),studio.voteKey({...s,dbA:-8}));
  assert.ok(Math.abs(studio.levelAt(1,.5,true)**2-.5)<1e-8);
});

test("sync bass swap and blend follow A's drifting bars with faster and slower B",()=>{
 for(const bpm of [116,124]){
  const s=syncScene(bpm);
  s.grid[1]={bpm,first:.2};
  s.start=.2;
  for(let k=0;k<=16;k++){
   s.waves[0].kicks[33404+k*100+Math.min(k,10)]=1;
   s.waves[1].kicks[Math.round((.2+k*60/bpm)*200)]=1;
  }
  const plan=sync.syncPlan(s);
  assert.equal(plan.local,true);
  assert.ok(Math.abs(plan.barTimes[2]-4)>.01);
  for(const shift of [-1,0,1]){
   const swap=studio.bassTiming({...s,...plan,shift});
   // The initial median is 10 ms. Relative bar anchors are 2.010, 4.030 and 6.040.
   assert.ok(Math.abs(swap.point-[3.525,4.03,4.5325][shift+1])<1e-6);
   assert.ok(Math.abs(plan.warp.at(swap.point)-(8+shift)*60/bpm)<.015);
   for(const bassMode of ["swap","blend"]){
    const mix={...s,...plan,bassMode,swap};
    const [a,b]=[0,1].map(i=>studio.bassEnvelope(mix,i));
    assert.deepEqual(a.map(x=>x[0]),b.map(x=>x[0]));
    assert.ok(Math.abs((a[0][0]+a[1][0])/2-swap.point)<1e-7);
    assert.equal(a[1][1],-24);assert.equal(b[1][1],0);
   }
  }
 }
});
test("preview sends both bass ramps to the same beat and chains filters and echoes",()=>{
  const events=[];
  const parameter=()=>({
    setValueAtTime(v,t){events.push([v,t])},
    linearRampToValueAtTime(v,t){events.push([v,t])},
    exponentialRampToValueAtTime(v,t){assert.ok(v>0)}
  });
  const node=()=>({gain:parameter(),frequency:parameter(),Q:{},delayTime:{},links:[],
    connect(n){this.links.push(n)}});
  const ctx={sampleRate:48000,createGain:node,createBiquadFilter:node,createDelay:node};
  const s={fade:8,swap:{point:4,beat:.5},bassMode:"swap"};
  for(const style of ["bass","fade","up","down","echo"])for(const i of [0,1]){
    const src=node(),output=node();
    events.length=0;
    studio.wirePreview(ctx,src,output,{...s,style},i,10);
    const eq=src.links[0];
    assert.equal(eq.type,"lowshelf");
    assert.deepEqual(events.slice(0,2),[[i?-24:0,13.994],[i?0:-24,14.006]]);
    if(!i&&style==="echo")assert.equal(eq.links.length,3);
    if(!i&&style==="up")assert.equal(eq.links[0].type,"highpass");
    if(!i&&style==="down")assert.equal(eq.links[0].type,"lowpass");
  }
});

test("blend diagnostics distinguish tempo, structure and missing evidence",()=>{
  const p={beats:8,fade:4,drift:34};
  assert.match(studio.lengthReason(p),/105 ms/);
  assert.match(studio.lengthReason({...p,drift:0}),/laut Plan/);
  assert.match(studio.lengthReason({...p,drift:0},{analysis:{seconds:180,outro:179},nextAnalysis:{seconds:200,intro:2}}),/zu kurz/);
  assert.equal(studio.lengthReason(null,{reason:"Break"}),"Break");
});

test("only an ordered pair with matching plan times identifies the transition",()=>{
  const s={tracks:[{id:"a"},{id:"b"}],plan:{end:99,start:1,fade:4},fade:3};
  assert.equal(studio.matchProbe({},s),"Ohne Paarzuordnung");
  assert.equal(studio.matchProbe({transition:["a","b",99,1,4]},s),"Passend zum Auto-DJ-Plan");
  assert.equal(studio.matchProbe({transition:["a","b",99,1,3]},s),"Gleiches Paar · andere Mixpunkte");
  assert.equal(studio.matchProbe({transition:["b","a",99,1,4]},s),"Anderes Titelpaar");
  assert.match(studio.harmony("12A","1A"),/kompatibel/);
  assert.match(studio.harmony("2A","2B"),/kompatibel/);
  assert.match(studio.harmony("2A","6B"),/gegenhören/);
  assert.equal(studio.gradeFor(null),"");
});

test("timing bands use absolute offsets and ignore unreliable readings",()=>{
  for(const [ms,grade] of [[-20,"good"],[26.5,"check"],[40,"check"],[-59.5,"poor"]]){
    assert.equal(studio.probeReading({number:1,reliable:true,deck_b_ms:ms}).grade,grade);
  }
  assert.equal(studio.probeReading({number:2,reliable:false,deck_b_ms:0}).grade,"");
  assert.throws(()=>studio.probeReading({}));
});

test("manual fade starts by the named outro or a matching analysis",()=>{
  const a={ms:354429}, b={ms:302106}, analysis={seconds:354.4,outro:332};
  const bounds=studio.mixBounds(a,b,analysis);
  const draft=studio.defaultDraft({end:354.429,fade:4,start:.005},bounds);
  assert.equal(draft.out,332);
  assert.equal(draft.start,.005);
  assert.equal(studio.mixError(draft,bounds),"");
  assert.match(studio.mixError({...draft,out:332.001},bounds),/Outro/);
  assert.equal(studio.mixBounds({...a,outro_ms:330000},b,analysis).limit,330);
  assert.equal(studio.mixBounds(a,b,{...analysis,seconds:350}).limit,null);
});

test("manual preview reserves both handles and validates fade lengths",()=>{
  const bounds=studio.mixBounds({ms:20000},{ms:20000});
  const draft={out:4,fade:16,start:0};
  assert.equal(studio.mixError(draft,bounds),"");
  for(const change of [{out:3.999},{out:4.001},{start:-.005},{start:.005},{fade:0},{fade:17},{fade:NaN}]){
    assert.ok(studio.mixError({...draft,...change},bounds));
  }
  const rounded=studio.defaultDraft({end:20,start:0,fade:8.0679},bounds);
  assert.equal(rounded.fade,8.068);
  assert.equal(studio.mixError(rounded,bounds),"");
});

test("local drafts belong to an ordered pair and track lengths",()=>{
  const a={id:1,ms:22000}, b={id:2,ms:25000};
  assert.notEqual(studio.mixKey(a,b),studio.mixKey(b,a));
  assert.notEqual(studio.mixKey(a,b),studio.mixKey(a,{...b,ms:25001}));
});

const tick=()=>new Promise(resolve=>setImmediate(resolve));
function liveHarness(hash,command){
 const nodes={},events={},plays=[];
 const $=id=>nodes[id]??={paused:true,pause(){this.paused=true},setAttribute(k,v){this[k]=v},classList:{toggle(){}}};
 const addEventListener=(event,fn)=>{events[event]=fn};
 const ctx={$,events,plays,live:true,active:false,audio:null,audition:null,location:{hash},
  document:{hidden:false,body:{classList:{add(){},remove(){}}},addEventListener},
  window:{addEventListener},crypto:require("node:crypto"),icon:()=>"",setInterval(){},
  Audio:class{
   pause(){} removeAttribute(){} load(){}
   async play(){
    plays.push(this);
    if(ctx.blocked)throw Object.assign(Error(),{name:"NotAllowedError"});
   }
  }};
 vm.runInNewContext(source.slice(source.indexOf("function miniControl("),source.indexOf("function set(id,")),ctx);
 ctx.playbackCommand=command|| (async action=>action==="watch"?new Promise(()=>{}):true);
 return ctx;
}
test("dashboard and studio auto-start once at half volume and preserve a running stream",async()=>{
 for(const hash of ["","#dashboard","#studio"]){
  const ctx=liveHarness(hash);
  ctx.live=false;ctx.autoLive();assert.equal(ctx.plays.length,0);
  ctx.live=true;ctx.autoLive();ctx.autoLive();await tick();
  assert.equal(ctx.plays.length,1);
  assert.equal(ctx.audio.volume,.5);
  assert.equal(ctx.audio.src,"/musicx.mp3");
  ctx.audio.volume=.22;
  ctx.location.hash=hash==="#studio"?"#dashboard":"#studio";
  ctx.events.hashchange();assert.equal(ctx.audio.volume,.22);
  ctx.$("play").onclick();ctx.autoLive();ctx.events.visibilitychange();
  assert.equal(ctx.active,false);assert.equal(ctx.plays.length,1);
  ctx.location.hash="#queue";ctx.events.hashchange();assert.equal(ctx.plays.length,1);
  ctx.location.hash="#studio";ctx.events.hashchange();await tick();assert.equal(ctx.plays.length,2);
 }
});
test("automatic monitor waits for visibility and leaves local auditions alone",async()=>{
 const ctx=liveHarness("#studio");
 ctx.document.hidden=true;ctx.autoLive();assert.equal(ctx.plays.length,0);
 ctx.document.hidden=false;ctx.events.visibilitychange();await tick();assert.equal(ctx.plays.length,1);
 for(const mode of ["mix","track","other"]){
  const c=liveHarness(mode==="other"?"#system":"#dashboard");
  if(mode==="mix")c.audition={};
  if(mode==="track")c.$("trackaudio").paused=false;
  c.autoLive();await tick();assert.equal(c.plays.length,0);
 }
});
test("blocked autoplay shows a hint and waits for explicit play",async()=>{
 const ctx=liveHarness("#studio");
 ctx.blocked=true;ctx.autoLive();
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(ctx.active,false);
 assert.match(ctx.$("miniArtist").textContent,/Play/);
 ctx.autoLive();assert.equal(ctx.plays.length,1);
 ctx.blocked=false;ctx.$("play").onclick();await tick();
 assert.equal(ctx.active,true);assert.equal(ctx.plays.length,2);
});
test("live monitor shows immediate progress and ignores a cancelled grant",async()=>{
 let grant;
 const ctx=liveHarness("#studio",async action=>action==="take"?new Promise(resolve=>{grant=resolve}):false);
 ctx.$("play").onclick();
 assert.equal(ctx.$("miniPlay")["aria-busy"],"true");
 assert.match(ctx.$("play").innerHTML,/Lädt/);
 ctx.$("play").onclick();
 grant(true);await tick();
 assert.equal(ctx.plays.length,0);
 assert.equal(ctx.$("miniPlay")["aria-busy"],"false");
});
test("buffering indicators follow audio events and ignore a stopped player",async()=>{
 const ctx=liveHarness("#studio");
 ctx.requestLive(false,"/musicx-test.mp3");
 await tick();
 const player=ctx.audio;
 player.onwaiting();
 for(const id of ["play","miniPlay","channelTest"])assert.equal(ctx.$(id)["aria-busy"],"true");
 assert.equal(ctx.$("channelMain")["aria-busy"],"false");
 player.onplaying();
 assert.equal(ctx.$("play")["aria-busy"],"false");
 player.onwaiting();player.onerror();player.onwaiting();
 assert.equal(ctx.$("miniPlay")["aria-busy"],"false");
 assert.equal(ctx.active,false);
});
test("mix previews show loading until playback starts",()=>{
 const ctx=liveHarness("#studio"),run={},button=ctx.$("pilotListen");
 ctx.previewLoading(run,button);
 assert.equal(button["aria-busy"],"true");
 ctx.previewReady(run);
 assert.equal(button["aria-busy"],"false");
 assert.equal(button.textContent,"Stopp");
});
test("preferred channel follows availability on startup",async()=>{
 for(const available of [true,false]){
  const ctx=liveHarness("#dashboard");
  ctx.$("preferTest").checked=true;
  vm.runInNewContext("testAvailable="+available,ctx);
  ctx.autoLive();await tick();
  if(available)assert.match(ctx.audio.src,/^\/musicx-test\.mp3\?listen=[a-f0-9-]{36}$/);
  else assert.equal(ctx.audio.src,"/musicx.mp3");
  ctx.stop();
 }
});
test("two independent browsers only transfer playback after explicit Play",async()=>{
 let owner,wake;
 const command=async(action,token)=>{
  if(action==="watch")return new Promise(resolve=>{wake=resolve});
  if(action==="release"){if(owner===token)owner=null;return false}
  if(owner&&action==="take"){wake(false);await tick()}
  if(owner)return false;
  owner=token;return true;
 };
 const a=liveHarness("#studio",command),b=liveHarness("#dashboard",command);
 a.autoLive();b.autoLive();await tick();
 assert.equal(a.plays.length,1);assert.equal(b.plays.length,0);
 assert.match(b.$("miniArtist").textContent,/Übernehmen/);
 b.$("play").onclick();await tick();await tick();
 assert.equal(a.active,false);assert.equal(b.active,true);
 b.events.pagehide();await tick();assert.equal(owner,null);
});
test("new auditions reset both monitor sliders and output while manual changes still work",()=>{
 const controls={volume:{value:96},dsVolume:{},mute:{}};
 const ctx={$:id=>controls[id],icon:()=>"",audio:{},audition:{output:{gain:{}}}};
 vm.runInNewContext(source.slice(source.indexOf("let previous="),source.indexOf('$("volume").oninput')),ctx);
 for(const before of [0,12,90]){
  controls.volume.value=before;ctx.volume();
  assert.equal(ctx.audio.volume,before/100);
  ctx.startVolume();
  assert.equal(controls.volume.value,50);
  assert.equal(controls.dsVolume.value,50);
  assert.equal(ctx.audio.volume,.5);
  assert.equal(ctx.audition.output.gain.value,.5);
 }
});
test("stereo meter uses source samples independently of monitor volume",()=>{
  const channels=[new Float32Array(44100).fill(.5),new Float32Array(44100).fill(.25)];
  const pcm={length:44100,sampleRate:44100,numberOfChannels:2,getChannelData:i=>channels[i]};
  const rows=studio.peaks(pcm);
  assert.equal(rows.length,10);
  assert.equal(Math.round(rows[0][0]),-6);
  assert.equal(Math.round(rows[0][1]),-12);
  channels[0].fill(0);
  pcm.numberOfChannels=1;
  assert.ok(studio.peaks(pcm).every(pair=>pair.every(db=>db < -60)));
});

test("zoom preserves the shared midpoint for adaptive and standard fades",()=>{
  for(const fade of [4,8.0679,16]){
    const full=studio.timeline(fade,false),zoom=studio.timeline(fade,true);
    assert.equal(full.fraction(fade/2),.5);
    assert.equal(zoom.fraction(fade/2),.5);
    assert.ok(zoom.fraction(0)<full.fraction(0));
    assert.ok(zoom.fraction(fade)>full.fraction(fade));
  }
});

test("inspector preview uses speaker time even when live metadata changes during loading",()=>{
 const run={view:{},lead:8,ctx:{currentTime:13.5,state:"running",getOutputTimestamp:()=>({contextTime:13.21,performanceTime:990})}};
 assert.equal(studio.previewTime(run,1000),null);
 assert.equal(studio.keepInspector({custom:true},run,null,2000,false),true);
 run.started=5;
 assert.ok(Math.abs(studio.previewTime(run,1000)-.22)<1e-8);
 run.ctx={currentTime:13.5,baseLatency:.1,outputLatency:.2};
 assert.ok(Math.abs(studio.previewTime(run,1000)-.2)<1e-8);
});
test("a 16 second live mix keeps both decks through metadata change and eight seconds of tail",()=>{
 const scene={end:198,fade:16,clock:{origin:10000}};
 assert.equal(studio.keepInspector(scene,null,null,183000,false),false);
 assert.equal(studio.keepInspector(scene,null,null,184000,false),true);
 assert.equal(studio.liveTime(scene,null,200000),8);
 scene.clock.origin=200000;
 assert.equal(studio.liveTime(scene,null,208000),16);
 assert.equal(studio.keepInspector(scene,null,null,215999,false),true);
 assert.equal(studio.keepInspector(scene,null,null,216000,false),false);
 assert.equal(studio.keepInspector(scene,null,null,209499,true),true);
 assert.equal(studio.keepInspector(scene,null,null,209500,true),false);
});
test("live listener follows buffered playback and pauses with the media clock",()=>{
 const s={end:198,fade:16,clock:{origin:10000}};
 const audio={readyState:4,currentTime:20,buffered:{length:1,start:()=>0,end:()=>23}};
 assert.equal(studio.liveTime(s,audio,200000),5);
 assert.equal(studio.liveTime(s,audio,203000),5);
 audio.currentTime=23;
 assert.equal(studio.liveTime(s,audio,206000),8);
});
test("pinned pair survives preview end, keeps beat edits and releases to latest metadata",()=>{
 const nodes={inspector:{},pinMix:{},needle:{style:{}},mixClock:{}};
 const pair={pending:true,barShift:2,end:198,fade:16,clock:{origin:10000},waves:[]};
 const ctx={...studio,scene:pair,audition:null,audio:null,closeUp:false,location:{hash:"#studio"},
  Date:{now:()=>200000},$:id=>nodes[id],syncQueue(){},studioData:null,set(){},stopMix(){}};
 for(const name of ["inspect","drawNeedle"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 vm.runInNewContext(source.slice(source.indexOf('$("pinMix").onclick'),source.indexOf("function beginComparison")),ctx);
 nodes.pinMix.onclick();
 const next={live:true,current:{id:"b",ms:200000},queue:[{id:"c",ms:100000}]};
 ctx.inspect(next,true);
 ctx.drawNeedle();
 assert.equal(nodes.needle.hidden,true);
 assert.equal(ctx.scene.barShift,2);
 assert.equal(pair.pending,false);
 let released;
 ctx.inspect=(data,force)=>{released=[data,force]};
 nodes.pinMix.onclick();
 assert.deepEqual(released,[next,true]);
 assert.equal(pair.pinned,false);
});
test("switching audition mode starts the other version, same button stops",()=>{
 const ctx={scene:{},set(){},stopMix(){ctx.audition=null}};
 const start=source.indexOf("function beginComparison(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 for(const [from,to,play] of [[4,4,false],[4,8,true],[8,false,true],[0,4,true]]){
  ctx.audition={view:{entryBars:from,replay:true}};
  assert.equal(ctx.beginComparison(to),play);
  assert.equal(ctx.audition,null);
 }
 for(const sync of [false,true]){
  for(const switchMode of [false,true]){
   ctx.audition={view:{warp:sync?{}:null}};
   assert.equal(ctx.beginComparison(switchMode?!sync:sync),switchMode);
   assert.equal(ctx.audition,null);
  }
 }
});
test("metadata switches in the middle, but Inspector retains A until the frame ends",()=>{
 const nodes={inspector:{},needle:{style:{}},mixClock:{textContent:""}};
 const pair={end:198,fade:16,tracks:[{id:"a"},{id:"b"}],clock:{origin:10000},waves:[]};
 let now=200000;
 const ctx={...studio,scene:pair,audition:null,audio:null,closeUp:false,location:{hash:"#studio"},
  Date:{now:()=>now},$:id=>nodes[id],syncQueue(){},studioData:null};
 for(const name of ["inspect","drawNeedle"]){
  const start=source.indexOf("function "+name+"(");
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 }
 const next={live:true,current:{id:"b",ms:200000},queue:[{id:"c",ms:100000}]};
 ctx.inspect(next);
 assert.equal(ctx.scene,pair);
 assert.equal(pair.pending,true);
 let released=null;
 ctx.inspect=data=>{released=data};
 now=215999;ctx.drawNeedle();
 assert.equal(nodes.needle.hidden,false);
 assert.equal(released,null);
 now=216001;ctx.drawNeedle();
 assert.equal(released,next);
});
test("inspector audio and waveform use identical margins including the sync return",()=>{
 for(const [lead,tail] of [[8,8],[1.5,1.5],[8,18],[4,6]]){
  const frame=studio.timeline(16,false,lead,tail);
  const [a,b]=studio.previewSchedule(198,.05,16,1,lead,tail);
  assert.equal(frame.fraction(a.when-b.when),0);
  assert.equal(frame.fraction(b.duration),1);
  assert.equal(frame.fraction(a.duration-lead),frame.fraction(16));
 }
});
test("queue preview plays the planned cue and keeps four seconds on either side",()=>{
  for(const fade of [4,8.0679,16]){
    const [a,b]=studio.previewSchedule(336,.57,fade,10,4);
    assert.equal(a.when+4,b.when);
    assert.equal(a.fadeAt,b.when);
    assert.equal(b.offset,.57);
    assert.ok(Math.abs(a.offset+a.duration-336)<1e-7);
    assert.equal(b.duration,fade+4);
  }
});

test("ambiguous live excerpts do not set a false position",()=>{
  const song=Array.from({length:2000},(_,i)=>Math.sin(i*i/300)+Math.cos(i/60));
  const excerpt=song.slice(350,800);
  assert.equal(studio.locateSong(song,excerpt),16);
  assert.equal(studio.locateSong(song.concat(song),excerpt),null);
  assert.equal(studio.locateSong(song,Array(300).fill(0)),null);
});

test("library checks eight at a time, resumes, filters issues and quotes correction CSV",async()=>{
 const script=fs.readFileSync(path.join(__dirname,"../dashboard/library.js"),"utf8");
 const nodes={},el=id=>nodes[id]??=make();
 function make(){
  return {value:"",options:[{}],dataset:{},classList:{add(){},remove(){},toggle(){}},children:[],
   append(...a){this.children.push(...a)},replaceChildren(){this.children=[]},add(o){this.options.push(o)},
   setAttribute(){},click(){},querySelector(){return this.badge??=make()}};
 }
 const buttons=["all","pending","green","yellow","red","error"].map(grade=>({...make(),dataset:{grade}}));
 el("qualityGrades").querySelectorAll=()=>buttons;
 const tracks=Array.from({length:11},(_,i)=>({id:String(i).padStart(24,"0"),size:1000,
  title:i===1?'=Test;"Lied"':"Titel "+i,artist:i===10?"Other":"DJ"}));
 const calls=[];
 let csv;
 const audioCalls=[];
 const ctx={document:{getElementById:el,createElement:make,body:make()},Image:make,Option:make,
  AbortSignal,icon:()=>"",location:{hash:"#library"},window:{addEventListener(){}},
  Blob:class {constructor(parts){csv=parts[0]}},URL:{createObjectURL:()=>"blob:test",revokeObjectURL(){}},
  setTimeout:fn=>fn(),fetch:async url=>{
   if(url.startsWith("/api/library/analyse/")){
    audioCalls.push(url);
    if(audioCalls.length===1)el("stopChecks").onclick();
    const audioCheck=audioCalls.length===1?{status:"warning",issues:["header"],deltaMs:-30}:
     audioCalls.length===2?{status:"unreadable",issues:["unreadable"],deltaMs:-60000}:{status:"ok",issues:[]};
    return {ok:true,json:async()=>({intro:0,outro:55,bpm:120,grid:null,audioCheck})};
   }
   if(url.includes("?ids=")){
    const ids=url.split("=")[1].split(",");
    calls.push(ids);
    if(calls.length===1)el("stopChecks").onclick();
    return {ok:true,json:async()=>Object.fromEntries(ids.map(id=>[id,Number(id)===1?
     {grade:"yellow",cues:2,missing:["outro"]}:{grade:"green",cues:1,missing:[]}]))};
   }
   return {ok:true,json:async()=>({tracks:url==="/api/imports"?[]:tracks,skipped:0,analysisUnavailable:url==="/api/imports"})};
  }};
 el("order").value="artist";
 vm.runInNewContext(script,ctx);
 await new Promise(resolve=>setImmediate(resolve));
 assert.match(el("coverage").textContent,/Analyse-Speicher nicht lesbar/);
 el("search").value="DJ";el("search").oninput();
 await el("checkSelection").onclick();
 assert.match(el("qualityStatus").textContent,/Gestoppt.*8 von 10/);
 assert.equal(buttons[1].badge.textContent,"2");
 await el("checkSelection").onclick();
 assert.deepEqual(calls.map(c=>c.length),[8,2]);
 assert.equal(new Set(calls.flat()).size,10);
 assert.ok(!calls.flat().includes(tracks[10].id));
 await el("analyseSelection").onclick();
 assert.match(el("qualityStatus").textContent,/Gestoppt.*1 von 10/);
 await el("analyseSelection").onclick();
 assert.equal(audioCalls.length,10);
 assert.equal(new Set(audioCalls).size,10);
 assert.ok(audioCalls.every(url=>url.startsWith("/api/library/analyse/catalog/")));
 assert.equal(el("analyseSelection").disabled,true);
 assert.match(el("analysisCount").textContent,/2 auffällig/);
 for(const [value,count] of [["issues",2],["warning",1],["unreadable",1],["ok",8],["pending",0],["",10]]){
  el("audioFilter").value=value;el("audioFilter").onchange();
  assert.equal(el("results").textContent,count+" Treffer");
 }
 buttons[2].onclick();
 assert.equal(el("exportIssues").disabled,true);
 el("qualityField").value="outro";el("qualityField").onchange();
 assert.equal(el("songs").children.length,1);
 el("exportIssues").onclick();
 assert.equal(csv.split("\r\n").length,3);
 assert.ok(csv.includes('"\u0027=Test;""Lied"""'));
 assert.match(csv,/Outro-Cue setzen/);
 el("clear").onclick();
 assert.equal(el("songs").children.length,11);
 const pick=i=>el("songs").children.find(row=>row.children[1].children[0].textContent===tracks[i].title)
  .children[1].children.at(-1).onclick();
 pick(2);pick(0);
 el("search").value="Other";el("search").oninput();
 el("selectPage").onclick();
 let ids;
 ctx.window.appendLibraryTracks=(values,done)=>{ids=Array.from(values);done()};
 el("appendSet").onclick();
 assert.deepEqual(ids,[tracks[2].id,tracks[0].id,tracks[10].id]);
 assert.equal(el("appendSet").disabled,true);
});

test("listener lyrics follow buffer and disappear on pause and change",()=>{
 const src=fs.readFileSync(path.join(__dirname,"../site/player.js"),"utf8");
 const fields={};
 const ctx={$:id=>fields[id]??={},performance:{now:()=>0},stamp:String,
   timing:{at:0,position:6,end:20,fade:4,length:20},
   player:{currentTime:3,buffered:{length:1,end:()=>6},paused:false}};
 vm.runInNewContext(src.slice(src.indexOf("let words"),src.indexOf("setInterval(paintTime")),ctx);
 vm.runInNewContext('words={lines:[[2000,"<b>Test"],[5000,"Später"]]};paintTime()',ctx);
 assert.equal(fields.words.textContent,"<b>Test");
 ctx.player.paused=true;
 ctx.paintTime();
 assert.equal(fields.words.hidden,true);
 vm.runInNewContext("words={};paintTime()",ctx);
 assert.equal(fields.words.textContent,"");
});

test("release page shows only its own content and marks the version link",()=>{
 const link=hash=>({hash,textContent:"Version",classList:{toggle(){}},setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]}});
 const links=[link("#dashboard"),link("#releases")],heading={};
 const pages=["dashboard","releases","info"].map(pages=>({dataset:{pages}}));
 const ctx={location:{hash:"#releases"},$:()=>heading,requestAnimationFrame(){},
  document:{querySelectorAll:q=>q.includes(".versionLink")?links:pages}};
 const start=source.indexOf("function navigation(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 ctx.navigation();
 assert.equal(heading.textContent,"Versionshinweise");
 assert.equal(links[1]["aria-current"],"page");
 assert.deepEqual(pages.map(p=>p.hidden),[true,false,true]);
});

test("keyboard switches between visible modes and wraps",()=>{
 const ctx={};
 const start=source.indexOf("function stepProbeMode(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 const events=[];
 const buttons=[0,1,2].map(i=>({hidden:i===1,focus(){events.push("f"+i)},click(){events.push(i)}}));
 const panel={querySelectorAll:()=>buttons};
 for(const key of ["ArrowRight","ArrowLeft","Home","End","Tab"])
  ctx.stepProbeMode(panel,{key,target:buttons[0],preventDefault(){}});
 assert.deepEqual(events,["f2",2,"f2",2,"f0",0,"f2",2]);
});

test("a confirmed zero survives partner and deck changes only with matching bytes, analysis and phase",()=>{
 const data=new Map(),fields={},ctx={localStorage:{getItem:k=>data.get(k)??null},$:id=>fields[id]??={}};
 vm.runInNewContext(source.slice(source.indexOf("function barRecord("),source.indexOf("for(const i of [0,1]){\n const d=i?",source.indexOf("function barRecord("))),ctx);
 const x={bpm:120,in:{phase:0,quality:.9},out:{phase:0,quality:.8}};
 const a={sha:"a".repeat(64)},b={sha:"b".repeat(64)},grid={first:0,bpm:120};
 const s={waves:[a,b],grid:[grid,grid],analysis:x,entryAnalysis:x};
 ctx.restoreBeats(s);
 assert.equal(data.size,0);
 data.set("musicx.eins.v1."+a.sha,JSON.stringify({...s.records[0],shift:0}));
 data.set("musicx.eins.v1."+b.sha,JSON.stringify({...s.records[1],shift:2}));
 ctx.restoreBeats(s);
 assert.equal(s.barShiftA,0);assert.equal(s.barShift,2);
 assert.equal(fields.syncBeatA.value,"0");
 s.waves=[{sha:"c".repeat(64)},a];s.grid[1]={...grid,first:.5};
 ctx.restoreBeats(s);assert.equal(s.barShiftA,null);assert.equal(s.barShift,3);
 s.grid[1]={...grid,first:.1};ctx.restoreBeats(s);assert.equal(s.barShift,null);
 s.grid[1]=grid;s.entryAnalysis={...x,out:{phase:0,quality:.7}};
 ctx.restoreBeats(s);assert.equal(s.barShift,null);
 s.entryAnalysis=x;data.delete("musicx.eins.v1."+a.sha);ctx.restoreBeats(s);
 assert.equal(s.barShift,null);assert.equal(data.size,1);
 s.grid[1]={...grid,confirmed_shift:0};
 ctx.restoreBeats(s);assert.equal(s.barShift,0);assert.equal(fields.savedB.textContent,"MP3 +0");
 data.set("musicx.eins.v1."+a.sha,JSON.stringify({...s.records[1],shift:3}));
 ctx.restoreBeats(s);assert.equal(s.barShift,3);
 data.clear();s.grid[1].estimated=true;
 ctx.restoreBeats(s);assert.equal(s.barShift,null);assert.equal(data.size,0);
});

test("uncertain vocal evidence cannot replace a confirmed clash",()=>{
 const plan={end:10,start:0,fade:4,earlierA:0,laterB:0};
 const base={peak:10,gridPeak:10,plan,vocalClash:true};
 const s={vocals:[{ranges:[[6000,7500]]},{ranges:[[100,900]]}]};
 assert.equal(sync.vocalOverlap(s,plan),true);
 for(const ranges of [[[800,300]],[[0,300],[250,500]],[[null,1]],["invalid"]]){
  s.vocals[1]={ranges};
  assert.equal(sync.vocalOverlap(s,plan),null);
 }
 assert.equal(sync.suggestSync([base,{...base,vocalClash:null,peak:0}]).pick,undefined);
});

test("set restores missing IDs, cues and the last edit across reloads",()=>{
  const tracks=mixRows(),byId=new Map(tracks.map(t=>[t.id,t]));
  const doc={id:"fixture",name:"Abend",rows:tracks.map(t=>studio.djAssign(t,t))};
  const previous={doc:structuredClone(doc),pos:2};
  doc.rows[1].marks.in=3;
  byId.delete(tracks[1].id);
  const state=studio.djReload(JSON.parse(JSON.stringify({...doc,pos:1,previous})),byId);
  assert.equal(state.pos,1);
  assert.equal(state.doc.rows[1].id,undefined);
  assert.match(studio.djProblem(state.doc.rows,1),/fehlt/);
  assert.equal(state.undo[0].doc.rows[1].marks.in,2);
  assert.equal(state.undo[0].pos,2);
  assert.equal("previous" in state.doc,false);
  byId.set(tracks[1].id,tracks[1]);
  const restored=studio.djRestore(JSON.parse(JSON.stringify(state.doc)),byId);
  assert.deepEqual(Array.from(restored.rows,r=>r.id),tracks.map(t=>t.id));
  assert.equal(restored.rows[1].marks.in,3);
  assert.equal(studio.djReload(doc,byId).undo.length,0);
});
test("set playback rejects missing or short files and discards late decodes after stop",async()=>{
  const start=source.indexOf("async function djDecode("),env={fetch:async()=>({ok:false})};
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),env);
  const abort=new AbortController(),ctx={decodeAudioData:async()=>({duration:10})};
  const decode=()=>env.djDecode(ctx,{id:42},{offset:2,duration:20},2,abort.signal);
  await assert.rejects(decode(),/Titel 3 nicht lesbar/);
  env.fetch=async()=>({ok:true,arrayBuffer:async()=>new ArrayBuffer(8)});
  await assert.rejects(decode(),/Titel 3 kürzer/);
  ctx.decodeAudioData=async()=>{abort.abort();return {duration:60}};
  await assert.rejects(decode(),{name:"AbortError"});
  await assert.rejects(decode(),{name:"AbortError"});
});

test("rescheduling preserves independent mix marks and compares the whole set with the slot",()=>{
  const rows=mixRows(),block=studio.weekSetBlock(" Abend ",rows);
  rows.reverse();
  rows[1].marks.in=7;
  const saved=JSON.parse(JSON.stringify(block));
  assert.equal(saved.name,"Abend");
  assert.deepEqual(saved.songs,mixRows());
  assert.equal(studio.weekReserve(saved.songs,1),12);
  saved.songs[2].marks.out=34;
  assert.equal(studio.weekReserve(saved.songs,1),0);
  saved.songs[2].marks.out=34.001;
  assert.ok(studio.weekReserve(saved.songs,1)<0);
  const day=Date.UTC(2027,2,28);
  const long=[{ms:5400000}];
  assert.equal(studio.weekReserve(long,120),1800);
  assert.equal(studio.weekReserve(long,studio.weekDuration(day,60,180).minutes),-1800);
});

const exchangeTracks=["Mära","Zürich","Dritte"].map((artist,i)=>({
 id:String(i+1).repeat(24),artist,title:["Grüsse <live>","02 #1 50%","Ende"][i],ms:24000,bpm:120
}));
test("TagStudioSX M3U8 imports name, Unicode, repeat positions and missing entries without paths",()=>{
 const a="#EXTINF:24,Mära - Grüsse <live>\n..\\01_Library\\Titel.mp3\n";
 const b="#EXTINF:-1,02 #1 50%\nS:\\Lieder\\02 #1 50%.mp3\n";
 const raw="\uFEFF#EXTM3U\n#PLAYLIST:Schöne Nacht\n"+a+b+a+"#EXTINF:-1,Unbekannt\n../Titel.mp3\n";
 const {doc,message}=studio.djImport(raw,"TagStudioSX","x.m3u8",studio.djIndex(exchangeTracks));
 assert.equal(doc.name,"Schöne Nacht");
 assert.deepEqual(Array.from(doc.rows,r=>r.id?.[0]),["1","2","1",undefined]);
 assert.ok(!JSON.stringify(doc).includes("01_Library"));
 assert.equal(studio.djProblem(doc.rows,3),"Titel fehlt");
 assert.match(message,/1 fehlen/);
 assert.match(message,/0 Titel mit Mixmarken/);
 assert.equal(studio.djSeconds(doc.rows.slice(0,3)),64);
 assert.equal(Object.keys(doc.rows[0].marks).length,0);
});
test("TagStudioSX optional marks belong to the next entry and use seconds, not milliseconds",()=>{
 const raw="#MUSICX:IN=0.125,OUT=20.125,FADE=3.5\nEnde.mp3\nEnde.mp3";
 const {doc}=studio.djImport(raw,"TagStudioSX","Zwei.m3u8",studio.djIndex(exchangeTracks));
 assert.equal(doc.rows[0].marks.in*1000,125);
 assert.equal(doc.rows[1].marks.in,undefined);
 assert.equal(studio.djSeconds(doc.rows),40.5);
 assert.equal(studio.djProblem(doc.rows,0),"");
});
test("external imports never fetch links or accept non-MP3 entries",()=>{
 for(const path of ["https://example.org/a.mp3","file:///a.mp3","//host/a.mp3","../a.wav","../a%2fb.mp3"])
  assert.throws(()=>studio.parsePlaylist("#EXTINF:10,Test\n"+path,"TagStudioSX"));
 assert.throws(()=>studio.parsePlaylist("#EXTINF:10,Test\n../a.mp3"));
});
test("DJ.Studio example reports missing data and the saved weekly preview retains timing",()=>{
 const raw="#EXTM3U\n#OTHER:unknown\n"+exchangeTracks.map(t=>"#EXTINF:24,"+t.artist+" - "+t.title+"\n"+t.id+".mp3").join("\n");
 const {doc,message}=studio.djImport(raw,"DJ.Studio","Abend.m3u8",studio.djIndex(exchangeTracks));
 assert.match(message,/1 unbekannte/);
 assert.match(message,/Beatgrids/);
 assert.match(message,/0 Titel mit Mixmarken/);
 const block=studio.weekSetBlock(doc.name,doc.rows);
 const rows=studio.weekPreviewRows(JSON.parse(JSON.stringify(block)).songs);
 assert.deepEqual(Array.from(rows,t=>t.id),exchangeTracks.map(t=>t.id));
 assert.deepEqual(Array.from(studio.djLayout(rows),s=>s.at),[0,20,40]);
 assert.equal(studio.djSeconds(rows),64);
 rows[0].marks.in=3;
 assert.equal(block.songs[0].marks.in,undefined);
 assert.throws(()=>studio.weekPreviewRows([{...rows[0],id:"../other"}]));
 assert.throws(()=>studio.weekPreviewRows([{...rows[0],marks:{out:30}}]));
});

test("saved week button schedules three sources and stops on click or navigation",async()=>{
 const nodes={},starts=[],button={},timers=new Set();
 let closes=0;
 const env={structuredClone,AbortController,location:{hash:"#sets"},active:false,pendingMount:false,
  $:id=>nodes[id]??={value:"50",querySelectorAll:()=>[]},set:(id,value)=>env.$(id).textContent=value,
  scene:null,showEntryCompare(){},previewReady(){},startVolume(){},clockText:String,
  setInterval:fn=>{timers.add(fn);return fn},clearInterval:fn=>timers.delete(fn),
  djLayout:studio.djLayout,djSeconds:studio.djSeconds,djProblem:studio.djProblem,
  weekPreviewRows:studio.weekPreviewRows,djDecode:async()=>({}),
  djWire:(ctx,src,out,rows,layout,i)=>starts.push(layout[i].at),
  AudioContext:class {
   currentTime=0;
   async resume(){}
   async close(){closes++}
   createGain(){return {gain:{},connect(){}}}
   createBufferSource(){return {}}
  }};
 const block=(from,to)=>source.slice(source.indexOf(from),source.indexOf(to,source.indexOf(from)));
 vm.runInNewContext("var audition=null,playWeekSet;"+block("playWeekSet=(songs,"," const presetsKey=")+
   block("function routeWeek(){","window.addEventListener(\"hashchange\",routeWeek)")+
   block("function stopMix(){","\n}")+"\n}",env);
 const raw=exchangeTracks.map(t=>"#EXTINF:24,"+t.artist+" - "+t.title+"\n"+t.id+".mp3").join("\n");
 const songs=studio.djImport(raw,"DJ.Studio","Test.m3u8",studio.djIndex(exchangeTracks)).doc.rows;
 songs[0].marks.fade=10;
 await env.playWeekSet(songs,button);
 assert.deepEqual(starts,[0,14,34].slice(0,2));
 env.audition.ctx.currentTime=8;
 await env.audition.timer();
 assert.deepEqual(starts,[0,14,34]);
 await env.playWeekSet(songs,button);
 assert.equal(closes,1);
 assert.equal(timers.size,0);
 await env.playWeekSet(songs,button);
 env.routeWeek();
 assert.equal(closes,2);
 assert.equal(timers.size,0);
 assert.equal(env.audition,null);
 assert.match(button.textContent,/Vorhören/);
});

test("weekly transfer resolves Zurich dates and converts marks once",()=>{
 const songs=exchangeTracks.map(t=>({...t,marks:{in:0.125,out:20.125,fade:3.5}}));
 const rule={songs,start:1080,end:1081};
 const block=studio.weekExport(rule,Date.UTC(2026,11,25));
 assert.equal(block.starts_at,"2026-12-25T17:00:00.000Z");
 assert.equal(block.tracks[0].in_ms,125);
 assert.equal(block.tracks[0].out_ms,20125);
 assert.equal(block.tracks[1].overlap_next_ms,3500);
 assert.equal(block.tracks[2].overlap_next_ms,0);
 assert.throws(()=>studio.weekExport({...rule,start:150,end:180},Date.UTC(2027,2,28)));
 songs[0].marks.fade=16;
 assert.throws(()=>studio.weekExport(rule,Date.UTC(2026,11,25)),/15 Sekunden/);
});

test("DJ.Studio playlist compares source duration and plays the saved set with explicit cues",()=>{
 const raw=fs.readFileSync(path.join(__dirname,"fixtures/dj-studio-example.m3u8"),"utf8");
 const songs=exchangeTracks.map((t,i)=>({...t,title:"Titel "+i,artist:"Test"}));
 const {doc,message}=studio.djImport(raw,"DJ.Studio","Beispiel.m3u8",studio.djIndex(songs));
 assert.match(message,/Position 2/);
 assert.match(message,/Set mit Blenden: 52 s/);
 const saved=JSON.parse(JSON.stringify(studio.weekSetBlock(doc.name,doc.rows)));
 const rows=studio.weekPreviewRows(saved.songs);
 assert.deepEqual(Array.from(rows,t=>t.id),[songs[2].id,songs[0].id,songs[1].id]);
 assert.deepEqual(Array.from(studio.djLayout(rows),s=>[s.at,s.offset,s.duration]),[[0,1,20],[16,2,20],[32,3,20]]);
 assert.equal(studio.djSeconds(rows),52);
});

test("offline help searches in place and copies only the edited report",async()=>{
 const nodes={},get=id=>nodes[id]??={value:"",focus(){},select(){this.selected=true}};
 const topics=[{dataset:{help:"plan week"},textContent:"Plan prüfen"},{dataset:{help:"system"},textContent:"Puffer prüfen"}];
 let selected,open=false;
 Object.assign(get("helpDialog"),{querySelectorAll:()=>topics,querySelector:()=>topics[0],
  insertBefore:t=>{selected=t},showModal:()=>{open=true},close:()=>{open=false}});
 const ctx={document:{getElementById:get,querySelectorAll:()=>[]},location:{hash:"#week",search:"?hilfe=system"},URLSearchParams};
 const start=source.lastIndexOf(';(()=>{\n const dialog=document.getElementById("helpDialog")');
 assert.ok(start>=0);
 vm.runInNewContext(source.slice(start),ctx);
 assert.equal(selected,topics[1]);
 get("helpClose").onclick();
 get("quickHelp").onclick();
 assert.equal(selected,topics[0]);
 get("helpQuery").value="prüfen PUFFER";
 get("helpQuery").oninput();
 assert.equal(topics[0].hidden,true);
 assert.equal(topics[1].open,true);
 get("helpActual").value="A".repeat(6000);
 get("helpPrepare").onclick();
 assert.ok(get("helpPreview").value.includes("A".repeat(6000)));
 get("helpPreview").value="Korrigierte Fassung";
 await get("helpCopy").onclick();
 assert.ok(get("helpPreview").selected);
 let copied;
 ctx.navigator={clipboard:{writeText:async text=>{copied=text}}};
 await get("helpCopy").onclick();
 assert.equal(copied,"Korrigierte Fassung");
 get("helpClose").onclick();
 assert.equal(open,false);
 assert.equal(ctx.location.hash,"#week");
});

test("live check recognises each WAV sequence only in its own order",()=>{
 const {testWave,detector}=require("../dashboard/live-copy.js");
 for (const app of ["Mixxx","VirtualDJ"]) {
  const raw=Buffer.from(testWave(app));
  assert.equal(raw.toString("ascii",0,4),"RIFF");
  assert.equal(raw.readUInt32LE(24),44100);
  assert.equal(raw.readUInt32LE(40),44100*6*2);
  const check=detector(app), other=detector(app==="Mixxx"?"VirtualDJ":"Mixxx");
  let stage=0, wrong=0;
  for(let second=0;second<6;second++){
   let crosses=0;
   for(let i=second*44100;i<(second+1)*44100-1;i++){
    if(raw.readInt16LE(44+i*2)<=0 && raw.readInt16LE(46+i*2)>0) crosses++;
   }
   const bins=new Float32Array(2048).fill(-100);
   bins[Math.round(crosses/11)]=-30;
   for(let t=0;t<1000;t+=100){
    stage=check(bins,11,second*1000+t);
    wrong=other(bins,11,second*1000+t);
   }
  }
  assert.equal(stage,3);
  assert.ok(wrong<3);
 }
});
test("live check rejects quiet signals, short peaks and gaps",()=>{
 const {detector}=require("../dashboard/live-copy.js");
 const check=detector("Mixxx"), bins=new Float32Array(2048).fill(-100);
 bins[97]=-75;
 for(let t=0;t<1200;t+=100) assert.equal(check(bins,10,t),0);
 bins[97]=-20;
 assert.equal(check(bins,10,1200),0);
 for(let t=2000;t<2700;t+=100) assert.equal(check(bins,10,t),0);
 assert.equal(check(bins,10,2700),1);
 assert.equal(check(bins,10,3900),0);
});

function moderationFixture(){
 const nodes={};
 const $=id=>nodes[id]??={classList:{toggle(){}},value:""};
 const ctx={$,document:{body:{classList:{contains:()=>false}}}};
 const start=source.indexOf("function tempoWarp(");
 vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),ctx);
 vm.runInNewContext(source.slice(source.indexOf("function moderationPlan("),source.indexOf("// End editorial preview")),ctx);
 const data={live:true,current:{id:"a"},queue:[{id:"b",title:"Abend",artist:"Studio",ms:60000}],
  mix:{pair:{start:2,end:59,fade:4},nextAnalysis:{vocals:{ranges:[[15000,20000]]}}}};
 return {$,data,plan:ctx.moderationPlan,update:ctx.setupModeration()};
}
test("announcement requires preview and loses approval on edit or track change",()=>{
 const {$,data,update}=moderationFixture();
 update(data);
 assert.equal($("mcText").value,"Jetzt kommt «Abend» von Studio.");
 assert.ok($("mcApprove").disabled);
 $("mcReview").onclick();
 assert.equal($("mcPreview").textContent,$("mcText").value);
 $("mcApprove").onclick();
 assert.equal($("mcSave").disabled,false);
 update(structuredClone(data));
 assert.match($("mcNote").textContent,/freigegeben/);
 $("mcApprove").onclick();
 assert.equal($("mcSave").disabled,true);
 assert.doesNotMatch($("mcNote").textContent,/freigegeben/);
 $("mcText").value="Abend von Studio";
 $("mcText").oninput();
 update(data);
 assert.equal($("mcText").value,"Abend von Studio");
 assert.ok($("mcApprove").disabled);
 $("mcReview").onclick();$("mcApprove").onclick();
 data.queue[0].id="c";update(data);
 assert.ok($("mcApprove").disabled);
 assert.equal($("mcPreview").textContent,"");
});
test("announcement respects cue, crossfade, tempo recovery and vocal margin",()=>{
 const {data,plan,$,update}=moderationFixture();
 assert.equal(plan(data).seconds,8);
 data.mix.nextAnalysis.vocals={onsets:[15000]};
 Object.assign(data.mix.pair,{barTimes:[0,4],sourceBars:[0,5],returnSeconds:2});
 assert.ok(Math.abs(plan(data).seconds-6.75)<.11);
 data.mix.nextAnalysis.vocals={onsets:[9500]};
 update(data);$("mcReview").onclick();
 assert.ok($("mcApprove").disabled);
 assert.match($("mcNote").textContent,/kürzen/);
 for(const vocals of [null,{ranges:[]},{ranges:[[4000,5000]]},{onsets:[-1]},{ranges:[[30000,20000]]}]){
  data.mix.nextAnalysis.vocals=vocals;
  assert.ok(plan(data).error);
 }
});
test("invalid data cannot approve text or touch the player",()=>{
 const {data,plan,$,update}=moderationFixture();
 for(const track of [{title:""},{artist:" "},{artist:"Unknown"}]){
  const copy=structuredClone(data);
  Object.assign(copy.queue[0],track);
  assert.ok(plan(copy).error);
 }
 update(data);$("mcReview").onclick();$("mcApprove").onclick();
 update({get live(){throw Error("offline")}});
 assert.ok($("mcApprove").disabled);
 assert.match($("mcNote").textContent,/Musik läuft weiter/);
});

function editorialContext(extra={}){
 const ctx={URL,...extra};
 vm.runInNewContext(source.slice(source.indexOf("function bulletin("),source.indexOf("// End local editorial tools")),ctx);
 return ctx;
}
test("weather includes location and suppresses stale or future reports",()=>{
 const {bulletin}=editorialContext(),w={kind:"weather",stamp:10,place:"Testdorf",copy:"Sonnig."};
 assert.match(bulletin(w,10).text,/Testdorf/);
 for(const time of [9,7200010])assert.throws(()=>bulletin(w,time));
 assert.throws(()=>bulletin({...w,place:""},10));
});
test("news needs explicit source approval, date and safe source label",()=>{
 const {bulletin}=editorialContext(),news={kind:"news",copy:"Meldung",source:"https://news.example.org",stamp:0,trust:true};
 assert.equal(bulletin(news,100).info.split(" · ").at(-1),news.source);
 for(const bad of [{trust:false},{source:"http://news.example.org"},{stamp:NaN}])
  assert.throws(()=>bulletin({...news,...bad},100));
 assert.throws(()=>bulletin(news,21600000));
 assert.throws(()=>bulletin({kind:"track",track:""},0));
});
test("clock uses actual playout, DST and a bounded delay",()=>{
 const {clockCopy}=editorialContext(),t=Date.UTC(2026,6,1,12,59,59);
 assert.equal(clockCopy(t,t,"Europe/Zurich"),"Es ist 14 Uhr 59.");
 assert.equal(clockCopy(t+1000,t,"Europe/Zurich"),"Es ist 15 Uhr.");
 assert.equal(clockCopy(t,t,"UTC"),"Es ist 12 Uhr 59.");
 assert.throws(()=>clockCopy(t+2001,t,"UTC"));
});
test("draft rotation, artist gap and optional mood",()=>{
 const {musicIdeas,artistGap}=editorialContext();
 const tracks=["A","B","C","D","D","F","G","H","I"].map((artist,i)=>({artist,id:String(i),title:"Titel "+i,
  ms:60000,bpm:[80,90,120,130,150,90,120,130,null][i],genre:i===8?"Pop":"Jazz"}));
 const fixed=tracks.slice(0,4);
 const ids=(mood,theme="")=>Array.from(musicIdeas(tracks,fixed,theme,mood,5,0),t=>t.id);
 assert.deepEqual(ids("slow"),["5"]);assert.deepEqual(ids("medium"),["6"]);
 assert.deepEqual(ids("fast"),["7"]);assert.deepEqual(ids("","pop"),["8"]);
 assert.deepEqual(ids("","Jazz"),["5","6","7","4"]);
 assert.equal(artistGap(fixed,tracks[4]),false);
 assert.equal(musicIdeas(tracks,fixed,"","",1,6)[0].id,"6");
});
test("local mix estimate excludes self and incomplete or conflicting cases",()=>{
 const {mixEstimate}=editorialContext();
 const rows=[1,2,3,4].map(number=>({number,vote:"likeMix",mode:"swap",ms:4,phase:{measured:[1,2,3,4,5]}}));
 rows[0].vote="dislikeMix";
 assert.match(mixEstimate(rows[0],rows),/abweichend/);
 rows[1].vote="dislikeMix";
 assert.match(mixEstimate(rows[0],rows),/unsicher/);
 assert.match(mixEstimate({...rows[0],approximate:true},rows),/Unsicher/);
});
test("show voices stay local and a changed source invalidates approval",()=>{
 const nodes={},voices=[{name:"A",voiceURI:"a",localService:true},{name:"B",voiceURI:"b",localService:true},{name:"Remote",voiceURI:"c"}];
 const $=key=>nodes[key]??={value:"",options:[],replaceChildren(...v){this.options=v},add(v){this.options.push(v)}};
 const heard=[];
 const ctx=editorialContext({$,document:{addEventListener(){}},window:{addEventListener(){},speechSynthesis:{
  getVoices:()=>voices,addEventListener(){},speak(u){heard.push(u.voice.voiceURI);u.onend()}}},
  SpeechSynthesisUtterance:class{},Option:class{},setTimeout(){},clearTimeout(){},localStorage:{setItem(){}}});
 $("edShow").value="Tag";$("edKind").value="news";
 ctx.setupDesk();
 assert.equal($("edVoice").options.length,3);
 for(const [show,id] of [["Tag","a"],["Nacht","b"]]){
  $("edShow").value=show;$("edShow").oninput();$("edVoice").value=id;$("edVoice").onchange();$("edListen").onclick();
 }
 $("edShow").value="Tag";$("edShow").oninput();assert.equal($("edVoice").value,"a");
 $("edDate").value=new Date().toISOString();$("edCopy").value="Beitrag";$("edTrust").checked=true;
 $("edSource").value="https://news.example.org";
 $("edReview").onclick();$("edPlay").onclick();assert.deepEqual(heard,["a","b"]);
 $("edApprove").onclick();$("edPlay").onclick();assert.deepEqual(heard,["a","b","a"]);
 $("edSource").oninput();assert.ok($("edPlay").disabled);assert.equal($("edTrust").checked,false);
 voices.length=0;$("edListen").onclick();assert.match($("edStatus").textContent,/Stimme/);
});

test("player reconnects only on request and respects lock screen stop",async()=>{
 const js=fs.readFileSync(path.join(__dirname,"../site/player.js"),"utf8");
 const buttons={},events={},actions={},timers=new Map(),streams=[];
 const mediaSession={setActionHandler:(name,fn)=>actions[name]=fn};
 const env={navigator:{onLine:true,mediaSession},window:{addEventListener:(name,fn)=>events[name]=fn},
  document:{body:{classList:{add(){},remove(){}}}},MediaMetadata:class{constructor(data){Object.assign(this,data)}},
  Audio:class{constructor(){streams.push(this)}play(){this.onplaying()}pause(){}removeAttribute(){}load(){}},
  setTimeout(fn,ms){timers.set(fn,ms);return fn},clearTimeout(fn){timers.delete(fn)},
  player:null,meter:null,ctx:null,raf:0,volume(){},draw(){},cancelAnimationFrame(){},$:id=>buttons[id]??={}};
 vm.runInNewContext(js.slice(js.indexOf("let retryTimer"),js.indexOf("let art;")),env);
 events.online();
 assert.equal(streams.length,0);
 await buttons.play.onclick();
 env.$("title").textContent="Pilot";
 env.mediaTitle({live:true,cover:"https://example.org/art"});
 assert.equal(mediaSession.metadata.title,"Pilot");
 assert.equal(mediaSession.metadata.artwork[0].src,"/symbol.jpg");
 env.navigator.onLine=false;events.offline();
 assert.equal(timers.size,0);
 assert.equal(mediaSession.metadata,null);
 env.navigator.onLine=true;events.online();
 assert.equal(streams.length,2);
 streams[0].onerror();
 const active=streams[1];
 active.currentTime=1;active.onwaiting();
 active.currentTime=1.2;
 const fire=()=>{
  assert.equal(timers.size,1);
  const [[fn,ms]]=timers;
  assert.equal(ms,10000);
  timers.delete(fn);fn();
 };
 fire();
 assert.equal(streams.length,2);
 fire();
 assert.equal(mediaSession.playbackState,"paused");
 fire();
 assert.equal(streams.length,3);
 streams[2].currentTime=16;streams[2].ontimeupdate();
 assert.equal(mediaSession.playbackState,"playing");
 actions.pause();events.online();
 assert.equal(mediaSession.metadata,null);
 assert.equal(streams.length,3);
 actions.play();
 for(const delay of [10000,20000,40000]){
  streams.at(-1).onerror();
  assert.equal(timers.size,1);
  const [[fn,ms]]=timers;
  assert.equal(ms,delay);
  timers.delete(fn);fn();
 }
 streams.at(-1).onended();
 assert.equal(timers.size,0);
 assert.equal(buttons.state.textContent,"Erneut starten");
 events.online();
 assert.equal(streams.length,7);
});

test("radio refresh ignores old responses and recovers from a hanging request",async()=>{
 const js=fs.readFileSync(path.join(__dirname,"../site/player.js"),"utf8");
 const timers=new Map(),requests=[],fields={};
 const env={AbortController,embed:true,art:null,words:{},timing:null,
  document:{body:{classList:{toggle(){}}}},$:id=>fields[id]??={},
  mediaTitle(){},paintTime(){},showWords(){},
  setTimeout(fn,ms){timers.set(fn,ms);return fn},clearTimeout(fn){timers.delete(fn)},
  fetch:(url,{signal})=>new Promise((resolve,reject)=>{
   signal.addEventListener("abort",()=>reject(signal.reason));
   requests.push(title=>resolve({ok:true,json:async()=>({live:true,title})}));
  })};
 vm.runInNewContext(js.slice(js.indexOf("let refreshTimer"),js.indexOf('window.addEventListener("online",refresh)')),env);
 const old=env.refresh(),current=env.refresh();
 requests[1]("Neu");await current;
 requests[0]("Alt");await old;
 assert.equal(fields.title.textContent,"Neu");
 assert.deepEqual([...timers.values()],[3000]);
 const stuck=env.refresh();
 const [[expire,delay]]=timers;
 assert.equal(delay,8000);
 expire();await stuck;
 assert.equal(fields.live.textContent,"OFFLINE");
 assert.deepEqual([...timers.values()],[3000]);
 const recovered=env.refresh();
 requests[3]("Zurück");await recovered;
 assert.equal(fields.title.textContent,"Zurück");
 assert.deepEqual([...timers.values()],[3000]);
});
