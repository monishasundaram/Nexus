export const links: [string, string][] = [
  ['/', 'Dashboard'], ['/environments', 'Environments'], ['/explorer', 'Dependency Explorer'],
  ['/scenarios', 'Scenarios'], ['/results', 'Results'], ['/compare', 'Compare'],
  ['/interventions', 'Interventions'], ['/sensitivity', 'Sensitivity'], ['/reports', 'Reports'],
]

/** The menu entry whose path starts the current path, so /results/3 is titled "Results". */
export function pageTitle(pathname: string): string {
  const hit = links.filter(([to]) => (to === '/' ? pathname === '/' : pathname === to || pathname.startsWith(`${to}/`)))
  return hit.length ? hit[hit.length - 1][1] : 'Not found'
}
