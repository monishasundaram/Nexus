"""Graph editor end-to-end tests: create, add, move, connect, edit and delete, each confirmed in the database through the API."""
import time

from conftest import ok


def until(fn, what: str, seconds: float = 10):
    """Poll until fn() returns something truthy; the editor saves after the gesture, so the database lags the screen slightly."""
    end = time.time() + seconds
    while time.time() < end:
        value = fn()
        if value:
            return value
        time.sleep(0.2)
    raise AssertionError(f"timed out waiting for: {what}")


def detail(api, env_id):
    return ok(api.get(f"/environments/{env_id}"))


def centre(locator):
    box = locator.bounding_box()
    assert box, "element has no box (not visible?)"
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def settled(locator, tries=40):
    """The centre of an element once it has stopped moving (the editor may still be re-fitting the view after a change)."""
    last = None
    for _ in range(tries):
        now = centre(locator)
        if now == last:
            return now
        last = now
        locator.page.wait_for_timeout(100)
    raise AssertionError("element kept moving and never settled")


def drag(page, start, end, steps=15):
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end, steps=steps)
    page.mouse.up()


def test_create_an_environment_from_the_list(page, api):
    page.goto("/environments")
    page.get_by_placeholder("New environment name").fill("E2E created from the form")
    page.get_by_role("button", name="Create", exact=True).click()
    page.wait_for_url("**/environments/*")
    env_id = int(page.url.rstrip("/").split("/")[-1])
    env = detail(api, env_id)
    assert env["name"] == "E2E created from the form"
    assert env["nodes"] == [] and env["edges"] == []
    page.get_by_label("Environment name").wait_for()


def test_add_move_connect_and_delete(page, api):
    env_id = ok(api.post("/environments", json={"name": "E2E editor flow"}))["id"]
    page.goto(f"/environments/{env_id}")
    add = page.get_by_role("button", name="+ Add node")
    add.wait_for()

    # add two nodes (they appear near the centre of the view and may overlap)
    add.click()
    until(lambda: len(detail(api, env_id)["nodes"]) == 1, "first node saved")
    add.click()
    until(lambda: len(detail(api, env_id)["nodes"]) == 2, "second node saved")
    page.locator(".react-flow__node").nth(1).wait_for()
    assert page.locator(".react-flow__node").count() == 2
    first, second = sorted(detail(api, env_id)["nodes"], key=lambda n: n["id"])

    # move the second node to the right: the new position must reach the database
    node2 = page.locator(f'.react-flow__node[data-id="{second["id"]}"]')
    x, y = settled(node2)
    drag(page, (x, y), (x + 320, y + 120))
    before = second["pos_x"]
    until(lambda: next(n for n in detail(api, env_id)["nodes"] if n["id"] == second["id"])["pos_x"] > before + 50,
          "moved position saved")

    # connect: drag from the first node's right handle to the second node's left handle
    src = page.locator(f'.react-flow__node[data-id="{first["id"]}"] .react-flow__handle-right')
    dst = page.locator(f'.react-flow__node[data-id="{second["id"]}"] .react-flow__handle-left')
    page.wait_for_timeout(300)  # let the view finish re-fitting after the move
    drag(page, settled(src), settled(dst))
    edges = until(lambda: detail(api, env_id)["edges"], "edge saved")
    assert len(edges) == 1
    assert (edges[0]["source_id"], edges[0]["destination_id"]) == (first["id"], second["id"])  # source supplies destination

    # the new connection is selected: delete it (the editor asks first)
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Delete", exact=True).click()
    until(lambda: detail(api, env_id)["edges"] == [], "edge deleted")

    # delete the first node
    page.locator(f'.react-flow__node[data-id="{first["id"]}"]').click()
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Delete node").click()
    left = until(lambda: len(detail(api, env_id)["nodes"]) == 1 and detail(api, env_id)["nodes"], "node deleted")
    assert left[0]["id"] == second["id"]


def test_declining_the_delete_dialog_keeps_the_node(page, api):
    env_id = ok(api.post("/environments", json={"name": "E2E keep on cancel"}))["id"]
    node = ok(api.post(f"/environments/{env_id}/nodes", json={"name": "Keep me", "category": "building", "pos_x": 100, "pos_y": 100}))
    page.goto(f"/environments/{env_id}")
    page.locator(f'.react-flow__node[data-id="{node["id"]}"]').click()
    page.once("dialog", lambda d: d.dismiss())
    page.get_by_role("button", name="Delete node").click()
    page.wait_for_timeout(500)
    assert [n["id"] for n in detail(api, env_id)["nodes"]] == [node["id"]]


def test_editing_a_node_saves_its_fields(page, api):
    env_id = ok(api.post("/environments", json={"name": "E2E node form"}))["id"]
    node = ok(api.post(f"/environments/{env_id}/nodes", json={"name": "Pump", "category": "water", "pos_x": 100, "pos_y": 100}))
    page.goto(f"/environments/{env_id}")
    page.locator(f'.react-flow__node[data-id="{node["id"]}"]').click()
    page.get_by_label("Name", exact=True).fill("Main pump")
    page.get_by_label("Capacity", exact=True).fill("250")
    page.get_by_role("button", name="Save changes").click()
    saved = until(lambda: next(n for n in detail(api, env_id)["nodes"] if n["id"] == node["id"])["name"] == "Main pump", "name saved")
    assert saved
    stored = next(n for n in detail(api, env_id)["nodes"] if n["id"] == node["id"])
    assert stored["capacity"] == 250
    assert page.get_by_text("All changes saved").is_visible()


def test_renaming_the_environment_and_validating_the_graph(page, api):
    env_id = ok(api.post("/environments", json={"name": "E2E rename"}))["id"]
    ok(api.post(f"/environments/{env_id}/nodes", json={"name": "Lonely", "category": "building", "pos_x": 0, "pos_y": 0}))
    page.goto(f"/environments/{env_id}")
    box = page.get_by_label("Environment name")
    box.fill("E2E renamed")
    box.blur()
    until(lambda: detail(api, env_id)["name"] == "E2E renamed", "environment renamed")
    with page.expect_response(lambda r: r.url.endswith(f"/environments/{env_id}/validate")) as resp:
        page.get_by_role("button", name="Validate graph").click()
    assert resp.value.status == 200
