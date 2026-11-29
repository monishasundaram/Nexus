import csv
import io
import json

from app.engine.compare import compare
from app.engine.sensitivity import run_sweep
from app.reports.build import build_report
from app.reports.render import csv_safe, pdf_text, render_csv, render_json, render_pdf
from helpers8 import payload_for


def report(extra_analyses=None, comparisons=None):
    payload, ids = payload_for(0)
    return build_report(payload, extra_analyses or [], comparisons or [], "2026-01-01T00:00:00+00:00"), payload, ids


def test_report_contains_the_required_sections_from_the_stored_result():
    r, payload, _ = report()
    for key in ("identifiers", "baseline", "events", "summary", "affected_nodes", "traces", "warnings", "assumptions",
                "limitations", "formula", "methodology", "provenance", "comparisons", "sensitivity", "explanation", "disclaimer"):
        assert key in r
    assert r["identifiers"]["scenario_name"] == "Primary electricity supply failure" and r["identifiers"]["base_hash"] == "abc123"
    assert r["summary"]["impact_score"] == payload["result"]["metrics"]["impact_score"] == 0.45522
    assert len(r["affected_nodes"]) == 14 and len(r["node_results"]) == 21
    assert r["baseline"]["nodes_by_category"]["building"] == 8 and "21 nodes and 50 connections" in r["baseline"]["description"]
    assert r["events"][0]["label"].startswith("Infrastructure failure on 'Primary Grid Supply'")
    assert r["unserved"]["electricity (kW)"]["scenario"] == 470
    kinds = [p["kind"] for p in r["provenance"]]
    assert "Synthetic data" in kinds and "AI-generated text" in kinds
    assert next(p for p in r["provenance"] if p["kind"] == "AI-generated text")["text"].startswith("None")
    assert r["explanation"]["mode"] == "deterministic"


def test_a_non_demo_environment_is_not_called_synthetic():
    payload, _ = payload_for(0)
    payload["snapshot"]["environment"]["is_demo"] = False
    r = build_report(payload, [], [], "t")
    assert "Synthetic data" not in [p["kind"] for p in r["provenance"]]
    assert "not validated" in next(p for p in r["provenance"] if p["kind"] == "Environment data")["text"]


def test_sensitivity_and_comparison_sections():
    payload, ids = payload_for(0)
    gen = ids["Backup Diesel Generator"]
    sweep = run_sweep(payload["snapshot"]["nodes"], payload["snapshot"]["edges"], payload["snapshot"]["events"],
                      [{"kind": "capacity", "target_id": gen, "values": [0, 400, 800]}])
    a, _ = payload_for(2, sim_id=2)
    cmp_ = {"id": 9, **compare([payload, a])}
    r = build_report(payload, [{"id": 3, "created_at": "t", "result": sweep}], [cmp_], "t")
    s = r["sensitivity"][0]
    assert s["kind"] == "sweep" and s["parameters"][0]["values_tested"] == [0, 400, 800] and s["ranking"]
    assert any("not a ranking of real-world importance" in n for n in s["notes"])
    c = r["comparisons"][0]
    assert c["id"] == 9 and [x["id"] for x in c["simulations"]] == [1, 2] and c["metrics"] and c["explanations"]
    assert "Sweep #3" in " ".join(f["text"] for f in r["explanation"]["facts"])


def test_json_round_trips_exactly():
    r, _, _ = report()
    assert json.loads(render_json(r)) == r


def test_csv_has_one_row_per_node_and_opens_in_excel():
    r, _, _ = report()
    raw = render_csv(r)
    assert raw.startswith(b"\xef\xbb\xbf")                              # byte-order mark so Excel reads UTF-8
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    assert rows[0][:6] == ["simulation_id", "scenario", "scenario_version", "model_version", "node_id", "node"]
    assert len(rows) == 22
    sub = next(x for x in rows if x[5] == "Main Substation")
    assert sub[6] == "electricity" and float(sub[9]) == 0.405063 and sub[13] == "indirect" and sub[0] == "1"


def test_csv_cannot_start_a_spreadsheet_formula():
    assert csv_safe("=HYPERLINK(\"http://x\")") == "'=HYPERLINK(\"http://x\")"
    assert csv_safe("+1") == "'+1" and csv_safe("@SUM(A1)") == "'@SUM(A1)" and csv_safe("-2+3") == "'-2+3"
    assert csv_safe("Normal name") == "Normal name" and csv_safe(5) == 5
    r, _, _ = report()
    r["node_results"][0]["name"] = "=cmd|' /C calc'!A0"
    row = list(csv.reader(io.StringIO(render_csv(r).decode("utf-8-sig"))))[1]
    assert row[5].startswith("'=")


def test_csv_keeps_non_english_names():
    r, _, _ = report()
    r["node_results"][0]["name"] = "மதுரை நூலகம்"
    assert "மதுரை நூலகம்" in render_csv(r).decode("utf-8-sig")


def test_pdf_is_a_real_document_with_the_results_in_it():
    r, _, _ = report()
    pdf = render_pdf(r)
    assert pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF") and len(pdf) > 10_000
    for needle in (b"Primary electricity supply failure", b"Impact score at the peak", b"0.455", b"Main Substation",
                   b"Educational what-if simulation", b"Limitation:"):
        assert needle in pdf, needle


def test_pdf_survives_markup_and_unsupported_characters():
    r, _, _ = report()
    r["node_results"][0]["name"] = "<b>bold</b> & <script>alert(1)</script>"
    r["affected_nodes"][0]["name"] = "மதுரை → ≈ x"
    pdf = render_pdf(r)
    assert pdf.startswith(b"%PDF-") and b"<script>" not in pdf
    assert pdf_text("a → b ≈ c") == "a -&gt; b ~ c"
    assert set(pdf_text("மதுரை")) == {"?"}                              # built-in PDF fonts cannot draw Tamil; JSON and CSV keep it
    assert pdf_text(None) == ""
