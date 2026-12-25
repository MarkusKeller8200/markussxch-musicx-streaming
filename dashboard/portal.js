(() => {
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
      const response = await fetch("/api/session", {cache:"no-store", signal:AbortSignal.timeout(5000)});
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
