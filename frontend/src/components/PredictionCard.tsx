import React from 'react';
import type { PredictionResult } from '../types';
import { getClubBranding } from '../utils/teamUtils';
import {
  TrendingUp,
  Shield,
  Zap,
} from 'lucide-react';

interface PredictionCardProps {
  prediction: PredictionResult;
}

export const PredictionCard: React.FC<PredictionCardProps> = ({ prediction }) => {
  const { fixture, tactical_context, probabilities, market_comparison, players } = prediction;
  const homeBrand = getClubBranding(fixture.home_team_code);
  const awayBrand = getClubBranding(fixture.away_team_code);

  const homeEdge = market_comparison?.edges?.home_edge_pct;
  const drawEdge = market_comparison?.edges?.draw_edge_pct;
  const awayEdge = market_comparison?.edges?.away_edge_pct;

  return (
    <div className="w-full space-y-6 animate-fadeIn">
      {/* Top Banner: Fixture & Horizon */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-800 bg-gradient-to-b from-slate-900 via-slate-900/90 to-slate-950 p-6 shadow-card">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-4">
          <div className="flex items-center gap-2">
            <span className="rounded-md bg-brand-500/10 px-2.5 py-1 text-xs font-semibold text-brand-400 border border-brand-500/20 font-mono">
              GW {fixture.matchweek}
            </span>
            <span className="text-xs text-slate-400">
              {fixture.date} • {fixture.venue}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`rounded-full px-3 py-1 text-xs font-semibold uppercase tracking-wider ${
                fixture.horizon === 'confirmed_lineup'
                  ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/30'
                  : 'bg-indigo-500/10 text-indigo-400 border border-indigo-500/30'
              }`}
            >
              {fixture.horizon === 'confirmed_lineup'
                ? 'Confirmed Lineup (T-1h)'
                : 'Pre-Lineup Expected XI (T-24h)'}
            </span>
          </div>
        </div>

        {/* Teams Head-to-Head Display */}
        <div className="grid grid-cols-1 md:grid-cols-3 items-center py-6 gap-6">
          {/* Home Team */}
          <div className="flex items-center md:justify-end gap-4 text-left md:text-right">
            <div>
              <h2 className="text-2xl font-black tracking-tight text-white m-0">
                {fixture.home_team_name}
              </h2>
              <div className="flex items-center md:justify-end gap-2 text-xs text-slate-400 mt-1 font-mono">
                <span>Elo: {tactical_context.home_elo.toFixed(0)}</span>
                <span>•</span>
                <span>Form: {tactical_context.home_form_points} pts (L5)</span>
              </div>
            </div>
            <div
              className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl ${homeBrand.badgeBg} text-white font-black text-xl shadow-lg border border-white/10`}
            >
              {fixture.home_team_code}
            </div>
          </div>

          {/* Center VS & Goal Margin */}
          <div className="flex flex-col items-center justify-center text-center px-4">
            <span className="text-xs font-bold uppercase tracking-widest text-slate-500 mb-1 font-mono">
              Expected Goal Margin
            </span>
            <div className="text-3xl font-black tracking-tight text-brand-400 font-mono">
              {probabilities.expected_goal_diff > 0 ? `+${probabilities.expected_goal_diff.toFixed(2)}` : probabilities.expected_goal_diff.toFixed(2)}
            </div>
            <span className="text-xs text-slate-400 mt-1">
              {probabilities.expected_goal_diff > 0
                ? `${fixture.home_team_code} Advantage`
                : probabilities.expected_goal_diff < 0
                ? `${fixture.away_team_code} Advantage`
                : 'Level Projection'}
            </span>
          </div>

          {/* Away Team */}
          <div className="flex items-center justify-start gap-4">
            <div
              className={`flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl ${awayBrand.badgeBg} text-white font-black text-xl shadow-lg border border-white/10`}
            >
              {fixture.away_team_code}
            </div>
            <div>
              <h2 className="text-2xl font-black tracking-tight text-white m-0">
                {fixture.away_team_name}
              </h2>
              <div className="flex items-center gap-2 text-xs text-slate-400 mt-1 font-mono">
                <span>Elo: {tactical_context.away_elo.toFixed(0)}</span>
                <span>•</span>
                <span>Form: {tactical_context.away_form_points} pts (L5)</span>
              </div>
            </div>
          </div>
        </div>

        {/* Probability Distribution Bar */}
        <div className="mt-4 pt-4 border-t border-slate-800">
          <div className="flex justify-between text-xs font-mono font-medium text-slate-400 mb-2">
            <span>{fixture.home_team_code} {probabilities.home_win_pct}%</span>
            <span>DRAW {probabilities.draw_pct}%</span>
            <span>{fixture.away_team_code} {probabilities.away_win_pct}%</span>
          </div>

          <div className="h-4 w-full overflow-hidden rounded-full bg-slate-800 flex shadow-inner">
            <div
              style={{ width: `${probabilities.home_win_pct}%` }}
              className="bg-gradient-to-r from-blue-600 to-blue-500 transition-all duration-500 relative group"
              title={`${fixture.home_team_name}: ${probabilities.home_win_pct}%`}
            />
            <div
              style={{ width: `${probabilities.draw_pct}%` }}
              className="bg-slate-600 transition-all duration-500 relative group"
              title={`Draw: ${probabilities.draw_pct}%`}
            />
            <div
              style={{ width: `${probabilities.away_win_pct}%` }}
              className="bg-gradient-to-r from-indigo-500 to-purple-600 transition-all duration-500 relative group"
              title={`${fixture.away_team_name}: ${probabilities.away_win_pct}%`}
            />
          </div>
        </div>
      </div>

      {/* 3 Outcome Metric Cards: 1X2 Probabilities & Fair Odds */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Home Win */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 shadow-card hover:border-blue-500/40 transition-colors">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400 mb-2">
            <span className="uppercase tracking-wider">Home Win ({fixture.home_team_code})</span>
            {homeEdge !== undefined && homeEdge > 2 ? (
              <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-400 border border-emerald-500/30">
                +{homeEdge}% Edge
              </span>
            ) : null}
          </div>
          <div className="flex items-baseline justify-between">
            <div className="text-3xl font-black text-blue-400 font-mono">
              {probabilities.home_win_pct.toFixed(1)}%
            </div>
            <div className="text-right">
              <span className="text-[10px] text-slate-400 block uppercase">Fair Odds</span>
              <span className="text-lg font-bold text-white font-mono">
                {probabilities.fair_odds.home.toFixed(2)}
              </span>
            </div>
          </div>
          {market_comparison?.market_odds?.home ? (
            <div className="mt-3 text-xs text-slate-400 pt-2 border-t border-slate-800 flex justify-between font-mono">
              <span>Market Odds:</span>
              <span className="text-slate-200">{market_comparison.market_odds.home.toFixed(2)}</span>
            </div>
          ) : null}
        </div>

        {/* Draw */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 shadow-card hover:border-slate-700 transition-colors">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400 mb-2">
            <span className="uppercase tracking-wider">Draw</span>
            {drawEdge !== undefined && drawEdge > 2 ? (
              <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-400 border border-emerald-500/30">
                +{drawEdge}% Edge
              </span>
            ) : null}
          </div>
          <div className="flex items-baseline justify-between">
            <div className="text-3xl font-black text-slate-300 font-mono">
              {probabilities.draw_pct.toFixed(1)}%
            </div>
            <div className="text-right">
              <span className="text-[10px] text-slate-400 block uppercase">Fair Odds</span>
              <span className="text-lg font-bold text-white font-mono">
                {probabilities.fair_odds.draw.toFixed(2)}
              </span>
            </div>
          </div>
          {market_comparison?.market_odds?.draw ? (
            <div className="mt-3 text-xs text-slate-400 pt-2 border-t border-slate-800 flex justify-between font-mono">
              <span>Market Odds:</span>
              <span className="text-slate-200">{market_comparison.market_odds.draw.toFixed(2)}</span>
            </div>
          ) : null}
        </div>

        {/* Away Win */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 shadow-card hover:border-purple-500/40 transition-colors">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400 mb-2">
            <span className="uppercase tracking-wider">Away Win ({fixture.away_team_code})</span>
            {awayEdge !== undefined && awayEdge > 2 ? (
              <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[11px] font-semibold text-emerald-400 border border-emerald-500/30">
                +{awayEdge}% Edge
              </span>
            ) : null}
          </div>
          <div className="flex items-baseline justify-between">
            <div className="text-3xl font-black text-purple-400 font-mono">
              {probabilities.away_win_pct.toFixed(1)}%
            </div>
            <div className="text-right">
              <span className="text-[10px] text-slate-400 block uppercase">Fair Odds</span>
              <span className="text-lg font-bold text-white font-mono">
                {probabilities.fair_odds.away.toFixed(2)}
              </span>
            </div>
          </div>
          {market_comparison?.market_odds?.away ? (
            <div className="mt-3 text-xs text-slate-400 pt-2 border-t border-slate-800 flex justify-between font-mono">
              <span>Market Odds:</span>
              <span className="text-slate-200">{market_comparison.market_odds.away.toFixed(2)}</span>
            </div>
          ) : null}
        </div>
      </div>

      {/* Secondary Metrics: Goals & Tactical Mismatches */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Goal Expectancy (Over / Under 2.5) */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="flex items-center gap-2 mb-4">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-amber-500/10 text-amber-400 border border-amber-500/20">
              <TrendingUp className="h-4 w-4" />
            </div>
            <h3 className="text-sm font-semibold text-white m-0">
              Goals Market & Poisson Expectancy
            </h3>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="rounded-lg bg-slate-800/60 p-3 border border-slate-800">
              <span className="text-xs text-slate-400 block">Over 2.5 Goals</span>
              <span className="text-xl font-bold text-amber-400 font-mono">
                {probabilities.over_2_5_pct.toFixed(1)}%
              </span>
              <div className="h-1.5 w-full bg-slate-700 rounded-full mt-2 overflow-hidden">
                <div
                  style={{ width: `${probabilities.over_2_5_pct}%` }}
                  className="h-full bg-amber-400 rounded-full"
                />
              </div>
            </div>

            <div className="rounded-lg bg-slate-800/60 p-3 border border-slate-800">
              <span className="text-xs text-slate-400 block">Under 2.5 Goals</span>
              <span className="text-xl font-bold text-slate-200 font-mono">
                {probabilities.under_2_5_pct.toFixed(1)}%
              </span>
              <div className="h-1.5 w-full bg-slate-700 rounded-full mt-2 overflow-hidden">
                <div
                  style={{ width: `${probabilities.under_2_5_pct}%` }}
                  className="h-full bg-slate-400 rounded-full"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Tactical Edge & Elo Differential */}
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <div className="flex items-center gap-2 mb-4">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <Shield className="h-4 w-4" />
            </div>
            <h3 className="text-sm font-semibold text-white m-0">
              Tactical Clash & Elo Ratings
            </h3>
          </div>

          <div className="space-y-3 font-mono text-xs">
            <div className="flex items-center justify-between rounded-lg bg-slate-800/50 p-2.5 border border-slate-800">
              <span className="text-slate-400">Dynamic Elo Gap:</span>
              <span
                className={`font-semibold ${
                  tactical_context.elo_diff > 0
                    ? 'text-blue-400'
                    : tactical_context.elo_diff < 0
                    ? 'text-purple-400'
                    : 'text-slate-200'
                }`}
              >
                {tactical_context.elo_diff > 0 ? `+${tactical_context.elo_diff.toFixed(0)}` : tactical_context.elo_diff.toFixed(0)} pts ({fixture.home_team_code})
              </span>
            </div>

            <div className="flex items-center justify-between rounded-lg bg-slate-800/50 p-2.5 border border-slate-800">
              <span className="text-slate-400">Attack vs Defense Edge (Home):</span>
              <span
                className={`font-semibold ${
                  tactical_context.attack_vs_defense_home_edge > 0
                    ? 'text-emerald-400'
                    : 'text-rose-400'
                }`}
              >
                {tactical_context.attack_vs_defense_home_edge > 0 ? `+${tactical_context.attack_vs_defense_home_edge.toFixed(2)}` : tactical_context.attack_vs_defense_home_edge.toFixed(2)}
              </span>
            </div>

            <div className="flex items-center justify-between rounded-lg bg-slate-800/50 p-2.5 border border-slate-800">
              <span className="text-slate-400">Attack vs Defense Edge (Away):</span>
              <span
                className={`font-semibold ${
                  tactical_context.attack_vs_defense_away_edge > 0
                    ? 'text-emerald-400'
                    : 'text-rose-400'
                }`}
              >
                {tactical_context.attack_vs_defense_away_edge > 0 ? `+${tactical_context.attack_vs_defense_away_edge.toFixed(2)}` : tactical_context.attack_vs_defense_away_edge.toFixed(2)}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Squad Player Projections: PlayerMLP Predictions */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-6 shadow-card">
        <div className="flex items-center gap-2 mb-6">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-500/10 text-brand-400 border border-brand-500/20">
            <Zap className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-base font-bold text-white m-0">
              Key Squad Player Projections (PlayerMLP)
            </h3>
            <p className="text-xs text-slate-400">
              Multi-task deep neural network predictions for minutes, fantasy performance index, and goal involvement probability
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Home Players */}
          <div className="space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <span className="text-xs font-bold uppercase tracking-wider text-blue-400">
                {fixture.home_team_name} Impact Players
              </span>
              <span className="text-[11px] text-slate-500 font-mono">Top Projections</span>
            </div>

            {players.home_players && players.home_players.length > 0 ? (
              players.home_players.map((p, idx) => (
                <div
                  key={String(p.player_id) + idx}
                  className="flex items-center justify-between rounded-xl bg-slate-800/40 p-3 border border-slate-800/80 hover:border-slate-700 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-500/10 text-blue-400 font-mono text-xs font-bold">
                      {idx + 1}
                    </div>
                    <div>
                      <div className="text-sm font-semibold text-white">{p.name}</div>
                      <div className="flex items-center gap-2 text-xs text-slate-400 font-mono mt-0.5">
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                          {p.role}
                        </span>
                        <span>{p.expected_minutes} mins</span>
                      </div>
                    </div>
                  </div>

                  <div className="text-right font-mono">
                    <div className="text-sm font-bold text-blue-400">
                      {p.projected_fantasy_score.toFixed(1)} <span className="text-[10px] text-slate-400">pts</span>
                    </div>
                    <div className="text-[11px] text-emerald-400">
                      {p.goal_involvement_pct.toFixed(0)}% GI
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-xs text-slate-500 p-4 text-center">No player projections available</div>
            )}
          </div>

          {/* Away Players */}
          <div className="space-y-3">
            <div className="flex items-center justify-between border-b border-slate-800 pb-2">
              <span className="text-xs font-bold uppercase tracking-wider text-purple-400">
                {fixture.away_team_name} Impact Players
              </span>
              <span className="text-[11px] text-slate-500 font-mono">Top Projections</span>
            </div>

            {players.away_players && players.away_players.length > 0 ? (
              players.away_players.map((p, idx) => (
                <div
                  key={String(p.player_id) + idx}
                  className="flex items-center justify-between rounded-xl bg-slate-800/40 p-3 border border-slate-800/80 hover:border-slate-700 transition-colors"
                >
                  <div className="flex items-center gap-3">
                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-purple-500/10 text-purple-400 font-mono text-xs font-bold">
                      {idx + 1}
                    </div>
                    <div>
                      <div className="text-sm font-semibold text-white">{p.name}</div>
                      <div className="flex items-center gap-2 text-xs text-slate-400 font-mono mt-0.5">
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                          {p.role}
                        </span>
                        <span>{p.expected_minutes} mins</span>
                      </div>
                    </div>
                  </div>

                  <div className="text-right font-mono">
                    <div className="text-sm font-bold text-purple-400">
                      {p.projected_fantasy_score.toFixed(1)} <span className="text-[10px] text-slate-400">pts</span>
                    </div>
                    <div className="text-[11px] text-emerald-400">
                      {p.goal_involvement_pct.toFixed(0)}% GI
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-xs text-slate-500 p-4 text-center">No player projections available</div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
