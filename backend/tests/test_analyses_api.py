import pytest


def campus(client):
    env = client.post("/api/demo/campus").json()
    made = {s["name"]: s for s in client.post(f"/api/environments/{env['id']}/demo-scenarios").json()}
    detail = client.get(f"/api/environments/{env['id']}").json()
    return env, made, {n["name"]: n for n in detail["nodes"]}


def primary(client):
    env, made, nodes = campus(client)
    return env, made["Primary electricity supply failure"], nodes


def sweep_body(nodes, values=(0, 400, 1000)):
    return {"parameters": [{"kind": "capacity", "target_id": nodes["Backup Diesel Generator"]["id"],
                            "values": list(values)}]}


def mc_body(nodes, seed=5, runs=20):
    return {"seed": seed, "runs": runs, "parameters": [
        {"kind": "capacity", "target_id": nodes["Backup Diesel Generator"]["id"],
         "distribution": {"type": "triangular", "low": 200, "mode": 400, "high": 1000}}]}


def stored(client, scenario_id=None):
    url = "/api/analyses" + (f"?scenario_id={scenario_id}" if scenario_id else "")
    return client.get(url).json()


# ---------- only final versions ----------
def test_drafts_cannot_be_analysed(client):
    _, sc, nodes = primary(client)
    draft = client.post(f"/api/scenarios/{sc['id']}/new-version").json()       # v2 is a draft
    for url, body in ((f"/api/scenarios/{draft['id']}/sensitivity", sweep_body(nodes)),
                      (f"/api/scenarios/{draft['id']}/monte-carlo", mc_body(nodes))):
        r = client.post(url, json=body)
        assert r.status_code == 409 and "Finalize" in r.json()["detail"]
    assert client.get(f"/api/scenarios/{draft['id']}/parameters").status_code == 409
    assert stored(client) == []


def test_missing_scenario_and_analysis_are_404(client):
    ok_body = {"parameters": [{"kind": "capacity", "target_id": 1, "values": [1, 2]}]}
    assert client.post("/api/scenarios/999/sensitivity", json=ok_body).status_code == 404
    assert client.get("/api/scenarios/999/parameters").status_code == 404
    assert client.get("/api/analyses/999").status_code == 404
    assert client.delete("/api/analyses/999").status_code == 404


# ---------- parameters ----------
def test_parameters_lists_what_can_be_varied(client):
    _, sc, nodes = primary(client)
    p = client.get(f"/api/scenarios/{sc['id']}/parameters").json()
    assert len(p["nodes"]) == 21 and len(p["edges"]) == 50 and len(p["events"]) == 1
    gen = next(n for n in p["nodes"] if n["name"] == "Backup Diesel Generator")
    assert gen["capacity"] == 400 and gen["unit"] == "kW" and gen["has_demand"] is False
    # buildings declare demand; the substation only carries the total of its consumers
    assert next(n for n in p["nodes"] if n["name"] == "Central Library")["has_demand"] is True
    assert next(n for n in p["nodes"] if n["name"] == "Main Substation")["has_demand"] is False
    assert sum(n["has_demand"] for n in p["nodes"]) == 11
    assert p["events"][0]["can_vary_duration"] and not p["events"][0]["can_vary_pct"]
    assert len(p["kinds"]) == 5


# ---------- sweeps ----------
def test_sweep_runs_stores_and_reads_back(client):
    _, sc, nodes = primary(client)
    r = client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=sweep_body(nodes))
    assert r.status_code == 201, r.text
    a = r.json()
    assert a["kind"] == "sweep" and a["status"] == "completed" and a["scenario_version"] == 1
    res = a["result"]
    assert res["runs"] == 4 and res["baseline"]["metrics"]["impact_score"] == 0.45522     # same as the real simulation
    pts = res["parameters"][0]["points"]
    assert [p["metrics"]["unserved"]["electricity (kW)"] for p in pts] == [790, 470, 0]
    assert any("nodes" in a and n["name"] == "Main Substation" for n in a["nodes"])
    assert client.get(f"/api/analyses/{a['id']}").json()["result"] == res
    rows = stored(client, sc["id"])
    assert len(rows) == 1 and rows[0]["headline"]["runs"] == 4 and rows[0]["headline"]["top_parameter"]
    assert client.delete(f"/api/analyses/{a['id']}").status_code == 204
    assert stored(client) == [] and client.get(f"/api/analyses/{a['id']}").status_code == 404


def test_demand_sweep_on_a_consumer_works_and_on_a_pass_through_node_is_refused(client):
    _, sc, nodes = primary(client)
    url = f"/api/scenarios/{sc['id']}/sensitivity"
    ok = client.post(url, json={"parameters": [{"kind": "demand_pct", "target_id": nodes["Central Library"]["id"],
                                                "values": [50, 100, 150]}]})
    assert ok.status_code == 201, ok.text
    pts = ok.json()["result"]["parameters"][0]["points"]
    unserved = [p["metrics"]["unserved"]["electricity (kW)"] for p in pts]
    assert unserved == sorted(unserved)                  # more demand never lowers the electricity shortfall
    bad = client.post(url, json={"parameters": [{"kind": "demand_pct", "target_id": nodes["Main Substation"]["id"],
                                                 "values": [50, 100]}]})
    assert bad.status_code == 422 and "declares no demand" in bad.json()["detail"]


def test_the_baseline_of_an_analysis_equals_the_simulation_of_the_same_scenario(client):
    _, sc, nodes = primary(client)
    a = client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=sweep_body(nodes)).json()
    sim = client.post(f"/api/scenarios/{sc['id']}/simulate").json()
    sim_score = sim["result"]["metrics"]["impact_score"] if "result" in sim else sim["metrics"]["impact_score"]
    assert a["result"]["baseline"]["metrics"]["impact_score"] == sim_score


@pytest.mark.parametrize("body", [
    {"parameters": [{"kind": "capacity", "target_id": 999999, "values": [1, 2]}]},                  # unknown node
    {"parameters": [{"kind": "event_pct", "target_id": 1, "values": [10, 20]}]},                    # event without a percentage
    {"parameters": [{"kind": "capacity", "target_id": 1, "values": [1, 1]}]},                       # one distinct value
    {"parameters": [{"kind": "strength", "target_id": 1, "values": [0, 3]}]},                       # strength above 1
])
def test_bad_sweeps_are_refused_and_nothing_is_stored(client, body):
    _, sc, _ = primary(client)
    r = client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=body)
    assert r.status_code == 422 and isinstance(r.json()["detail"], (str, list))
    assert stored(client) == []


def test_schema_limits_are_enforced_by_the_api(client):
    _, sc, nodes = primary(client)
    gen = nodes["Backup Diesel Generator"]["id"]
    url = f"/api/scenarios/{sc['id']}/sensitivity"
    too_many_values = {"parameters": [{"kind": "capacity", "target_id": gen, "values": list(range(26))}]}
    too_many_params = {"parameters": [{"kind": "capacity", "target_id": gen, "values": [1, 2]}] * 6}
    assert client.post(url, json=too_many_values).status_code == 422
    assert client.post(url, json=too_many_params).status_code == 422
    assert client.post(url, json={"parameters": [{"kind": "magic", "target_id": gen, "values": [1, 2]}]}).status_code == 422
    assert client.post(url, json={"parameters": [{"kind": "capacity", "target_id": gen, "values": [1, "x"]}]}).status_code == 422
    assert client.post(url, json={"parameters": []}).status_code == 422
    assert stored(client) == []


def test_duplicate_parameters_and_too_many_runs_are_refused(client):
    _, sc, nodes = primary(client)
    gen = nodes["Backup Diesel Generator"]["id"]
    sub = nodes["Main Substation"]["id"]
    url = f"/api/scenarios/{sc['id']}/sensitivity"
    r = client.post(url, json={"parameters": [{"kind": "capacity", "target_id": gen, "values": [1, 2]},
                                              {"kind": "capacity", "target_id": gen, "values": [3, 4]}]})
    assert r.status_code == 422 and "listed twice" in r.json()["detail"]
    many = [{"kind": "capacity", "target_id": nid, "values": list(range(100, 125))}
            for nid in (gen, sub, nodes["Primary Grid Supply"]["id"], nodes["Water Pump House"]["id"],
                        nodes["Overhead Water Tank"]["id"])]
    r = client.post(url, json={"parameters": many})
    assert r.status_code == 422 and "limit is 100" in r.json()["detail"]
    assert stored(client) == []


def test_a_time_budget_overrun_leaves_a_failed_row(client, monkeypatch):
    _, sc, nodes = primary(client)
    monkeypatch.setattr("app.api.analyses.MAX_ANALYSIS_SECONDS", -1.0)       # every check is already over budget
    r = client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=sweep_body(nodes))
    assert r.status_code == 422 and "budget" in r.json()["detail"]
    rows = stored(client, sc["id"])
    assert len(rows) == 1 and rows[0]["status"] == "failed" and rows[0]["headline"] is None
    assert "budget" in rows[0]["error_summary"]
    failed = client.get(f"/api/analyses/{rows[0]['id']}").json()
    assert failed["result"] is None and failed["status"] == "failed"


def test_an_unexpected_crash_is_reported_safely(client, monkeypatch):
    _, sc, nodes = primary(client)

    def boom(*a, **k):
        raise RuntimeError("secret internal detail")
    monkeypatch.setattr("app.api.analyses.run_sweep", boom)
    r = client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=sweep_body(nodes))
    assert r.status_code == 500 and "secret" not in r.text
    rows = stored(client)
    assert len(rows) == 1 and rows[0]["status"] == "failed" and "secret" not in (rows[0]["error_summary"] or "")


def test_the_analysis_keeps_its_own_frozen_copy_of_the_graph(client):
    env, sc, nodes = primary(client)
    a = client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=sweep_body(nodes)).json()
    gen = nodes["Backup Diesel Generator"]
    assert client.patch(f"/api/nodes/{gen['id']}", json={"capacity": 5}).status_code == 200      # edit the environment afterwards
    again = client.get(f"/api/analyses/{a['id']}").json()
    assert again["result"] == a["result"]
    assert again["result"]["baseline"]["metrics"]["impact_score"] == 0.45522
    p = client.get(f"/api/scenarios/{sc['id']}/parameters").json()
    assert next(n for n in p["nodes"] if n["id"] == gen["id"])["capacity"] == 5                 # new analyses see the new graph


def test_deleting_a_scenario_removes_its_analyses(client):
    _, sc, nodes = primary(client)
    client.post(f"/api/scenarios/{sc['id']}/sensitivity", json=sweep_body(nodes))
    assert client.delete(f"/api/scenarios/{sc['id']}?force=true").status_code in (200, 204)
    assert stored(client) == []


# ---------- interventions ----------
def test_a_sweep_can_vary_a_node_added_by_an_intervention(client):
    _, made, nodes = campus(client)
    base = made["Primary electricity supply failure"]
    v2 = client.post(f"/api/scenarios/{base['id']}/new-version").json()
    mods = [{"type": "add_node", "key": "solar", "name": "Solar Array", "category": "electricity",
             "capacity": 500, "importance": 0.6, "unit": "kW"},
            {"type": "add_edge", "source": "solar", "destination": nodes["Main Substation"]["id"],
             "relationship_type": "backup", "strength": 0.8}]
    assert client.put(f"/api/scenarios/{v2['id']}/modifications", json={"modifications": mods}).status_code == 200
    assert client.post(f"/api/scenarios/{v2['id']}/finalize").status_code == 200
    params = client.get(f"/api/scenarios/{v2['id']}/parameters").json()
    solar = next(n for n in params["nodes"] if n["name"] == "Solar Array")
    a = client.post(f"/api/scenarios/{v2['id']}/sensitivity", json={"parameters": [
        {"kind": "capacity", "target_id": solar["id"], "values": [0, 500]}]})
    assert a.status_code == 201, a.text
    res = a.json()["result"]
    pts = res["parameters"][0]["points"]
    # 790 kW needed - 0.8 * 400 (generator) - 0.8 * solar
    assert [p["metrics"]["unserved"]["electricity (kW)"] for p in pts] == [470, 70]
    assert res["baseline"]["metrics"]["unserved"]["electricity (kW)"] == 70
    assert a.json()["scenario_version"] == 2 and a.json()["nodes"][-1]["name"] == "Solar Array"
    # the original version is untouched
    assert all(n["name"] != "Solar Array" for n in client.get(f"/api/scenarios/{base['id']}/parameters").json()["nodes"])


# ---------- Monte Carlo ----------
def test_monte_carlo_is_reproducible_and_stored(client):
    _, sc, nodes = primary(client)
    url = f"/api/scenarios/{sc['id']}/monte-carlo"
    a = client.post(url, json=mc_body(nodes, seed=11, runs=30))
    b = client.post(url, json=mc_body(nodes, seed=11, runs=30))
    c = client.post(url, json=mc_body(nodes, seed=12, runs=30))
    assert a.status_code == 201, a.text
    ra, rb, rc = (x.json()["result"] for x in (a, b, c))
    assert ra == rb and ra["samples"] != rc["samples"] and a.json()["id"] != b.json()["id"]
    assert ra["kind"] == "monte_carlo" and ra["seed"] == 11 and ra["runs"] == 30
    assert ra["distributions"][0]["distribution"] == {"type": "triangular", "low": 200, "mode": 400, "high": 1000}
    assert any("not measured" in n for n in ra["notes"])
    head = stored(client, sc["id"])[-1]
    assert head["kind"] == "monte_carlo" and "score_mean" in head["headline"]
    assert a.json()["config"]["seed"] == 11


@pytest.mark.parametrize("patch", [
    {"runs": 9}, {"runs": 501}, {"seed": -1}, {"seed": 2 ** 31},
    {"parameters": []},
])
def test_bad_monte_carlo_requests_are_refused(client, patch):
    _, sc, nodes = primary(client)
    r = client.post(f"/api/scenarios/{sc['id']}/monte-carlo", json={**mc_body(nodes), **patch})
    assert r.status_code == 422 and stored(client) == []


def test_bad_distributions_are_refused(client):
    _, sc, nodes = primary(client)
    gen = nodes["Backup Diesel Generator"]["id"]
    url = f"/api/scenarios/{sc['id']}/monte-carlo"
    for dist in ({"type": "uniform", "low": 5, "high": 2},
                 {"type": "triangular", "low": 0, "high": 10},                       # no mode
                 {"type": "triangular", "low": 0, "mode": 20, "high": 10},
                 {"type": "uniform", "low": -5, "high": 10},                         # negative capacity
                 {"type": "normal", "low": 0, "high": 1}):
        r = client.post(url, json={"seed": 1, "runs": 10, "parameters": [
            {"kind": "capacity", "target_id": gen, "distribution": dist}]})
        assert r.status_code == 422, dist
    assert stored(client) == []
