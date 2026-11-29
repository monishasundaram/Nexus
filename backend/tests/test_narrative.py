import re

import pytest

from app.engine.compare import compare
from app.engine.narrative import KINDS, ExplainError, collect_facts, explain, fmt, pct
from app.engine.sensitivity import run_sweep
from helpers8 import payload_for

NUM = re.compile(r"\d+(?:\.\d+)?")


def numbers(text: str) -> set[str]:
    return set(NUM.findall(text))


def book_for(payload, **kw):
    return collect_facts(payload, **kw)


def test_number_formatting():
    assert fmt(0.4552) == "0.455" and fmt(470.0) == "470" and fmt(-0.0001) == "0" and fmt(127.468) == "127.468"
    assert pct(0.4049) == "40%" and pct(1) == "100%" and pct(0) == "0%"


def test_facts_are_numbered_in_order_and_match_the_engine():
    payload, _ = payload_for(0)
    book = book_for(payload)
    assert [f["ref"] for f in book.facts] == [f"F{i}" for i in range(1, len(book.facts) + 1)]
    text = " ".join(f["text"] for f in book.facts)
    assert "peak impact score was 0.455" in text                        # verified Phase 4 result for the primary grid failure
    assert "14 of 21 nodes were affected: 1 directly and 13 indirectly; 1 failed and 13 degraded" in text
    assert "Unserved electricity (kW): 0 in the baseline and 470 in the scenario" in text
    assert "not a probability" in text


def test_summary_only_says_what_the_facts_say():
    payload, _ = payload_for(0)
    book = book_for(payload)
    out = explain("summary", book, payload)
    fact_numbers = numbers(" ".join(f["text"] for f in book.facts))
    for p in out["paragraphs"]:
        assert numbers(p["text"]) <= fact_numbers                       # no number appears that is not in a fact
        for r in p["refs"]:
            assert r in {f["ref"] for f in book.facts}
        if p["refs"]:                                                   # a cited paragraph is exactly the fact text
            assert p["text"] == book.by_refs(p["refs"])[0]["text"]
    assert any("not a probability" in p["text"] for p in out["paragraphs"])


def test_node_explanation_uses_the_trace():
    payload, ids = payload_for(0)
    sub = ids["Main Substation"]
    book = book_for(payload, node_id=sub)
    out = explain("node", book, payload, node_id=sub)
    text = " ".join(p["text"] for p in out["paragraphs"])
    assert "'Main Substation' (electricity): service level 100% -> 41%" in text     # 320 kW of 790 kW
    assert "Dependency path: Primary Grid Supply -> Main Substation." in text
    assert "indirectly affected" in text


def test_a_node_that_is_not_affected_is_said_to_be_unaffected():
    payload, ids = payload_for(0)
    gen = ids["Backup Diesel Generator"]
    book = book_for(payload, node_id=gen)
    out = explain("node", book, payload, node_id=gen)
    assert "is not affected in this simulation" in out["paragraphs"][-1]["text"]


def test_bad_requests_are_refused():
    payload, _ = payload_for(0)
    book = book_for(payload)
    with pytest.raises(ExplainError, match="Choose a node"):
        explain("node", book, payload)
    with pytest.raises(ExplainError, match="not part of this simulation"):
        explain("node", collect_facts(payload, node_id=99999), payload, node_id=99999)
    with pytest.raises(ExplainError, match="Unknown"):
        explain("prophecy", book, payload)
    with pytest.raises(ExplainError, match="comparison"):
        explain("compare", book, payload)


def test_chains_and_limitations():
    payload, _ = payload_for(0)
    book = book_for(payload)
    chains = explain("chains", book, payload)["paragraphs"]
    assert chains and all(" -> " in p["text"] for p in chains) and all(p["refs"] for p in chains)
    lim = " ".join(p["text"] for p in explain("limitations", book, payload)["paragraphs"])
    assert "Impact score formula:" in lim and "Model limitation:" in lim and "synthetic" in lim


def test_scenario_assumptions_entered_by_the_user_are_quoted():
    payload, _ = payload_for(0, assumptions=["Generator starts within one minute."])
    lim = " ".join(p["text"] for p in explain("limitations", book_for(payload), payload)["paragraphs"])
    assert "Scenario assumption entered by the user: Generator starts within one minute." in lim


def test_sensitivity_without_data_says_so_and_with_data_quotes_it():
    payload, ids = payload_for(0)
    none = explain("sensitivity", book_for(payload), payload, analyses=[])["paragraphs"]
    assert "not enough data" in none[-1]["text"]
    gen = ids["Backup Diesel Generator"]
    sweep = run_sweep(payload["snapshot"]["nodes"], payload["snapshot"]["edges"], payload["snapshot"]["events"],
                      [{"kind": "capacity", "target_id": gen, "values": [0, 400, 800]}])
    analyses = [{"id": 7, "created_at": "x", "result": sweep}]
    out = explain("sensitivity", book_for(payload, analyses=analyses), payload, analyses=analyses)["paragraphs"]
    text = " ".join(p["text"] for p in out)
    assert "Sweep #7" in text and "tested from 0 to 800 kW" in text and "not a ranking of real-world importance" in text
    assert "not enough data" not in text


def test_suggestions_follow_from_the_results_and_are_labelled_as_ideas():
    payload, _ = payload_for(0)
    out = explain("suggestions", book_for(payload), payload, analyses=[])["paragraphs"]
    text = " ".join(p["text"] for p in out)
    assert out[0]["text"].startswith("These are ideas to test") and "not predictions" in out[0]["text"]
    assert "'Primary Grid Supply'" in text and "470" in text            # unserved electricity of the primary failure
    assert "add a recovery event" in text and "sensitivity sweep" in text


def test_compare_restates_the_comparison_and_cites_it():
    a, _ = payload_for(2, sim_id=1)      # road closure
    b, _ = payload_for(3, sim_id=2)      # combined
    cmp_ = {"id": 5, **compare([a, b])}
    book = collect_facts(a, comparisons=[cmp_])
    out = explain("compare", book, a, comparisons=[cmp_])["paragraphs"]
    text = " ".join(p["text"] for p in out)
    assert "Comparison #5 covers simulations #1, #2" in text and "0.594 vs 0.207" in text
    assert all(p["refs"] for p in out)


def test_every_kind_is_covered():
    assert set(KINDS) == {"summary", "node", "chains", "limitations", "sensitivity", "suggestions", "compare"}
