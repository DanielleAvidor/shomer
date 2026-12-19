"""The Power BI export (tools/powerbi/export_eval.py) must agree with the evaluation and keep its columns stable."""
import csv
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COLUMNS = ["run_id", "id", "kind", "origin", "category", "category_source", "category_he", "category_group_he", "text",
           "expected", "actual_verdict", "verdict_he", "verdict_order", "is_correct", "alert", "alert_he", "outcome_he",
           "outcome_order", "alert_chat_policy", "organization_named", "organizations", "has_link", "link_type",
           "evidence_basis", "evidence_basis_he", "signals", "reasons", "first_reason", "link_hosts", "reason_group_he",
           "reason_kind_he", "note"]


def _export(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "tools/powerbi/export_eval.py"), str(tmp_path)], check=True, capture_output=True)
    rows = list(csv.DictReader(open(tmp_path / "messages.csv", encoding="utf-8-sig")))
    return rows


def test_columns_are_stable_and_files_have_a_bom(tmp_path):
    rows = _export(tmp_path)
    assert list(rows[0].keys()) == COLUMNS
    for name in ("messages.csv", "signals.csv", "summary.csv", "run.csv"):
        assert (tmp_path / name).read_bytes()[:3] == b"\xef\xbb\xbf", name


def test_counts_match_the_corpus_and_every_row_is_explained(tmp_path):
    rows = _export(tmp_path)
    corpus = [json.loads(l) for l in open(ROOT / "eval/corpus.jsonl", encoding="utf-8") if l.strip()]
    assert len(rows) == len(corpus)
    assert all(r["is_correct"] == "true" for r in rows)  # expected records the accepted answer: a regression check
    assert all(r["category_source"] in ("corpus", "rule") for r in rows)  # nothing guessed
    unblocked = [r for r in rows if r["kind"] == "scam" and r["actual_verdict"] != "dont_click"]
    assert unblocked and all(r["reason_group_he"] and r["reason_group_he"] != "אחר" for r in unblocked)
    assert not [r for r in rows if r["kind"] == "scam" and r["alert"] == "false"]  # no scam passes in silence
