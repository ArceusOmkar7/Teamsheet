import React, { useState, useEffect } from 'react';
import type { FixtureSummary, Team, PredictionResult } from '../types';
import { fetchFixtures, predictMatchById } from '../api';
import { getClubBranding } from '../utils/teamUtils';
import { Loader2, AlertCircle } from 'lucide-react';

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
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#FAFAF7]/10 pb-5 mb-6">
          <div>
            <h2 className="text-lg font-bold text-[#FAFAF7] m-0">
              Fixtures archive and match center
            </h2>
            <p className="text-xs text-[#FAFAF7]/65 mt-0.5">
              Browse 1,900 indexed matches, examine actual scorelines against expected goals, and inspect tactical evaluations.
            </p>
          </div>

          <div className="text-xs text-[#FAFAF7]/70">
            <span className="rounded-md bg-[#10201C] px-3 py-1 border border-[#FAFAF7]/10 tabular-nums">
              {fixtures.length} matches loaded
            </span>
          </div>
        </div>

        {/* Filters Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {/* Season */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold text-[#FAFAF7]/80">
              Season campaign
            </label>
            <select
              value={selectedSeason}
              onChange={(e) => setSelectedSeason(e.target.value)}
              className="w-full rounded-lg border border-[#FAFAF7]/15 bg-[#10201C] px-3 py-2 text-xs font-bold text-[#FAFAF7] focus:border-[#FAFAF7]/40 focus:outline-none"
            >
              <option value="">All seasons (2020–2025)</option>
              {seasons.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </div>

          {/* Matchweek */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold text-[#FAFAF7]/80">
              Matchweek
            </label>
            <select
              value={selectedMatchweek}
              onChange={(e) => setSelectedMatchweek(e.target.value)}
              className="w-full rounded-lg border border-[#FAFAF7]/15 bg-[#10201C] px-3 py-2 text-xs font-bold text-[#FAFAF7] focus:border-[#FAFAF7]/40 focus:outline-none"
            >
              <option value="">All matchweeks (1–38)</option>
              {Array.from({ length: 38 }, (_, i) => i + 1).map((mw) => (
                <option key={mw} value={String(mw)}>
                  Matchweek {mw}
                </option>
              ))}
            </select>
          </div>

          {/* Club */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold text-[#FAFAF7]/80">
              Filter by club
            </label>
            <select
              value={selectedTeam}
              onChange={(e) => setSelectedTeam(e.target.value)}
              className="w-full rounded-lg border border-[#FAFAF7]/15 bg-[#10201C] px-3 py-2 text-xs font-bold text-[#FAFAF7] focus:border-[#FAFAF7]/40 focus:outline-none"
            >
              <option value="">All clubs</option>
              <optgroup label="Premier League (2026/27 Active)">
                {teams
                  .filter((t) => t.is_active !== false)
                  .map((t) => (
                    <option key={t.code} value={t.code}>
                      {t.name} ({t.code}){t.is_promoted ? ' ↗ [Promoted]' : ''}
                    </option>
                  ))}
              </optgroup>
              {teams.some((t) => t.is_active === false) && (
                <optgroup label="Relegated / Historical Clubs">
                  {teams
                    .filter((t) => t.is_active === false)
                    .map((t) => (
                      <option key={t.code} value={t.code}>
                        {t.name} ({t.code}) [Relegated {t.last_season || ''}]
                      </option>
                    ))}
                </optgroup>
              )}
            </select>
          </div>
        </div>
      </section>

      {error ? (
        <div className="flex items-center gap-2 rounded-lg bg-rose-500/10 p-3.5 border border-rose-500/30 text-xs text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      ) : null}

      {/* Fixture Match Grid */}
      {loading ? (
        <div className="flex flex-col items-center justify-center p-16 rounded-xl border border-[#FAFAF7]/10 bg-[#142723] text-[#FAFAF7]/70 space-y-2">
          <Loader2 className="h-6 w-6 animate-spin text-[#FAFAF7]" />
          <p className="text-xs">Loading historical matches...</p>
        </div>
      ) : fixtures.length === 0 ? (
        <div className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-12 text-center text-[#FAFAF7]/60 text-xs">
          No matches found for the selected season and matchweek filter.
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
                className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-4 flex flex-col justify-between space-y-3"
              >
                {/* Meta header without middle dots */}
                <div className="flex items-center justify-between text-xs text-[#FAFAF7]/60 border-b border-[#FAFAF7]/10 pb-2">
                  <div>
                    <span className="font-bold text-[#FAFAF7]">
                      Matchweek {m.matchweek}
                    </span>
                    <span className="text-[#FAFAF7]/40 ml-2">{m.season}</span>
                  </div>
                  <div className="text-[11px] tabular-nums text-[#FAFAF7]/50">
                    {m.date}
                  </div>
                </div>

                {/* Score / Teams Row */}
                <div className="flex items-center justify-between py-1">
                  {/* Home */}
                  <div className="flex items-center gap-2.5 flex-1">
                    <div
                      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-[#FAFAF7] font-bold text-xs border border-[#FAFAF7]/15"
                      style={{ backgroundColor: homeBrand.primaryColor }}
                    >
                      {m.home_team_code}
                    </div>
                    <div>
                      <div className="text-xs font-bold text-[#FAFAF7] truncate max-w-[130px]">
                        {m.home_team_name}
                      </div>
                      <div className="text-[10px] text-[#FAFAF7]/50">
                        Host
                      </div>
                    </div>
                  </div>

                  {/* Score or VS */}
                  <div className="flex flex-col items-center justify-center px-3">
                    {m.home_goals !== null && m.away_goals !== null ? (
                      <div className="text-xl font-bold text-[#FAFAF7] tabular-nums">
                        {m.home_goals} – {m.away_goals}
                      </div>
                    ) : (
                      <span className="rounded bg-[#10201C] px-2 py-0.5 text-[11px] font-bold text-[#FAFAF7]/60 border border-[#FAFAF7]/10">
                        vs
                      </span>
                    )}

                    {/* xG Comparison */}
                    {typeof m.home_xg === 'number' && typeof m.away_xg === 'number' ? (
                      <div className="text-[10px] text-[#FAFAF7]/60 tabular-nums mt-0.5">
                        <span>{m.home_xg.toFixed(2)}</span>
                        <span className="text-[#FAFAF7]/30 px-1">xG</span>
                        <span>{m.away_xg.toFixed(2)}</span>
                      </div>
                    ) : null}
                  </div>

                  {/* Away */}
                  <div className="flex items-center justify-end gap-2.5 flex-1 text-right">
                    <div>
                      <div className="text-xs font-bold text-[#FAFAF7] truncate max-w-[130px]">
                        {m.away_team_name}
                      </div>
                      <div className="text-[10px] text-[#FAFAF7]/50">
                        Visitor
                      </div>
                    </div>
                    <div
                      className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-[#FAFAF7] font-bold text-xs border border-[#FAFAF7]/15"
                      style={{ backgroundColor: awayBrand.primaryColor }}
                    >
                      {m.away_team_code}
                    </div>
                  </div>
                </div>

                {/* Footer with Venue and Analyze CTA */}
                <div className="pt-2 border-t border-[#FAFAF7]/10 flex items-center justify-between">
                  <span className="text-[11px] text-[#FAFAF7]/50 truncate max-w-[200px]">
                    {m.venue}
                  </span>

                  <button
                    type="button"
                    disabled={isAnalyzing}
                    onClick={() => handleAnalyze(m.match_id)}
                    className="flex items-center gap-1.5 rounded-md bg-[#1B4332] px-3 py-1 text-xs font-bold text-[#FAFAF7] hover:bg-[#245741] border border-[#FAFAF7]/15 transition-colors disabled:opacity-50 cursor-pointer"
                  >
                    {isAnalyzing ? (
                      <>
                        <Loader2 className="h-3 w-3 animate-spin" />
                        <span>Evaluating...</span>
                      </>
                    ) : (
                      <span>Inspect match</span>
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
