"""Turn a report dict into JSON, CSV or PDF bytes. Output depends only on the report dict."""
import csv
import io
import json
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MAX_TRACES_IN_PDF = 40
MAX_TIMELINE_IN_PDF = 60


def render_json(report: dict) -> bytes:
    return json.dumps(report, indent=2, ensure_ascii=False).encode("utf-8")


# ---------- CSV ----------
def csv_safe(value):
    """Stop spreadsheet programs from running a cell that starts like a formula."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


CSV_COLUMNS = ["simulation_id", "scenario", "scenario_version", "model_version", "node_id", "node", "category", "importance",
               "baseline_level", "level", "delta", "baseline_state", "state", "impact", "trend", "absorbed", "event_ids"]


def render_csv(report: dict) -> bytes:
    """One row per node. UTF-8 with a byte-order mark so Excel reads non-English names correctly."""
    ident = report["identifiers"]
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(CSV_COLUMNS)
    for n in report["node_results"]:
        w.writerow([csv_safe(v) for v in (
            ident["simulation_id"], ident["scenario_name"], ident["scenario_version"], ident["model_version"],
            n["node_id"], n["name"], n["category"], n["importance"], n["baseline_level"], n["level"], n["delta"],
            n["baseline_state"], n["state"], n["impact"], n["trend"], n["absorbed"], " ".join(str(e) for e in n["event_ids"]))])
    return buf.getvalue().encode("utf-8-sig")


# ---------- PDF ----------
_REPLACE = {"→": "->", "←": "<-", "≈": "~", "−": "-", "≤": "<=", "≥": ">=", "×": "x", "•": "-", "…": "..."}


def pdf_text(value) -> str:
    """The built-in PDF fonts only cover Western European text. Anything else becomes '?', and JSON/CSV keep the original."""
    s = "" if value is None else str(value)
    for k, v in _REPLACE.items():
        s = s.replace(k, v)
    return escape(s.encode("cp1252", errors="replace").decode("cp1252"))


def _num(x) -> str:
    if isinstance(x, bool) or x is None:
        return "-" if x is None else str(x)
    if isinstance(x, (int, float)):
        s = f"{round(float(x), 3):.3f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(x)


def render_pdf(report: dict) -> bytes:
    ss = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12)
    small = ParagraphStyle("s", parent=body, fontSize=7.5, leading=9.5)
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=17, leading=21, alignment=0)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12.5, spaceBefore=10, spaceAfter=4, textColor=colors.HexColor("#0E7490"))
    warn = ParagraphStyle("w", parent=body, backColor=colors.HexColor("#FEF3C7"), borderPadding=4, textColor=colors.HexColor("#78350F"))

    def P(text, style=body):
        return Paragraph(pdf_text(text), style)

    def table(rows, widths, header=True):
        data = [[Paragraph(pdf_text(c), small) for c in r] for r in rows]
        t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
        style = [("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#94A3B8")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                 ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]
        if header:
            style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")))
        t.setStyle(TableStyle(style))
        return t

    r, ident, s = report, report["identifiers"], report["summary"]
    el = [P(r["title"], h1), P(r["disclaimer"], warn), Spacer(1, 4)]

    el.append(P("1. Identifiers", h2))
    el.append(table([["Item", "Value"], ["Simulation", f"#{ident['simulation_id']}"],
                     ["Scenario", f"{ident['scenario_name']} v{ident['scenario_version']} (id {ident['scenario_id']})"],
                     ["Environment", f"{ident['environment_name']} (id {ident['environment_id']})"],
                     ["Model version", ident["model_version"]], ["Simulation started", ident["simulation_started_at"]],
                     ["Report generated", r["generated_at"]], ["Baseline fingerprint", ident["base_hash"] or "-"]], [45, 125]))

    el.append(P("2. Where the numbers come from", h2))
    el.append(table([["Type", "Meaning"]] + [[p["kind"], p["text"]] for p in r["provenance"]], [42, 128]))

    el.append(P("3. Baseline", h2))
    b = r["baseline"]
    el.append(P(b["description"]))
    el.append(P("Nodes by category: " + ", ".join(f"{k} {v}" for k, v in b["nodes_by_category"].items()) +
                ". Connections by type: " + ", ".join(f"{k} {v}" for k, v in b["edges_by_type"].items()) + "."))
    if b["non_operational_nodes"]:
        el.append(P("Not operational at baseline: " + ", ".join(f"{n['name']} ({n['state']})" for n in b["non_operational_nodes"]) + "."))

    el.append(P("4. Scenario events and assumptions", h2))
    el.append(table([["Event", "Start (h)", "Duration (h)"]] + [[e["label"], _num(e["start_time"]), _num(e["duration"]) if e["duration"] is not None else "whole run"]
                                                                  for e in r["events"]], [110, 25, 35]))
    for label in r["modifications"]:
        el.append(P(f"Intervention: {label}"))
    for a in r["scenario_assumptions"]:
        el.append(P(f"Scenario assumption (user): {a}"))

    el.append(P("5. Summary metrics", h2))
    el.append(table([["Metric", "Value"],
                     ["Impact score at the peak (index, not a probability)", _num(s["impact_score"])],
                     ["Peak time (h)", _num(s["peak_time"])],
                     ["Nodes affected / total", f"{s['affected_nodes']} / {s['total_nodes']} ({s['direct_nodes']} direct, {s['indirect_nodes']} indirect)"],
                     ["Failed / degraded nodes", f"{s['failed_nodes']} / {s['degraded_nodes']}"],
                     ["Impact-hours", _num(s["impact_hours"])],
                     ["Recovered at (h)", _num(s["recovered_at"])],
                     ["Affected categories", ", ".join(s["affected_categories"]) or "none"]] +
                    [[f"Unserved {k}: baseline -> scenario", f"{_num(v['baseline'])} -> {_num(v['scenario'])}"] for k, v in r["unserved"].items()],
                    [100, 70]))

    el.append(P("6. Explanation (deterministic, from the stored results)", h2))
    for para in r["explanation"]["paragraphs"]:
        refs = f" [{', '.join(para['refs'])}]" if para["refs"] else ""
        el.append(P(para["text"] + refs))

    el.append(P(f"7. Affected nodes ({len(r['affected_nodes'])})", h2))
    el.append(table([["Node", "Category", "Weight", "Level before", "Level after", "State", "Impact"]] +
                    [[n["name"], n["category"], _num(n["importance"]), _num(n["baseline_level"]), _num(n["level"]),
                      f"{n['baseline_state']} -> {n['state']}", n["impact"]] for n in r["affected_nodes"]],
                    [44, 22, 14, 22, 22, 28, 18]))

    el.append(P("8. Dependency traces", h2))
    for t in r["traces"][:MAX_TRACES_IN_PDF]:
        el.append(P(t["explanation"], small))
    if len(r["traces"]) > MAX_TRACES_IN_PDF:
        el.append(P(f"{len(r['traces']) - MAX_TRACES_IN_PDF} more traces are in the JSON report.", small))

    el.append(P("9. Event timeline", h2))
    el.append(table([["Time (h)", "Impact score", "Affected", "Failed", "Degraded"]] +
                    [[_num(t["time"]), _num(t["impact_score"]), t["affected_nodes"], t["failed_nodes"], t["degraded_nodes"]]
                     for t in r["timeline"][:MAX_TIMELINE_IN_PDF]], [30, 35, 30, 30, 30]))

    el.append(P("10. Scenario comparisons", h2))
    if not r["comparisons"]:
        el.append(P("No saved comparison includes this simulation."))
    for c in r["comparisons"]:
        el.append(P(f"Comparison #{c['id']}: " + "; ".join(s_["label"] for s_ in c["simulations"]) + " (the first is the reference)."))
        el.append(table([["Metric"] + [f"#{s_['id']}" for s_ in c["simulations"]]] +
                        [[m["label"]] + [_num(v) for v in m["values"]] for m in c["metrics"]], [70] + [100 // max(1, len(c["simulations"]))] * len(c["simulations"])))
        for e in c["explanations"]:
            el.append(P(e["headline"], small))
        for w in c["warnings"]:
            el.append(P("Warning: " + w, small))

    el.append(P("11. Sensitivity and uncertainty analyses", h2))
    if not r["sensitivity"]:
        el.append(P("No sensitivity or uncertainty analysis exists for this scenario version."))
    for a in r["sensitivity"]:
        if a["kind"] == "sweep":
            el.append(P(f"Sweep #{a['id']} (each value is a full simulation run, one input changed at a time):"))
            el.append(table([["Parameter", "Values tested", "Score min-max", "Trend"]] +
                            [[p["label"], ", ".join(_num(v) for v in p["values_tested"]), f"{_num(p['score_min'])} - {_num(p['score_max'])}", p["trend"]]
                             for p in a["parameters"]], [62, 62, 28, 18]))
        else:
            st = a["impact_score_stats"]
            el.append(P(f"Monte Carlo #{a['id']}: seed {a['seed']}, {a['runs']} runs. Impact score mean {_num(st['mean'])}, "
                        f"5th-95th percentile {_num(st['p5'])} - {_num(st['p95'])}. The input ranges are user assumptions, not measured probabilities."))
            el.append(table([["Parameter", "Distribution", "Low", "Mode", "High"]] +
                            [[d["label"], d["distribution"]["type"], _num(d["distribution"]["low"]), _num(d["distribution"].get("mode")), _num(d["distribution"]["high"])]
                             for d in a["distributions"]], [70, 30, 25, 25, 20]))
        for n in a["notes"]:
            el.append(P(n, small))

    el.append(P("12. Warnings", h2))
    for w in r["warnings"] or [{"level": "info", "source": "-", "message": "None"}]:
        el.append(P(f"[{w['level']}] {w['source']}: {w['message']}", small))

    el.append(PageBreak())
    el.append(P("13. Methodology, assumptions and limitations", h2))
    for line in r["methodology"]:
        el.append(P("- " + line))
    el.append(P("Impact score formula: " + r["formula"]))
    for a in r["assumptions"]:
        el.append(P("Assumption: " + a, small))
    for lim in r["limitations"]:
        el.append(P("Limitation: " + lim, small))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(20 * mm, 10 * mm, pdf_text_plain("NEXUS - educational simulation, synthetic or user-provided data. Not a validated forecast."))
        canvas.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                      title=r["title"][:200], author="NEXUS", pageCompression=0).build(el, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def pdf_text_plain(s: str) -> str:
    return s.encode("cp1252", errors="replace").decode("cp1252")
