import React, { useState, useEffect } from 'react';
import type { Team, PredictionResult } from '../types';
import { predictCustomFixture } from '../api';
import { PredictionCard } from './PredictionCard';
import { Sparkles, ArrowRightLeft, Loader2, AlertTriangle, Layers } from 'lucide-react';

interface PredictorViewProps {
  teams: Team[];
  initialPrediction?: PredictionResult | null;
}

const PRESET_MATCHUPS = [
  { home: 'Arsenal', away: 'Chelsea' },
  { home: 'Man City', away: 'Liverpool' },
  { home: 'Tottenham', away: 'Arsenal' },
  { home: 'Aston Villa', away: 'Newcastle' },
  { home: 'Man United', away: 'Chelsea' },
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

  // If no initial prediction, auto-run default matchup on load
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
      setError('Home and away teams must be different clubs');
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

  return (
    <div className="space-y-8">
      {/* Control Panel: Matchup Configurator */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-card">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600/10 text-brand-400 border border-brand-500/20">
              <Sparkles className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-base font-bold text-white m-0">
                Matchup Inference Engine
              </h2>
              <p className="text-xs text-slate-400">
                Select clubs and information horizon to generate calibrated probabilities & tactical edge
              </p>
            </div>
          </div>

          {/* Horizon Toggle */}
          <div className="flex items-center rounded-xl bg-slate-950 p-1 border border-slate-800">
            <button
              type="button"
              onClick={() => setHorizon('pre_lineup')}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                horizon === 'pre_lineup'
                  ? 'bg-brand-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Pre-Lineup (T-24h)
            </button>
            <button
              type="button"
              onClick={() => setHorizon('confirmed_lineup')}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-all ${
                horizon === 'confirmed_lineup'
                  ? 'bg-emerald-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Confirmed Lineup (T-1h)
            </button>
          </div>
        </div>

        {/* Team Selection Row */}
        <div className="grid grid-cols-1 md:grid-cols-7 items-center gap-4">
          {/* Home Team Selector */}
          <div className="md:col-span-3">
            <label className="block text-xs font-medium text-slate-400 mb-2">
              HOME SQUAD
            </label>
            <div className="relative">
              <select
                value={homeTeam}
                onChange={(e) => setHomeTeam(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm font-semibold text-white focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              >
                {teams.map((t) => (
                  <option key={t.code} value={t.name}>
                    {t.name} ({t.code})
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Swap Button */}
          <div className="md:col-span-1 flex justify-center pt-4 md:pt-0">
            <button
              type="button"
              onClick={handleSwapTeams}
              aria-label="Swap Home and Away Squads"
              className="flex h-11 w-11 items-center justify-center rounded-full bg-slate-800 text-slate-300 hover:bg-slate-700 hover:text-white border border-slate-700 transition-colors shadow-sm"
            >
              <div className="flex items-center">
                <ArrowRightLeft className="h-4 w-4" />
              </div>
            </button>
          </div>

          {/* Away Team Selector */}
          <div className="md:col-span-3">
            <label className="block text-xs font-medium text-slate-400 mb-2">
              AWAY SQUAD
            </label>
            <div className="relative">
              <select
                value={awayTeam}
                onChange={(e) => setAwayTeam(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm font-semibold text-white focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              >
                {teams.map((t) => (
                  <option key={t.code} value={t.name}>
                    {t.name} ({t.code})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Quick Presets & Submit CTA */}
        <div className="mt-6 pt-5 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs text-slate-500 font-mono flex items-center gap-1 mr-1">
              <Layers className="h-3.5 w-3.5" />
              PRESETS:
            </span>
            {PRESET_MATCHUPS.map((m) => (
              <button
                key={`${m.home}-vs-${m.away}`}
                type="button"
                onClick={() => {
                  setHomeTeam(m.home);
                  setAwayTeam(m.away);
                  handlePredict(m.home, m.away, horizon);
                }}
                className="rounded-lg bg-slate-800/80 px-2.5 py-1 text-xs font-medium text-slate-300 hover:bg-slate-700 hover:text-white border border-slate-700/60 transition-colors"
              >
                {m.home} vs {m.away}
              </button>
            ))}
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => handlePredict()}
            className="flex items-center justify-center gap-2 rounded-xl bg-brand-600 px-6 py-3 text-sm font-bold text-white shadow-glow hover:bg-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500 disabled:opacity-50 transition-all"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Running Neural Ensemble...</span>
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" />
                <span>Run Prediction</span>
              </>
            )}
          </button>
        </div>

        {error ? (
          <div className="mt-4 flex items-center gap-2 rounded-xl bg-rose-500/10 p-3 border border-rose-500/20 text-xs text-rose-300">
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{error}</span>
          </div>
        ) : null}
      </section>

      {/* Main Results View */}
      {prediction ? (
        <PredictionCard prediction={prediction} />
      ) : loading ? (
        <div className="flex flex-col items-center justify-center p-16 rounded-2xl border border-slate-800 bg-slate-900/40 text-slate-400 space-y-3">
          <Loader2 className="h-8 w-8 animate-spin text-brand-500" />
          <p className="text-sm font-medium">Evaluating tactical rolling features and model ensemble...</p>
        </div>
      ) : null}
    </div>
  );
};
