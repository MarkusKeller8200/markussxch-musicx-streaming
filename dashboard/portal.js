(() => {
  const initial=document.getElementById("portalData");
  const session=initial.dataset.session;
  const snapshot=JSON.parse(initial.textContent);
  const data=new Map(Object.entries(snapshot.values));
  initial.remove();
  let revision=snapshot.revision,chain=Promise.resolve(),pendingWrites=0,failed=false;
  function write(key,value){
    if(failed)throw Error("Speicher gesperrt. Bitte neu laden.");
    if(value===null)data.delete(key);else data.set(key,value);
    pendingWrites++;
    chain=chain.then(async()=>{
      if(failed)return;
      const r=await fetch("/api/workspace",{method:"POST",headers:{
        "Content-Type":"application/json","X-MusiCX-Session":session},
        body:JSON.stringify({revision,key,value}),signal:AbortSignal.timeout(15000)});
      if(!r.ok)throw Error();
      revision=(await r.json()).revision;
    }).catch(()=>{
      failed=true;
      const note=document.createElement("div");
      note.setAttribute("role","alert");note.className="portal-error";
      note.textContent="Änderungen nicht gespeichert. Prüfe die Verbindung und andere Tabs. Sichere dein Set vor dem Neuladen.";
      document.body.prepend(note);
    }).finally(()=>{pendingWrites--});
  }
  window.portalStorage={
    get length(){return data.size},
    key:i=>Array.from(data.keys())[i]??null,
    getItem:key=>data.get(key)??null,
    setItem:(key,value)=>write(key,String(value)),
    removeItem:key=>write(key,null)
  };
  window.addEventListener("beforeunload",e=>{if(pendingWrites||failed){e.preventDefault();e.returnValue=""}});
  document.querySelector(".signout")?.addEventListener("submit",async e=>{
    if(!pendingWrites)return;
    e.preventDefault();const form=e.currentTarget;
    await chain;if(!failed)form.submit();
  });
  const admin = document.body.classList.contains("portal-admin");
  function route() {
    if (!admin && location.hash === "#admin") location.replace("#dashboard");
  }
  route();
  window.addEventListener("hashchange", route);
  let pending = false;
  async function verify() {
    if (pending) return;
    pending = true;
    try {
      const response = await fetch("/api/session", {cache:"no-store",headers:{"X-MusiCX-Session":session}, signal:AbortSignal.timeout(5000)});
      if (!response.ok || await response.text() !== (admin ? "admin" : "user")) {
        location.replace("/");
      }
    } catch {
      location.replace("/");
    } finally {
      pending = false;
    }
  }
  window.addEventListener("pageshow", verify);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) verify(); });
  setInterval(verify, 15000);
})();
