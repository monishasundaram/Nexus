"""One end-to-end walk through the whole product, using only the public API and the real engine.

Graph (kW):  Grid(1000, w=1) -required-> Substation(1000, w=.5) -required-> Hall(needs 790, w=.5)
             Generator(400, w=.2) -backup(.8)-> Substation
Grid fails at t=0:  Substation gets 0 + .8*400 = 320 kW of the 790 kW wanted -> level 320/790 = 0.405063
  score = (1*1 + .5*(1-.405063) + .5*(1-.405063)) / (1 + .5 + .2 + .5) = 1.594937 / 2.2 = 0.724971
With the generator raised to 1000 kW the substation gets 800 kW >= 790: only the grid is lost -> 1 / 2.2 = 0.454545.
"""
import json

import pytest

from app import config


@pytest.fixture(autouse=True)
def reports_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")


def build(client):
    env = client.post("/api/environments", json={"name": "Mini Campus", "description": "hand-checkable"}).json()
    eid = env["id"]

    def node(name, category, **kw):
        r = client.post(f"/api/environments/{eid}/nodes", json={"name": name, "category": category, **kw})
        assert r.status_code == 201, r.text
        return r.json()

    kw = {"meta": {"unit": "kW"}}
    grid = node("Grid", "electricity", capacity=1000, importance=1.0, **kw)
    sub = node("Substation", "electricity", capacity=1000, importance=0.5, **kw)
    gen = node("Generator", "electricity", capacity=400, importance=0.2, **kw)
    hall = node("Hall", "building", importance=0.5, meta={"demands": {"electricity": 790}})
    for s, d, rel, st in ((grid, sub, "required", 1.0), (gen, sub, "backup", 0.8), (sub, hall, "required", 1.0)):
        r = client.post(f"/api/environments/{eid}/edges", json={"source_id": s["id"], "destination_id": d["id"],
                                                                "relationship_type": rel, "strength": st})
        assert r.status_code == 201, r.text
    return env, grid, sub, gen, hall


def test_the_whole_product_workflow(client, reports_dir):
    # 1-3  Environment is created, validated, reopened.
    env, grid, sub, gen, hall = build(client)
    eid = env["id"]
    assert client.post(f"/api/environments/{eid}/validate").json()["valid"] is True
    reopened = client.get(f"/api/environments/{eid}").json()
    assert [n["name"] for n in reopened["nodes"]] == ["Grid", "Substation", "Generator", "Hall"] and len(reopened["edges"]) == 3

    # 4  A scenario with a validated event; it must be final before it can run.
    sc = client.post(f"/api/environments/{eid}/scenarios", json={"name": "Grid failure", "events": [
        {"event_type": "failure", "target_node_id": grid["id"], "params": {}, "start_time": 0, "duration": None}]})
    assert sc.status_code == 201, sc.text
    sid = sc.json()["id"]
    assert client.post(f"/api/scenarios/{sid}/simulate").status_code == 409            # drafts cannot run
    assert client.post(f"/api/scenarios/{sid}/finalize").status_code == 200

    # 5-9  Simulation: real calculation, direct vs indirect, results stored with a baseline snapshot.
    sim = client.post(f"/api/scenarios/{sid}/simulate").json()
    res = client.get(f"/api/simulations/{sim['id']}").json()["result"]
    m = res["metrics"]
    assert m["impact_score"] == pytest.approx(0.724971, abs=1e-6)
    assert (m["total_nodes"], m["direct_nodes"], m["indirect_nodes"], m["failed_nodes"], m["degraded_nodes"]) == (4, 1, 2, 1, 2)
    by = {n["name"]: n for n in res["node_results"]}
    assert by["Substation"]["level"] == pytest.approx(320 / 790, abs=1e-6) and by["Substation"]["impact"] == "indirect"
    assert by["Grid"]["impact"] == "direct" and by["Generator"]["impact"] == "none"
    assert res["unserved"]["electricity (kW)"] == {"baseline": 0, "scenario": 470}
    assert any(t["node_name"] == "Hall" and t["path_names"] == ["Grid", "Substation", "Hall"] for t in res["traces"])
    snap = client.get(f"/api/simulations/{sim['id']}/snapshot").json()
    assert snap["scenario"]["name"] == "Grid failure" and len(snap["nodes"]) == 4

    # 8  The baseline environment is untouched by running scenarios.
    after = client.get(f"/api/environments/{eid}").json()
    assert after["nodes"] == reopened["nodes"] and after["edges"] == reopened["edges"]

    # 10-11  An intervention is a new version of the scenario; it is compared with the original.
    v2 = client.post(f"/api/scenarios/{sid}/new-version").json()
    assert v2["version"] == 2 and v2["status"] == "draft"
    mods = [{"type": "set_capacity", "node_id": gen["id"], "capacity": 1000}]
    assert client.put(f"/api/scenarios/{v2['id']}/modifications", json={"modifications": mods}).status_code == 200
    assert client.post(f"/api/scenarios/{v2['id']}/finalize").status_code == 200
    sim2 = client.post(f"/api/scenarios/{v2['id']}/simulate").json()
    m2 = client.get(f"/api/simulations/{sim2['id']}").json()["result"]["metrics"]
    assert m2["impact_score"] == pytest.approx(1 / 2.2, abs=1e-6) and m2["affected_nodes"] == 1
    assert client.get(f"/api/environments/{eid}").json()["nodes"] == reopened["nodes"]          # still unchanged
    cmp_ = client.post("/api/comparisons", json={"simulation_ids": [sim["id"], sim2["id"]]})
    assert cmp_.status_code == 201, cmp_.text
    row = next(r for r in cmp_.json()["metrics"] if r["key"] == "impact_score")
    assert row["values"] == [pytest.approx(0.724971, abs=1e-6), pytest.approx(0.454545, abs=1e-6)]

    # 12  The dashboard counts come from stored data.
    dash = client.get("/api/dashboard").json()
    assert dash["environments"] == 1 and dash["scenarios"] >= 2 and dash["completed_simulations"] == 2
    assert dash["most_affected_nodes"][0]["name"] == "Grid" and len(dash["recent_comparisons"]) == 1

    # J  Sensitivity: generator capacity vs unserved electricity (790 - 0.8 * capacity, never below 0).
    sw = client.post(f"/api/scenarios/{sid}/sensitivity", json={"parameters": [
        {"kind": "capacity", "target_id": gen["id"], "values": [0, 400, 1000]}]})
    assert sw.status_code == 201, sw.text
    pts = sw.json()["result"]["parameters"][0]["points"]
    assert [p["metrics"]["unserved"]["electricity (kW)"] for p in pts] == [790, 470, 0]
    mc1 = client.post(f"/api/scenarios/{sid}/monte-carlo", json={"seed": 7, "runs": 20, "parameters": [
        {"kind": "capacity", "target_id": gen["id"], "distribution": {"type": "uniform", "low": 0, "high": 1000}}]}).json()["result"]
    mc2 = client.post(f"/api/scenarios/{sid}/monte-carlo", json={"seed": 7, "runs": 20, "parameters": [
        {"kind": "capacity", "target_id": gen["id"], "distribution": {"type": "uniform", "low": 0, "high": 1000}}]}).json()["result"]
    assert mc1 == mc2 and mc1["stats"]["impact_score"]["n"] == 20                                # same seed, same result

    # L  Reports contain the stored results, the comparison and the sensitivity analysis.
    rep = client.get(f"/api/simulations/{sim['id']}/report").json()
    assert rep["summary"]["impact_score"] == m["impact_score"] and len(rep["comparisons"]) == 1 and len(rep["sensitivity"]) == 3                      # one sweep and two Monte Carlo runs
    for fmt in ("json", "csv", "pdf"):
        rec = client.post(f"/api/simulations/{sim['id']}/reports", json={"format": fmt}).json()
        assert client.get(rec["download_url"]).status_code == 200
    stored = next(r for r in client.get(f"/api/simulations/{sim['id']}/reports").json() if r["format"] == "json")
    assert json.loads(client.get(stored["download_url"]).content)["summary"]["impact_score"] == m["impact_score"]

    # K  Explanations are grounded in the same numbers.
    ex = client.post(f"/api/simulations/{sim['id']}/explain", json={"kind": "node", "node_id": sub["id"]}).json()
    assert "service level 100% -> 41%" in " ".join(p["text"] for p in ex["paragraphs"]) and ex["mode"] == "deterministic"

    # 14  Invalid input gives a useful error and stores nothing.
    before = {k: v for k, v in client.get("/api/dashboard").json().items() if isinstance(v, int)}
    bad = client.post(f"/api/environments/{eid}/edges", json={"source_id": grid["id"], "destination_id": 99999})
    assert bad.status_code in (404, 422) and "detail" in bad.json()
    assert client.post(f"/api/scenarios/{sid}/sensitivity", json={"parameters": [
        {"kind": "capacity", "target_id": 99999, "values": [1, 2]}]}).status_code == 422
    assert {k: v for k, v in client.get("/api/dashboard").json().items() if isinstance(v, int)} == before

    # M  Everything stays linked to the exact version: deleting a simulation removes only its own data.
    assert client.delete(f"/api/simulations/{sim2['id']}").status_code == 204
    assert client.get(f"/api/simulations/{sim['id']}").status_code == 200
