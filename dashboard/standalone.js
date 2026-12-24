"use strict";
const field = id => document.getElementById(id);
function paint(data, now) {
  const s = data.services || {};
  const fresh = Boolean(s.sender && s.next_at + 15000 >= now);
  const live = Boolean(data.live);
  const backup = live && (data.fallback || (fresh && s.mode === "fallback"));
  const ready = live && fresh && !backup;
  field("signal").textContent = !live ? "Kein Signal" : backup ? "Ersatzprogramm" :
    ready ? "Auf Sendung" : "Signal ohne aktuellen Planstatus";
  field("signal").dataset.live = String(ready);
  field("song").textContent = ready ? [data.artist,data.title].filter(Boolean).join(" · ") || "Titel ohne Angaben" :
    backup ? "Die lokale Reserve läuft." : "Keine aktuellen Titelangaben";
  const minutes = ready && Number.isFinite(s.reserve_ms) ? Math.floor(s.reserve_ms / 60000) : null;
  field("reserve").textContent = minutes === null ? "–" : Math.floor(minutes / 60)+" h "+minutes % 60+" min";
  field("buffer").value = minutes === null ? 0 : minutes / 60;
  field("space").textContent = fresh && Number.isFinite(s.free_percent) ? s.free_percent.toFixed(1)+" %" : "–";
  field("audience").textContent = live ? data.listeners ?? "–" : "–";
  const notes = [];
  if (ready && minutes !== null) notes.push(minutes < 2880 ? "Weniger als 48 Stunden geplant. Plan erneuern." : "Mindestens 48 Stunden geplant.");
  if (fresh && Number.isFinite(s.free_percent) && s.free_percent < 20) notes.push("Weniger als 20 % Speicher frei.");
  field("note").textContent = notes.join(" ") || "Programmreserve erst bei aktivem Plan messbar.";
  field("versions").textContent = "Zuletzt gemeldet · Core "+(s.core || "unbekannt")+" · Sender "+(s.sender || "unbekannt");
  field("stamp").textContent = "Abfrage "+new Date(now).toLocaleTimeString("de-CH");
}
async function refresh() {
  try {
    const r = await fetch("/api/status", {cache:"no-store",signal:AbortSignal.timeout(4500)});
    if (!r.ok) throw Error();
    paint(await r.json(), Date.now());
    const job = field("transfer");
    if (job) {
      job.hidden = true;
      try {
        const j = await (await fetch("/api/transfer",{cache:"no-store",signal:AbortSignal.timeout(2000)})).json();
        if (j.phase) {
          job.textContent = [j.phase, j.done+"/"+j.total+" Dateien", Math.ceil(j.remaining/1024)+" KiB im aktuellen Titel offen",
            j.errors+" Fehler", j.conflicts+" Konflikte", "Stand "+new Date(j.at*1000).toLocaleString("de-CH")].join(" · ");
          job.hidden = false;
        }
      } catch {}
    }
  } catch {
    paint({}, Date.now());
    field("signal").textContent = "Monitor nicht erreichbar";
  } finally {
    setTimeout(refresh, 5000);
  }
}
refresh();
