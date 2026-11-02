/** Sources: where every number comes from, how fresh it is, and how far back each kind of data goes. */
import { useState } from 'react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { ChevronDown } from 'lucide-react';
import type { Options } from './data';
import { seasonLabel } from './data';
import { ChartFrame, Tip, ValueTable, LegendKey, AXIS, GRID, ANIM } from './charts';
import { DataStatus } from '../DataStatus';
import { FreezeFramePitch } from '../FreezeFramePitch';
import { fetchFreezeFrames } from '../../api';
import type { DataCoverage, FreezeFrameItem } from '../../types';
import { ErrorNote, LoadingNote } from '../ui';

const SOURCES: [string, string][] = [
  ['Football-Data', 'Results, half-time scores, shots, corners, fouls, cards, referees and market odds (market benchmark, market average, Pinnacle), 2005/06 onward.'],
  ['Understat', 'Expected goals for matches from 2014/15, and player match logs (minutes, goals, xG, assists, xA, shots, key passes, cards).'],
  ['Fantasy Premier League', 'The current snapshot only: squads, positions, status, news and fantasy price, plus the upcoming fixture list and kick-off times.'],
  ['Transfermarkt', 'Dated player market values, summed into club squad values before each season’s first match.'],
  ['Open-Meteo', 'Kick-off weather at each stadium, from 2020/21.'],
];

const SERIES = [
  { key: 'results', label: 'Matches with results, statistics and odds', colour: '#0C0D0E' },
  { key: 'xg', label: 'Matches with xG', colour: '#A2A5A8' },
] as const;

export function SourcesPanel({ options, coverage, coverageError, refreshing, onRefresh }: {
  options: Options | null; coverage: DataCoverage | null; coverageError: string | null; refreshing: boolean; onRefresh: () => void;
}) {
  const [demo, setDemo] = useState(false);
  const [frames, setFrames] = useState<FreezeFrameItem[] | null>(null);
  const [demoError, setDemoError] = useState('');
  const seasons = [...(options?.coverage_by_season ?? [])].sort((a, b) => a.season.localeCompare(b.season));
  const openDemo = () => {
    setDemo((v) => !v);
    if (!frames) fetchFreezeFrames().then(setFrames).catch(() => setDemoError('The demo frames could not be loaded.'));
  };
  return (
    <div className="grid gap-12 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <section>
        <h3 className="text-[17px] font-semibold tracking-heading text-ink">Freshness</h3>
        <p className="mb-3 mt-1 text-sm text-ink-3">The archive is rebuilt from source files by the update pipeline. Nothing here is typed in by hand.</p>
        <DataStatus coverage={coverage} error={coverageError} refreshing={refreshing} onRefresh={onRefresh} />
        <h3 className="mt-10 text-[17px] font-semibold tracking-heading text-ink">Sources</h3>
        <dl className="mt-3 divide-y divide-line">
          {SOURCES.map(([k, v]) => <div key={k} className="py-3"><dt className="text-sm font-medium text-ink">{k}</dt><dd className="mt-0.5 text-sm text-ink-3">{v}</dd></div>)}
        </dl>
      </section>
      <section className="min-w-0">
        <ChartFrame title="Matches in the archive, season by season"
          takeaway={options ? <><span className="num">{options.matches.toLocaleString()}</span> matches and <span className="num">{options.player_rows.toLocaleString()}</span> player appearances. Results and match statistics go back to 2005/06; xG starts in 2014/15; player logs in 2020/21.</> : null}
          legend={SERIES.map((s) => <LegendKey key={s.key} colour={s.colour} label={s.label} />)}
          source={options?.note}
          table={<ValueTable columns={['Season', 'Results', 'Match statistics', 'Odds', 'xG', 'Player appearances']} rows={seasons.map((s) => [seasonLabel(s.season), s.results, s.match_stats, s.odds, s.xg, s.player_appearances.toLocaleString()])} />}>
          <div className="h-[300px]">
            <ResponsiveContainer>
              <BarChart data={seasons} margin={{ top: 4, right: 0, bottom: 0, left: -10 }} barGap={2} barCategoryGap="22%">
                <CartesianGrid {...GRID} />
                <XAxis dataKey="season" {...AXIS} tickFormatter={(s) => `’${String(s).slice(2, 4)}`} interval={1} />
                <YAxis {...AXIS} width={44} />
                <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
                  const s = payload[0].payload as typeof seasons[number];
                  return <Tip title={seasonLabel(s.season)} rows={[['Results', String(s.results), '#0C0D0E'], ['Match statistics', String(s.match_stats)], ['Odds', String(s.odds)], ['xG', String(s.xg), '#A2A5A8']]} />;
                })() : null} />
                {SERIES.map((s) => <Bar key={s.key} dataKey={s.key} fill={s.colour} radius={[3, 3, 0, 0]} maxBarSize={10} isAnimationActive {...ANIM} />)}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>

        {seasons.some((s) => s.player_appearances) ? (
          <div className="mt-10">
            <ChartFrame title="Player appearances per season" takeaway="Understat player match logs that passed validation and link to a processed match.">
              <div className="h-[160px]">
                <ResponsiveContainer>
                  <BarChart data={seasons.filter((s) => s.player_appearances)} margin={{ top: 4, right: 0, bottom: 0, left: -4 }} barCategoryGap="30%">
                    <CartesianGrid {...GRID} />
                    <XAxis dataKey="season" {...AXIS} tickFormatter={(s) => seasonLabel(String(s))} />
                    <YAxis {...AXIS} width={48} tickFormatter={(v) => `${Math.round(Number(v) / 1000)}K`} />
                    <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? <Tip title={seasonLabel(String((payload[0].payload as { season: string }).season))} rows={[['Appearances', Number(payload[0].value).toLocaleString()]]} /> : null} />
                    <Bar dataKey="player_appearances" fill="#666A6E" radius={[4, 4, 0, 0]} maxBarSize={28} isAnimationActive {...ANIM} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartFrame>
          </div>
        ) : null}

        <div className="mt-10 border-t border-line pt-6">
          <button type="button" onClick={openDemo} aria-expanded={demo} className="flex w-full items-center justify-between text-left">
            <span>
              <span className="block text-[17px] font-semibold tracking-heading text-ink">Euro 2024 shot freeze frames</span>
              <span className="mt-1 block text-sm text-ink-3">StatsBomb open data from two Euro 2024 matches. A demo of positional data; not Premier League and not a model input.</span>
            </span>
            <ChevronDown className={`h-5 w-5 shrink-0 text-ink-3 transition-transform duration-200 ${demo ? 'rotate-180' : ''}`} strokeWidth={1.75} />
          </button>
          {demo ? (
            <div className="unfold mt-6">
              {demoError ? <ErrorNote message={demoError} /> : frames ? (frames.length ? <FreezeFramePitch events={frames} /> : <p className="text-sm text-ink-3">No frames are available. Run scripts/extract_real_statsbomb_360.py to create them.</p>) : <LoadingNote message="Loading frames…" />}
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}
