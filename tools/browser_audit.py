"""Browser audit of every NEXUS page: accessibility (axe-core, WCAG 2.1 A/AA), sideways scrolling, and JavaScript errors.

Needs the backend and frontend running (see README) and some data (open the Environments page and load the demo campus,
then run a scenario, make one comparison and run a sensitivity sweep and a Monte Carlo analysis, so that results, comparison
and analysis pages have something to show; a page with no data shows a message, which is audited too). One-time setup, outside the project:

    pip install playwright
    python -m playwright install chromium
    mkdir axe-tool ; cd axe-tool ; npm init -y ; npm install axe-core      (then set AXE_JS to .../node_modules/axe-core/axe.min.js)

Usage:   python tools/browser_audit.py            (checks 1280, 768 and 390 pixel wide screens)
Env:     NEXUS_URL (default http://127.0.0.1:5173)   AXE_JS (path to axe.min.js)
         NEXUS_CHROMIUM (optional path to a Chromium binary, for machines where `playwright install` cannot download one)
Exit code 0 means no violations, no sideways scrolling and no JavaScript errors.
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = os.getenv("NEXUS_URL", "http://127.0.0.1:5173")
AXE_JS = os.getenv("AXE_JS", "")
WIDTHS = [1280, 768, 390]
ROUTES = ["/", "/environments", "/environments/1", "/explorer", "/scenarios", "/scenarios/1", "/results", "/results/1",
          "/compare", "/compare/1", "/interventions", "/sensitivity", "/sensitivity/1", "/sensitivity/2", "/reports?sim=1"]


def main() -> int:
    if not AXE_JS or not os.path.exists(AXE_JS):
        print("Set AXE_JS to the path of axe.min.js (see the top of this file).")
        return 2
    problems: list[str] = []
    errors: list[str] = []
    with sync_playwright() as p:
        chromium_path = os.getenv("NEXUS_CHROMIUM")
        browser = p.chromium.launch(executable_path=chromium_path, args=["--no-sandbox"]) if chromium_path else p.chromium.launch()
        page = browser.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text[:120]) if m.type == "error" else None)
        for width in WIDTHS:
            page.set_viewport_size({"width": width, "height": 900})
            for route in ROUTES:
                page.goto(BASE + route)
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(600)
                scroll, inner = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
                if scroll > inner:
                    problems.append(f"{width}px {route}: page scrolls sideways ({scroll} > {inner})")
                page.add_script_tag(path=AXE_JS)
                result = page.evaluate("axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa']}})")
                for v in result["violations"]:
                    problems.append(f"{width}px {route}: {v['id']} ({v['impact']}) on {len(v['nodes'])} element(s)")
            print(f"checked {len(ROUTES)} pages at {width}px")
        browser.close()
    problems += [f"JavaScript error: {e}" for e in errors[:10]]
    print("\n".join(problems) if problems else "No accessibility violations, no sideways scrolling, no JavaScript errors.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
