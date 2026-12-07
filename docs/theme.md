# Theme: Obsidian Copper (dark)

A dark theme that is warm instead of blue: charcoal (brown-black) panels with soft shadows, serif headings, a copper accent and lilac as the secondary colour.

## Where the look is defined
| What | File |
|---|---|
| Palette, radii, fonts, panel shadow, scrollbars, graph controls | `frontend/src/index.css` |
| Buttons and inputs | `frontend/src/components/formStyles.ts` |
| Sidebar, top bar with live backend status | `frontend/src/components/Layout.tsx` |
| Graph colours (categories, states, selection marks) | `frontend/src/graph/style.ts` |
| Comparison series colours (fills and text-safe versions) | `frontend/src/compare/format.ts` |

## Palette
| Role | Colour |
|---|---|
| Page / sidebar / panel / input | `#141211` / `#1A1715` / `#221E1B` / `#151311` |
| Text | `#F1ECE4`, muted `#A89F94` |
| Accent (copper) | `#EBA574` |
| Secondary (lilac) | `#B8A4F5` |
| OK / warning / failure | `#4ADE80` / `#EAB308` / `#FA8E8E` |

Graph states: operational green, degraded gold, failed red, maintenance violet. Node categories keep clearly different hues so the graph stays readable.

## Rules that keep it usable
* Text colours keep at least 4.5:1 contrast on panels and on every tinted badge. `tools/browser_audit.py` checks every page against WCAG 2.1 A/AA.
* Colour never carries meaning alone: states also have words. The recovery card is green only when service returns, orange when it does not.
* The status light in the top bar reports only what the real `/api/health` call returned.
* The report PDF stays a white, print-friendly page with copper-brown headings.

## Changing it
Edit the `@theme` block in `index.css`, then the colour tables listed above. Fonts are system fonts (Segoe UI, with a serif for headings), so nothing is downloaded.
