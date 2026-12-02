"""Writes docs/api.md from the real FastAPI application, so the API reference can never drift from the code.

Run from the backend folder (virtual environment active):   python scripts/export_api_docs.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.main import app  # noqa: E402

TAG_ORDER = ["health", "dashboard", "environments", "graph", "scenarios", "simulations", "comparisons", "analyses", "reports", "explanations"]
TITLE = {"health": "Health", "dashboard": "Dashboard", "environments": "Environments", "graph": "Nodes, connections and event types",
         "scenarios": "Scenarios and interventions", "simulations": "Simulations", "comparisons": "Comparisons",
         "analyses": "Sensitivity and uncertainty analyses", "reports": "Reports", "explanations": "Explanations"}


def ref_name(op: dict) -> str:
    schema = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    return schema.get("$ref", "").split("/")[-1] or ("(file)" if op.get("requestBody") else "")


def main() -> None:
    spec = app.openapi()
    groups: dict[str, list[tuple]] = {}
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            if method not in ("get", "post", "put", "patch", "delete"):
                continue
            tag = (op.get("tags") or ["other"])[0]
            ok = next((c for c in op["responses"] if c.startswith("2")), "200")
            query = ", ".join(p["name"] for p in op.get("parameters", []) if p["in"] == "query")
            groups.setdefault(tag, []).append((path, method.upper(), op.get("summary", ""), ref_name(op), ok, query))
    out = ["# NEXUS API reference", "",
           "Generated from the running application by `backend/scripts/export_api_docs.py`. "
           "The live, interactive version is at http://127.0.0.1:8000/docs while the backend is running.", "",
           "## Conventions", "",
           "* Every route is under `/api`. Bodies and responses are JSON (reports are files).",
           "* Errors are `{\"detail\": \"...\"}`: `404` not found, `409` conflict or locked (for example a draft scenario cannot run), "
           "`413` body too large, `422` invalid input, `429` too many heavy requests (see `Retry-After`), `500` generic failure (details only in the server log).",
           "* There is no login. The server only accepts the Host names in `NEXUS_ALLOWED_HOSTS` (default localhost and 127.0.0.1).",
           "* Rate-limited routes (60 per minute per client by default): simulate, sensitivity, monte-carlo, reports, explain, comparisons.", ""]
    total = 0
    for tag in TAG_ORDER + sorted(set(groups) - set(TAG_ORDER)):
        if tag not in groups:
            continue
        out += [f"## {TITLE.get(tag, tag.title())}", "", "| Method | Path | Summary | Body | Success | Query |", "|---|---|---|---|---|---|"]
        for path, method, summary, body, ok, query in sorted(groups[tag], key=lambda r: (r[0], r[1])):
            out.append(f"| {method} | `{path}` | {summary} | {body or '-'} | {ok} | {query or '-'} |")
            total += 1
        out.append("")
    out.insert(2, f"{total} endpoints.\n")
    (ROOT.parent / "docs" / "api.md").write_text("\n".join(out), encoding="utf-8")
    print(f"wrote docs/api.md with {total} endpoints")


if __name__ == "__main__":
    main()
