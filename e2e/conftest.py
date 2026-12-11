"""End-to-end test fixtures: a real backend, a real frontend dev server and a real Chromium.

By default the fixtures start everything themselves on free ports, with a throw-away SQLite database that is
migrated with Alembic exactly like a real install. To test an already running copy instead, set NEXUS_E2E_URL
(frontend) and NEXUS_E2E_API (backend).

One-time setup:   pip install -r backend/requirements.txt pytest playwright httpx ; python -m playwright install chromium
Run:              pytest e2e -q
Optional env:     NEXUS_CHROMIUM = path of a Chromium binary, for machines where `playwright install` cannot download one.
"""
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait(url: str, what: str, seconds: float = 60) -> None:
    end = time.time() + seconds
    while time.time() < end:
        try:
            if httpx.get(url, timeout=2).status_code < 500:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{what} did not become ready at {url} within {seconds:.0f}s")


def _stop(proc: subprocess.Popen) -> None:
    """Stop a server and everything it started, by process group (never by name pattern)."""
    try:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


@pytest.fixture(scope="module")
def stack():
    """A fresh backend, database and frontend per test module, so no module depends on what another one created."""
    web, api = os.getenv("NEXUS_E2E_URL"), os.getenv("NEXUS_E2E_API")
    if web and api:
        yield {"web": web.rstrip("/"), "api": api.rstrip("/")}
        return
    tmp = tempfile.TemporaryDirectory()
    api_port, web_port = _free_port(), _free_port()
    api_url, web_url = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{web_port}"
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{Path(tmp.name, 'e2e.db').as_posix()}",
           "REPORTS_DIR": str(Path(tmp.name, "reports")), "NEXUS_API_URL": api_url}
    env.pop("TEST_DATABASE_URL", None)
    backend = ROOT / "backend"
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=backend, env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    procs = [
        subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(api_port)], cwd=backend, env=env,
                         start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen(["npx", "--no-install", "vite", "--port", str(web_port), "--host", "127.0.0.1", "--strictPort"],
                         cwd=ROOT / "frontend", env=env, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
    ]
    try:
        _wait(f"{api_url}/api/health", "backend")
        _wait(f"{web_url}/api/health", "frontend dev server (and its proxy to the backend)")
        yield {"web": web_url, "api": api_url}
    finally:
        for p in procs:
            _stop(p)
        tmp.cleanup()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        path = os.getenv("NEXUS_CHROMIUM")
        b = p.chromium.launch(executable_path=path, args=["--no-sandbox"]) if path else p.chromium.launch()
        yield b
        b.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    setattr(item, "rep_" + outcome.get_result().when, outcome.get_result())


@pytest.fixture()
def page(browser, stack, request):
    """A fresh browser context per test. Any JavaScript error on the page fails the test.
    A test marked allow_409 may see the browser's own log line for an expected "409 Conflict" answer."""
    allow_409 = request.node.get_closest_marker("allow_409") is not None
    context = browser.new_context(viewport={"width": 1280, "height": 900}, base_url=stack["web"])
    pg = context.new_page()
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: errors.append(m.text[:200])
          if m.type == "error" and not (allow_409 and "status of 409" in m.text) else None)
    yield pg
    failed = getattr(request.node, "rep_call", None) is not None and request.node.rep_call.failed
    if failed:  # a picture of the screen at the moment of failure makes a flaky test explain itself
        out = Path(__file__).parent / "artifacts"
        out.mkdir(exist_ok=True)
        pg.screenshot(path=str(out / (request.node.name + ".png")), full_page=True)
    context.close()
    assert not errors, f"JavaScript errors on the page: {errors[:5]}"


@pytest.fixture()
def api(stack):
    with httpx.Client(base_url=stack["api"] + "/api", timeout=60) as c:
        yield c


def ok(response: httpx.Response):
    assert response.status_code < 300, f"{response.request.method} {response.request.url} -> {response.status_code}: {response.text[:300]}"
    return response.json() if response.content else None


@pytest.fixture(scope="module")
def demo(stack):
    """The demo campus with its four sample scenarios and one finished simulation of each, built once through the API."""
    with httpx.Client(base_url=stack["api"] + "/api", timeout=120) as c:
        env = ok(c.post("/demo/campus"))
        ok(c.post(f"/environments/{env['id']}/demo-scenarios"))
        scenarios = {s["name"]: s for s in ok(c.get("/scenarios", params={"environment_id": env["id"]})) if s["status"] == "final"}
        sims = {name: ok(c.post(f"/scenarios/{s['id']}/simulate"))["id"] for name, s in scenarios.items()}
        nodes = ok(c.get(f"/environments/{env['id']}"))["nodes"]
        generator = next(n for n in nodes if "generator" in n["name"].lower())
        return {"env_id": env["id"], "scenarios": scenarios, "sims": sims, "generator_id": generator["id"], "nodes": nodes}
