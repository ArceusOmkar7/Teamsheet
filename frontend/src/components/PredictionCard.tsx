import React, { useState } from 'react';
import type { PredictionResult, PlayerProjection } from '../types';
import { getClubBranding, deriveFormGuide } from '../utils/teamUtils';
import { AlertTriangle } from 'lucide-react';

interface PredictionCardProps {
  prediction: PredictionResult;
}

export const PredictionCard: React.FC<PredictionCardProps> = ({ prediction }) => {
  const { fixture, tactical_context, probabilities, market_comparison, players } = prediction;
  const homeBrand = getClubBranding(fixture.home_team_code || fixture.home_team_name);
  const awayBrand = getClubBranding(fixture.away_team_code || fixture.away_team_name);

  const homeEdge = market_comparison?.edges?.home_edge_pct;
  const drawEdge = market_comparison?.edges?.draw_edge_pct;
  const awayEdge = market_comparison?.edges?.away_edge_pct;

  const homeForm = deriveFormGuide(tactical_context.home_form_points);
  const awayForm = deriveFormGuide(tactical_context.away_form_points);

  const gd = probabilities.expected_goal_diff;

  // The model's confidence number: highest single outcome probability
  const confidencePct = Math.max(
    probabilities.home_win_pct,
    probabilities.draw_pct,
    probabilities.away_win_pct
  );

  const [selectedPlayer, setSelectedPlayer] = useState<PlayerProjection | null>(null);

  // Helper to place players tactically on the pitch diagram
  const getPlayerPosition = (
    player: PlayerProjection,
    index: number,
    total: number,
    isHome: boolean
  ) => {
    const roleUpper = (player.role || '').toUpperCase();
    let xPct = 25;
    let yPct = 50;

    const spacing = total > 1 ? (index / (total - 1)) * 60 + 20 : 50;

    if (roleUpper.includes('GK')) {
      xPct = isHome ? 7 : 93;
      yPct = 50;
    } else if (roleUpper.includes('CB') || roleUpper.includes('FB') || roleUpper.includes('WB') || roleUpper.includes('DEF')) {
      xPct = isHome ? 19 : 81;
      yPct = spacing;
    } else if (roleUpper.includes('DM') || roleUpper.includes('CM') || roleUpper.includes('AM') || roleUpper.includes('MID')) {
      xPct = isHome ? 32 : 68;
      yPct = spacing;
    } else {
      // Forward / Attacker
      xPct = isHome ? 42 : 58;
      yPct = spacing;
    }

    return { x: xPct, y: yPct };
  };

  const homePlayersList = players?.home_players || [];
  const awayPlayersList = players?.away_players || [];

  return (
    <div className="w-full space-y-6">
      {/* 1. HERO: Touchline Win-Probability Bar */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        {/* Match Header & Model Confidence (The ONLY place with #E9C46A) */}
        <div className="flex flex-wrap items-center justify-between gap-4 pb-5 mb-5 border-b border-[#FAFAF7]/10">
          <div>
            <div className="text-xs text-[#FAFAF7]/60">
              Matchweek {fixture.matchweek}, {fixture.venue}
            </div>
            <h2 className="text-xl font-bold text-[#FAFAF7] mt-0.5">
              {fixture.home_team_name} vs {fixture.away_team_name}
            </h2>
            <div className="text-xs text-[#FAFAF7]/50 mt-1">
              {fixture.horizon === 'confirmed_lineup'
                ? 'Confirmed line-up (1 hour before kick-off)'
                : 'Expected starting eleven (24 hours before kick-off)'}
            </div>
          </div>

          <div className="text-right">
            <div className="text-xs text-[#FAFAF7]/60">
              Model confidence
            </div>
            {/* The single element in the entire application permitted to use #E9C46A */}
            <div
              className="text-3xl font-bold tabular-nums"
              style={{ color: '#E9C46A' }}
            >
              {confidencePct.toFixed(1)}%
            </div>
          </div>
        </div>

        {/* Relegation / Historical Benchmark Alert */}
        {prediction.relegation_warning && (
          <div className="mb-5 flex items-start gap-2.5 rounded-lg bg-amber-500/10 p-3.5 border border-amber-500/30 text-xs text-amber-200">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400 mt-0.5" />
            <div>
              <span className="font-bold">Historical League Benchmark: </span>
              <span>{prediction.relegation_warning}</span>
            </div>
          </div>
        )}

        {/* Head-to-head teams bar */}
        <div className="grid grid-cols-1 md:grid-cols-7 items-center gap-4 py-2">
          {/* Home team */}
          <div className="md:col-span-3 flex items-center gap-3">
            <div
              className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg font-bold text-sm text-[#FAFAF7] border border-[#FAFAF7]/15"
              style={{ backgroundColor: homeBrand.primaryColor }}
            >
              {fixture.home_team_code}
            </div>
            <div>
              <div className="text-xs text-[#FAFAF7]/60">Home team</div>
              <div className="text-base font-bold text-[#FAFAF7]">
                {fixture.home_team_name}
              </div>
              <div className="flex items-center gap-1 mt-1">
                {homeForm.map((r, i) => (
                  <span
                    key={i}
                    className={`flex h-4 w-4 items-center justify-center rounded text-[9px] font-bold ${
                      r === 'W'
                        ? 'bg-emerald-600 text-[#FAFAF7]'
                        : r === 'D'
                        ? 'bg-[#1B4332] text-[#FAFAF7]/80'
                        : 'bg-rose-700 text-[#FAFAF7]'
                    }`}
                  >
                    {r}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Center margin note */}
          <div className="md:col-span-1 text-center py-2 md:py-0">
            <span className="text-[11px] text-[#FAFAF7]/50 block">Expected margin</span>
            <span className="text-sm font-bold tabular-nums text-[#FAFAF7]">
              {gd > 0 ? `+${gd.toFixed(2)}` : gd.toFixed(2)}
            </span>
          </div>

          {/* Away team */}
          <div className="md:col-span-3 flex items-center justify-start md:justify-end gap-3 text-left md:text-right">
            <div>
              <div className="text-xs text-[#FAFAF7]/60">Away team</div>
              <div className="text-base font-bold text-[#FAFAF7]">
                {fixture.away_team_name}
              </div>
              <div className="flex items-center justify-start md:justify-end gap-1 mt-1">
                {awayForm.map((r, i) => (
                  <span
                    key={i}
                    className={`flex h-4 w-4 items-center justify-center rounded text-[9px] font-bold ${
                      r === 'W'
                        ? 'bg-emerald-600 text-[#FAFAF7]'
                        : r === 'D'
                        ? 'bg-emerald-900 text-[#FAFAF7]/80'
                        : 'bg-rose-700 text-[#FAFAF7]'
                    }`}
                  >
                    {r}
                  </span>
                ))}
              </div>
            </div>
            <div
              className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg font-bold text-sm text-[#FAFAF7] border border-[#FAFAF7]/15"
              style={{ backgroundColor: awayBrand.primaryColor }}
            >
              {fixture.away_team_code}
            </div>
          </div>
        </div>

        {/* Pitch Touchline Win-Probability Bar */}
        <div className="mt-6 pt-5 border-t border-[#FAFAF7]/10">
          <div className="flex items-center justify-between text-xs font-bold text-[#FAFAF7] mb-2.5">
            <span className="flex items-center gap-1.5">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: homeBrand.primaryColor }}
              />
              <span>{fixture.home_team_name}</span>
              <span className="tabular-nums text-[#FAFAF7]/70 font-normal">
                {probabilities.home_win_pct.toFixed(1)}%
              </span>
            </span>

            <span className="flex items-center gap-1.5 text-[#FAFAF7]/80">
              <span>Draw</span>
              <span className="tabular-nums text-[#FAFAF7]/70 font-normal">
                {probabilities.draw_pct.toFixed(1)}%
              </span>
            </span>

            <span className="flex items-center gap-1.5">
              <span className="tabular-nums text-[#FAFAF7]/70 font-normal">
                {probabilities.away_win_pct.toFixed(1)}%
              </span>
              <span>{fixture.away_team_name}</span>
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: awayBrand.primaryColor }}
              />
            </span>
          </div>

          {/* Touchline bar with chalk-dash tick markings */}
          <div className="relative">
            <div className="relative h-6 w-full rounded overflow-hidden flex bg-[#10201C] border border-[#FAFAF7]/25">
              {/* Home win segment */}
              <div
                style={{
                  width: `${probabilities.home_win_pct}%`,
                  backgroundColor: homeBrand.primaryColor,
                }}
                className="h-full transition-all duration-500"
              />
              {/* Draw segment */}
              <div
                style={{
                  width: `${probabilities.draw_pct}%`,
                  backgroundColor: '#245741',
                }}
                className="h-full transition-all duration-500 border-x border-[#FAFAF7]/20"
              />
              {/* Away win segment */}
              <div
                style={{
                  width: `${probabilities.away_win_pct}%`,
                  backgroundColor: awayBrand.primaryColor,
                }}
                className="h-full transition-all duration-500"
              />
            </div>

            {/* Chalk-dash tick marks along the touchline */}
            <div className="relative h-4 w-full mt-1.5 flex justify-between text-[10px] text-[#FAFAF7]/50 select-none">
              {[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map((tick) => (
                <div key={tick} className="flex flex-col items-center">
                  <div className="h-1.5 w-px bg-[#FAFAF7]/30" />
                  <span className="tabular-nums mt-0.5">{tick}%</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* 2. PLAIN LABELED ROWS: Match Outcomes, Odds, and Spread (No Icon Grid) */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <h3 className="text-base font-bold text-[#FAFAF7] mb-4">
          Match outcome and odds comparison
        </h3>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-[#FAFAF7]/15 text-[#FAFAF7]/60">
                <th className="py-2.5 pr-4 font-normal">Metric</th>
                <th className="py-2.5 px-4 font-normal text-right">
                  {fixture.home_team_name} (Home)
                </th>
                <th className="py-2.5 px-4 font-normal text-right">Draw</th>
                <th className="py-2.5 pl-4 font-normal text-right">
                  {fixture.away_team_name} (Away)
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#FAFAF7]/10">
              <tr>
                <td className="py-3 pr-4 font-bold text-[#FAFAF7]">Win probability</td>
                <td className="py-3 px-4 text-right font-bold tabular-nums text-[#FAFAF7]">
                  {probabilities.home_win_pct.toFixed(1)}%
                </td>
                <td className="py-3 px-4 text-right font-bold tabular-nums text-[#FAFAF7]">
                  {probabilities.draw_pct.toFixed(1)}%
                </td>
                <td className="py-3 pl-4 text-right font-bold tabular-nums text-[#FAFAF7]">
                  {probabilities.away_win_pct.toFixed(1)}%
                </td>
              </tr>
              <tr>
                <td className="py-3 pr-4 text-[#FAFAF7]/80">Model fair odds</td>
                <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                  {probabilities.fair_odds.home.toFixed(2)}
                </td>
                <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                  {probabilities.fair_odds.draw.toFixed(2)}
                </td>
                <td className="py-3 pl-4 text-right tabular-nums text-[#FAFAF7]">
                  {probabilities.fair_odds.away.toFixed(2)}
                </td>
              </tr>
              {market_comparison?.market_odds?.home ? (
                <tr>
                  <td className="py-3 pr-4 text-[#FAFAF7]/80">Bookmaker market odds</td>
                  <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                    {market_comparison.market_odds.home.toFixed(2)}
                    {homeEdge !== undefined && homeEdge > 0 ? (
                      <span className="ml-1.5 text-emerald-400 font-bold">
                        +{homeEdge.toFixed(1)}% edge
                      </span>
                    ) : null}
                  </td>
                  <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                    {market_comparison.market_odds.draw.toFixed(2)}
                    {drawEdge !== undefined && drawEdge > 0 ? (
                      <span className="ml-1.5 text-emerald-400 font-bold">
                        +{drawEdge.toFixed(1)}% edge
                      </span>
                    ) : null}
                  </td>
                  <td className="py-3 pl-4 text-right tabular-nums text-[#FAFAF7]">
                    {market_comparison.market_odds.away.toFixed(2)}
                    {awayEdge !== undefined && awayEdge > 0 ? (
                      <span className="ml-1.5 text-emerald-400 font-bold">
                        +{awayEdge.toFixed(1)}% edge
                      </span>
                    ) : null}
                  </td>
                </tr>
              ) : null}
              <tr>
                <td className="py-3 pr-4 text-[#FAFAF7]/80">Expected goal difference</td>
                <td colSpan={3} className="py-3 pl-4 text-right font-bold tabular-nums text-[#FAFAF7]">
                  {gd > 0
                    ? `${fixture.home_team_name} +${gd.toFixed(2)} goals`
                    : gd < 0
                    ? `${fixture.away_team_name} +${Math.abs(gd).toFixed(2)} goals`
                    : 'Level expected goal difference (0.00)'}
                </td>
              </tr>
              <tr>
                <td className="py-3 pr-4 text-[#FAFAF7]/80">Total goals spread</td>
                <td colSpan={3} className="py-3 pl-4 text-right tabular-nums text-[#FAFAF7]">
                  Over 2.5 goals: <span className="font-bold">{probabilities.over_2_5_pct.toFixed(1)}%</span>
                  <span className="mx-2 text-[#FAFAF7]/30">|</span>
                  Under 2.5 goals: <span className="font-bold">{probabilities.under_2_5_pct.toFixed(1)}%</span>
                </td>
              </tr>
              <tr>
                <td className="py-3 pr-4 text-[#FAFAF7]/80">Team Elo rating</td>
                <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                  {tactical_context.home_elo.toFixed(0)}
                </td>
                <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]/60">
                  {tactical_context.elo_diff > 0
                    ? `+${tactical_context.elo_diff.toFixed(0)} advantage`
                    : `${tactical_context.elo_diff.toFixed(0)} deficit`}
                </td>
                <td className="py-3 pl-4 text-right tabular-nums text-[#FAFAF7]">
                  {tactical_context.away_elo.toFixed(0)}
                </td>
              </tr>
              <tr>
                <td className="py-3 pr-4 text-[#FAFAF7]/80">Tactical attack vs defense</td>
                <td className="py-3 px-4 text-right tabular-nums text-[#FAFAF7]">
                  {tactical_context.attack_vs_defense_home_edge > 0
                    ? `+${tactical_context.attack_vs_defense_home_edge.toFixed(2)} attack edge`
                    : `${tactical_context.attack_vs_defense_home_edge.toFixed(2)} edge`}
                </td>
                <td className="py-3 px-4 text-right text-[#FAFAF7]/40">—</td>
                <td className="py-3 pl-4 text-right tabular-nums text-[#FAFAF7]">
                  {tactical_context.attack_vs_defense_away_edge > 0
                    ? `+${tactical_context.attack_vs_defense_away_edge.toFixed(2)} attack edge`
                    : `${tactical_context.attack_vs_defense_away_edge.toFixed(2)} edge`}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      {/* 3. SQUAD IMPACT: Top-Down Tactical Pitch Diagram */}
      <section className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div>
            <h3 className="text-base font-bold text-[#FAFAF7] m-0">
              Player impact
            </h3>
            <p className="text-xs text-[#FAFAF7]/65 mt-0.5">
              Top-down tactical field projection showing player roles, expected minutes, and goal involvement threat.
            </p>
          </div>

          <div className="flex items-center gap-4 text-xs text-[#FAFAF7]/70">
            <div className="flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: homeBrand.primaryColor }}
              />
              <span>{fixture.home_team_name}</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: awayBrand.primaryColor }}
              />
              <span>{fixture.away_team_name}</span>
            </div>
          </div>
        </div>

        {/* The Top-Down Pitch Canvas */}
        <div className="relative w-full aspect-[2/1] min-h-[320px] rounded-lg bg-[#1B4332] border border-[#FAFAF7]/20 overflow-hidden select-none">
          {/* Pitch Markings */}
          {/* Halfway line */}
          <div className="absolute top-0 bottom-0 left-1/2 w-px bg-[#FAFAF7]/25 -translate-x-1/2" />

          {/* Center circle */}
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-28 h-28 rounded-full border border-[#FAFAF7]/25 pointer-events-none" />
          <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-1.5 h-1.5 rounded-full bg-[#FAFAF7]/40 pointer-events-none" />

          {/* Left Penalty Box (Home) */}
          <div className="absolute top-[20%] bottom-[20%] left-0 w-[16%] border-r border-y border-[#FAFAF7]/25 pointer-events-none" />
          {/* Left 6-yard Box */}
          <div className="absolute top-[35%] bottom-[35%] left-0 w-[6%] border-r border-y border-[#FAFAF7]/25 pointer-events-none" />
          {/* Left Penalty Spot */}
          <div className="absolute top-1/2 left-[11%] -translate-y-1/2 w-1 h-1 rounded-full bg-[#FAFAF7]/40 pointer-events-none" />

          {/* Right Penalty Box (Away) */}
          <div className="absolute top-[20%] bottom-[20%] right-0 w-[16%] border-l border-y border-[#FAFAF7]/25 pointer-events-none" />
          {/* Right 6-yard Box */}
          <div className="absolute top-[35%] bottom-[35%] right-0 w-[6%] border-l border-y border-[#FAFAF7]/25 pointer-events-none" />
          {/* Right Penalty Spot */}
          <div className="absolute top-1/2 right-[11%] -translate-y-1/2 w-1 h-1 rounded-full bg-[#FAFAF7]/40 pointer-events-none" />

          {/* Home Players */}
          {homePlayersList.map((player, idx) => {
            const pos = getPlayerPosition(player, idx, homePlayersList.length, true);
            const isSelected = selectedPlayer?.name === player.name;

            return (
              <button
                key={`home-${player.player_id}-${idx}`}
                type="button"
                onClick={() => setSelectedPlayer(isSelected ? null : player)}
                className="absolute flex flex-col items-center -translate-x-1/2 -translate-y-1/2 cursor-pointer transition-transform hover:scale-110 focus:outline-none z-10"
                style={{ left: `${pos.x}%`, top: `${pos.y}%` }}
                title={`${player.name} (${player.role})`}
              >
                <div
                  className={`flex h-7 w-7 items-center justify-center rounded-full text-[10px] font-bold text-[#FAFAF7] border-2 shadow-sm transition-colors ${
                    isSelected ? 'border-white ring-2 ring-white/50' : 'border-[#FAFAF7]/30'
                  }`}
                  style={{ backgroundColor: homeBrand.primaryColor }}
                >
                  {player.role.slice(0, 2)}
                </div>
                <span className="text-[10px] font-bold text-[#FAFAF7] bg-[#10201C]/80 px-1 rounded mt-0.5 whitespace-nowrap">
                  {player.name.split(' ').pop()}
                </span>
              </button>
            );
          })}

          {/* Away Players */}
          {awayPlayersList.map((player, idx) => {
            const pos = getPlayerPosition(player, idx, awayPlayersList.length, false);
            const isSelected = selectedPlayer?.name === player.name;

            return (
              <button
                key={`away-${player.player_id}-${idx}`}
                type="button"
                onClick={() => setSelectedPlayer(isSelected ? null : player)}
                className="absolute flex flex-col items-center -translate-x-1/2 -translate-y-1/2 cursor-pointer transition-transform hover:scale-110 focus:outline-none z-10"
                style={{ left: `${pos.x}%`, top: `${pos.y}%` }}
                title={`${player.name} (${player.role})`}
              >
                <div
                  className={`flex h-7 w-7 items-center justify-center rounded-full text-[10px] font-bold text-[#FAFAF7] border-2 shadow-sm transition-colors ${
                    isSelected ? 'border-white ring-2 ring-white/50' : 'border-[#FAFAF7]/30'
                  }`}
                  style={{ backgroundColor: awayBrand.primaryColor }}
                >
                  {player.role.slice(0, 2)}
                </div>
                <span className="text-[10px] font-bold text-[#FAFAF7] bg-[#10201C]/80 px-1 rounded mt-0.5 whitespace-nowrap">
                  {player.name.split(' ').pop()}
                </span>
              </button>
            );
          })}

          {/* Selected Player Callout Panel inside Pitch */}
          {selectedPlayer && (
            <div className="absolute bottom-3 left-1/2 -translate-x-1/2 bg-[#10201C]/95 border border-[#FAFAF7]/20 rounded-lg p-3 text-xs text-[#FAFAF7] shadow-lg flex items-center gap-4 z-20">
              <div>
                <div className="font-bold text-sm">{selectedPlayer.name}</div>
                <div className="text-[#FAFAF7]/60 text-[11px]">{selectedPlayer.role}</div>
              </div>
              <div className="h-6 w-px bg-[#FAFAF7]/20" />
              <div className="text-center">
                <span className="text-[#FAFAF7]/60 text-[10px] block">Expected minutes</span>
                <span className="font-bold tabular-nums">{selectedPlayer.expected_minutes} mins</span>
              </div>
              <div className="h-6 w-px bg-[#FAFAF7]/20" />
              <div className="text-center">
                <span className="text-[#FAFAF7]/60 text-[10px] block">Projected score</span>
                <span className="font-bold tabular-nums">{selectedPlayer.projected_fantasy_score.toFixed(1)} pts</span>
              </div>
              <div className="h-6 w-px bg-[#FAFAF7]/20" />
              <div className="text-center">
                <span className="text-[#FAFAF7]/60 text-[10px] block">Goal involvement</span>
                <span className="font-bold tabular-nums">{selectedPlayer.goal_involvement_pct.toFixed(0)}%</span>
              </div>
              <button
                type="button"
                onClick={() => setSelectedPlayer(null)}
                className="text-[#FAFAF7]/50 hover:text-[#FAFAF7] ml-2 text-sm"
              >
                ✕
              </button>
            </div>
          )}
        </div>

        {/* Detailed Player Projection Tables */}
        <div className="mt-6 grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Home Squad Table */}
          <div className="space-y-2">
            <div className="flex items-center gap-2 pb-2 border-b border-[#FAFAF7]/10 text-xs font-bold text-[#FAFAF7]">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: homeBrand.primaryColor }}
              />
              <span>{fixture.home_team_name} key squad projections</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="text-[#FAFAF7]/60 border-b border-[#FAFAF7]/10">
                    <th className="py-2 font-normal">Player</th>
                    <th className="py-2 font-normal">Role</th>
                    <th className="py-2 font-normal text-right">Minutes</th>
                    <th className="py-2 font-normal text-right">Score</th>
                    <th className="py-2 font-normal text-right">GI %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#FAFAF7]/10">
                  {homePlayersList.map((p, idx) => (
                    <tr
                      key={`h-row-${idx}`}
                      onClick={() => setSelectedPlayer(p)}
                      className="hover:bg-[#19312c] cursor-pointer transition-colors"
                    >
                      <td className="py-2 font-bold text-[#FAFAF7]">{p.name}</td>
                      <td className="py-2 text-[#FAFAF7]/70">{p.role}</td>
                      <td className="py-2 text-right tabular-nums text-[#FAFAF7]">
                        {p.expected_minutes}m
                      </td>
                      <td className="py-2 text-right font-bold tabular-nums text-[#FAFAF7]">
                        {p.projected_fantasy_score.toFixed(1)}
                      </td>
                      <td className="py-2 text-right tabular-nums text-[#FAFAF7]/80">
                        {p.goal_involvement_pct.toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Away Squad Table */}
          <div className="space-y-2">
            <div className="flex items-center gap-2 pb-2 border-b border-[#FAFAF7]/10 text-xs font-bold text-[#FAFAF7]">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: awayBrand.primaryColor }}
              />
              <span>{fixture.away_team_name} key squad projections</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="text-[#FAFAF7]/60 border-b border-[#FAFAF7]/10">
                    <th className="py-2 font-normal">Player</th>
                    <th className="py-2 font-normal">Role</th>
                    <th className="py-2 font-normal text-right">Minutes</th>
                    <th className="py-2 font-normal text-right">Score</th>
                    <th className="py-2 font-normal text-right">GI %</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#FAFAF7]/10">
                  {awayPlayersList.map((p, idx) => (
                    <tr
                      key={`a-row-${idx}`}
                      onClick={() => setSelectedPlayer(p)}
                      className="hover:bg-[#19312c] cursor-pointer transition-colors"
                    >
                      <td className="py-2 font-bold text-[#FAFAF7]">{p.name}</td>
                      <td className="py-2 text-[#FAFAF7]/70">{p.role}</td>
                      <td className="py-2 text-right tabular-nums text-[#FAFAF7]">
                        {p.expected_minutes}m
                      </td>
                      <td className="py-2 text-right font-bold tabular-nums text-[#FAFAF7]">
                        {p.projected_fantasy_score.toFixed(1)}
                      </td>
                      <td className="py-2 text-right tabular-nums text-[#FAFAF7]/80">
                        {p.goal_involvement_pct.toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
