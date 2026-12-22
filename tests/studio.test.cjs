// Run with node --test tests/studio.test.cjs. No server or music files required.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.join(__dirname,"../dashboard/ui.js"),"utf8");
const studio = {};
for (const name of ["peaks","timeline","previewSchedule","energy","locateSong","mixBounds","mixError","mixKey","defaultDraft"]) {
  const start = source.indexOf("function "+name+"(");
  assert.notEqual(start,-1);
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),studio);
}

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

test("preview plays the planned cue and keeps four seconds on either side",()=>{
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
