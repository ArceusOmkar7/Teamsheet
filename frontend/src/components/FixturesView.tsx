import React, { useState, useEffect, startTransition } from 'react';
import type { FixtureSummary, Team, PredictionResult } from '../types';
import { fetchFixtures, predictMatchById } from '../api';
import { ArrowUpRight, Loader2 } from 'lucide-react';
import { ErrorNote, KitStrip, LoadingNote, PageHeader } from './ui';

interface FixturesViewProps {
  teams: Team[];
  seasons: string[];
  onSelectFixtureForAnalysis: (pred: PredictionResult) => void;
}

const PAGE_SIZE = 40;

export const FixturesView: React.FC<FixturesViewProps> = ({ teams, seasons, onSelectFixtureForAnalysis }) => {
  const [fixtures, setFixtures] = useState<FixtureSummary[]>([]);
  const [selectedSeason, setSelectedSeason] = useState<string>('2024-2025');
  const [selectedMatchweek, setSelectedMatchweek] = useState<string>('');
  const [selectedTeam, setSelectedTeam] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(true);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadFixtures = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchFixtures({
        season: selectedSeason || undefined,
        matchweek: selectedMatchweek ? Number(selectedMatchweek) : undefined,
        team: selectedTeam || undefined,
        limit: PAGE_SIZE,
      });
      setFixtures(data);
    } catch (err: any) {
      setError(err.message || 'Fixtures could not be loaded.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFixtures();
  }, [selectedSeason, selectedMatchweek, selectedTeam]);

  const handleAnalyze = async (matchId: string) => {
    setAnalyzingId(matchId);
    setError(null);
    try {
      const pred = await predictMatchById(matchId, 'pre_lineup');
      onSelectFixtureForAnalysis(pred);
    } catch (err: any) {
      setError(err.message || 'This match could not be opened in the predictor.');
    } finally {
      setAnalyzingId(null);
    }
  };

  const seasonOptions = seasons.includes(selectedSeason) || !selectedSeason ? seasons : [selectedSeason, ...seasons];

  return (
    <div>
      <PageHeader title="Fixtures">
        Results set against expected goals. Open any match to see the model's pre-match prediction.
      </PageHeader>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <label className="block">
          <span className="mb-1.5 block text-xs text-ink-3">Season</span>
          <select value={selectedSeason} onChange={(e) => { const v = e.target.value; startTransition(() => setSelectedSeason(v)); }} className="field">
            <option value="">All seasons</option>
            {seasonOptions.map((s) => (
              <option key={s} value={s}>{s.replace('-', '/')}</option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-1.5 block text-xs text-ink-3">Matchweek</span>
          <select value={selectedMatchweek} onChange={(e) => { const v = e.target.value; startTransition(() => setSelectedMatchweek(v)); }} className="field">
            <option value="">All matchweeks</option>
            {Array.from({ length: 38 }, (_, i) => i + 1).map((mw) => (
              <option key={mw} value={String(mw)}>Matchweek {mw}</option>
            ))}
          </select>
        </label>
        <label className="block">
          <span className="mb-1.5 block text-xs text-ink-3">Club</span>
          <select value={selectedTeam} onChange={(e) => { const v = e.target.value; startTransition(() => setSelectedTeam(v)); }} className="field">
            <option value="">All clubs</option>
            <optgroup label="Premier League 2026/27">
              {teams.filter((t) => t.is_active !== false).map((t) => (
                <option key={t.code} value={t.code}>{t.name}</option>
              ))}
            </optgroup>
            {teams.some((t) => t.is_active === false) && (
              <optgroup label="Former Premier League clubs">
                {teams.filter((t) => t.is_active === false).map((t) => (
                  <option key={t.code} value={t.code}>{t.name}</option>
                ))}
              </optgroup>
            )}
          </select>
        </label>
      </div>

      {error ? <div className="mt-6"><ErrorNote message={error} onRetry={loadFixtures} /></div> : null}

      <div className="mt-8">
        {loading ? (
          <LoadingNote message="Loading matches…" />
        ) : fixtures.length === 0 ? (
          <p className="border-t border-line py-14 text-center text-sm text-ink-3">
            No matches for these filters. Try another matchweek or clear the club filter.
          </p>
        ) : (
          <>
            <div className="num flex items-baseline justify-between border-b border-line pb-3 text-xs text-ink-3">
              <span>
                {fixtures.length} {fixtures.length === 1 ? 'match' : 'matches'}
                {fixtures.length === PAGE_SIZE ? ` (first ${PAGE_SIZE}; narrow the filters to see others)` : ''}
              </span>
              <span className="hidden md:block">Score · xG</span>
            </div>
            <ul>
              {fixtures.map((m) => {
                const isAnalyzing = analyzingId === m.match_id;
                const played = m.home_goals != null && m.away_goals != null;
                const hasXg = typeof m.home_xg === 'number' && typeof m.away_xg === 'number';
                return (
                  <li
                    key={m.match_id}
                    className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-2 border-b border-line py-4 transition-colors hover:bg-wash/60 md:grid-cols-[120px_1fr_88px_1fr_96px_auto] md:gap-x-6 md:px-2 [content-visibility:auto] [contain-intrinsic-size:64px]"
                  >
                    <div className="num col-span-2 text-xs text-ink-3 md:col-span-1">
                      <div className="text-ink-2">{m.date}</div>
                      <div>MW {m.matchweek} · {m.season.replace('-', '/')}</div>
                    </div>

                    <div className="flex min-w-0 items-center gap-2.5 md:justify-end">
                      <KitStrip club={m.home_team_code} className="md:order-2" />
                      <span className="truncate font-medium text-ink md:order-1">{m.home_team_name}</span>
                    </div>

                    <div className="num row-span-2 text-right text-2xl font-semibold tracking-heading text-ink md:row-span-1 md:text-center">
                      {played ? `${m.home_goals}–${m.away_goals}` : <span className="text-sm font-normal text-ink-3">Not played</span>}
                    </div>

                    <div className="flex min-w-0 items-center gap-2.5">
                      <KitStrip club={m.away_team_code} />
                      <span className="truncate font-medium text-ink">{m.away_team_name}</span>
                    </div>

                    <div className="num col-span-2 text-xs text-ink-3 md:col-span-1 md:text-center md:text-sm">
                      {hasXg ? (
                        <>
                          <span className="md:hidden">xG </span>
                          {m.home_xg!.toFixed(2)}–{m.away_xg!.toFixed(2)}
                        </>
                      ) : (
                        <span>No xG</span>
                      )}
                    </div>

                    <button
                      type="button"
                      disabled={isAnalyzing}
                      onClick={() => handleAnalyze(m.match_id)}
                      className="btn-secondary col-span-2 py-1.5 text-xs md:col-span-1"
                      aria-label={`Open ${m.home_team_name} v ${m.away_team_name} in the predictor`}
                    >
                      {isAnalyzing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ArrowUpRight className="h-3.5 w-3.5" strokeWidth={1.75} />}
                      {isAnalyzing ? 'Opening…' : 'Predictor'}
                    </button>
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </div>
    </div>
  );
};
