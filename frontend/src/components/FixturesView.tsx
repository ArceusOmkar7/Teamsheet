import React, { useState, useEffect } from 'react';
import type { FixtureSummary, Team, PredictionResult } from '../types';
import { fetchFixtures, predictMatchById } from '../api';
import { getClubBranding } from '../utils/teamUtils';
import { Loader2, Sparkles, AlertCircle } from 'lucide-react';

interface FixturesViewProps {
  teams: Team[];
  seasons: string[];
  onSelectFixtureForAnalysis: (pred: PredictionResult) => void;
}

export const FixturesView: React.FC<FixturesViewProps> = ({
  teams,
  seasons,
  onSelectFixtureForAnalysis,
}) => {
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
        limit: 40,
      });
      setFixtures(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load fixtures');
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
      setError(err.message || 'Failed to analyze fixture');
    } finally {
      setAnalyzingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Filter Controls */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-card">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="text-base font-bold text-white m-0">
              Premier League Fixtures Archive & Live Registry
            </h2>
            <p className="text-xs text-slate-400">
              Browse 1,900+ indexed matches, compare actual scores and xG, or run inference on any fixture
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs font-mono text-slate-400">
            <span className="rounded-full bg-slate-800 px-2.5 py-1">
              Showing {fixtures.length} matches
            </span>
          </div>
        </div>

        {/* Filter Toolbar */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {/* Season Filter */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              SEASON
            </label>
            <select
              value={selectedSeason}
              onChange={(e) => setSelectedSeason(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-white focus:border-brand-500 focus:outline-none"
            >
              <option value="">All Seasons</option>
              {seasons.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          {/* Matchweek Filter */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              MATCHWEEK
            </label>
            <select
              value={selectedMatchweek}
              onChange={(e) => setSelectedMatchweek(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-white focus:border-brand-500 focus:outline-none"
            >
              <option value="">All Matchweeks (1-38)</option>
              {Array.from({ length: 38 }, (_, i) => i + 1).map((mw) => (
                <option key={mw} value={String(mw)}>
                  Matchweek {mw}
                </option>
              ))}
            </select>
          </div>

          {/* Team Filter */}
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">
              CLUB
            </label>
            <select
              value={selectedTeam}
              onChange={(e) => setSelectedTeam(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-white focus:border-brand-500 focus:outline-none"
            >
              <option value="">All Clubs</option>
              {teams.map((t) => (
                <option key={t.code} value={t.code}>
                  {t.name} ({t.code})
                </option>
              ))}
            </select>
          </div>
        </div>
      </section>

      {error ? (
        <div className="flex items-center gap-2 rounded-xl bg-rose-500/10 p-4 border border-rose-500/20 text-xs text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Fixtures Table / Grid */}
      {loading ? (
        <div className="flex flex-col items-center justify-center p-16 rounded-2xl border border-slate-800 bg-slate-900/40 text-slate-400 space-y-3">
          <Loader2 className="h-8 w-8 animate-spin text-brand-500" />
          <p className="text-sm font-medium">Loading match archive...</p>
        </div>
      ) : fixtures.length === 0 ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-12 text-center text-slate-400">
          No matches found for the selected filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {fixtures.map((m) => {
            const homeBrand = getClubBranding(m.home_team_code);
            const awayBrand = getClubBranding(m.away_team_code);
            const isAnalyzing = analyzingId === m.match_id;

            return (
              <div
                key={m.match_id}
                className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 hover:border-slate-700 transition-all shadow-card flex flex-col justify-between space-y-3"
              >
                {/* Meta info */}
                <div className="flex items-center justify-between text-xs text-slate-400 border-b border-slate-800/80 pb-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-semibold text-brand-400">
                      GW {m.matchweek}
                    </span>
                    <span>•</span>
                    <span>{m.season}</span>
                  </div>
                  <span className="font-mono text-[11px] text-slate-500">
                    {m.date}
                  </span>
                </div>

                {/* Score / Teams Row */}
                <div className="flex items-center justify-between py-1">
                  {/* Home */}
                  <div className="flex items-center gap-2.5 flex-1">
                    <div
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${homeBrand.badgeBg} text-white font-black text-xs shadow-sm`}
                    >
                      {m.home_team_code}
                    </div>
                    <span className="text-sm font-semibold text-white truncate max-w-[130px]">
                      {m.home_team_name}
                    </span>
                  </div>

                  {/* Score or VS */}
                  <div className="flex flex-col items-center justify-center px-3">
                    {m.home_goals !== null && m.away_goals !== null ? (
                      <div className="flex items-center gap-2">
                        <span className="text-lg font-black text-white font-mono">
                          {m.home_goals} - {m.away_goals}
                        </span>
                      </div>
                    ) : (
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-bold text-slate-400 font-mono">
                        VS
                      </span>
                    )}

                    {typeof m.home_xg === 'number' && typeof m.away_xg === 'number' ? (
                      <span className="text-[10px] text-slate-400 font-mono">
                        xG: {m.home_xg.toFixed(2)} - {m.away_xg.toFixed(2)}
                      </span>
                    ) : null}
                  </div>

                  {/* Away */}
                  <div className="flex items-center justify-end gap-2.5 flex-1">
                    <span className="text-sm font-semibold text-white truncate max-w-[130px] text-right">
                      {m.away_team_name}
                    </span>
                    <div
                      className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${awayBrand.badgeBg} text-white font-black text-xs shadow-sm`}
                    >
                      {m.away_team_code}
                    </div>
                  </div>
                </div>

                {/* Card footer with Analyze CTA */}
                <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between">
                  <span className="text-[11px] text-slate-400 truncate max-w-[180px]">
                    {m.venue}
                  </span>

                  <button
                    type="button"
                    disabled={isAnalyzing}
                    onClick={() => handleAnalyze(m.match_id)}
                    className="flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-semibold text-brand-300 hover:bg-brand-600 hover:text-white border border-slate-700/80 hover:border-brand-500 transition-all disabled:opacity-50"
                  >
                    {isAnalyzing ? (
                      <>
                        <Loader2 className="h-3 w-3 animate-spin" />
                        <span>Inferring...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-3 w-3" />
                        <span>Analyze Match</span>
                      </>
                    )}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
