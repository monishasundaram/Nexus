"""Load demo data through the public API so audits and end-to-end tests have something to show.

Creates: the NEXUS Campus, the four sample scenarios, one simulation per scenario, one comparison,
one sensitivity sweep (generator capacity) and one seeded Monte Carlo analysis.
Every call goes through the same API the browser uses; any non-2xx answer stops the script.

Usage:   python tools/seed_demo.py            (NEXUS_API defaults to http://127.0.0.1:8000)
Needs:   pip install httpx
"""
import os
import sys

import httpx

API = os.getenv("NEXUS_API", "http://127.0.0.1:8000") + "/api"


def call(client: httpx.Client, method: str, path: str, **kw):
    r = client.request(method, API + path, **kw)
    if r.status_code >= 300:
        sys.exit(f"{method} {path} -> {r.status_code}: {r.text[:300]}")
    return r.json() if r.content else None


def main() -> int:
    with httpx.Client(timeout=60) as c:
        env = call(c, "POST", "/demo/campus")
        env_id = env["id"]
        call(c, "POST", f"/environments/{env_id}/demo-scenarios")
        scenarios = [s for s in call(c, "GET", "/scenarios", params={"environment_id": env_id}) if s["status"] == "final"]
        if len(scenarios) < 2:
            sys.exit(f"expected at least 2 final sample scenarios, found {len(scenarios)}")
        sim_ids = [call(c, "POST", f"/scenarios/{s['id']}/simulate")["id"] for s in scenarios]
        call(c, "POST", "/comparisons", json={"simulation_ids": sim_ids[:2]})
        nodes = call(c, "GET", f"/environments/{env_id}")["nodes"]
        gen = next(n for n in nodes if "generator" in n["name"].lower())
        primary = next(s for s in scenarios if s["name"] == "Primary electricity supply failure")
        sid = primary["id"]
        call(c, "POST", f"/scenarios/{sid}/sensitivity",
             json={"parameters": [{"kind": "capacity", "target_id": gen["id"], "values": [0, 200, 400, 600, 800, 1000, 1200]}]})
        call(c, "POST", f"/scenarios/{sid}/monte-carlo",
             json={"seed": 42, "runs": 50,
                   "parameters": [{"kind": "capacity", "target_id": gen["id"],
                                   "distribution": {"type": "uniform", "low": 400, "high": 1000}}]})
        print(f"seeded environment {env_id}: {len(scenarios)} scenarios, {len(sim_ids)} simulations, "
              f"1 comparison, 1 sweep, 1 Monte Carlo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
