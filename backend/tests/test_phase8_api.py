import pytest

from app import config
from app.database import get_db
from app.main import app
from app.models import Report, Simulation


@pytest.fixture(autouse=True)
def reports_dir(tmp_path, monkeypatch):
    d = tmp_path / "reports"
    monkeypatch.setattr(config, "REPORTS_DIR", d)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return d


def db():
    return next(app.dependency_overrides[get_db]())


def campus(client):
    env = client.post("/api/demo/campus").json()
    sc = {s["name"]: s for s in client.post(f"/api/environments/{env['id']}/demo-scenarios").json()}
    nodes = {n["name"]: n for n in client.get(f"/api/environments/{env['id']}").json()["nodes"]}
    return sc, nodes


def simulate(client, sc, name="Primary electricity supply failure"):
    r = client.post(f"/api/scenarios/{sc[name]['id']}/simulate")
    assert r.status_code == 201, r.text
    return r.json()["id"]


def files(d):
    return sorted(p.name for p in d.iterdir()) if d.exists() else []


# ---------- reports ----------
def test_preview_is_built_from_the_stored_result_and_stores_nothing(client, reports_dir):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    r = client.get(f"/api/simulations/{sid}/report")
    assert r.status_code == 200
    rep = r.json()
    assert rep["summary"]["impact_score"] == 0.45522 and rep["identifiers"]["simulation_id"] == sid
    assert rep["assumptions"] and rep["limitations"] and rep["formula"] and rep["methodology"]
    assert files(reports_dir) == [] and client.get(f"/api/simulations/{sid}/reports").json() == []


@pytest.mark.parametrize("fmt, ctype, magic", [("json", "application/json", b"{"), ("csv", "text/csv", b"\xef\xbb\xbf"),
                                               ("pdf", "application/pdf", b"%PDF-")])
def test_generate_store_and_download(client, reports_dir, fmt, ctype, magic):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    r = client.post(f"/api/simulations/{sid}/reports", json={"format": fmt})
    assert r.status_code == 201, r.text
    rec = r.json()
    assert rec["format"] == fmt and rec["available"] and rec["size_bytes"] > 100 and len(files(reports_dir)) == 1
    d = client.get(rec["download_url"])
    assert d.status_code == 200 and d.headers["content-type"].startswith(ctype) and d.content.startswith(magic)
    assert d.headers["content-disposition"] == f'attachment; filename="nexus-simulation-{sid}-report-{rec["id"]}.{fmt}"'
    assert d.headers["x-content-type-options"] == "nosniff" and d.headers["cache-control"] == "no-store"
    assert len(d.content) == rec["size_bytes"]
    assert [x["id"] for x in client.get(f"/api/simulations/{sid}/reports").json()] == [rec["id"]]


def test_a_stored_report_is_a_snapshot_of_that_moment(client):
    sc, nodes = campus(client)
    sid = simulate(client, sc)
    rec = client.post(f"/api/simulations/{sid}/reports", json={"format": "json"}).json()
    before = client.get(rec["download_url"]).content
    client.patch(f"/api/nodes/{nodes['Backup Diesel Generator']['id']}", json={"capacity": 5})
    assert client.get(rec["download_url"]).content == before


def test_bad_requests(client):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    assert client.post(f"/api/simulations/{sid}/reports", json={"format": "docx"}).status_code == 422
    assert client.post(f"/api/simulations/{sid}/reports", json={}).status_code == 422
    assert client.post("/api/simulations/999/reports", json={"format": "json"}).status_code == 404
    assert client.get("/api/simulations/999/report").status_code == 404
    assert client.get("/api/reports/999/download").status_code == 404
    assert client.delete("/api/reports/999").status_code == 404


def test_a_failed_simulation_has_no_report_and_no_explanation(client):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    s = db()
    good = s.get(Simulation, sid)
    s.add(Simulation(scenario_id=good.scenario_id, scenario_version=1, baseline_snapshot={}, model_version="1.0.0",
                     status="failed", error_summary="x"))
    s.commit()
    bad = max(x["id"] for x in client.get("/api/simulations").json())
    assert bad != sid
    assert client.get(f"/api/simulations/{bad}/report").status_code == 409
    assert client.post(f"/api/simulations/{bad}/reports", json={"format": "pdf"}).status_code == 409
    assert client.post(f"/api/simulations/{bad}/explain", json={"kind": "summary"}).status_code == 409


def test_delete_removes_the_row_and_the_file(client, reports_dir):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    rec = client.post(f"/api/simulations/{sid}/reports", json={"format": "csv"}).json()
    assert client.delete(f"/api/reports/{rec['id']}").status_code == 204
    assert files(reports_dir) == [] and client.get(rec["download_url"]).status_code == 404


def test_deleting_the_simulation_removes_its_report_files(client, reports_dir):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    client.post(f"/api/simulations/{sid}/reports", json={"format": "csv"})
    client.post(f"/api/simulations/{sid}/reports", json={"format": "json"})
    assert len(files(reports_dir)) == 2
    assert client.delete(f"/api/simulations/{sid}").status_code == 204
    assert files(reports_dir) == [] and db().query(Report).count() == 0


def test_a_missing_file_is_reported_not_crashed(client, reports_dir):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    rec = client.post(f"/api/simulations/{sid}/reports", json={"format": "json"}).json()
    for p in reports_dir.iterdir():
        p.unlink()
    assert client.get(rec["download_url"]).status_code == 404
    listed = client.get(f"/api/simulations/{sid}/reports").json()[0]
    assert listed["available"] is False and listed["size_bytes"] is None


def test_a_tampered_storage_reference_cannot_read_other_files(client, reports_dir, tmp_path):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    rec = client.post(f"/api/simulations/{sid}/reports", json={"format": "json"}).json()
    outside = tmp_path / "secret.txt"
    outside.write_text("top secret")
    s = db()
    row = s.get(Report, rec["id"])
    for evil in ("../secret.txt", "..\\secret.txt", str(outside), "sub/../../secret.txt"):
        row.storage_ref = evil
        s.commit()
        r = client.get(rec["download_url"])
        assert r.status_code == 404 and b"top secret" not in r.content, evil
    assert outside.exists()


def test_orphan_report_files_are_tidied_but_other_files_are_not(client, reports_dir):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "deadbeef.pdf").write_bytes(b"orphan")
    (reports_dir / "notes.txt").write_text("mine")
    client.post(f"/api/simulations/{sid}/reports", json={"format": "json"})
    assert "deadbeef.pdf" not in files(reports_dir) and "notes.txt" in files(reports_dir) and len(files(reports_dir)) == 2


def test_a_rendering_failure_saves_nothing_and_hides_details(client, reports_dir, monkeypatch):
    sc, _ = campus(client)
    sid = simulate(client, sc)

    def boom(_):
        raise RuntimeError("secret internal detail")
    monkeypatch.setattr("app.api.reports.RENDER", {"pdf": boom, "json": boom, "csv": boom})
    r = client.post(f"/api/simulations/{sid}/reports", json={"format": "pdf"})
    assert r.status_code == 500 and "secret" not in r.text
    assert files(reports_dir) == [] and db().query(Report).count() == 0


def test_the_report_includes_comparisons_and_sensitivity_when_they_exist(client):
    sc, nodes = campus(client)
    a = simulate(client, sc)
    b = simulate(client, sc, "Combined disruption")
    assert client.post("/api/comparisons", json={"simulation_ids": [a, b]}).status_code == 201
    gen = nodes["Backup Diesel Generator"]["id"]
    sweep = client.post(f"/api/scenarios/{sc['Primary electricity supply failure']['id']}/sensitivity",
                        json={"parameters": [{"kind": "capacity", "target_id": gen, "values": [0, 400, 800]}]})
    assert sweep.status_code == 201
    rep = client.get(f"/api/simulations/{a}/report").json()
    assert [c["simulations"][0]["id"] for c in rep["comparisons"]] == [a] and rep["comparisons"][0]["metrics"]
    assert rep["sensitivity"][0]["kind"] == "sweep" and rep["sensitivity"][0]["parameters"][0]["values_tested"] == [0, 400, 800]
    other = client.get(f"/api/simulations/{b}/report").json()
    assert other["sensitivity"] == [] and len(other["comparisons"]) == 1       # the sweep belongs to the other scenario


# ---------- explanations ----------
def test_every_builtin_kind_answers_and_is_stored(client):
    sc, nodes = campus(client)
    sid = simulate(client, sc)
    sub = nodes["Main Substation"]["id"]
    asked = {}
    for kind, extra in [("summary", {}), ("node", {"node_id": sub}), ("chains", {}), ("limitations", {}),
                        ("sensitivity", {}), ("suggestions", {})]:
        r = client.post(f"/api/simulations/{sid}/explain", json={"kind": kind, **extra})
        assert r.status_code == 201, (kind, r.text)
        rec = r.json()
        assert rec["mode"] == "deterministic" and rec["kind"] == kind and rec["paragraphs"]
        cited = {ref for p in rec["paragraphs"] for ref in p["refs"]}
        assert cited == {f["ref"] for f in rec["facts"]}                 # every cited fact is returned
        asked[kind] = rec
    assert asked["node"]["question"] == "Why was 'Main Substation' affected?"
    assert asked["summary"]["question"] == "Summarize this simulation"
    assert "100% -> 41%" in " ".join(p["text"] for p in asked["node"]["paragraphs"])
    hist = client.get(f"/api/simulations/{sid}/explanations").json()
    assert [h["kind"] for h in hist][0] == "suggestions" and len(hist) == 6
    assert client.delete(f"/api/explanations/{hist[0]['id']}").status_code == 204
    assert len(client.get(f"/api/simulations/{sid}/explanations").json()) == 5
    assert client.delete(f"/api/explanations/{hist[0]['id']}").status_code == 404


def test_sensitivity_explanation_uses_stored_analyses(client):
    sc, nodes = campus(client)
    sid = simulate(client, sc)
    gen = nodes["Backup Diesel Generator"]["id"]
    client.post(f"/api/scenarios/{sc['Primary electricity supply failure']['id']}/sensitivity",
                json={"parameters": [{"kind": "capacity", "target_id": gen, "values": [0, 400, 800]}]})
    text = " ".join(p["text"] for p in client.post(f"/api/simulations/{sid}/explain", json={"kind": "sensitivity"}).json()["paragraphs"])
    assert "Sweep #" in text and "not enough data" not in text


def test_compare_needs_a_comparison_that_includes_the_simulation(client):
    sc, _ = campus(client)
    a, b = simulate(client, sc), simulate(client, sc, "Combined disruption")
    assert client.post(f"/api/simulations/{a}/explain", json={"kind": "compare"}).status_code == 422
    cid = client.post("/api/comparisons", json={"simulation_ids": [a, b]}).json()["id"]
    ok = client.post(f"/api/simulations/{a}/explain", json={"kind": "compare", "comparison_id": cid})
    assert ok.status_code == 201 and "Comparison #" in ok.json()["paragraphs"][0]["text"]
    c = simulate(client, sc, "Water supply capacity reduced by 50%")
    assert client.post(f"/api/simulations/{c}/explain", json={"kind": "compare", "comparison_id": cid}).status_code == 422


def test_bad_explain_requests(client):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    url = f"/api/simulations/{sid}/explain"
    assert client.post(url, json={"kind": "node"}).status_code == 422
    assert client.post(url, json={"kind": "node", "node_id": 123456}).status_code == 422
    assert client.post(url, json={"kind": "astrology"}).status_code == 422
    assert client.post(url, json={"kind": "question", "question": "x" * 501, "use_ai": True}).status_code == 422
    assert client.post("/api/simulations/999/explain", json={"kind": "summary"}).status_code == 404
    assert client.get("/api/simulations/999/explanations").status_code == 404
    assert client.get(f"/api/simulations/{sid}/explanations").json() == []


def test_without_a_key_free_questions_are_refused_and_ai_requests_fall_back(client):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    url = f"/api/simulations/{sid}/explain"
    assert client.get("/api/explain/status").json()["enabled"] is False
    r = client.post(url, json={"kind": "question", "question": "Is it safe?", "use_ai": True})
    assert r.status_code == 422 and "not enabled" in r.json()["detail"]
    assert client.post(url, json={"kind": "question", "question": "Is it safe?"}).status_code == 422
    fb = client.post(url, json={"kind": "summary", "use_ai": True})
    assert fb.status_code == 201 and fb.json()["mode"] == "deterministic"
    assert any("not configured" in n for n in fb.json()["notes"])


def test_ai_answers_are_used_only_when_grounded(client, monkeypatch):
    sc, _ = campus(client)
    sid = simulate(client, sc)
    url = f"/api/simulations/{sid}/explain"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-123")
    assert client.get("/api/explain/status").json() == {"enabled": True, "model": config.AI_DEFAULT_MODEL}
    prompts = []

    def good(system, user):
        prompts.append(user)
        return "The peak impact score was 0.455 [F3], an index and not a probability [F3]."
    monkeypatch.setattr("app.assistant.ask_model", good)
    ok = client.post(url, json={"kind": "question", "question": "How bad was it?", "use_ai": True})
    assert ok.status_code == 201, ok.text
    rec = ok.json()
    assert rec["mode"] == "ai" and rec["question"] == "How bad was it?" and rec["paragraphs"][0]["refs"] == ["F3"]
    assert [f["ref"] for f in rec["facts"]] == ["F3"] and "peak impact score was 0.455" in rec["facts"][0]["text"]
    assert "[F1]" in prompts[0] and "QUESTION\nHow bad was it?" in prompts[0] and "test-key-123" not in prompts[0]

    monkeypatch.setattr("app.assistant.ask_model", lambda s, u: "The score was 0.455 [F1].")      # true number, wrong source
    wrong = client.post(url, json={"kind": "summary", "use_ai": True}).json()
    assert wrong["mode"] == "deterministic" and any("rejected" in n for n in wrong["notes"])
    monkeypatch.setattr("app.assistant.ask_model", lambda s, u: "Impact will reach 0.9 next week [F1].")
    bad = client.post(url, json={"kind": "summary", "use_ai": True}).json()
    assert bad["mode"] == "deterministic" and any("rejected" in n for n in bad["notes"])
    assert "0.9" not in " ".join(p["text"] for p in bad["paragraphs"])

    from app.assistant import AIUnavailable

    def down(s, u):
        raise AIUnavailable("The AI provider could not be reached or returned an error.")
    monkeypatch.setattr("app.assistant.ask_model", down)
    dn = client.post(url, json={"kind": "limitations", "use_ai": True}).json()
    assert dn["mode"] == "deterministic" and any("could not be reached" in n for n in dn["notes"])

    everything = client.get(f"/api/simulations/{sid}/explanations").text + client.get("/api/explain/status").text
    assert "test-key-123" not in everything                              # the key never leaves the server
