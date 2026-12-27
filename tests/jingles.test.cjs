const {test}=require("node:test");
const assert=require("node:assert/strict");
const vm=require("node:vm");
const source=require("node:fs").readFileSync(require("node:path").join(__dirname,"../dashboard/ui.js"),"utf8");

test("browser preview ducks only the stream, tracks master volume and cancels safely",async()=>{
 const elements={},events={};
 const $=id=>elements[id]??={value:"12",options:[],selectedIndex:0,
  replaceChildren(){this.options=[]},add(option){this.options.push(option)},setAttribute(){}};
 $("volume").value="50";
 let voice,gain,frame,now=0;
 const audio={volume:.5,paused:false};
 class AudioContext {
  async resume(){}
  async close(){}
  async decodeAudioData(){return {duration:4}}
  createBufferSource(){return voice={connect(){return gain},start(){},stop(){}}}
  createGain(){return gain={gain:{},connect(){}}}
 }
 const ctx={$,audio,AudioContext,active:true,pendingMount:"",location:{hash:"#studio"},
  performance:{now:()=>now},requestAnimationFrame:f=>{frame=f},cancelAnimationFrame:()=>{frame=null},
  document:{body:{classList:{contains:()=>false}},addEventListener(){}},
  window:{addEventListener:(k,f)=>events[k]=f},Option:class{},AbortController,AbortSignal,
  fetch:async()=>({ok:true,json:async()=>[{id:"default",name:"Studio"}],arrayBuffer:async()=>new ArrayBuffer(1)})};
 vm.runInNewContext(source.slice(source.indexOf("function setupStudioJingles()")),ctx);
 await new Promise(resolve=>setImmediate(resolve));
 const advance=()=>{now+=100;frame()};
 await $("jlIntro").onclick();
 advance();
 assert.ok(Math.abs(audio.volume-.5*10**(-12/20))<.0001);
 $("jlDuck").value="20";$("jlDuck").oninput();advance();
 assert.ok(Math.abs(audio.volume-.05)<.0001);
 $("volume").value="80";ctx.window.studioJingles.apply();
 assert.equal(gain.gain.value,.8);
 voice.onended();advance();
 assert.equal(audio.volume,.8);
 await $("jlOutro").onclick();advance();
 $("jlStop").onclick();advance();
 assert.equal(audio.volume,.8);
 await $("jlIntro").onclick();advance();
 ctx.location.hash="#dashboard";events.hashchange();
 assert.equal(audio.volume,.8);
 assert.equal($("jlStop").disabled,true);
});
