"""Builds docs/index.html: the demo page as a single static site (no server), for GitHub Pages.

The page is the same file the local server serves (shomer/static/index.html). Here the /api calls are answered in the
browser from results the real Python engine produced for the example messages, so what you see is real engine output,
and any other message is checked in the browser by the same Python engine, run with Pyodide (the site workflow copies Pyodide and the
engine files next to the page). Run:  python tools/build_demo.py
"""
import json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from shomer.agent import should_alert
from shomer.engine import Engine

html = (ROOT / "shomer/static/index.html").read_text(encoding="utf-8")
texts = re.findall(r'\bt:"((?:[^"\\]|\\.)*)"', html)                       # the lock-screen simulation
block = html[html.index("const EX = ["):].split("];")[0]
texts += [json.loads(s) for s in re.findall(r'^\s*("(?:[^"\\]|\\.)*")', block, re.M)]  # the "try an example" chips
texts = [json.loads('"' + t + '"') if "\\" in t and not t.startswith('"') else t for t in texts]

eng = Engine()
table = {}
for t in dict.fromkeys(texts):
    r = eng.check(t)
    d = r.to_dict()
    d["alert"] = should_alert(r, strict=False)
    d["alert_strict"] = should_alert(r, strict=True)
    d["event_id"] = None
    table[t] = d

SHIM = """<script>
/* Static demo: answers the page's /api calls in the browser from results the real engine produced for the examples. */
(() => {
  const T = %s;
  const json = (o, s = 200) => new Response(JSON.stringify(o), {status: s, headers: {"Content-Type": "application/json"}});
  const unknown = {applicable: false, verdict: "cant_verify", headline_he: "לא הצלחנו להשלים את הבדיקה כאן",
    advice_he: "הדפדפן לא הצליח לטעון את מנוע הבדיקה. אפשר לרענן את הדף ולנסות שוב, או לבחור אחת מההודעות לדוגמה. אם משהו מדאיג אתכם בהודעה, אל תלחצו ושאלו מישהו מהמשפחה.",
    reasons_he: [], links: [], claimed_orgs: [], signals_he: [], signal_ids: [], steps_he: [], certain: false};
  const realFetch = window.fetch.bind(window);
  /* The full check: the Python engine itself, running in this browser through Pyodide (same files as the app's reference engine). Loaded in the background. */
  let engine = null;
  const loadEngine = () => engine || (engine = (async () => {
    await new Promise((ok, bad) => { const s = document.createElement("script"); s.src = "pyodide/pyodide.js"; s.onload = ok; s.onerror = bad; document.head.appendChild(s); });
    const py = await loadPyodide({indexURL: "pyodide/"});
    const files = ["shomer/__init__.py", "shomer/engine.py", "shomer/agent.py", "shomer/data/directory.json"];
    py.FS.mkdirTree("/app/shomer/data");
    for (const f of files) { const r = await realFetch("engine/" + f); if (!r.ok) throw new Error(f); py.FS.writeFile("/app/" + f, await r.text()); }
    py.runPython(`
import sys, json
sys.path.insert(0, "/app")
from shomer.engine import Engine
from shomer.agent import should_alert
_E = Engine("/app/shomer/data/directory.json")
def _check(text):
    r = _E.check(text)
    d = r.to_dict()
    d["alert"] = should_alert(r, strict=False)
    d["alert_strict"] = should_alert(r, strict=True)
    d["event_id"] = None
    return json.dumps(d, ensure_ascii=False)
`);
    const check = py.globals.get("_check");
    return t => JSON.parse(check(t));
  })());
  const mine = [];
  window.__shomerEngine = loadEngine;
  setTimeout(() => loadEngine().catch(() => {}), 1500);
  const runFull = async text => {
    const timeout = new Promise((_, bad) => setTimeout(() => bad(new Error("timeout")), 120000));
    try { const c = await Promise.race([loadEngine(), timeout]); return c(text); } catch (e) { engine = null; return null; }
  };
  window.fetch = async (u, o = {}) => {
    if (!String(u).startsWith("/api/")) return realFetch(u, o);
    const body = o.body ? JSON.parse(o.body) : {};
    if (u === "/api/ingest" || u === "/api/check") {
      let r = T[body.text];
      if (!r && body.text) r = await runFull(body.text);
      if (!r) return json(u === "/api/check" ? unknown : {error: true}, u === "/api/check" ? 200 : 500);
      const out = {...r}; out.alert = body.channel === "sms" ? r.alert : r.alert_strict;
      if (r.applicable !== false || r.verdict) mine.unshift({id: Date.now(), ts: Math.floor(Date.now() / 1000), verdict: r.verdict, org: "", host: (r.links && r.links[0] && r.links[0].host) || "", tapped: false, handled: false, certain: !!r.certain});
      return json(out);
    }
    if (u === "/api/recent-mine") return json({recent: mine, settings: {name: "", relation: "", consented: false, external_ai: false}});
    if (u === "/api/guardian") {
      const now = Math.floor(Date.now() / 1000);
      return json({counts: {dont_click: 1, cant_verify: 1, matches_official: 1},
        alerts: [{id: 1, ts: now - 240, verdict: "dont_click", org: "דואר ישראל", host: "israelpost.paliet.top", tapped: false, handled: false, certain: true}],
        recent: [
          {id: 3, ts: now - 1500, verdict: "matches_official", org: "", host: "", tapped: false, handled: false, certain: false},
          {id: 2, ts: now - 900, verdict: "cant_verify", org: "", host: "", tapped: false, handled: false, certain: false},
          {id: 1, ts: now - 240, verdict: "dont_click", org: "דואר ישראל", host: "israelpost.paliet.top", tapped: false, handled: false, certain: true}],
        settings: {name: "סבתא רחל", relation: "סבתא", consented: true, external_ai: false}});
    }
    if (u === "/api/settings") return json({name: body.name || "", relation: body.relation || "", consented: !!body.consented, external_ai: false});
    return json({ok: true});
  };
})();
</script>
""" % json.dumps(table, ensure_ascii=False)

out = html.replace("/static/fonts/", "fonts/")
# On the static site the "recently checked" list shows only what this visitor checked, never invented entries.
_old = 'g = await get("/api/guardian"); } catch (e) { return; } settings = g.settings;'
assert _old in out
out = out.replace(_old, 'g = await get("/api/recent-mine"); } catch (e) { return; }', 1)
# WebAssembly (Pyodide) needs this one extra permission; eval of strings stays blocked.
out = out.replace("script-src 'self' 'unsafe-inline'", "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'", 1)
out = out.replace("<script>", SHIM + "<script>", 1)
dest = ROOT / "docs"
(dest / "fonts").mkdir(exist_ok=True)
for f in (ROOT / "shomer/static/fonts").glob("*.woff"):
    shutil.copy(f, dest / "fonts" / f.name)
(dest / "index.html").write_text(out, encoding="utf-8")
(dest / ".nojekyll").write_text("")
print(f"docs/index.html written, {len(table)} messages precomputed, {sum(d['alert'] for d in table.values())} alert on SMS")
