import React, { useState, useEffect, startTransition } from 'react';
import type { Team, PredictionResult } from '../types';
import { predictCustomFixture } from '../api';
import { PredictionCard } from './PredictionCard';
import { ArrowLeftRight, Loader2, TriangleAlert } from 'lucide-react';
import { ErrorNote, KitStrip, LoadingNote } from './ui';

type Horizon = 'pre_lineup' | 'confirmed_lineup';

interface PredictorViewProps {
  teams: Team[];
  initialPrediction?: PredictionResult | null;
}

// Shortcuts to common fixtures; only the derbies carry a name because those names are facts.
const QUICK_PICKS = [
  { home: 'Arsenal', away: 'Chelsea', label: 'London derby' },
  { home: 'Tottenham', away: 'Arsenal', label: 'North London derby' },
  { home: 'Liverpool', away: 'Everton', label: 'Merseyside derby' },
  { home: 'Man City', away: 'Liverpool' },
  { home: 'Aston Villa', away: 'Newcastle' },
  { home: 'Man United', away: 'Chelsea' },
];

const HORIZONS: { id: Horizon; label: string; hint: string }[] = [
  { id: 'pre_lineup', label: '24h before', hint: 'FotMob history predicts starting and appearance chances. Current squads and recorded injuries or suspensions are checked before selecting the XI.' },
  { id: 'confirmed_lineup', label: '1h before', hint: 'Same forecast as 24h before: the match model uses only ratings, and confirmed line-ups are not supplied by the current sources.' },
];

const ClubSelect: React.FC<{
  id: string;
  label: string;
  value: string;
  teams: Team[];
  onChange: (v: string) => void;
}> = ({ id, label, value, teams, onChange }) => {
  const active = teams.filter((t) => t.is_active !== false);
  const historical = teams.filter((t) => t.is_active === false);
  const team = teams.find((t) => t.name === value || t.code === value);

  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1.5 flex items-center gap-2 text-xs text-ink-3">
        <KitStrip club={team?.code ?? value} />
        {label}
        {team?.is_promoted ? <span className="text-pos">· Promoted 2026/27</span> : null}
        {team && team.is_active === false ? (
          <span className="text-warn">· Not in 2026/27 ({team.last_season ? `last season ${team.last_season}` : 'historical'})</span>
        ) : null}
      </label>
      <select id={id} value={value} onChange={(e) => onChange(e.target.value)} className="field py-2.5 text-[15px]">
        <optgroup label="Premier League 2026/27">
          {active.map((t) => (
            <option key={t.code} value={t.name}>
              {t.name}
            </option>
          ))}
        </optgroup>
        {historical.length > 0 && (
          <optgroup label="Former Premier League clubs">
            {historical.map((t) => (
              <option key={t.code} value={t.name}>
                {t.name}
              </option>
            ))}
          </optgroup>
        )}
      </select>
    </div>
  );
};

export const PredictorView: React.FC<PredictorViewProps> = ({ teams, initialPrediction }) => {
  const [homeTeam, setHomeTeam] = useState<string>('Arsenal');
  const [awayTeam, setAwayTeam] = useState<string>('Chelsea');
  const [horizon, setHorizon] = useState<Horizon>('pre_lineup');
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
    startTransition(() => {
      setHomeTeam(awayTeam);
      setAwayTeam(homeTeam);
    });
  };

  const handlePredict = async (home: string = homeTeam, away: string = awayTeam, h: Horizon = horizon) => {
    if (home === away) {
      setError('Pick two different clubs.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await predictCustomFixture(home, away, h);
      setPrediction(res);
    } catch (err: any) {
      setError(err.message || 'The prediction could not be calculated. Try again.');
    } finally {
      setLoading(false);
    }
  };

  const homeObj = teams.find((t) => t.name === homeTeam || t.code === homeTeam);
  const awayObj = teams.find((t) => t.name === awayTeam || t.code === awayTeam);
  const historical = [homeObj, awayObj].filter((t): t is Team => !!t && t.is_active === false);

  return (
    <div>
      {/* Fixture picker */}
      <form
        className="grid grid-cols-1 items-end gap-3 sm:grid-cols-[1fr_auto_1fr] lg:grid-cols-[1fr_auto_1fr_auto_auto]"
        onSubmit={(e) => {
          e.preventDefault();
          handlePredict();
        }}
      >
        <ClubSelect id="home-club" label="Home" value={homeTeam} teams={teams} onChange={(v) => startTransition(() => setHomeTeam(v))} />
        <button
          type="button"
          onClick={handleSwapTeams}
          title="Swap home and away"
          aria-label="Swap home and away"
          className="hidden h-[42px] w-10 items-center justify-center rounded-lg text-ink-3 transition-colors hover:bg-wash hover:text-ink sm:flex"
        >
          <ArrowLeftRight className="h-4 w-4" strokeWidth={1.75} />
        </button>
        <ClubSelect id="away-club" label="Away" value={awayTeam} teams={teams} onChange={(v) => startTransition(() => setAwayTeam(v))} />

        <div className="sm:col-span-2 lg:col-span-1">
          <span className="mb-1.5 block text-xs text-ink-3" id="horizon-label">Kick-off horizon</span>
          <div role="radiogroup" aria-labelledby="horizon-label" className="flex h-[42px] rounded-lg bg-wash p-1">
            {HORIZONS.map((h) => (
              <button
                key={h.id}
                type="button"
                role="radio"
                aria-checked={horizon === h.id}
                onClick={() => {
                  startTransition(() => setHorizon(h.id));
                  if (prediction) handlePredict(homeTeam, awayTeam, h.id);
                }}
                className={`flex-1 whitespace-nowrap rounded-md px-3 text-sm transition-all duration-150 ${
                  horizon === h.id ? 'bg-paper font-medium text-ink shadow-[0_1px_2px_rgba(12,13,14,0.08)]' : 'text-ink-3 hover:text-ink'
                }`}
              >
                {h.label}
              </button>
            ))}
          </div>
        </div>

        <button type="submit" disabled={loading} className="btn-primary h-[42px] px-5">
          {loading ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" strokeWidth={2} />
          ) : (
            <span className="h-3 w-3 rounded-full border-2 border-lime" aria-hidden="true" />
          )}
          {loading ? 'Predicting…' : 'Predict'}
        </button>
      </form>

      <div className="mt-4 flex flex-col gap-3 text-sm lg:flex-row lg:items-baseline lg:justify-between">
        <div className="flex flex-wrap items-baseline gap-x-4 gap-y-1.5">
          <span className="text-ink-3">Quick picks</span>
          {QUICK_PICKS.map((f) => {
            const isActive = homeTeam === f.home && awayTeam === f.away;
            return (
              <button
                key={`${f.home}-${f.away}`}
                type="button"
                onClick={() => {
                  startTransition(() => {
                    setHomeTeam(f.home);
                    setAwayTeam(f.away);
                  });
                  handlePredict(f.home, f.away, horizon);
                }}
                className={`underline-offset-4 transition-colors ${
                  isActive ? 'font-medium text-ink underline decoration-lime decoration-2' : 'text-ink-2 hover:text-ink hover:underline'
                }`}
                title={f.label}
              >
                {f.home} v {f.away}
              </button>
            );
          })}
        </div>
        <p className="text-ink-3">{HORIZONS.find((h) => h.id === horizon)?.hint}</p>
      </div>

      {historical.length > 0 ? (
        <p className="mt-5 flex items-start gap-2.5 text-sm text-warn">
          <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" strokeWidth={1.75} />
          <span>
            {historical.map((t) => t.name).join(' and ')} {historical.length > 1 ? 'are' : 'is'} not in the 2026/27 league.
            The model rates {historical.length > 1 ? 'them' : 'it'} from historical Elo, so treat this as a what-if.
          </span>
        </p>
      ) : null}

      {error ? (
        <div className="mt-6">
          <ErrorNote message={error} />
        </div>
      ) : null}

      <div className="mt-10">
        {prediction ? (
          <div className={`transition-opacity duration-300 ${loading ? 'opacity-40' : 'opacity-100'}`} aria-busy={loading}>
            <PredictionCard prediction={prediction} />
          </div>
        ) : loading ? (
          <LoadingNote message="Calculating probabilities and squad projections…" />
        ) : null}
      </div>
    </div>
  );
};
