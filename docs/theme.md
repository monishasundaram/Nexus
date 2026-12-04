# Theme: Warm Paper (light)

A light, calm theme: warm stone paper background, white panels with soft shadows, serif headings, deep teal accent.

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
| Paper / sidebar / panel | `#F4F1EA` / `#FBF9F5` / `#FFFFFF` |
| Ink (text) | `#1C1917`, muted `#57534E` |
| Accent (deep teal) | `#0B5E57` |
| Secondary (indigo) | `#4F46E5` |
| OK / warning / failure | `#166534` / `#92400E` / `#A51616` |

## How the old dark-theme code keeps working
Two theme variables are redefined in `index.css`, so no class names had to change:
* `--color-white` is warm ink, so overlays such as `border-white/10` and `bg-white/5` become soft ink tints on the light background.
* The `slate` text scale is inverted (`slate-100` darkest, `slate-500` lightest), so `text-slate-300` and friends stay readable.

## Rules that keep it usable
* Text colours keep at least 4.5:1 contrast. `tools/browser_audit.py` checks every page against WCAG 2.1 A/AA.
* Colour never carries meaning alone: states also have words. The recovery card is green only when service returns, orange when it does not.
* The status light in the top bar reports only what the real `/api/health` call returned.
* The report PDF uses the same teal for headings on a white page.

## Changing it
Edit the `@theme` block in `index.css`, then the colour tables listed above. Fonts are system fonts (Segoe UI on Windows, Georgia-style serif for headings), so nothing is downloaded.
