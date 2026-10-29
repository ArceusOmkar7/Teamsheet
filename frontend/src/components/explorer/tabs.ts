/** Explorer tab identity, kept apart from the explorer so the shell can route without loading charts. */
export type ExplorerTab = 'clubs' | 'players' | 'matches' | 'match' | 'shots' | 'profiles' | 'lab' | 'sources';
export const EXPLORER_TABS: ExplorerTab[] = ['clubs', 'players', 'matches', 'match', 'shots', 'profiles', 'lab', 'sources'];
// Older shared links used ?explorer=<mode>.
const LEGACY: Record<string, ExplorerTab> = { teams: 'clubs', league: 'clubs', players: 'players', matches: 'matches', advanced: 'lab', coverage: 'sources', demo: 'sources' };

export function readExplorerTab(): ExplorerTab {
  const p = new URLSearchParams(location.search);
  const tab = p.get('tab') as ExplorerTab | null;
  return tab && EXPLORER_TABS.includes(tab) ? tab : LEGACY[p.get('explorer') ?? ''] ?? 'clubs';
}
