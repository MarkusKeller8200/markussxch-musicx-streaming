"use strict";
if (typeof document !== "undefined") for (const button of document.querySelectorAll(".dj-fields button")) {
  button.addEventListener("click", async () => {
    const input = button.previousElementSibling.querySelector("input");
    try {
      await navigator.clipboard.writeText(input.value);
      button.textContent = "Kopiert";
    } catch {
      input.focus();
      input.select();
      button.textContent = "Markiert · bitte manuell kopieren";
    }
  });
}

const signals = {Mixxx:[970,620,1250], VirtualDJ:[1250,620,970]};

function testWave(app) {
  const rate = 44100, frames = 6*rate;
  const data = new DataView(new ArrayBuffer(44+frames*2));
  const tag = (offset,text) => [...text].forEach((c,i)=>data.setUint8(offset+i,c.charCodeAt(0)));
  tag(0,"RIFF");
  data.setUint32(4,36+frames*2,true);
  tag(8,"WAVEfmt ");
  data.setUint32(16,16,true);
  data.setUint16(20,1,true);
  data.setUint16(22,1,true);
  data.setUint32(24,rate,true);
  data.setUint32(28,2*rate,true);
  data.setUint16(32,2,true);
  data.setUint16(34,16,true);
  tag(36,"data");
  data.setUint32(40,2*frames,true);
  for (let i=0;i<frames;i++) {
    const t=i%(2*rate), hz=signals[app][Math.floor(i/(2*rate))];
    const ramp=Math.min(1,t/882,(2*rate-1-t)/882);
    data.setInt16(44+i*2,Math.round(3000*ramp*Math.sin(2*Math.PI*hz*t/rate)),true);
  }
  return data.buffer;
}

function detector(app) {
  let stage=0, since=null, last=null, first=null;
  return (bins,step,now)=>{
    if (stage===3) return stage;
    if ((last!==null && now-last>400) || (first!==null && now-first>8000)) {
      stage=0; since=first=null;
    }
    last=now;
    let peak=0;
    for (let i=1;i<bins.length;i++) if (bins[i]>bins[peak]) peak=i;
    if (bins[peak]<-50 || Math.abs(peak*step-signals[app][stage])>18) {
      since=null;
    } else {
      since ??= now;
      if (now-since>=700) {
        first ??= since;
        stage++;
        since=null;
      }
    }
    return stage;
  };
}

function setupTrial() {
  const app=document.getElementById("dj-app");
  if (!app) return;
  const button=document.getElementById("dj-start"), result=document.getElementById("dj-result");
  document.getElementById("dj-file").onclick=()=>{
    const url=URL.createObjectURL(new Blob([testWave(app.value)],{type:"audio/wav"}));
    const a=document.createElement("a");
    a.href=url;
    a.download="MusiCXtream-"+app.value+".wav";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),60000);
  };
  let cancel;
  button.onclick=async()=>{
    if (cancel) return cancel();
    const audio=new Audio(), check=detector(app.value);
    let context, timer, done=false, stage=0, playing=false;
    const finish=message=>{
      if (done) return;
      done=true;
      clearInterval(timer);
      clearTimeout(timer);
      audio.pause();
      audio.removeAttribute("src");
      audio.load();
      if (context) context.close().catch(()=>{});
      window.removeEventListener("pagehide",stop);
      app.disabled=false;
      button.textContent="Hörprobe starten";
      result.textContent=message;
      cancel=null;
    };
    const stop=()=>finish("Hörprobe beendet.");
    cancel=stop;
    window.addEventListener("pagehide",stop);
    app.disabled=true;
    button.textContent="Hörprobe stoppen";
    result.textContent="Verbinde mit dem Hörerstream …";
    try {
      context=new AudioContext();
      const analyser=context.createAnalyser();
      analyser.fftSize=4096;
      analyser.smoothingTimeConstant=0;
      const bins=new Float32Array(analyser.frequencyBinCount);
      context.createMediaElementSource(audio).connect(analyser).connect(context.destination);
      audio.volume=.25;
      audio.onerror=audio.onended=()=>finish("Stream unterbrochen. Prüfe die Verbindung und starte erneut.");
      audio.onplaying=()=>{
        if (done || stage===3) return;
        playing=true;
        result.textContent="Stream läuft. Spiele jetzt die Testdatei in "+app.value+" ab.";
      };
      audio.onwaiting=()=>{playing=false;};
      audio.src="/musicx.mp3";
      const started=performance.now();
      timer=setInterval(()=>{
        const now=performance.now();
        if (now-started>120000) return finish("Zeit abgelaufen. Keine vollständige Tonfolge erkannt.");
        if (!playing || context.state!=="running") return;
        analyser.getFloatFrequencyData(bins);
        const next=check(bins,context.sampleRate/analyser.fftSize,now);
        if (next===3) {
          stage=3;
          result.textContent="3 von 3 Prüftönen erkannt. Beende die Übertragung und höre, ob die Musik an derselben Stelle weiterläuft.";
          clearInterval(timer);
          timer=setTimeout(()=>finish("3 von 3 Prüftönen erkannt. Kontrolliere die Rückkehr zur Musik im Player."),30000);
        } else if (next!==stage) {
          stage=next;
          result.textContent=stage+" von 3 Prüftönen erkannt.";
        }
      },100);
      await Promise.all([context.resume(),audio.play()]);
    } catch {
      finish("Hörprobe nicht verfügbar. Prüfe Browser, Anmeldung und Sender.");
    }
  };
}
if (typeof document !== "undefined") setupTrial();
if (typeof module !== "undefined") module.exports={testWave,detector};
