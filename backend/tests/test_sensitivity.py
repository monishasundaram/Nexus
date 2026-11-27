"""Sensitivity and Monte Carlo tests. Small graphs with expected values worked out by hand (see comments)."""
import copy
import math

import pytest

from app.engine.sensitivity import (AnalysisInputError, AnalysisLimitError, apply_parameter, check_distribution,
                                    draw, histogram, list_parameters, monotone, pearson, percentile, run_monte_carlo,
                                    run_sweep, sample, stats)
from app.engine.simulate import run_simulation
from app.seed.plain import campus_graph, sample_events
from app.seed.scenarios import SAMPLE_SCENARIOS

# Graph: S (electricity, 100 kW) -> C (building, needs 50 kW). Event 1: S loses 60% of its capacity.
#   S delivers 100 * 0.4 = 40 kW of the 50 kW requested, so level(S) = 0.8 and C (required, strength 1) = 0.8.
#   Both nodes have importance 0.5, so score = (0.5*0.2 + 0.5*0.2) / (0.5 + 0.5) = 0.2.
S, C = 1, 2


def tiny(strength=1.0, rel="required"):
    nodes = [
        {"id": S, "name": "Supply", "category": "electricity", "state": "operational", "capacity": 100.0,
         "demand": 0.0, "importance": 0.5, "meta": {"unit": "kW"}},
        {"id": C, "name": "Consumer", "category": "building", "state": "operational", "capacity": 0.0,
         "demand": 0.0, "importance": 0.5, "meta": {"demands": {"electricity": 50}}},
    ]
    edges = [{"id": 1, "source_id": S, "destination_id": C, "relationship_type": rel,
              "strength": strength, "capacity": None}]
    events = [{"id": 1, "event_type": "capacity_reduction", "target_node_id": S, "params": {"reduction_pct": 60},
               "start_time": 0.0, "duration": None}]
    return nodes, edges, events


def sweep(kind, target, values, **kw):
    nodes, edges, events = tiny(**kw)
    return run_sweep(nodes, edges, events, [{"kind": kind, "target_id": target, "values": values}])["parameters"][0]


def scores(param):
    return [p["metrics"]["impact_score"] for p in param["points"]]


# ---------- pure statistics ----------
def test_stats_of_one_to_five():
    s = stats([1, 2, 3, 4, 5])
    assert (s["n"], s["mean"], s["min"], s["max"]) == (5, 3, 1, 5)
    assert s["std"] == pytest.approx(math.sqrt(2.5), abs=1e-6)          # sample standard deviation
    assert (s["p5"], s["p25"], s["p50"], s["p75"], s["p95"]) == (1.2, 2, 3, 4, 4.8)


def test_stats_of_a_single_value_has_zero_spread():
    s = stats([0.25])
    assert (s["n"], s["mean"], s["std"], s["p5"], s["p95"]) == (1, 0.25, 0, 0.25, 0.25)
    assert percentile([7.0], 50) == 7.0


def test_pearson():
    assert pearson([1, 2, 3], [2, 4, 6]) == 1
    assert pearson([1, 2, 3], [3, 2, 1]) == -1
    assert pearson([1, 1, 1], [1, 2, 3]) is None        # no variation in x
    assert pearson([1, 2, 3], [5, 5, 5]) is None        # no variation in y


def test_histogram_counts_and_edges():
    h = histogram([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], bins=10)
    assert h["counts"] == [1, 1, 1, 1, 1, 1, 1, 1, 1, 2]    # the maximum goes into the last bin
    assert h["edges"][0] == 0 and h["edges"][-1] == 10 and len(h["edges"]) == 11
    assert histogram([0.3, 0.3, 0.3]) == {"edges": [0.3, 0.3], "counts": [3]}


def test_monotone_labels():
    assert monotone([1, 1, 1]) == "flat"
    assert monotone([0, 1, 1, 2]) == "increasing"
    assert monotone([2, 1, 1, 0]) == "decreasing"
    assert monotone([0, 2, 1]) == "non-monotone"


# ---------- sampling ----------
def test_uniform_and_triangular_sampling_at_known_points():
    u = {"type": "uniform", "low": 10, "high": 20}
    assert sample(u, 0) == 10 and sample(u, 0.5) == 15 and sample(u, 0.999999) == pytest.approx(20, abs=1e-4)
    t = {"type": "triangular", "low": 0, "mode": 25, "high": 100}
    assert sample(t, 0) == 0
    assert sample(t, 0.25) == pytest.approx(25)          # u = (mode - low) / (high - low) gives the mode
    assert sample(t, 0.999999) == pytest.approx(100, abs=0.2)
    # median of a triangle with c = 0.25: 100 - sqrt(0.5 * 100 * 75)
    assert sample(t, 0.5) == pytest.approx(100 - math.sqrt(0.5 * 100 * 75))


def test_draw_never_leaves_the_bounds():
    d = {"type": "triangular", "low": 0.1, "mode": 0.1, "high": 0.9}
    for i in range(1001):
        v = draw(d, i / 1001)
        assert 0.1 <= v <= 0.9


def test_distribution_checks():
    ok = {"type": "uniform", "low": 0, "high": 1}
    assert check_distribution("strength", ok) is None
    assert "low must be below high" in check_distribution("strength", {"type": "uniform", "low": 1, "high": 1})
    assert "mode" in check_distribution("strength", {"type": "triangular", "low": 0, "mode": 2, "high": 1})
    assert "outside" in check_distribution("strength", {"type": "uniform", "low": 0, "high": 1.5})
    assert "'uniform' or 'triangular'" in check_distribution("strength", {"type": "normal", "low": 0, "high": 1})
    assert "numeric" in check_distribution("strength", {"type": "uniform", "low": "a", "high": 1})


# ---------- deterministic sweeps, checked by hand ----------
def test_capacity_sweep_matches_hand_calculation():
    # delivered = 0.4 * capacity; level = min(1, delivered / 50). The score is measured against the baseline OF THE SAME RUN:
    #   capacity 25 : baseline level 25/50 = 0.5, scenario level 10/50 = 0.2 -> score = (0.5 - 0.2) / 0.5 = 0.6
    #   capacity 50 : baseline 1, scenario 20/50 = 0.4 -> 0.6;  capacity 100: 0.2;  capacity >= 125: absorbed -> 0
    p = sweep("capacity", S, [25, 50, 100, 125, 200])
    assert scores(p) == [0.6, 0.6, 0.2, 0.0, 0.0]
    assert [pt["metrics"]["baseline_unserved"]["electricity (kW)"] for pt in p["points"]] == [25, 0, 0, 0, 0]
    assert [pt["metrics"]["unserved"]["electricity (kW)"] for pt in p["points"]] == [40, 30, 10, 0, 0]
    assert p["baseline_value"] == 100 and p["unit"] == "kW"
    assert p["summary"]["trend"] == "decreasing" and p["summary"]["score_range"] == 0.6


def test_largest_step_is_the_biggest_jump_between_neighbours():
    p = sweep("capacity", S, [25, 50, 100, 125, 200])
    # changes: 0, -0.4, -0.2, 0 -> the biggest is between 50 and 100
    assert p["summary"]["largest_step"] == {"between": [50.0, 100.0], "score_change": -0.4}


def test_event_percentage_sweep():
    # delivered = 100 * (1 - p/100); level = min(1, delivered / 50); an absorbed event changes nothing
    p = sweep("event_pct", 1, [10, 50, 60, 80, 100])
    assert scores(p) == [0.0, 0.0, 0.2, 0.6, 1.0]
    assert [pt["metrics"]["affected_nodes"] for pt in p["points"]] == [0, 0, 2, 2, 2]
    assert p["baseline_value"] == 60 and p["summary"]["trend"] == "increasing"


def test_demand_sweep_scales_declared_demand():
    # demand on the supply = 50 * pct/100; delivered stays 40
    p = sweep("demand_pct", C, [50, 100, 200])
    assert scores(p) == [0.0, 0.2, 0.6]


def test_strength_sweep_on_a_partial_edge():
    # level(S) = 0.8; level(C) = 1 - s * 0.2; score = (0.5*0.2 + 0.5*0.2*s) / 1 = 0.1 + 0.1 s
    p = sweep("strength", 1, [0, 0.5, 1], rel="partial")
    assert scores(p) == [0.1, 0.15, 0.2]
    assert p["baseline_value"] == 1.0


def test_plain_demand_field_is_scaled_when_there_are_no_declared_demands():
    nodes, edges, events = tiny()
    nodes[1]["meta"] = {}
    nodes[1]["demand"] = 50.0
    r = run_sweep(nodes, edges, events, [{"kind": "demand_pct", "target_id": C, "values": [50, 100]}])
    assert scores(r["parameters"][0]) == [0.0, 0.2]


def test_every_sweep_point_equals_a_manual_single_run():
    nodes, edges, events = tiny()
    out = run_sweep(nodes, edges, events, [{"kind": "capacity", "target_id": S, "values": [30, 70]}])
    for pt in out["parameters"][0]["points"]:
        manual = copy.deepcopy(nodes)
        manual[0]["capacity"] = pt["value"]
        assert run_simulation(manual, edges, events)["metrics"]["impact_score"] == pt["metrics"]["impact_score"]
    base = run_simulation(nodes, edges, events)
    assert out["baseline"]["metrics"]["impact_score"] == base["metrics"]["impact_score"] == 0.2


def test_ranking_orders_parameters_by_score_range():
    nodes, edges, events = tiny()
    out = run_sweep(nodes, edges, events, [
        {"kind": "strength", "target_id": 1, "values": [0.5, 1.0]},        # required edge: level(C) = 1 - 0.2 s, range 0.1*0.2
        {"kind": "event_pct", "target_id": 1, "values": [10, 100]},        # 0 .. 1
    ])
    assert [r["kind"] for r in out["ranking"]] == ["event_pct", "strength"]
    assert out["ranking"][0]["score_range"] == 1.0


def test_values_are_sorted_and_duplicates_removed():
    nodes, edges, events = tiny()
    out = run_sweep(nodes, edges, events, [{"kind": "capacity", "target_id": S, "values": [100, 25, 100, 50]}])
    assert [pt["value"] for pt in out["parameters"][0]["points"]] == [25, 50, 100]
    assert out["runs"] == 4


def test_duration_sweep_changes_impact_hours_but_not_the_peak_score():
    nodes, edges, _ = tiny()
    events = [{"id": 7, "event_type": "failure", "target_node_id": S, "params": {}, "start_time": 2.0, "duration": 4.0}]
    p = run_sweep(nodes, edges, events, [{"kind": "event_duration", "target_id": 7, "values": [2, 4, 8]}])["parameters"][0]
    peaks = scores(p)
    assert len(set(peaks)) == 1 and peaks[0] == 1.0     # everything depends on the supply, so the peak is the whole graph
    hours = [pt["metrics"]["impact_hours"] for pt in p["points"]]
    assert hours == [2.0, 4.0, 8.0]                     # score 1.0 for d hours
    assert [pt["metrics"]["recovered_at"] for pt in p["points"]] == [4, 6, 10]
    assert p["baseline_value"] == 4.0 and p["summary"]["trend"] == "flat"


def test_duration_of_an_event_that_lasts_the_whole_run_has_no_baseline_value():
    nodes, edges, events = tiny()
    out = run_sweep(nodes, edges, events, [{"kind": "event_duration", "target_id": 1, "values": [2, 4]}])
    assert out["parameters"][0]["baseline_value"] is None


# ---------- input validation ----------
def err(params, **kw):
    nodes, edges, events = tiny()
    with pytest.raises(AnalysisInputError) as exc:
        run_sweep(nodes, edges, events, params, **kw)
    return " | ".join(exc.value.messages)


def test_sweep_rejects_bad_parameters():
    assert "Unknown parameter kind" in err([{"kind": "magic", "target_id": 1, "values": [1, 2]}])
    assert "node 99 does not exist" in err([{"kind": "capacity", "target_id": 99, "values": [1, 2]}])
    assert "connection 99 does not exist" in err([{"kind": "strength", "target_id": 99, "values": [0, 1]}])
    assert "event 99 does not exist" in err([{"kind": "event_pct", "target_id": 99, "values": [10, 20]}])
    assert "declares no demand" in err([{"kind": "demand_pct", "target_id": S, "values": [50, 100]}])
    assert "at least 2 different values" in err([{"kind": "capacity", "target_id": S, "values": [5, 5]}])
    assert "finite numbers" in err([{"kind": "capacity", "target_id": S, "values": [5, "x"]}])
    assert "finite numbers" in err([{"kind": "capacity", "target_id": S, "values": [5, float("nan")]}])
    assert "outside 0 to 1" in err([{"kind": "strength", "target_id": 1, "values": [0, 1.5]}])
    assert "must be above 0" in err([{"kind": "event_pct", "target_id": 1, "values": [0, 50]}])
    assert "must be above 0" in err([{"kind": "event_duration", "target_id": 1, "values": [0, 5]}])
    assert "listed twice" in err([{"kind": "capacity", "target_id": S, "values": [1, 2]},
                                  {"kind": "capacity", "target_id": S, "values": [3, 4]}])
    assert "between 1 and 5 parameters" in err([])


def test_recovery_events_have_no_duration_or_percentage():
    nodes, edges, events = tiny()
    events.append({"id": 2, "event_type": "recovery", "target_node_id": S, "params": {}, "start_time": 5.0, "duration": None})
    for kind in ("event_duration", "event_pct"):
        with pytest.raises(AnalysisInputError):
            run_sweep(nodes, edges, events, [{"kind": kind, "target_id": 2, "values": [10, 20]}])


def test_too_many_values_and_too_many_runs_are_refused():
    values = [i * 10 for i in range(26)]
    assert "at most 25 values" in err([{"kind": "capacity", "target_id": S, "values": values}])
    five = [{"kind": "capacity", "target_id": S, "values": list(range(10, 35))},
            {"kind": "capacity", "target_id": C, "values": list(range(10, 35))},
            {"kind": "demand_pct", "target_id": C, "values": list(range(10, 35))},
            {"kind": "strength", "target_id": 1, "values": [i / 30 for i in range(25)]},
            {"kind": "event_pct", "target_id": 1, "values": list(range(10, 35))}]
    assert "126 runs; the limit is 100" in err(five)


def test_a_sweep_can_be_stopped_by_its_time_budget():
    ticks = iter(range(1000))
    nodes, edges, events = tiny()
    with pytest.raises(AnalysisLimitError):
        run_sweep(nodes, edges, events, [{"kind": "capacity", "target_id": S, "values": list(range(10, 20))}],
                  max_seconds=3.5, clock=lambda: next(ticks))


def test_inputs_are_never_modified():
    nodes, edges, events = tiny()
    before = copy.deepcopy((nodes, edges, events))
    run_sweep(nodes, edges, events, [{"kind": "capacity", "target_id": S, "values": [1, 2]},
                                     {"kind": "demand_pct", "target_id": C, "values": [50, 150]},
                                     {"kind": "strength", "target_id": 1, "values": [0.2, 0.4]},
                                     {"kind": "event_pct", "target_id": 1, "values": [20, 40]}])
    run_monte_carlo(nodes, edges, events, [{"kind": "capacity", "target_id": S,
                                            "distribution": {"type": "uniform", "low": 10, "high": 90}},
                                           {"kind": "demand_pct", "target_id": C,
                                            "distribution": {"type": "uniform", "low": 50, "high": 150}}],
                    seed=1, runs=10)
    assert (nodes, edges, events) == before


def test_apply_parameter_returns_copies():
    nodes, edges, events = tiny()
    n, e, ev = apply_parameter(nodes, edges, events, "capacity", S, 5)
    assert n[0]["capacity"] == 5 and nodes[0]["capacity"] == 100
    n, e, ev = apply_parameter(nodes, edges, events, "demand_pct", C, 200)
    assert n[1]["meta"]["demands"] == {"electricity": 100} and nodes[1]["meta"]["demands"] == {"electricity": 50}


def test_list_parameters_describes_what_can_be_varied():
    nodes, edges, events = tiny()
    p = list_parameters(nodes, edges, events)
    assert [n["has_demand"] for n in p["nodes"]] == [False, True]
    assert p["nodes"][0]["unit"] == "kW"
    assert p["edges"][0]["label"] == "Supply -> Consumer"
    assert p["events"][0]["can_vary_pct"] and p["events"][0]["pct"] == 60
    assert {k["kind"] for k in p["kinds"]} == {"capacity", "demand_pct", "strength", "event_duration", "event_pct"}


# ---------- Monte Carlo ----------
def mc(seed=7, runs=40, **kw):
    nodes, edges, events = tiny()
    params = [{"kind": "capacity", "target_id": S, "distribution": {"type": "uniform", "low": 30, "high": 130}},
              {"kind": "event_pct", "target_id": 1, "distribution": {"type": "triangular", "low": 20, "mode": 60, "high": 90}}]
    return run_monte_carlo(nodes, edges, events, params, seed=seed, runs=runs, **kw)


def test_same_seed_gives_identical_results_and_different_seed_different_samples():
    a, b, c = mc(seed=7), mc(seed=7), mc(seed=8)
    assert a == b
    assert [s["values"] for s in a["samples"]] != [s["values"] for s in c["samples"]]


def test_samples_stay_inside_their_bounds_and_runs_are_counted():
    out = mc(runs=60)
    assert out["runs"] == 60 and len(out["samples"]) == 60 and out["stats"]["impact_score"]["n"] == 60
    for s in out["samples"]:
        assert 30 <= s["values"][0] <= 130 and 20 <= s["values"][1] <= 90
    assert sum(out["histogram"]["counts"]) == 60


def test_every_stored_sample_can_be_recomputed_exactly():
    nodes, edges, events = tiny()
    out = mc(runs=25)
    for s in out["samples"]:
        n, e, ev = nodes, edges, events
        for d, v in zip(out["distributions"], s["values"]):
            n, e, ev = apply_parameter(n, e, ev, d["kind"], d["target_id"], v)
        assert run_simulation(n, e, ev)["metrics"]["impact_score"] == s["impact_score"]


def test_statistics_come_from_the_stored_scores():
    out = mc(runs=30)
    scores_ = [s["impact_score"] for s in out["samples"]]
    assert out["stats"]["impact_score"] == stats(scores_)
    assert out["stats"]["impact_score"]["min"] == min(scores_) and out["stats"]["impact_score"]["max"] == max(scores_)


def test_correlations_have_the_expected_sign():
    out = mc(runs=80)
    cap, pct = out["correlations"]
    assert cap["pearson"] < 0 < pct["pearson"]       # more capacity lowers the score; a bigger reduction raises it


def test_node_shares_are_fractions_of_runs():
    out = mc(runs=20)
    for row in out["nodes"]:
        assert 0 <= row["share_failed"] <= row["share_affected"] <= 1
        assert row["share_affected"] * 20 == pytest.approx(round(row["share_affected"] * 20))
    assert "probabilit" not in " ".join(out["notes"]).replace("not a real-world probability", "").replace("empirically established probabilities", "")


def test_a_constant_parameter_has_no_correlation():
    nodes, edges, events = tiny()
    out = run_monte_carlo(nodes, edges, events,
                          [{"kind": "capacity", "target_id": S, "distribution": {"type": "uniform", "low": 300, "high": 400}}],
                          seed=3, runs=10)
    assert out["stats"]["impact_score"]["max"] == 0 and out["correlations"][0]["pearson"] is None   # always absorbed


def test_monte_carlo_validation():
    nodes, edges, events = tiny()
    good = {"kind": "capacity", "target_id": S, "distribution": {"type": "uniform", "low": 1, "high": 2}}
    with pytest.raises(AnalysisInputError, match="between 10 and 500 runs"):
        run_monte_carlo(nodes, edges, events, [good], seed=1, runs=9)
    with pytest.raises(AnalysisInputError, match="between 10 and 500 runs"):
        run_monte_carlo(nodes, edges, events, [good], seed=1, runs=501)
    with pytest.raises(AnalysisInputError, match="listed twice"):
        run_monte_carlo(nodes, edges, events, [good, good], seed=1, runs=10)
    bad = {**good, "distribution": {"type": "uniform", "low": 5, "high": 2}}
    with pytest.raises(AnalysisInputError, match="low must be below high"):
        run_monte_carlo(nodes, edges, events, [bad], seed=1, runs=10)
    with pytest.raises(AnalysisInputError, match="between 1 and 5 parameters"):
        run_monte_carlo(nodes, edges, events, [], seed=1, runs=10)


def test_monte_carlo_time_budget():
    ticks = iter(range(10_000))
    with pytest.raises(AnalysisLimitError):
        mc(runs=50, max_seconds=5.5, clock=lambda: next(ticks))


# ---------- the NEXUS Campus, with the real sample scenario ----------
def campus_case():
    ids, nodes, edges = campus_graph()
    return ids, nodes, edges, sample_events(SAMPLE_SCENARIOS[0], ids)       # primary grid failure


def test_campus_generator_capacity_sweep():
    # Substation level = min(1, 0.8 * generator / 790); unserved electricity = 790 - 0.8 * generator (floored at 0)
    ids, nodes, edges, events = campus_case()
    gen = ids["Backup Diesel Generator"]
    p = run_sweep(nodes, edges, events, [{"kind": "capacity", "target_id": gen,
                                          "values": [0, 200, 400, 600, 800, 1000, 1200]}])["parameters"][0]
    assert [pt["metrics"]["unserved"]["electricity (kW)"] for pt in p["points"]] == [790, 630, 470, 310, 150, 0, 0]
    s = scores(p)
    assert s[2] == 0.45522                          # the unchanged scenario (generator 400 kW)
    assert s == sorted(s, reverse=True) and s[-1] == s[-2] == 0.064935      # flat from 987.5 kW upwards
    assert p["summary"]["trend"] == "decreasing"
    assert p["summary"]["largest_step"]["between"] == [600.0, 800.0]        # measured: -0.130884, vs -0.130244 for 800-1000


def test_campus_duration_sweep():
    ids, nodes, edges, _ = campus_case()
    events = [{"id": 1, "event_type": "failure", "target_node_id": ids["Primary Grid Supply"], "params": {},
               "start_time": 2.0, "duration": None}]
    p = run_sweep(nodes, edges, events, [{"kind": "event_duration", "target_id": 1, "values": [2, 4, 8]}])["parameters"][0]
    assert scores(p) == [0.45522] * 3
    assert [pt["metrics"]["impact_hours"] for pt in p["points"]] == [0.91044, 1.820879, 3.641759]   # 0.45522 x hours
    assert [pt["metrics"]["recovered_at"] for pt in p["points"]] == [4, 6, 10]


def test_campus_monte_carlo_is_fast_enough_and_reproducible():
    ids, nodes, edges, events = campus_case()
    params = [{"kind": "capacity", "target_id": ids["Backup Diesel Generator"],
               "distribution": {"type": "triangular", "low": 200, "mode": 400, "high": 1000}}]
    a = run_monte_carlo(nodes, edges, events, params, seed=42, runs=100)
    b = run_monte_carlo(nodes, edges, events, params, seed=42, runs=100)
    assert a == b and 0.0649 <= a["stats"]["impact_score"]["min"] <= a["stats"]["impact_score"]["max"] <= 0.5642
    assert a["correlations"][0]["pearson"] < -0.9
