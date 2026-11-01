/** Data explorer shell: the questions a reader can ask of the archive, one tab each. */
import { PageHeader, ErrorNote } from '../ui';
import type { DataCoverage } from '../../types';
import type { Options } from './data';
import { useQuery } from './data';
import { ClubsPanel } from './ClubsPanel';
import { PlayersPanel } from './PlayersPanel';
import { MatchesPanel } from './MatchesPanel';
import { FeatureLab } from './FeatureLab';
import { SourcesPanel } from './SourcesPanel';
import { Suspense, lazy, useState } from 'react';
import { ChevronDown } from 'lucide-react';
// FotMob views load on first use so the other tabs do not pay for them.
const FotmobTab = lazy(() => import('./fotmob/FotmobTab').then((m) => ({ default: m.FotmobTab })));

import type { ExplorerTab } from './tabs';
const TABS: { id: ExplorerTab; label: string; question: string; hint: string }[] = [
  { id: 'clubs', label: 'Season & clubs', question: 'Who is setting the pace?', hint: 'Start with the table, then examine the title race, underlying numbers and who beat market expectations.' },
  { id: 'players', label: 'Players', question: 'Who is making the difference?', hint: 'Start with the leaders, then inspect finishing against xG and every appearance.' },
  { id: 'matches', label: 'Matches', question: 'What happened in the game?', hint: 'Start with the latest results, then open any match for its statistics, odds and market expectation.' },
  { id: 'match', label: 'Match centre', question: 'Replay one match in detail', hint: 'Every shot, the xG race, line-ups and team statistics for one match, from FotMob.' },
  { id: 'shots', label: 'Shot explorer', question: 'Where are chances created?', hint: 'Premier League shot density since 2020/21, with every shot available when you need to inspect it.' },
  { id: 'profiles', label: 'People & clubs', question: 'Follow a career or club', hint: 'Player seasons, shots and ratings; coaching spells; and club histories.' },
  { id: 'lab', label: 'What shaped forecasts?', question: 'How did pre-match evidence relate to results?', hint: 'Explore the numbers available before kick-off and how results changed across them.' },
  { id: 'sources', label: 'Data & sources', question: 'Can I trust the coverage?', hint: 'See where each number comes from, how fresh it is and how far back it goes.' },
];
const PRIMARY = TABS.slice(0, 3);
const RESEARCH = TABS.slice(3);
const KEEP = new Set(['view', 'tab', 'season', 'team']);

export default function ExplorerView({ tab, onTab, coverage, coverageError, refreshing, onRefresh }: {
  tab: ExplorerTab; onTab: (t: ExplorerTab) => void;
  coverage: DataCoverage | null; coverageError: string | null; refreshing: boolean; onRefresh: () => void;
}) {
  const { data: options, error } = useQuery<Options>('/api/explorer/options');

  // Remounts the panel on every open, so a link to another player or match inside the same tab takes effect.
  const [visit, setVisit] = useState(0);
  const switchTab = (t: ExplorerTab, params: Record<string, string | number> = {}) => {
    const u = new URL(location.href);
    for (const k of [...u.searchParams.keys()]) if (!KEEP.has(k)) u.searchParams.delete(k);
    for (const [k, v] of Object.entries(params)) u.searchParams.set(k, String(v));
    history.replaceState(history.state, '', u);
    setVisit((n) => n + 1);
    onTab(t);
    window.scrollTo({ top: 0 });
  };
  const active = TABS.find((t) => t.id === tab)!;

  return (
    <div>
      <PageHeader title="Data explorer">
        {options ? <><span className="num">{options.matches.toLocaleString()}</span> Premier League matches since 2005, </> : 'Premier League matches since 2005, '}with the source behind every number. Start with what you want to understand.
      </PageHeader>
      <nav aria-label="Explore by question" className="border-y border-line">
        <div className="grid sm:grid-cols-3">
          {PRIMARY.map((t, i) => (
            <button key={t.id} type="button" onClick={() => switchTab(t.id)} aria-current={tab === t.id ? 'page' : undefined}
              className={`group relative px-1 py-4 text-left sm:px-5 ${i ? 'border-t border-line sm:border-l sm:border-t-0' : ''}`}>
              <span className={`block text-sm font-medium transition-colors ${tab === t.id ? 'text-ink' : 'text-ink-2 group-hover:text-ink'}`}>{t.label}</span>
              <span className="mt-1 block text-sm text-ink-3">{t.question}</span>
              <span className={`absolute inset-x-0 -bottom-px h-[2px] bg-ink transition-transform duration-300 ease-out ${tab === t.id ? 'scale-x-100' : 'scale-x-0'}`} />
            </button>
          ))}
        </div>
      </nav>
      <details className="group border-b border-line py-3" open={RESEARCH.some((t) => t.id === tab) || undefined}>
        <summary className="inline-flex min-h-11 w-full cursor-pointer list-none items-center justify-between gap-4 rounded-lg border border-line-strong bg-paper px-3 text-sm font-medium text-ink transition-colors hover:border-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 sm:w-auto">
          <span>{RESEARCH.some((t) => t.id === tab) ? `More tools · ${active.label}` : 'Explore more tools'}</span>
          <span className="inline-flex items-center gap-2 text-xs font-normal text-ink-3">
            5 tools
            <ChevronDown aria-hidden="true" className="h-4 w-4 transition-transform duration-200 group-open:rotate-180" strokeWidth={1.75} />
          </span>
        </summary>
        <nav aria-label="Research tools" className="unfold flex flex-wrap gap-2 pt-3">
          {RESEARCH.map((t) => (
            <button key={t.id} type="button" onClick={() => switchTab(t.id)} aria-current={tab === t.id ? 'page' : undefined}
              className={`min-h-11 rounded-lg border px-3 py-2 text-sm transition-colors ${tab === t.id ? 'border-ink bg-wash font-medium text-ink' : 'border-line-strong bg-paper text-ink-2 hover:border-ink hover:text-ink'}`}>
              {t.label}
            </button>
          ))}
        </nav>
      </details>
      <div className="mb-7 mt-5 max-w-3xl">
        <p className="text-[17px] font-medium text-ink">{active.question}</p>
        <p className="mt-1 text-sm text-ink-3">{active.hint}</p>
      </div>
      {error ? <div className="mb-6"><ErrorNote message={error} /></div> : null}
      {options ? (
        <div key={`${tab}-${visit}`} className="view-in">
          {tab === 'clubs' ? <ClubsPanel options={options} />
            : tab === 'players' ? <PlayersPanel options={options} />
            : tab === 'matches' ? <MatchesPanel options={options} />
            : tab === 'match' || tab === 'shots' || tab === 'profiles' ? <Suspense fallback={<div className="skeleton h-[420px] w-full rounded-xl" />}><FotmobTab tab={tab} open={(t, p) => switchTab(t, p)} /></Suspense>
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
