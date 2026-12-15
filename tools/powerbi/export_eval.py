"""Export the evaluation corpus run to CSV files for Power BI.

Runs the engine over eval/corpus.jsonl and writes three UTF-8 (with BOM) CSV files:
  messages.csv  one row per message
  signals.csv   one row per (message, content signal)
  summary.csv   ready-made counts by kind, category and verdict

Standard library only. It does not change the engine, the corpus or the tests.
The corpus is synthetic and was written by the project author, so these files describe what was tested,
not real-world accuracy.

Usage:  python tools/powerbi/export_eval.py [output_dir]      (default: tools/powerbi/out)
"""
import csv
import json
import re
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
    ("unknown organization", r"unrelated organization|not in directory"),
    ("official domain, redirect or path trick", r"open redirect|dot-dot|restricted|gov\.il is shared|shared, only|short parameter"),
    ("shortener", r"shortener|short link"),
    ("lookalike domain", r"lookalike|subdomain prefix|claims org, link elsewhere|brand lookalike|fine pattern|debt-message pattern"),
]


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
    note = row["note"].lower()
    if row["kind"] == "legit":
        if not result.applicable:
            return "legit: nothing to check"
        if result.verdict is Verdict.MATCHES_OFFICIAL:
            return "legit: official address"
        return "legit: cannot verify"
    for name, pattern in NOTE_RULES:
        if re.search(pattern, note):
            return name
    # fallback from what the engine saw, for corpus rows added later
    if ltype == "none":
        return "no link (content only)"
    if ltype == "lookalike":
        return "lookalike domain"
    if ltype == "shortener":
        return "shortener"
    if ltype == "official":
        return "official link with pressure"
    return "unknown organization"


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    engine = Engine()
    sig_meta = {s["id"]: s for s in json.loads(DIRECTORY.read_text(encoding="utf-8"))["signals"]}

    rows = []
    sig_rows = []
    for r in load_corpus():
        res = engine.check(r["text"])
        verdict = res.verdict.value if res.applicable else "not_applicable"
        ltype = link_type(res, engine)
        correct = verdict == r["expected"]
        rows.append({
            "id": r["id"],
            "kind": r["kind"],
            "category": categorize(r, res, ltype),
            "text": r["text"],
            "expected": r["expected"],
            "actual_verdict": verdict,
            "is_correct": str(correct).lower(),
            "alert": str(bool(should_alert(res))).lower(),
            "alert_chat_policy": str(bool(should_alert(res, strict=True))).lower(),
            "organization_named": str(bool(res.claimed_orgs)).lower(),
            "organizations": ";".join(res.claimed_orgs),
            "has_link": str(bool(res.links)).lower(),
            "link_type": ltype,
            "signals": ";".join(res.signal_ids),
            "reasons": " | ".join(res.reasons_he),
            "note": r["note"],
        })
        for sid in res.signal_ids:
            meta = sig_meta.get(sid, {})
            sig_rows.append({"id": r["id"], "signal": sid, "signal_kind": meta.get("kind", ""), "signal_weight": meta.get("weight", "")})

    def write(name, fields, data):
        with open(out / name, "w", encoding="utf-8-sig", newline="") as f:  # utf-8-sig = UTF-8 with BOM
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(data)

    write("messages.csv", list(rows[0].keys()), rows)
    write("signals.csv", ["id", "signal", "signal_kind", "signal_weight"], sig_rows)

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


if __name__ == "__main__":
    main()
