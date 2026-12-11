"""Scenario forms and simulation runs, driven through the browser and checked against hand-worked numbers."""
import pytest

from conftest import ok


def result_card(page, title: str):
    """The value shown in a summary card, found by the card's title."""
    return page.get_by_text(title, exact=True).locator("xpath=following-sibling::div[1]")


def choose_environment(page, env_id: int):
    page.get_by_label("Environment for the new scenario").select_option(str(env_id))


def test_primary_grid_failure_reference_numbers_through_the_ui(page, api):
    """From a fresh click on 'Load NEXUS Campus demo' to the verified 1.0 reference result (14 of 21 affected, score 0.455)."""
    page.goto("/environments")
    page.get_by_role("button", name="Load NEXUS Campus demo").click()
    page.wait_for_url("**/environments/*")
    env_id = int(page.url.rstrip("/").split("/")[-1])

    page.goto("/scenarios")
    choose_environment(page, env_id)
    page.get_by_role("button", name="Add sample scenarios").click()
    page.get_by_text("Added 4 sample scenarios.").wait_for()

    card = page.locator("div.rounded-xl", has=page.get_by_role("heading", name="Primary electricity supply failure")) \
        .filter(has_text=f"NEXUS Campus")
    card.first.get_by_role("link", name="Open").click()
    page.wait_for_url("**/scenarios/*")
    page.get_by_role("button", name="Run simulation").click()
    page.wait_for_url("**/results/*")

    assert result_card(page, "Affected nodes").inner_text() == "14 of 21"
    assert result_card(page, "Modelled impact score").inner_text() == "0.455"
    assert page.get_by_text("1 direct · 13 indirect").is_visible()
    assert page.get_by_text("A modelled index, not a probability.", exact=False).first.is_visible()

    sim_id = int(page.url.rstrip("/").split("/")[-1])
    stored = ok(api.get(f"/simulations/{sim_id}"))
    assert round(stored["result"]["metrics"]["impact_score"], 3) == 0.455  # the screen shows what the engine stored


@pytest.mark.allow_409
def test_loading_the_demo_twice_explains_itself_and_creates_no_copy(page, api):
    if not any(e["is_demo"] for e in ok(api.get("/environments"))):
        ok(api.post("/demo/campus"))  # make sure it is loaded, whatever ran before
    before = len(ok(api.get("/environments")))
    page.goto("/environments")
    page.get_by_role("button", name="Load NEXUS Campus demo").click()
    page.get_by_text("NEXUS Campus is already loaded", exact=False).wait_for()
    assert len(ok(api.get("/environments"))) == before
    assert page.url.rstrip("/").endswith("/environments")


def test_scenario_form_save_validate_finalize_and_run(page, api):
    """A two-node graph worked by hand: if A fails, B (which requires A at strength 1) loses everything, so the score is exactly 1.000."""
    env_id = ok(api.post("/environments", json={"name": "E2E tiny chain"}))["id"]
    a = ok(api.post(f"/environments/{env_id}/nodes", json={"name": "Source A", "category": "electricity", "capacity": 100, "importance": 0.5, "pos_x": 0, "pos_y": 0}))
    b = ok(api.post(f"/environments/{env_id}/nodes", json={"name": "Building B", "category": "building", "importance": 0.5, "pos_x": 300, "pos_y": 0}))
    ok(api.post(f"/environments/{env_id}/edges", json={"source_id": a["id"], "destination_id": b["id"], "relationship_type": "required", "strength": 1}))

    page.goto("/scenarios")
    choose_environment(page, env_id)
    page.get_by_placeholder("New scenario name").fill("E2E source A fails")
    page.get_by_role("button", name="Create scenario").click()
    page.wait_for_url("**/scenarios/*")
    sid = int(page.url.rstrip("/").split("/")[-1])

    page.get_by_role("button", name="+ Add event").click()
    page.get_by_label("Event type").select_option("failure")
    page.get_by_label("Target node").select_option(str(a["id"]))
    page.get_by_label("Start time (hours)").fill("0")
    page.get_by_role("button", name="Save draft").click()
    page.get_by_text("Draft saved.").wait_for()
    events = ok(api.get(f"/scenarios/{sid}"))["events"]
    assert len(events) == 1 and events[0]["event_type"] == "failure" and events[0]["target_node_id"] == a["id"]

    # running before finalizing is not offered
    assert page.get_by_role("button", name="Run simulation").count() == 0

    page.get_by_role("button", name="Validate").click()
    page.get_by_role("button", name="Finalize").wait_for()
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Finalize").click()
    page.get_by_text("Scenario finalized and locked.").wait_for()
    assert ok(api.get(f"/scenarios/{sid}"))["status"] == "final"

    page.get_by_role("button", name="Run simulation").click()
    page.wait_for_url("**/results/*")
    assert result_card(page, "Affected nodes").inner_text() == "2 of 2"
    assert result_card(page, "Modelled impact score").inner_text() == "1.000"
    assert page.get_by_text("1 direct · 1 indirect").is_visible()


def test_a_scenario_event_without_a_target_is_rejected_and_nothing_is_saved(page, api):
    env_id = ok(api.post("/environments", json={"name": "E2E invalid event"}))["id"]
    ok(api.post(f"/environments/{env_id}/nodes", json={"name": "Only node", "category": "building", "pos_x": 0, "pos_y": 0}))
    sid = ok(api.post(f"/environments/{env_id}/scenarios", json={"name": "E2E no target"}))["id"]
    page.goto(f"/scenarios/{sid}")
    page.get_by_role("button", name="+ Add event").click()
    page.get_by_role("button", name="Save draft").click()
    page.locator("div.border-danger\\/40").first.wait_for()
    assert ok(api.get(f"/scenarios/{sid}"))["events"] == []
