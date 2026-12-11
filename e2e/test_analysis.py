"""Comparison, sensitivity sweep, reports and explanations, driven through the browser and checked against the stored data."""
import csv
import io
import json

from conftest import ok
from test_editor import until

PRIMARY = "Primary electricity supply failure"


def test_compare_two_simulations(page, api, demo):
    a, b = (demo["sims"][n] for n in list(demo["sims"])[:2])
    page.goto("/compare")
    page.get_by_label(f"Select simulation {a}").wait_for()
    page.locator("tr", has=page.get_by_label(f"Select simulation {a}")).click()
    page.locator("tr", has=page.get_by_label(f"Select simulation {b}")).click()
    page.get_by_role("button", name="Compare 2 selected").click()
    page.wait_for_url("**/compare/*")
    cid = int(page.url.rstrip("/").split("/")[-1])
    page.get_by_role("heading", name=f"Comparison #{cid}").wait_for()
    assert page.get_by_role("heading", name="Why do the results differ?").is_visible()
    saved = next(c for c in ok(api.get("/comparisons")) if c["id"] == cid)
    assert sorted(saved["simulation_ids"]) == sorted([a, b])


def test_sensitivity_sweep_finds_the_known_threshold(page, api, demo):
    """Generator capacity 0 to 1200 on the primary grid failure: the largest score step lies between 600 and 800."""
    sid = demo["scenarios"][PRIMARY]["id"]
    page.goto("/sensitivity")
    page.locator("select").first.select_option(str(sid))
    page.get_by_label("What to vary").select_option("capacity")
    page.get_by_label("Target").select_option(str(demo["generator_id"]))
    page.get_by_label("Values to test (comma separated, you can edit this list)").fill("0, 200, 400, 600, 800, 1000, 1200")
    page.get_by_role("button", name="Run sweep").click()
    page.wait_for_url("**/sensitivity/*")
    page.get_by_text("Largest change in impact score").first.wait_for()
    assert page.get_by_text("between 600 and 800", exact=False).first.is_visible()

    aid = int(page.url.rstrip("/").split("/")[-1])
    step = ok(api.get(f"/analyses/{aid}"))["result"]["parameters"][0]["summary"]["largest_step"]
    assert step["between"] == [600.0, 800.0]
    assert step["score_change"] < 0  # more generator capacity means a lower impact score


def test_downloading_each_report_format(page, api, demo):
    sim = demo["sims"][PRIMARY]
    page.goto(f"/reports?sim={sim}")
    page.get_by_role("button", name="Download PDF").wait_for()

    with page.expect_download() as d:
        page.get_by_role("button", name="Download PDF").click()
    pdf = open(d.value.path(), "rb").read()
    assert pdf.startswith(b"%PDF") and len(pdf) > 2000

    with page.expect_download() as d:
        page.get_by_role("button", name="Download JSON").click()
    doc = json.loads(open(d.value.path(), encoding="utf-8").read())
    stored = ok(api.get(f"/simulations/{sim}"))["result"]["metrics"]["impact_score"]
    assert doc["summary"]["impact_score"] == stored  # the report carries the engine's stored score, not a recomputed one
    assert round(stored, 3) == 0.455

    with page.expect_download() as d:
        page.get_by_role("button", name="Download CSV (node table)").click()
    rows = list(csv.reader(io.StringIO(open(d.value.path(), encoding="utf-8-sig").read())))
    assert len(rows) == 1 + len(demo["nodes"])  # header plus one row per node


def test_explanations_are_built_from_facts_and_never_use_ai_unasked(page, api, demo):
    sim = demo["sims"][PRIMARY]
    page.goto(f"/results/{sim}")
    page.get_by_role("heading", name="Explain this result").wait_for()

    # asking about a node without choosing one is refused on screen and stores nothing
    page.get_by_role("button", name="Why was a node affected?").click()
    page.wait_for_timeout(300)
    assert ok(api.get(f"/simulations/{sim}/explanations")) == []

    page.get_by_label("Node (for", exact=False).select_option(index=1)
    page.get_by_role("button", name="Why was a node affected?").click()
    page.get_by_text("Facts used").first.wait_for()
    records = until(lambda: ok(api.get(f"/simulations/{sim}/explanations")), "explanation stored")
    assert len(records) == 1
    assert records[0]["mode"] != "ai"  # the AI box was not ticked, so no model was involved
    assert records[0]["facts"], "an explanation must carry the numbered facts it was built from"
