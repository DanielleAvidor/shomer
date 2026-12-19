"""Export the evaluation corpus run to CSV files for Power BI.

Runs the engine over eval/corpus.jsonl and writes three UTF-8 (with BOM) CSV files:
  messages.csv  one row per message
  signals.csv   one row per (message, content signal)
  summary.csv   ready-made counts by kind, category and verdict

Standard library only. It does not change the engine, the corpus or the tests.
The corpus is synthetic and was written by the project author, who also wrote the rules (some messages were
added after a reviewer found them, and the engine was fixed until they passed). These files describe what was
tested, not real-world accuracy. `expected` records the accepted result, so `is_correct` is true for every
row by construction: do not show it as a score.

Usage:  python tools/powerbi/export_eval.py [output_dir]      (default: tools/powerbi/out)
"""
import csv
import datetime
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))
from shomer.agent import should_alert  # noqa: E402
from shomer.engine import Engine, Verdict  # noqa: E402

CORPUS = ROOT / "eval" / "corpus.jsonl"
DIRECTORY = ROOT / "shomer" / "data" / "directory.json"

# Ordered rules: the first match on the corpus note decides the category. Rules are written against the
# note text, so a new corpus row with a new kind of note falls to the data-based fallback below.
NOTE_RULES = [
    ("@ trick", r"@ trick"),
    ("punycode", r"punycode"),
    ("QR lure", r"\bqr\b"),
    ("raw IP address", r"ip address|ipv6"),
    ("hidden or odd characters", r"cyrillic|fullwidth|invisible|spread with spaces|digit used as a letter|'dot'|\(dot\)|letters mixed with digits"),
    ("official link with pressure", r"official (?:domain|link) (?:but|plus)|official link carries|pressures and asks|payment request is not a match|refund promise"),
    ("unknown or unrelated organization", r"unrelated organization|not in directory"),
    ("official domain, redirect or path trick", r"open redirect|dot-dot|restricted|gov\.il is shared|shared, only|short parameter"),
    ("shortener", r"shorten|short link"),
    ("official link with pressure", r"^the same without the quotation"),
    ("no link (content only)", r"no link|without a link|without link|impersonation"),
    ("lookalike domain", r"lookalike|subdomain prefix|claims org, link elsewhere|brand lookalike|fine pattern|debt-message pattern|'gift' campaign"),
]


VERDICT_HE = {"dont_click": "אל תלחצו", "cant_verify": "לא ניתן לאמת", "matches_official": "תואם לאתר הרשמי", "not_applicable": "אין מה לבדוק"}
VERDICT_ORDER = {"dont_click": 1, "cant_verify": 2, "matches_official": 3, "not_applicable": 4}
SIGNAL_HE = {"urgency": "דחיפות", "threat": "איום", "credentials": "פרטי כניסה", "prize": "פרס", "payment": "תשלום",
             "family": "בקשת כסף ממשפחה", "family_intro": "היכרות משפחתית", "staff": "נציג רשמי", "install": "התקנה", "qr": "קוד QR"}
# category -> (Hebrew name, Hebrew group used for charts; groups keep every bar above one or two messages)
CATEGORY_HE = {
    "lookalike domain": ("כתובת שמחקה אתר רשמי", "כתובת שמחקה אתר רשמי"),
    "@ trick": ("טריק @", "כתובת מוסווית"),
    "punycode": ("punycode", "כתובת מוסווית"),
    "raw IP address": ("מספר IP במקום שם", "כתובת מוסווית"),
    "hidden or odd characters": ("תווים מוסתרים בכתובת", "כתובת מוסווית"),
    "shortener": ("קישור מקוצר", "קישור מקוצר"),
    "no link (content only)": ("בלי קישור", "בלי קישור, נתפסה לפי הניסוח"),
    "QR lure": ("פיתוי לסרוק קוד QR", "בלי קישור, נתפסה לפי הניסוח"),
    "official link with pressure": ("כתובת אמיתית עם לחץ", "כתובת אמיתית של גוף רשמי, עם לחץ או הפניה"),
    "official domain, redirect or path trick": ("כתובת אמיתית עם הפניה", "כתובת אמיתית של גוף רשמי, עם לחץ או הפניה"),
    "unknown or unrelated organization": ("גוף לא מוכר או כתובת של גוף אחר", "גוף לא מוכר, או כתובת של גוף אחר"),
    "legit: official address": ("לגיטימית: כתובת רשמית", "לגיטימית"),
    "legit: cannot verify": ("לגיטימית: לא ניתן לאמת", "לגיטימית"),
    "legit: nothing to check": ("לגיטימית: אין מה לבדוק", "לגיטימית"),
}
# s103-s106 were added after the product critic found them on 2026-12-15 (their notes do not all say so); see docs/PRD.md.
# Known limitation: a better fix is an explicit `origin` field in eval/corpus.jsonl.
REVIEWER_IDS = {"s103", "s104", "s105", "s106"}
BASIS_HE = {"link_and_signals": "קישור וניסוח", "link_only": "קישור בלבד", "signals_only": "ניסוח בלבד", "neither": "אף אחד"}
# the answer as a viewer sees it: the verdict, with "can't verify" split by whether the SMS policy alerts
OUTCOME = {("dont_click", True): (1, "אל תלחצו"), ("cant_verify", True): (2, "לא ניתן לאמת, עם אזהרה"),
           ("cant_verify", False): (3, "לא ניתן לאמת, בלי אזהרה"), ("matches_official", True): (4, "תואם לאתר הרשמי, עם אזהרה"),
           ("matches_official", False): (4, "תואם לאתר הרשמי"), ("not_applicable", False): (5, "אין מה לבדוק"),
           ("not_applicable", True): (5, "אין מה לבדוק"), ("dont_click", False): (1, "אל תלחצו")}


# Why a scam was not blocked, from the engine's first reason (Hebrew text the engine writes).
# (pattern, group, kind): kind "החלטה מכוונת" = the engine chose not to block on purpose; "פער לתיקון" = a gap to fix.
REASON_GROUPS = [
    (r"^הכתובת תואמת, אבל|מבקשת גם להתקשר", "כתובת אמיתית, וההודעה מבקשת כסף, פרטים או טלפון", "החלטה מכוונת"),
    (r"אתר ממשלתי כללי", "אתר ממשלתי כללי (gov.il) שלא שייך לשולח", "החלטה מכוונת"),
    (r"כוללת הפניה לכתובת אחרת", "כתובת אמיתית עם הפניה לכתובת אחרת", "פער לתיקון"),
    (r"שייך לגוף אחר|לא אומרת מי שלח", "קישור של גוף אחר, או בלי שם שולח", "פער לתיקון"),
    (r"קישור קצר", "קישור מקוצר בלי שם שולח (שומר מזהיר)", "החלטה מכוונת"),
]


def reason_group(verdict, reasons):
    if verdict in ("dont_click", "not_applicable"):
        return "", ""
    first = reasons[0] if reasons else ""
    for pattern, group, kind in REASON_GROUPS:
        if re.search(pattern, first):
            return group, kind
    return "אחר", "לבדוק"


def run_info():
    def git(*args):
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            return ""
    return {
        "run_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": git("rev-parse", "--short", "HEAD"),
        "corpus_sha256": hashlib.sha256(CORPUS.read_bytes()).hexdigest()[:12],
    }


def load_corpus():
    return [json.loads(line) for line in CORPUS.read_text(encoding="utf-8").splitlines() if line.strip()]


def link_type(result, engine):
    """official / lookalike / shortener / other / none, taking the most serious link in the message."""
    if not result.links:
        return "none"
    kinds = set()
    for link in result.links:
        host = link.host or ""
        short = host in engine.shorteners or (link.real_domain or "") in engine.shorteners
        if short:
            kinds.add("shortener")
        elif link.verdict is Verdict.MATCHES_OFFICIAL:
            kinds.add("official")
        elif link.verdict is Verdict.DONT_CLICK:
            kinds.add("lookalike")
        else:
            kinds.add("other")
    for k in ("lookalike", "shortener", "other", "official"):
        if k in kinds:
            return k
    return "other"


def categorize(row, result, ltype):
    """Returns (category, source): 'rule' if a note rule matched, 'fallback' if guessed from the engine's result."""
    note = (row.get("note") or "").lower()
    if row.get("category") and row["kind"] != "legit":
        return row["category"], "corpus"
    if row["kind"] == "legit":
        if not result.applicable:
            return "legit: nothing to check", "rule"
        if result.verdict is Verdict.MATCHES_OFFICIAL:
            return "legit: official address", "rule"
        return "legit: cannot verify", "rule"
    for name, pattern in NOTE_RULES:
        if re.search(pattern, note):
            return name, "rule"
    # fallback for corpus rows added later; the export warns about each one
    guess = {"none": "no link (content only)", "lookalike": "lookalike domain", "shortener": "shortener",
             "official": "official link with pressure"}.get(ltype, "unknown or unrelated organization")
    return guess, "fallback"


def evidence_basis(has_link, has_signals):
    if has_link and has_signals:
        return "link_and_signals"
    if has_link:
        return "link_only"
    return "signals_only" if has_signals else "neither"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    engine = Engine()
    sig_meta = {s["id"]: s for s in json.loads(DIRECTORY.read_text(encoding="utf-8"))["signals"]}

    run = run_info()
    run_id = run["run_at_utc"].replace(":", "").replace("-", "")
    rows = []
    sig_rows = []
    fallback_ids = []
    for r in load_corpus():
        res = engine.check(r["text"])
        verdict = res.verdict.value if res.applicable else "not_applicable"
        ltype = link_type(res, engine)
        note = r.get("note") or ""
        category, cat_source = categorize(r, res, ltype)
        if cat_source == "fallback":
            fallback_ids.append(r["id"])
        cat_he, group_he = CATEGORY_HE[category]
        signals = list(dict.fromkeys(res.signal_ids))  # one row per (message, signal)
        basis = evidence_basis(bool(res.links), bool(signals))
        alert = bool(should_alert(res))
        rgroup, rkind = reason_group(verdict, res.reasons_he) if r["kind"] == "scam" else ("", "")
        rows.append({
            "run_id": run_id,
            "id": r["id"],
            "kind": r["kind"],
            "origin": r.get("origin") or ("reviewer" if (r["id"] in REVIEWER_IDS or re.search(r"critic|reviewer|red-team", note, re.I)) else "author"),
            "category": category,
            "category_source": cat_source,
            "category_he": cat_he,
            "category_group_he": group_he,
            "text": r["text"],
            "expected": r["expected"],
            "actual_verdict": verdict,
            "verdict_he": VERDICT_HE[verdict],
            "verdict_order": VERDICT_ORDER[verdict],
            "is_correct": str(verdict == r["expected"]).lower(),
            "alert": str(alert).lower(),
            "alert_he": "עם אזהרה" if alert else "בלי אזהרה",
            "outcome_he": OUTCOME[(verdict, alert)][1],
            "outcome_order": OUTCOME[(verdict, alert)][0],
            "alert_chat_policy": str(bool(should_alert(res, strict=True))).lower(),
            "organization_named": str(bool(res.claimed_orgs)).lower(),
            "organizations": ";".join(res.claimed_orgs),
            "has_link": str(bool(res.links)).lower(),
            "link_type": ltype,
            "evidence_basis": basis,
            "evidence_basis_he": BASIS_HE[basis],
            "signals": ";".join(signals),
            "reasons": " | ".join(res.reasons_he),
            "first_reason": res.reasons_he[0] if res.reasons_he else "",
            "link_hosts": ";".join(dict.fromkeys(l.host or "" for l in res.links)),
            "reason_group_he": rgroup,
            "reason_kind_he": rkind,
            "note": note,
        })
        for sid in signals:
            meta = sig_meta.get(sid, {})
            sig_rows.append({"id": r["id"], "signal": sid, "signal_he": SIGNAL_HE.get(sid, sid),
                             "signal_kind": meta.get("kind", ""), "signal_weight": meta.get("weight", "")})

    # self-checks: fail loudly instead of writing numbers that do not add up
    assert rows, "the corpus is empty"
    assert len({r["id"] for r in rows}) == len(rows), "duplicate message ids in the corpus"
    assert len(sig_rows) == sum(len([x for x in r["signals"].split(";") if x]) for r in rows), "signal rows do not match the messages"
    assert all(r["category"] and r["verdict_he"] for r in rows), "a row has no category or verdict"
    assert all(r["category"] in CATEGORY_HE for r in rows), "a category has no Hebrew name in CATEGORY_HE"

    def write(name, fields, data):
        with open(out / name, "w", encoding="utf-8-sig", newline="") as f:  # utf-8-sig = UTF-8 with BOM
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(data)

    write("messages.csv", list(rows[0].keys()), rows)
    kinds_count = Counter(r["kind"] for r in rows)
    write("run.csv", ["run_id", "run_at_utc", "git_commit", "corpus_sha256", "messages", "scams", "legit"],
          [{"run_id": run_id, **run, "messages": len(rows), "scams": kinds_count["scam"], "legit": kinds_count["legit"]}])
    write("signals.csv", ["id", "signal", "signal_he", "signal_kind", "signal_weight"], sig_rows)

    summary = []
    by_kind = Counter((r["kind"], r["actual_verdict"]) for r in rows)
    for (kind, verdict), n in sorted(by_kind.items()):
        summary.append({"grouping": "kind_by_verdict", "kind": kind, "category": "", "actual_verdict": verdict, "messages": n})
    by_cat = Counter((r["kind"], r["category"], r["actual_verdict"]) for r in rows)
    for (kind, cat, verdict), n in sorted(by_cat.items()):
        summary.append({"grouping": "category_by_verdict", "kind": kind, "category": cat, "actual_verdict": verdict, "messages": n})
    by_alert = Counter((r["kind"], r["alert"]) for r in rows)
    for (kind, alert), n in sorted(by_alert.items()):
        summary.append({"grouping": "kind_by_alert:" + alert, "kind": kind, "category": "", "actual_verdict": "", "messages": n})
    write("summary.csv", ["grouping", "kind", "category", "actual_verdict", "messages"], summary)

    kinds = Counter(r["kind"] for r in rows)
    print(f"wrote {len(rows)} messages ({kinds['scam']} scam, {kinds['legit']} legit), {len(sig_rows)} signal rows to {out}")
    other = [r["id"] for r in rows if r["reason_group_he"] == "אחר"]
    if other:
        print("WARNING: no REASON_GROUPS pattern matched these unblocked messages: " + ", ".join(other), file=sys.stderr)
    if fallback_ids:
        print("WARNING: no note rule matched these rows, so their category was guessed from the engine's result "
              "(category_source = fallback). Check them or add a rule: " + ", ".join(fallback_ids), file=sys.stderr)


if __name__ == "__main__":
    main()
