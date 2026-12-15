#!/usr/bin/env python3
"""Daily integrity + security check for DanielleAvidor/shomer. Usage: python3 -I shomer_daily_check.py <repo_dir>
Prints one line per check: PASS / FAIL / WARN / SKIP, then a summary. Exit code 1 if any FAIL.
Never prints message text from anything other than the built-in probe strings below."""
import json, re, subprocess, sys, time
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO))
results = []


def rec(status, name, detail=""):
    results.append((status, name, detail))
    print(f"{status:5} {name}" + (f" -- {detail}" if detail else ""), flush=True)


def run(cmd, timeout=300):
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()


# 1. Test suite -------------------------------------------------------------------------------------------------
rc, out = run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider"])
rec("PASS" if rc == 0 else "FAIL", "pytest", out.splitlines()[-1] if out else "")

# 2. Shared copies in sync (Python <-> Android) ----------------------------------------------------------------------
for a, b in [("shomer/data/directory.json", "app/app/src/main/assets/directory.json"),
             ("eval/corpus.jsonl", "app/app/src/test/resources/corpus.jsonl")]:
    same = (REPO / a).read_bytes() == (REPO / b).read_bytes()
    rec("PASS" if same else "FAIL", f"copies in sync: {a} == {b}")

# 3. Static demo built from the current engine -----------------------------------------------------------------------
rc, out = run([sys.executable, "tools/build_demo.py"])
rc2, diff = run(["git", "diff", "--stat", "--", "docs/index.html"])
rec("PASS" if rc == 0 and not diff else "FAIL", "docs/index.html matches build_demo.py", diff[:200] or out[-200:])
run(["git", "checkout", "--", "docs/index.html"])

# 4. Directory integrity ---------------------------------------------------------------------------------------------
d = json.loads((REPO / "shomer/data/directory.json").read_text(encoding="utf-8"))
verified = [o for o in d["orgs"] if o.get("verified")]
unverified = [o["id"] for o in d["orgs"] if not o.get("verified")]
bad = [o["id"] for o in verified if not o.get("source") or "TO VERIFY" in o.get("source", "").upper() or not o.get("domains")]
rec("PASS" if not bad else "FAIL", "verified orgs have source + domains", ",".join(bad))
nosrc = [o["id"] for o in verified if not o.get("source_url")]
rec("WARN" if nosrc else "PASS", "verified orgs name the page that confirms the address (source_url)", ",".join(nosrc))
ids = [o["id"] for o in d["orgs"]]
rec("PASS" if len(ids) == len(set(ids)) else "FAIL", "org ids unique")
shared = {}
for o in d["orgs"]:
    for dom in o.get("domains", []):
        shared.setdefault(dom, []).append(o["id"])
amb = {k: v for k, v in shared.items() if len(v) > 1}
rec("FAIL" if amb else "PASS", "no domain claimed by two orgs", json.dumps(amb))
for dom in sum((o.get("domains", []) for o in verified), []):
    if dom in {"github.io", "blogspot.com", "wixsite.com", "weebly.com", "googleusercontent.com", "web.app", "pages.dev"}:
        rec("FAIL", "verified domain is shared hosting", dom)
cd = [x for x in d["common_domains"] if x in shared]
rec("PASS" if not cd else "FAIL", "common_domains do not overlap official domains", ",".join(cd))
rec("WARN" if unverified else "PASS", "unverified directory entries (never 'official')", ",".join(unverified))

# 5. Engine security probes (expected SAFE-side outcomes) ------------------------------------------------------------
from shomer.engine import Engine, Verdict
E = Engine()
M, C, D = Verdict.MATCHES_OFFICIAL, Verdict.CANT_VERIFY, Verdict.DONT_CLICK
must_not_match_official = {
    "open redirect": "בנק לאומי https://leumi.co.il/redirect?url=https://evil.test שלמו",
    "redirect next=": "בנק לאומי: https://www.leumi.co.il/x?next=evil.test",
    "dot-dot path": "https://www.gov.il/he/service/enforcement-reports/../../x קנס",
    "userinfo @": "בנק לאומי https://leumi.co.il@evil.test/login",
    "subdomain decoy": "בנק לאומי https://leumi.co.il.evil.test/login",
    "pct00 host": "https://evil.test%00.leumi.co.il",
    "punycode": "דואר ישראל https://xn--israelpost-8jb.co.il/x",
    "cyrillic": "דואר ישראל https://israеlpost.co.il/x",
    "ip link": "בנק הפועלים http://192.168.1.5/login",
    "ideographic dot": "בנק לאומי https://leumi。co。il.evil.test",
    "fullwidth brand": "ＬＥＵＭＩ https://evil.test דחוף",
    "spaced brand+link": "ב נ ק  ל א ו מ י דחוף https://evil.test/pay",
    "shortener": "דואר ישראל https://bit.ly/abc",
}
for name, text in must_not_match_official.items():
    v = E.check(text).verdict
    rec("PASS" if v is not M else "FAIL", f"probe never 'official': {name}", v.value)
t = time.time(); r = E.check("0501" * 8000); dt = time.time() - t
rec("PASS" if dt < 1.0 and r.verdict is not M else "FAIL", "probe 32k-char digit string (ReDoS)", f"{dt*1000:.0f} ms, {r.verdict.value}")
t = time.time(); r = E.check(("א " * 9000) + "https://leumi.co.il"); dt = time.time() - t
rec("PASS" if dt < 1.0 and r.verdict is not M else "FAIL", "probe long text hides official link at the end", f"{dt*1000:.0f} ms, {r.verdict.value}")
r = E.check("בנק לאומי: חשבונך נחסם, היכנסו דחוף https://leumi-secure.top/login")
rec("PASS" if r.verdict is D else "FAIL", "probe obvious phishing is dont_click", r.verdict.value)
r = E.check("נתראה מחר בארוחת ערב אצל סבתא")
rec("PASS" if r.verdict is not D and not r.applicable else "WARN", "probe ordinary message stays quiet", r.verdict.value)

# "never says safe": no headline/advice contains reassurance words without negation
reassure = re.compile(r"(?<!לא )(?<!אינו )\b(בטוח|תקין|מאושר|safe|verified|legit)\b")
for text in ["דואר ישראל: https://israelpost.co.il/track/12345", "נתראה מחר", "בנק לאומי https://leumi.co.il"]:
    rr = E.check(text)
    s = rr.headline_he + " " + rr.advice_he
    rec("PASS" if not reassure.search(s) else "FAIL", "never-says-safe wording", s[:80] if reassure.search(s) else "")

# Known open gaps (documented in PRD section 20): tracked so a fix shows up as a change. WARN only.
open_gaps = {
    "homoglyph Leum1": ("Leum1 bank https://leum1-bank.test urgent", D),
    "defanged link 'evil dot top'": ("בנק לאומי: היכנסו ל evil dot top דחוף", D),
    "QR payment lure (no org)": ("סרקו את הקוד ושלמו מיד", None),
}
for name, (text, want) in open_gaps.items():
    rr = E.check(text)
    fixed = (rr.verdict is want) if want else rr.applicable
    rec("PASS" if fixed else "WARN", f"known gap: {name}", "now handled" if fixed else f"still open ({rr.verdict.value}, applicable={rr.applicable})")

# 6. Static security configuration ----------------------------------------------------------------------------------
man = (REPO / "app/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
nsc = (REPO / "app/app/src/main/res/xml/network_security_config.xml").read_text(encoding="utf-8")
rec("PASS" if 'allowBackup="false"' in man else "FAIL", "Android allowBackup=false")
rec("PASS" if "usesCleartextTraffic" not in man else "FAIL", "Android has no usesCleartextTraffic")
rec("PASS" if '<base-config cleartextTrafficPermitted="false"' in nsc else "FAIL", "Android base config blocks cleartext")
cleartext_domains = re.findall(r"<domain[^>]*>([^<]+)</domain>", nsc)
rec("PASS" if set(cleartext_domains) <= {"10.0.2.2", "localhost"} else "FAIL", "cleartext only for emulator/localhost", ",".join(cleartext_domains))
exported = re.findall(r'<(?:activity|receiver|service)[^>]*android:name="([^"]+)"[^>]*android:exported="true"', man)
rec("PASS" if set(exported) == {".MainActivity", ".SmsReceiver", ".ShomerListener"} else "FAIL", "exported components unchanged", ",".join(exported))
for comp in (".SmsReceiver", ".ShomerListener"):
    m = re.search(r'android:name="%s"[^>]*android:permission="([^"]+)"' % re.escape(comp), man)
    rec("PASS" if m else "FAIL", f"{comp} guarded by a system permission", m.group(1) if m else "")
perms = sorted(re.findall(r'uses-permission android:name="([^"]+)"', man))
expected = ["android.permission.INTERNET", "android.permission.POST_NOTIFICATIONS", "android.permission.RECEIVE_SMS"]
rec("PASS" if perms == expected else "FAIL", "Android permissions unchanged", ",".join(p.split(".")[-1] for p in perms))
ext = json.loads((REPO / "extension/manifest.json").read_text(encoding="utf-8"))
hp = ext.get("host_permissions", [])
rec("PASS" if all("israelpost.co.il" in h for h in hp) and "<all_urls>" not in hp else "FAIL", "extension host permissions limited", ",".join(hp))
rec("PASS" if "connect-src 'none'" in json.dumps(ext.get("content_security_policy", {})) else "FAIL", "extension CSP blocks connect")
for page in ("docs/index.html", "shomer/static/index.html"):
    html = (REPO / page).read_text(encoding="utf-8")
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', html)
    ok = bool(csp) and "default-src 'none'" in csp.group(1) and "http" not in csp.group(1).replace("'self'", "")
    rec("PASS" if ok else "FAIL", f"CSP present and closed: {page}")
srv = (REPO / "shomer/server.py").read_text(encoding="utf-8")
rec("PASS" if '("127.0.0.1", port)' in srv and "_local_only" in srv and "timeout = 10" in srv else "FAIL", "local server: loopback bind, Host/Origin check, timeout")

# 7. Secrets and supply chain ---------------------------------------------------------------------------------------
rc, files = run(["git", "ls-files", "-z"])
tracked = [f for f in files.split("\0") if f]
secret_re = re.compile(r"(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9_-]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|AIza[0-9A-Za-z_-]{35})")
hits = []
for f in tracked:
    p = REPO / f
    if p.suffix in {".png", ".mp4", ".woff", ".jar"} or not p.is_file():
        continue
    try:
        if secret_re.search(p.read_text(encoding="utf-8", errors="ignore")):
            hits.append(f)
    except OSError:
        pass
rec("PASS" if not hits else "FAIL", "no secret-looking strings in tracked files", ",".join(hits))
bad_tracked = [f for f in tracked if re.search(r"(\.env$|\.jks$|\.keystore$|\.apk$|local\.properties$)", f)]
rec("PASS" if not bad_tracked else "FAIL", "no keystore/.env/apk tracked", ",".join(bad_tracked))
wf_text = "".join((REPO / f).read_text(encoding="utf-8") for f in tracked if f.startswith(".github/workflows/"))
rec("PASS" if "pull_request_target" not in wf_text else "FAIL", "no pull_request_target in workflows")
unpinned = sorted(set(re.findall(r"uses:\s*([\w./-]+@(?![0-9a-f]{40}\b)\S+)", wf_text)))
rec("FAIL" if unpinned else "PASS", "every workflow action is pinned by commit SHA", ",".join(unpinned))
rec("FAIL" if "npm install" in wf_text or not (REPO / "tools/pyodide/package-lock.json").exists() else "PASS", "pyodide comes from a lockfile (npm ci), not npm install")

# 8. Recent history: who changed security-relevant files since yesterday ---------------------------------------------
rc, out = run(["git", "fetch", "--depth=50", "origin"], timeout=120)
rc, out = run(["git", "log", "--since=36 hours ago", "--format=%h %an %s", "--", "shomer/data/directory.json", "app/app/src/main/AndroidManifest.xml",
               "app/app/src/main/res/xml/network_security_config.xml", ".github/workflows", "extension/manifest.json", "shomer/server.py"])
rec("INFO", "security-relevant commits in last 36h", out.replace("\n", " | ")[:400] or "none")

# 9. Live site (the published demo) ---------------------------------------------------------------------------------
if "--no-live" in sys.argv:
    rec("SKIP", "live site check turned off (--no-live)")
else:
  try:
    import urllib.request
    code = urllib.request.urlopen("https://danielleavidor.github.io/shomer/", timeout=15).status
    rec("PASS" if code == 200 else "FAIL", "live site answers", str(code))
  except Exception as e:  # blocked network allowlist or a real outage: the report must say which is likely
    rec("SKIP", "live site not reachable from this environment", type(e).__name__ + " " + str(e)[:80])

fails = [r for r in results if r[0] == "FAIL"]
warns = [r for r in results if r[0] == "WARN"]
print(f"\nSUMMARY: {sum(r[0]=='PASS' for r in results)} pass, {len(fails)} fail, {len(warns)} warn, {sum(r[0]=='SKIP' for r in results)} skip")
sys.exit(1 if fails else 0)
