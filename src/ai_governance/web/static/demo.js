// Browser-demo (GitHub Pages, specs/004-pages-demo).
// Kører den samme Python-kode som serveren i Pyodide og gemmer data i browserens IndexedDB.
// Indlæses som klassisk script FØR app.js; app.js bruger window.AIGOV_TRANSPORT i stedet for HTTP.
(() => {
  // Egen database (ikke /data), så den arkiverede demo ikke læser den nyere versions data på samme domæne
  const DB = "/aigov-old/aigov.db";
  let pyodide, demo, saving = Promise.resolve();

  const persist = () => {
    saving = saving.then(() => new Promise((ok) => pyodide.FS.syncfs(false, () => ok())));
    return saving;
  };

  const progress = (msg) => {
    const m = document.getElementById("main");
    if (m && !m.dataset.booted) m.innerHTML = `<div class="loading">${msg}</div>`;
  };

  const ready = (async () => {
    progress("Starter demo – indlæser Python i browseren (første gang tager det lidt tid)…");
    pyodide = await loadPyodide({ indexURL: new URL("pyodide/", document.baseURI).href });
    progress("Indlæser pakker…");
    await pyodide.loadPackage(["pydantic", "pyyaml", "sqlite3"]);
    progress("Indlæser vidensbase og regler…");
    const zip = await (await fetch("app.zip", { cache: "no-cache" })).arrayBuffer();
    pyodide.unpackArchive(zip, "zip", { extractDir: "/app" });
    pyodide.FS.mkdirTree("/aigov-old");
    pyodide.FS.mount(pyodide.FS.filesystems.IDBFS, {}, "/aigov-old");
    await new Promise((ok) => pyodide.FS.syncfs(true, () => ok()));
    pyodide.runPython(`
import sys
sys.path.insert(0, "/app/src")
from ai_governance.web.demo import Demo
demo = Demo("${DB}")
`);
    demo = pyodide.globals.get("demo");
    await persist();
    const m = document.getElementById("main");
    if (m) m.dataset.booted = "1";
  })();

  ready.catch((e) => {
    console.error(e);
    const m = document.getElementById("main");
    if (m) m.innerHTML = `<div class="loading">Demoen kunne ikke starte i denne browser: ${String(e.message || e).replace(/[<&]/g, "")}</div>`;
  });

  window.AIGOV_TRANSPORT = async (method, path, body) => {
    await ready;
    const out = JSON.parse(demo.handle(method, path, body === undefined ? null : JSON.stringify(body)));
    if (method !== "GET") await persist();
    return out;
  };

  const banner = () => {
    const b = document.createElement("div");
    b.className = "demo-banner";
    b.setAttribute("role", "note");
    b.innerHTML = `<strong>Demo</strong><span>Data gemmes kun i denne browser. Integrationer til ServiceNow, Decision Focus og ARIS er simulerede, og Claude-assistenten er slået fra. Brug ikke fortrolige oplysninger.</span>
      <button type="button" class="btn btn-sm">Nulstil demo</button>`;
    b.querySelector("button").addEventListener("click", async () => {
      if (!confirm("Slet dine ændringer og gendan eksempeldata?")) return;
      await ready;
      demo.reset();
      await persist();
      location.hash = "#/";
      location.reload();
    });
    document.body.prepend(b);
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", banner);
  else banner();
})();
