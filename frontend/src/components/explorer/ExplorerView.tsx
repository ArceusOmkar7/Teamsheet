/** Data explorer shell: five questions a reader can ask of the archive, one tab each. */
import { PageHeader, ErrorNote } from '../ui';
import type { DataCoverage } from '../../types';
import type { Options } from './data';
import { useQuery } from './data';
import { ClubsPanel } from './ClubsPanel';
import { PlayersPanel } from './PlayersPanel';
import { MatchesPanel } from './MatchesPanel';
import { FeatureLab } from './FeatureLab';
import { SourcesPanel } from './SourcesPanel';

import type { ExplorerTab } from './tabs';
const TABS: { id: ExplorerTab; label: string; hint: string }[] = [
  { id: 'clubs', label: 'Clubs', hint: 'League tables, the title race, and who beat their odds.' },
  { id: 'players', label: 'Players', hint: 'Leaders, finishing against xG, and every appearance.' },
  { id: 'matches', label: 'Matches', hint: 'Every result with its statistics, odds and biggest upsets.' },
  { id: 'lab', label: 'Feature lab', hint: 'The pre-match numbers, and how results split across them.' },
  { id: 'sources', label: 'Sources', hint: 'Where the data comes from, how fresh it is, how far back it goes.' },
];
const KEEP = new Set(['view', 'tab', 'season', 'team']);

export default function ExplorerView({ tab, onTab, coverage, coverageError, refreshing, onRefresh }: {
  tab: ExplorerTab; onTab: (t: ExplorerTab) => void;
  coverage: DataCoverage | null; coverageError: string | null; refreshing: boolean; onRefresh: () => void;
}) {
  const { data: options, error } = useQuery<Options>('/api/explorer/options');

  const switchTab = (t: ExplorerTab) => {
    const u = new URL(location.href);
    for (const k of [...u.searchParams.keys()]) if (!KEEP.has(k)) u.searchParams.delete(k);
    history.replaceState(history.state, '', u);
    onTab(t);
  };
  const active = TABS.find((t) => t.id === tab)!;

  return (
    <div>
      <PageHeader title="Data explorer">
        {options ? <><span className="num">{options.matches.toLocaleString()}</span> Premier League matches since 2005, </> : 'Premier League matches since 2005, '}with the source behind every number. Pick a question to start.
      </PageHeader>
      <nav aria-label="Explorer sections" className="-mx-4 overflow-x-auto px-4 sm:mx-0 sm:px-0">
        <div className="flex min-w-max gap-1 border-b border-line">
          {TABS.map((t) => (
            <button key={t.id} type="button" onClick={() => switchTab(t.id)} aria-current={tab === t.id ? 'page' : undefined}
              className={`relative px-3 pb-3 pt-1 text-[15px] transition-colors duration-150 ${tab === t.id ? 'font-medium text-ink' : 'text-ink-3 hover:text-ink'}`}>
              {t.label}
              <span className={`absolute inset-x-3 -bottom-px h-[2px] rounded-full bg-ink transition-all duration-300 ease-out ${tab === t.id ? 'scale-x-100 opacity-100' : 'scale-x-50 opacity-0'}`} />
            </button>
          ))}
        </div>
      </nav>
      <p className="mb-6 mt-3 text-sm text-ink-3">{active.hint}</p>
      {error ? <div className="mb-6"><ErrorNote message={error} /></div> : null}
      {options ? (
        <div key={tab} className="view-in">
          {tab === 'clubs' ? <ClubsPanel options={options} />
            : tab === 'players' ? <PlayersPanel options={options} />
            : tab === 'matches' ? <MatchesPanel options={options} />
            : tab === 'lab' ? <FeatureLab options={options} />
            : <SourcesPanel options={options} coverage={coverage} coverageError={coverageError} refreshing={refreshing} onRefresh={onRefresh} />}
        </div>
      ) : !error ? (
        <div className="space-y-4" aria-busy="true" aria-label="Loading the archive">
          <div className="skeleton h-10 w-full rounded-lg" />
          <div className="skeleton h-8 w-2/3 rounded-md" />
          <div className="skeleton h-[320px] w-full rounded-xl" />
        </div>
      ) : null}
    </div>
  );
}
