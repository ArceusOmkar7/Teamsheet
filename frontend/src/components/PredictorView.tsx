import React, { useState, useEffect } from 'react';
import type { Team, PredictionResult } from '../types';
import { predictCustomFixture } from '../api';
import { PredictionCard } from './PredictionCard';
import { ArrowRightLeft, Loader2, AlertTriangle } from 'lucide-react';
import { getClubBranding } from '../utils/teamUtils';

interface PredictorViewProps {
  teams: Team[];
  initialPrediction?: PredictionResult | null;
}

const FEATURED_FIXTURES = [
  { home: 'Arsenal', away: 'Chelsea', label: 'London Derby' },
  { home: 'Man City', away: 'Liverpool', label: 'Title Clash' },
  { home: 'Tottenham', away: 'Arsenal', label: 'North London Derby' },
  { home: 'Aston Villa', away: 'Newcastle', label: 'Top 4 Battle' },
  { home: 'Man United', away: 'Chelsea', label: 'Classic Duel' },
  { home: 'Liverpool', away: 'Everton', label: 'Merseyside Derby' },
];

export const PredictorView: React.FC<PredictorViewProps> = ({
  teams,
  initialPrediction,
}) => {
  const [homeTeam, setHomeTeam] = useState<string>('Arsenal');
  const [awayTeam, setAwayTeam] = useState<string>('Chelsea');
  const [horizon, setHorizon] = useState<'pre_lineup' | 'confirmed_lineup'>('pre_lineup');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [prediction, setPrediction] = useState<PredictionResult | null>(initialPrediction || null);

  useEffect(() => {
    if (initialPrediction) {
      setPrediction(initialPrediction);
      setHomeTeam(initialPrediction.fixture.home_team_name);
      setAwayTeam(initialPrediction.fixture.away_team_name);
    }
  }, [initialPrediction]);

  // Initial load auto-prediction
  useEffect(() => {
    if (!prediction && teams.length > 0) {
      handlePredict('Arsenal', 'Chelsea', 'pre_lineup');
    }
  }, [teams.length]);

  const handleSwapTeams = () => {
    const temp = homeTeam;
    setHomeTeam(awayTeam);
    setAwayTeam(temp);
  };

  const handlePredict = async (
    home: string = homeTeam,
    away: string = awayTeam,
    h: 'pre_lineup' | 'confirmed_lineup' = horizon
  ) => {
    if (home === away) {
      setError('Home and away squads cannot be identical.');
      return;
    }

    setLoading(true);
    setError(null);
    try {
      const res = await predictCustomFixture(home, away, h);
      setPrediction(res);
    } catch (err: any) {
      setError(err.message || 'Failed to generate prediction');
    } finally {
      setLoading(false);
    }
  };

  const homeBrand = getClubBranding(homeTeam);
  const awayBrand = getClubBranding(awayTeam);

  return (
    <div className="space-y-6">
      {/* Quick Fixtures Ribbon */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-4">
        <div className="mb-2.5 text-xs font-bold text-[#FAFAF7]/70">
          Matchday presets
        </div>

        <div className="flex items-center gap-2 overflow-x-auto pb-1 scrollbar-none">
          {FEATURED_FIXTURES.map((f) => {
            const isActive = homeTeam === f.home && awayTeam === f.away;
            const fHomeBrand = getClubBranding(f.home);
            const fAwayBrand = getClubBranding(f.away);

            return (
              <button
                key={`${f.home}-${f.away}`}
                type="button"
                onClick={() => {
                  setHomeTeam(f.home);
                  setAwayTeam(f.away);
                  handlePredict(f.home, f.away, horizon);
                }}
                className={`flex-shrink-0 flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-semibold transition-colors border ${
                  isActive
                    ? 'bg-[#1B4332] border-[#FAFAF7]/30 text-[#FAFAF7]'
                    : 'bg-[#10201C] border-[#FAFAF7]/10 text-[#FAFAF7]/80 hover:border-[#FAFAF7]/20 hover:text-[#FAFAF7]'
                }`}
              >
                <span className="flex items-center gap-1.5">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: fHomeBrand.primaryColor }}
                  />
                  <span className="font-bold">{f.home}</span>
                </span>
                <span className="text-[#FAFAF7]/40 text-[11px]">vs</span>
                <span className="flex items-center gap-1.5">
                  <span
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: fAwayBrand.primaryColor }}
                  />
                  <span className="font-bold">{f.away}</span>
                </span>
                <span className="text-[10px] text-[#FAFAF7]/50 ml-1">
                  {f.label}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Compare Two Teams Configuration */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#FAFAF7]/10 pb-5 mb-6">
          <div>
            <h2 className="text-lg font-bold text-[#FAFAF7] m-0">
              Compare two teams
            </h2>
            <p className="text-xs text-[#FAFAF7]/65 mt-0.5">
              Select two clubs and line-up timing to evaluate win probability, expected goals, and player impact.
            </p>
          </div>

          {/* Horizon Selector */}
          <div className="flex items-center rounded-lg bg-[#10201C] p-1 border border-[#FAFAF7]/10">
            <button
              type="button"
              onClick={() => {
                setHorizon('pre_lineup');
                if (prediction) handlePredict(homeTeam, awayTeam, 'pre_lineup');
              }}
              className={`rounded-md px-3 py-1.5 text-xs font-bold transition-colors ${
                horizon === 'pre_lineup'
                  ? 'bg-[#1B4332] text-[#FAFAF7]'
                  : 'text-[#FAFAF7]/70 hover:text-[#FAFAF7]'
              }`}
            >
              Pre-lineup (24 hours before kick-off)
            </button>
            <button
              type="button"
              onClick={() => {
                setHorizon('confirmed_lineup');
                if (prediction) handlePredict(homeTeam, awayTeam, 'confirmed_lineup');
              }}
              className={`rounded-md px-3 py-1.5 text-xs font-bold transition-colors ${
                horizon === 'confirmed_lineup'
                  ? 'bg-[#1B4332] text-[#FAFAF7]'
                  : 'text-[#FAFAF7]/70 hover:text-[#FAFAF7]'
              }`}
            >
              Confirmed line-up (1 hour before kick-off)
            </button>
          </div>
        </div>

        {/* Team Selectors Row */}
        {(() => {
          const activeTeams = teams.filter((t) => t.is_active !== false);
          const relegatedTeams = teams.filter((t) => t.is_active === false);
          const homeTeamObj = teams.find((t) => t.name === homeTeam || t.code === homeTeam);
          const awayTeamObj = teams.find((t) => t.name === awayTeam || t.code === awayTeam);

          return (
            <>
              <div className="grid grid-cols-1 md:grid-cols-7 items-center gap-4">
                {/* Home Team (Left) */}
                <div className="md:col-span-3 space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: homeBrand.primaryColor }}
                      />
                      <label className="text-xs font-bold text-[#FAFAF7]/80">
                        Home team (host venue)
                      </label>
                    </div>
                    {homeTeamObj?.is_promoted && (
                      <span className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300 border border-emerald-500/30">
                        ↑ Promoted (2026/27)
                      </span>
                    )}
                    {homeTeamObj && homeTeamObj.is_active === false && (
                      <span className="inline-flex items-center gap-1 rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-bold text-amber-300 border border-amber-500/30">
                        ↓ Relegated ({homeTeamObj.last_season || 'Historical'})
                      </span>
                    )}
                  </div>
                  <div className="relative">
                    <select
                      value={homeTeam}
                      onChange={(e) => setHomeTeam(e.target.value)}
                      className="w-full rounded-lg border border-[#FAFAF7]/15 bg-[#10201C] px-3.5 py-2.5 text-sm font-bold text-[#FAFAF7] focus:border-[#FAFAF7]/40 focus:outline-none"
                    >
                      <optgroup label="Premier League (2026/27 Active)">
                        {activeTeams.map((t) => (
                          <option key={t.code} value={t.name}>
                            {t.name} ({t.code}){t.is_promoted ? ' ↗ [Promoted]' : ''}
                          </option>
                        ))}
                      </optgroup>
                      {relegatedTeams.length > 0 && (
                        <optgroup label="Relegated / Historical Clubs">
                          {relegatedTeams.map((t) => (
                            <option key={t.code} value={t.name}>
                              {t.name} ({t.code}) [Relegated {t.last_season || ''}]
                            </option>
                          ))}
                        </optgroup>
                      )}
                    </select>
                  </div>
                  <div className="text-xs text-[#FAFAF7]/60">
                    Host venue: {homeBrand.stadium}
                  </div>
                </div>

                {/* Swap Button */}
                <div className="md:col-span-1 flex justify-center pt-2 md:pt-4">
                  <button
                    type="button"
                    onClick={handleSwapTeams}
                    title="Swap home and away teams"
                    aria-label="Swap home and away teams"
                    className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#10201C] text-[#FAFAF7]/80 hover:text-[#FAFAF7] border border-[#FAFAF7]/15 hover:border-[#FAFAF7]/30 transition-colors cursor-pointer"
                  >
                    <ArrowRightLeft className="h-4 w-4" />
                  </button>
                </div>

                {/* Away Team (Right) */}
                <div className="md:col-span-3 space-y-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: awayBrand.primaryColor }}
                      />
                      <label className="text-xs font-bold text-[#FAFAF7]/80">
                        Away team (visiting club)
                      </label>
                    </div>
                    {awayTeamObj?.is_promoted && (
                      <span className="inline-flex items-center gap-1 rounded bg-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-300 border border-emerald-500/30">
                        ↑ Promoted (2026/27)
                      </span>
                    )}
                    {awayTeamObj && awayTeamObj.is_active === false && (
                      <span className="inline-flex items-center gap-1 rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-bold text-amber-300 border border-amber-500/30">
                        ↓ Relegated ({awayTeamObj.last_season || 'Historical'})
                      </span>
                    )}
                  </div>
                  <div className="relative">
                    <select
                      value={awayTeam}
                      onChange={(e) => setAwayTeam(e.target.value)}
                      className="w-full rounded-lg border border-[#FAFAF7]/15 bg-[#10201C] px-3.5 py-2.5 text-sm font-bold text-[#FAFAF7] focus:border-[#FAFAF7]/40 focus:outline-none"
                    >
                      <optgroup label="Premier League (2026/27 Active)">
                        {activeTeams.map((t) => (
                          <option key={t.code} value={t.name}>
                            {t.name} ({t.code}){t.is_promoted ? ' ↗ [Promoted]' : ''}
                          </option>
                        ))}
                      </optgroup>
                      {relegatedTeams.length > 0 && (
                        <optgroup label="Relegated / Historical Clubs">
                          {relegatedTeams.map((t) => (
                            <option key={t.code} value={t.name}>
                              {t.name} ({t.code}) [Relegated {t.last_season || ''}]
                            </option>
                          ))}
                        </optgroup>
                      )}
                    </select>
                  </div>
                  <div className="text-xs text-[#FAFAF7]/60">
                    Visiting club: {awayBrand.name}
                  </div>
                </div>
              </div>

              {/* Promotion / Relegation Historical Alert */}
              {(homeTeamObj?.is_active === false || awayTeamObj?.is_active === false) && (
                <div className="mt-4 flex items-start gap-2.5 rounded-lg bg-amber-500/10 p-3.5 border border-amber-500/30 text-xs text-amber-200">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
                  <div>
                    <span className="font-bold">Historical League Benchmark Simulation: </span>
                    <span>
                      {[
                        homeTeamObj?.is_active === false ? `${homeTeamObj.name} (Relegated ${homeTeamObj.last_season || 'Historical'})` : null,
                        awayTeamObj?.is_active === false ? `${awayTeamObj.name} (Relegated ${awayTeamObj.last_season || 'Historical'})` : null,
                      ].filter(Boolean).join(' and ')} is not in the active 2026/27 Premier League campaign. The model evaluates this fixture against calibrated historical Premier League Elo ratings and performance metrics.
                    </span>
                  </div>
                </div>
              )}
            </>
          );
        })()}

        {/* Action Button & Lineup timing explanation */}
        <div className="mt-6 pt-5 border-t border-[#FAFAF7]/10 flex flex-wrap items-center justify-between gap-4">
          <div className="text-xs text-[#FAFAF7]/65">
            {horizon === 'confirmed_lineup'
              ? 'Confirmed line-up mode evaluates starting eleven fatigue, key absences, and bench depth.'
              : 'Pre-lineup mode estimates expected starting eleven based on recent availability and rolling form.'}
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => handlePredict()}
            className="flex items-center justify-center gap-2 rounded-lg bg-[#1B4332] px-6 py-2.5 text-sm font-bold text-[#FAFAF7] hover:bg-[#245741] focus:outline-none disabled:opacity-50 transition-colors cursor-pointer border border-[#FAFAF7]/20"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Calculating prediction...</span>
              </>
            ) : (
              <span>Calculate prediction</span>
            )}
          </button>
        </div>

        {error ? (
          <div className="mt-4 flex items-center gap-2 rounded-lg bg-rose-500/10 p-3 border border-rose-500/30 text-xs text-rose-300">
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        ) : null}
      </section>

      {/* Main Results View */}
      {prediction ? (
        <PredictionCard prediction={prediction} />
      ) : loading ? (
        <div className="flex flex-col items-center justify-center p-16 rounded-xl border border-[#FAFAF7]/10 bg-[#142723] text-[#FAFAF7]/70 space-y-3">
          <Loader2 className="h-6 w-6 animate-spin text-[#FAFAF7]" />
          <p className="text-xs">
            Calculating probabilities and squad projections...
          </p>
        </div>
      ) : null}
    </div>
  );
};
