// Run with node --test tests/studio.test.cjs. No server or music files required.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.join(__dirname,"../dashboard/ui.js"),"utf8");
const studio = {};
for (const name of ["peaks","timeline","previewSchedule","energy","locateSong"]) {
  const start = source.indexOf("function "+name+"(");
  assert.notEqual(start,-1);
  vm.runInNewContext(source.slice(start,source.indexOf("\n}",start)+2),studio);
}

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
