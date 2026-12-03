# Theme: Industrial Security / Tactical Workstation

Carbon-black panels, steel linework, hazard-yellow accent, instrument-style labels. One theme; there is no switcher.

## Where the look is defined
| What | File |
|---|---|
| Palette, radii, fonts, panel frame (corner marks), hazard stripe, scrollbars, graph controls | `frontend/src/index.css` |
| Buttons and inputs | `frontend/src/components/formStyles.ts` |
| Top bar with live backend status, indexed menu | `frontend/src/components/Layout.tsx` |
| Graph colours (categories, states, selection marks) | `frontend/src/graph/style.ts` |
| Comparison series colours (fills and text-safe versions) | `frontend/src/compare/format.ts` |

## Palette
| Role | Colour |
|---|---|
| Background / surface / panel / steel line | `#0D0F10` / `#14181B` / `#1B2024` / `#2F383F` |
| Accent (hazard yellow) | `#FFC107` |
| Secondary (steel blue) | `#7FA6C9` |
| OK / warning / failure | `#4ADE80` / `#FB923C` / `#F04438` |

Graph states: operational green, degraded orange, failed red, maintenance steel blue. Node categories keep clearly different
hues (building blue, road grey, electricity gold, water sky, drainage teal, transport bronze, communication pink) so the graph stays readable.

## Rules that keep it usable
* Text colours keep at least 4.5:1 contrast on their background. `tools/browser_audit.py` checks every page (WCAG 2.1 A/AA) and a unit test checks the comparison text colours.
* Colour never carries meaning alone: states also have words, and the recovery card is green only when service returns and orange when it does not.
* The status light in the top bar reports only what the real `/api/health` call returned (checking, online, database problem, offline). Nothing in the interface is decorative data.
* Titles and table headings are shown in capitals by CSS only; the underlying text is unchanged.
* The report PDF stays print-friendly (white page, dark amber headings).

## Changing the theme
Edit the `@theme` block in `index.css` (colours, radii, fonts), then the three small colour tables listed above. The fonts are system fonts
(Bahnschrift on Windows, with fallbacks), so no font files are downloaded.

## Verification of this change
Frontend 93 tests, backend 307 tests, `tsc` and `oxlint` clean, production build succeeds, and the browser audit reports 0 accessibility
violations, no sideways scrolling and no JavaScript errors on 15 pages at 1280, 768 and 390 px.
