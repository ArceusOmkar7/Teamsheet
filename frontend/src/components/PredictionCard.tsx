import React, { useState, useCallback, useId } from 'react';
import type { PredictionResult, PlayerProjection } from '../types';
import { inkOn, pairColours } from '../utils/teamUtils';
import { CircleHelp, TriangleAlert, X } from 'lucide-react';
import { KitStrip, Section, SectionTitle } from './ui';
import { fmtSigned } from '../utils/format';
import { Managers, PersonPhoto } from './Identity';
import { CHALK, Turf } from './Turf';

interface PredictionCardProps {
  prediction: PredictionResult;
}

const playerValue = (value: number | null | undefined, digits = 1, suffix = '') =>
  value == null ? 'Unavailable' : `${value.toFixed(digits)}${suffix}`;

// ── Pitch ─────────────────────────────────────────────────────────────────────

const PitchMarkings = React.memo(() => (
  <svg viewBox="0 0 105 68" className="absolute inset-0 h-full w-full" preserveAspectRatio="none" aria-hidden="true">
    <Turf width={105} height={68} />
    <g fill="none" stroke={CHALK} strokeWidth="1" className="[&>*]:[vector-effect:non-scaling-stroke]">
      <rect x="0.5" y="0.5" width="104" height="67" />
      <line x1="52.5" y1="0.5" x2="52.5" y2="67.5" />
      <circle cx="52.5" cy="34" r="9.15" />
      <rect x="0.5" y="13.84" width="16.5" height="40.32" />
      <rect x="0.5" y="24.84" width="5.5" height="18.32" />
      <rect x="88" y="13.84" width="16.5" height="40.32" />
      <rect x="99" y="24.84" width="5.5" height="18.32" />
    </g>
  </svg>
));
PitchMarkings.displayName = 'PitchMarkings';

// FotMob coordinates are relative to a team's own half. Rotate the away side 180°.
const hasLayout = (players: PlayerProjection[]) => players.length === 11 && players.every((p) =>
  p.pitch_x != null && p.pitch_y != null && p.lineup_position &&
  Number.isFinite(p.pitch_x) && Number.isFinite(p.pitch_y) &&
  p.pitch_x >= 0 && p.pitch_x <= 1 && p.pitch_y >= 0 && p.pitch_y <= 1);
const playerPosition = (player: PlayerProjection) => player.lineup_position ?? player.position ?? player.role;

interface PitchProps {
  homePlayers: PlayerProjection[];
  awayPlayers: PlayerProjection[];
  homeColor: string;
  awayColor: string;
  selected: PlayerProjection | null;
  onSelect: (p: PlayerProjection | null) => void;
}

const Pitch = React.memo<PitchProps>(({ homePlayers, awayPlayers, homeColor, awayColor, selected, onSelect }) => {
  const renderSide = (players: PlayerProjection[], isHome: boolean, color: string) => {
    if (!hasLayout(players)) return <p className="absolute top-1/2 w-2/5 -translate-y-1/2 text-center text-xs text-white" style={{ left: isHome ? '5%' : '55%' }}>Formation layout unavailable</p>;
    return players.map((player, idx) => {
      const x = player.pitch_x! * 50;
      const y = player.pitch_y! * 100;
      const isSelected = selected?.name === player.name;
      const dimmed = selected !== null && !isSelected;
      return (
        <button
          key={`${isHome ? 'h' : 'a'}-${player.player_id}-${idx}`}
          type="button"
          onClick={() => onSelect(isSelected ? null : player)}
          aria-pressed={isSelected}
          aria-label={`${player.name}, ${roleLabel(playerPosition(player))}`}
          className={`group absolute flex -translate-x-1/2 -translate-y-1/2 flex-col items-center transition-opacity duration-200 ${
            dimmed ? 'opacity-30 hover:opacity-80' : 'opacity-100'
          }`}
          style={{ left: `${isHome ? x : 100 - x}%`, top: `${isHome ? y : 100 - y}%` }}
        >
          <span
            className={`flex h-7 w-7 items-center justify-center rounded-full text-[10px] font-semibold ring-2 transition-transform duration-200 ease-out group-hover:scale-110 sm:h-8 sm:w-8 ${
              isSelected ? 'scale-110 ring-ink' : 'ring-paper'
            }`}
            style={{ backgroundColor: color, color: inkOn(color) }}
          >
            <PersonPhoto id={player.player_id} className="h-full w-full" />
          </span>
          <span className="mt-1 text-[9px] font-medium text-white/85 sm:text-[10px]">{player.lineup_position}</span>
          <span className="hidden whitespace-nowrap text-[11px] font-medium text-white sm:block">
            {player.name.split(' ').slice(player.name.includes('van ') ? -2 : -1).join(' ')}
          </span>
        </button>
      );
    });
  };

  return (
    <div className="panel relative aspect-[105/68] w-full select-none overflow-hidden">
      <PitchMarkings />
      {renderSide(homePlayers, true, homeColor)}
      {renderSide(awayPlayers, false, awayColor)}
    </div>
  );
});
Pitch.displayName = 'Pitch';

const ROLE_LABELS: Record<string, string> = {
  GK: 'Goalkeeper', CB: 'Centre-back', FB_WB: 'Full-back', DM: 'Defensive mid', CM: 'Central mid',
  AM_WING: 'Attacking mid / winger', ST_CF: 'Striker',
  RB: 'Right-back', LB: 'Left-back', RWB: 'Right wing-back', LWB: 'Left wing-back',
  AM: 'Attacking mid', RW: 'Right winger', LW: 'Left winger', RM: 'Right mid', LM: 'Left mid', ST: 'Striker',
};
const roleLabel = (r: string) => ROLE_LABELS[r] ?? r.replace(/_/g, ' ');

// ── Squad table ───────────────────────────────────────────────────────────────

interface SquadTableProps {
  teamName: string;
  teamCode: string;
  players: PlayerProjection[];
  selected: PlayerProjection | null;
  onSelect: (p: PlayerProjection | null) => void;
}

function MetricHeading({ label, explanation }: { label: string; explanation: string }) {
  const id = useId();
  const [open, setOpen] = useState(false);
  return (
    <span className="relative inline-flex" onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)}>
      <button type="button" aria-label={`How ${label} is calculated`} aria-describedby={open ? id : undefined}
        onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onClick={() => setOpen(true)}
        onKeyDown={(event) => { if (event.key === 'Escape') setOpen(false); }}
        className="inline-flex items-center gap-1 py-1 underline decoration-dotted underline-offset-4 hover:text-ink focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-lime">
        {label}<CircleHelp aria-hidden="true" className="h-3 w-3" strokeWidth={1.75} />
      </button>
      {open ? (
        <span id={id} role="tooltip" className="absolute right-0 top-full z-50 w-56 max-w-[55vw] pt-2 text-left text-sm font-normal normal-case leading-relaxed tracking-normal text-ink-2 sm:w-72">
          <span className="block rounded-lg border border-line bg-paper p-3 shadow-lg">{explanation}</span>
        </span>
      ) : null}
    </span>
  );
}

const SquadTable = React.memo<SquadTableProps>(({ teamName, teamCode, players, selected, onSelect }) => (
  <div className="min-w-0">
    <h3 className="mb-3 flex items-center gap-2 text-sm font-medium text-ink">
      <KitStrip club={teamCode} />
      {teamName}
    </h3>
    {players.length === 0 ? (
      <p className="border-t border-line py-4 text-sm text-ink-3">No player projections returned for this side.</p>
    ) : (
      <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-line text-left">
            <th className="label py-2 font-medium">Player</th>
            <th className="label py-2 font-medium">Role</th>
            <th scope="col" className="label py-2 text-right font-medium">
              <MetricHeading label="Mins" explanation="Expected minutes including the chance of not playing. FotMob lineup history estimates the chances of starting and coming off the bench, combined with minutes expected in each case." />
            </th>
            <th scope="col" className="label py-2 text-right font-medium">
              <MetricHeading label="Impact" explanation="Expected contribution including the chance of not playing. A prediction from linked Understat history is multiplied by the FotMob appearance probability. The custom index is minutes/90 + 4×goals + 3×assists + 0.2×shots + 0.5×key passes; it is not FPL points. Unavailable means recent linked history is missing." />
            </th>
            <th scope="col" className="label py-2 text-right font-medium">
              <MetricHeading label="Goal inv." explanation="Chance of scoring or assisting at least once, including the chance of not playing. The appearance-conditional estimate from linked Understat history is multiplied by FotMob appearance probability. Unavailable means recent linked history is missing." />
            </th>
          </tr>
        </thead>
        <tbody>
          {players.map((p, idx) => {
            const isSelected = selected?.name === p.name;
            const dimmed = selected !== null && !isSelected;
            return (
              <tr
                key={`row-${p.player_id}-${idx}`}
                onClick={() => onSelect(isSelected ? null : p)}
                className={`cursor-pointer border-b border-line/70 transition-[opacity,background-color] duration-200 hover:bg-wash ${
                  isSelected ? 'bg-wash' : ''
                } ${dimmed ? 'opacity-45' : ''}`}
              >
                <td className="py-2.5 pr-2">
                  <button
                    type="button"
                    className={`inline-flex items-center gap-2 text-left ${isSelected ? 'font-medium text-ink' : 'text-ink'}`}
                    onClick={(e) => {
                      e.stopPropagation();
                      onSelect(isSelected ? null : p);
                    }}
                  >
                    <PersonPhoto id={p.player_id} className="h-7 w-7" />{p.name}
                  </button>
                  {p.history_as_of ? <div className="mt-1 text-xs text-ink-3">History through {p.history_as_of}</div> : null}
                  {p.starting_probability_pct != null ? <div className="mt-1 text-xs text-ink-3">Starts {playerValue(p.starting_probability_pct, 0, '%')} · Appears {playerValue(p.appearance_probability_pct, 0, '%')}</div> : null}
                </td>
                <td className="py-2.5 text-ink-3" title={p.position_as_of ? `Position recorded ${p.position_as_of}` : undefined}>{roleLabel(playerPosition(p))}</td>
                <td className="num py-2.5 text-right text-ink-2">{p.expected_minutes}</td>
                <td className="num py-2.5 text-right font-medium text-ink">{playerValue(p.projected_impact_score ?? p.projected_fantasy_score)}</td>
                <td className="num py-2.5 text-right text-ink-2">{playerValue(p.goal_involvement_pct, 0, '%')}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      </div>
    )}
  </div>
));
SquadTable.displayName = 'SquadTable';

// ── Proof rows ────────────────────────────────────────────────────────────────

const ProofRow: React.FC<{ label: string; note?: string; children: React.ReactNode }> = ({ label, note, children }) => (
  <div className="border-b border-line py-4 first:pt-0 last:border-b-0">
    <div className="flex items-baseline justify-between gap-4">
      <dt className="text-sm text-ink-2">{label}</dt>
      <dd className="num text-right text-[15px] font-medium text-ink">{children}</dd>
    </div>
    {note ? <p className="mt-1 text-xs text-ink-3">{note}</p> : null}
  </div>
);

/** Form on a fixed 0–15 points scale, home growing left from the centre, away growing right. */
const FormBars: React.FC<{ home: number; away: number; homeColor: string; awayColor: string }> = ({
  home,
  away,
  homeColor,
  awayColor,
}) => (
  <div className="mt-2.5 grid grid-cols-2 gap-[3px]" aria-hidden="true">
    <div className="flex h-1.5 justify-end overflow-hidden rounded-l-full bg-wash">
      <div className="h-full rounded-l-full" style={{ width: `${(Math.min(15, home) / 15) * 100}%`, backgroundColor: homeColor }} />
    </div>
    <div className="flex h-1.5 overflow-hidden rounded-r-full bg-wash">
      <div className="h-full rounded-r-full" style={{ width: `${(Math.min(15, away) / 15) * 100}%`, backgroundColor: awayColor }} />
    </div>
  </div>
);

// ── Card ──────────────────────────────────────────────────────────────────────

export const PredictionCard: React.FC<PredictionCardProps> = ({ prediction }) => {
  const { fixture, tactical_context: tc, probabilities: pr, market_comparison, players } = prediction;
  const { first: homeColor, second: awayColor } = pairColours(
    fixture.home_team_code || fixture.home_team_name,
    fixture.away_team_code || fixture.away_team_name,
  );

  const [selected, setSelected] = useState<PlayerProjection | null>(null);
  const handleSelect = useCallback((p: PlayerProjection | null) => setSelected(p), []);

  const homeName = fixture.home_team_name;
  const awayName = fixture.away_team_name;

  const outcomes = [
    { key: 'home', label: `${homeName} win`, pct: pr.home_win_pct, odds: pr.fair_odds.home, color: homeColor, club: fixture.home_team_code },
    { key: 'draw', label: 'Draw', pct: pr.draw_pct, odds: pr.fair_odds.draw, color: '#D3D3CF', club: undefined },
    { key: 'away', label: `${awayName} win`, pct: pr.away_win_pct, odds: pr.fair_odds.away, color: awayColor, club: fixture.away_team_code },
  ] as const;
  const likeliest = outcomes.reduce((a, b) => (b.pct > a.pct ? b : a));

  const verdict =
    likeliest.key === 'home' ? `${homeName} to win` : likeliest.key === 'away' ? `${awayName} to win` : 'A draw is the likeliest result';

  const gd = pr.expected_goal_diff;
  const eloLeader = tc.elo_diff >= 0 ? homeName : awayName;
  const ratingGap = pr.match_model === 'odds_elo_score_matrix' && typeof tc.odds_elo_diff === 'number' ? tc.odds_elo_diff : null;

  const market = market_comparison?.market_odds;
  const edges = market_comparison?.edges ?? {};
  const hasMarket = !!market && typeof market.home === 'number';

  const homePlayers = players?.home_players ?? [];
  const awayPlayers = players?.away_players ?? [];
  const hasPlayerProjections = homePlayers.length > 0 || awayPlayers.length > 0;
  const selectedSide = selected ? (homePlayers.some((p) => p.name === selected.name) ? homeName : awayName) : null;

  return (
    <div>
      {prediction.relegation_warning ? (
        <p className="mb-8 flex items-start gap-2.5 text-sm text-warn">
          <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" strokeWidth={1.75} />
          {prediction.relegation_warning}
        </p>
      ) : null}

      <div className="mb-8"><Managers home={fixture.home_team_code} away={fixture.away_team_code} date={fixture.date} /></div>
      {/* Claim | proof */}
      <div className="grid grid-cols-1 gap-12 pb-12 lg:grid-cols-12 lg:gap-16">
        <div className="lg:col-span-7">
          <h1 className="text-[2.5rem] font-semibold leading-[1.05] tracking-display text-ink sm:text-[3.5rem]">
            {verdict}
          </h1>
          <p className="mt-4 text-[17px] text-ink-2">
            <span className="num font-medium text-ink">{likeliest.pct.toFixed(1)}%</span> chance, by the model's estimate.
          </p>
          <p className="mt-1 text-sm text-ink-3">
            {fixture.horizon === 'confirmed_lineup'
              ? 'One-hour horizon. Same forecast as 24 hours out: the match model uses only ratings, and confirmed line-ups are not supplied.'
              : '24-hour model horizon. Player selection uses earlier FotMob lineups; this is not a confirmed XI.'}
          </p>

          <div className="mt-10 grid grid-cols-3 gap-4 sm:gap-8">
            {outcomes.map((o) => (
              <div key={o.key} className="min-w-0">
                <div className="flex min-w-0 items-center gap-2 text-sm text-ink-3">
                  {o.club ? <KitStrip club={o.club} /> : <span className="h-3.5 w-2.5 shrink-0 rounded-[3px] bg-line-strong" />}
                  <span className="truncate">{o.label}</span>
                </div>
                <div className="mt-2 flex items-center gap-2">
                  <span className="num text-[2rem] font-semibold leading-none tracking-heading text-ink sm:text-[2.75rem]">
                    {o.pct.toFixed(1)}
                    <span className="text-[0.55em] font-medium text-ink-3">%</span>
                  </span>
                  {o.key === likeliest.key ? (
                    <span className="h-3 w-3 shrink-0 rounded-full border-2 border-lime" title="Likeliest outcome" />
                  ) : null}
                </div>
                <div className="num mt-1.5 text-xs text-ink-3">Fair odds {o.odds.toFixed(2)}</div>
              </div>
            ))}
          </div>

          {/* The 1X2 strip always fills exactly 100% */}
          <div
            className="mt-6 flex h-2.5 w-full gap-[3px]"
            role="img"
            aria-label={`Home win ${pr.home_win_pct.toFixed(1)}%, draw ${pr.draw_pct.toFixed(1)}%, away win ${pr.away_win_pct.toFixed(1)}%`}
          >
            {outcomes.map((o) => (
              <div
                key={o.key}
                className="h-full rounded-full transition-[flex-grow] duration-700 ease-out"
                style={{ flexGrow: o.pct, flexBasis: 0, backgroundColor: o.color }}
              />
            ))}
          </div>
        </div>

        <div className="lg:col-span-5">
          <h2 className="mb-5 text-base font-medium text-ink">Why the model leans this way</h2>
          <dl>
            {ratingGap !== null ? (
              <ProofRow
                label="Rating gap"
                note="Elo built from the pre-match odds of each club's past games, never this game's. The model's only input."
              >
                {Math.abs(ratingGap) < 0.5 ? 'Level' : `${ratingGap > 0 ? homeName : awayName} +${Math.abs(ratingGap).toFixed(0)}`}
              </ProofRow>
            ) : (
              <ProofRow label="Elo rating" note={`${eloLeader} rated ${Math.abs(tc.elo_diff).toFixed(0)} points higher`}>
                {tc.home_elo.toFixed(0)} <span className="font-normal text-ink-4">v</span> {tc.away_elo.toFixed(0)}
              </ProofRow>
            )}
            <div className="border-b border-line py-4">
              <div className="flex items-baseline justify-between gap-4">
                <dt className="text-sm text-ink-2">Points from last five</dt>
                <dd className="num text-[15px] font-medium text-ink">
                  {tc.home_form_points.toFixed(0)} <span className="font-normal text-ink-4">v</span> {tc.away_form_points.toFixed(0)}
                </dd>
              </div>
              <FormBars home={tc.home_form_points} away={tc.away_form_points} homeColor={homeColor} awayColor={awayColor} />
              <p className="mt-1.5 text-xs text-ink-3">Out of a possible 15{ratingGap !== null ? '. Context only, not a model input' : ''}</p>
            </div>
            <ProofRow label="Expected goal difference">
              {gd === 0 ? 'Level' : `${gd > 0 ? homeName : awayName} +${Math.abs(gd).toFixed(2)}`}
            </ProofRow>
            <ProofRow label="Over 2.5 goals" note={`Under 2.5: ${pr.under_2_5_pct.toFixed(1)}%`}>
              {pr.over_2_5_pct.toFixed(1)}%
            </ProofRow>
          </dl>
        </div>
      </div>

      {/* Prices */}
      <Section>
        <SectionTitle title="Prices">
          {hasMarket
            ? "Compare the model's fair odds with the bookmaker's prices. A positive edge means the model gives the outcome a higher chance than the price implies."
            : 'Model fair odds. No bookmaker prices are available for this fixture.'}
        </SectionTitle>
        <div className="overflow-x-auto">
          <table className={`w-full text-sm ${hasMarket ? 'min-w-[520px]' : ''}`}>
            <thead>
              <tr className="border-b border-line text-left">
                <th className="label py-2.5 font-medium">Outcome</th>
                <th className="label py-2.5 text-right font-medium">Probability</th>
                <th className="label py-2.5 text-right font-medium">Fair odds</th>
                {hasMarket ? <th className="label py-2.5 text-right font-medium">Bookmaker</th> : null}
                {hasMarket ? <th className="label py-2.5 text-right font-medium">Edge</th> : null}
              </tr>
            </thead>
            <tbody>
              {outcomes.map((o) => {
                const edge = edges[`${o.key}_edge_pct`];
                return (
                  <tr key={o.key} className="border-b border-line/70">
                    <td className="py-3.5">
                      <span className="flex items-center gap-2.5 text-ink">
                        {o.club ? <KitStrip club={o.club} /> : <span className="h-3.5 w-2.5 rounded-[3px] bg-line-strong" />}
                        {o.label}
                      </span>
                    </td>
                    <td className="num py-3.5 text-right font-medium text-ink">{o.pct.toFixed(1)}%</td>
                    <td className="num py-3.5 text-right text-ink-2">{o.odds.toFixed(2)}</td>
                    {hasMarket ? (
                      <td className="num py-3.5 text-right text-ink-2">{market![o.key]?.toFixed(2) ?? '—'}</td>
                    ) : null}
                    {hasMarket ? (
                      <td className={`num py-3.5 text-right font-medium ${typeof edge === 'number' && edge > 0 ? 'text-pos' : 'text-ink-3'}`}>
                        {typeof edge === 'number' ? `${fmtSigned(edge, 1)}%` : '—'}
                      </td>
                    ) : null}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Section>

      {/* Players */}
      <Section className="pb-4">
        <SectionTitle title="Player impact">
          {hasPlayerProjections
            ? "Starting probabilities select eleven players within compatible positions in a recent FotMob formation. The shape is based on past lineups; it is not a confirmed or independently predicted formation."
            : 'Player projections unavailable'}
        </SectionTitle>

        <p className="mb-3 text-sm text-ink-2">
          Players forecast for {fixture.date.slice(0, 10)}.
          {Object.values(prediction.player_eligibility ?? {}).some((context) => context.historical)
            ? ' Historical squad information applies here, rather than today’s roster.' : null}
        </p>

        {Object.keys(prediction.player_eligibility ?? {}).length > 0 ? (
          <details className="mb-6 border-y border-line py-3">
            <summary className="cursor-pointer text-sm font-medium text-ink">Squad and availability checks</summary>
            <div className="mt-4 grid gap-5 sm:grid-cols-2">
              {Object.entries(prediction.player_eligibility ?? {}).map(([side, context]) => (
                <div key={side}>
                  <h3 className="mb-2 text-sm font-medium text-ink">{side === 'home' ? fixture.home_team_name : fixture.away_team_name}</h3>
                  {context.roster_as_of ? <p className="mb-2 text-xs text-ink-2">Squad checked <time dateTime={context.roster_as_of}>{new Date(context.roster_as_of).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })}</time></p> : null}
                  {context.excluded?.length ? (
                    <ul className="space-y-1 text-sm text-ink-2">
                      {context.excluded.map((person) => <li key={`${person.person_id}-${person.reason}`}>{person.name}: {person.reason}</li>)}
                    </ul>
                  ) : <p className="text-sm text-ink-2">No recorded exclusions in the available evidence.</p>}
                  {context.notes?.map((note) => <p key={note} className="mt-2 text-xs text-ink-2">{note}</p>)}
                </div>
              ))}
            </div>
          </details>
        ) : null}

        {prediction.player_projection_note && hasPlayerProjections ? (
          <p className="mb-6 max-w-prose text-sm text-ink-2">{prediction.player_projection_note}</p>
        ) : null}

        {prediction.player_projection_warning || !hasPlayerProjections ? (
          <div role="status" className="mb-6 max-w-prose text-sm text-ink-2">
            <p>{prediction.player_projection_warning || 'No player projections were returned for this fixture.'}</p>
          </div>
        ) : null}

        {hasPlayerProjections ? (
          <>
        <div className="mb-4 grid gap-4 sm:grid-cols-2">
          {(['home', 'away'] as const).map((side) => {
            const layout = prediction.player_eligibility?.[side]?.layout;
            return <div key={side}>
              <h3 className="text-sm font-medium text-ink">{side === 'home' ? homeName : awayName}{layout?.formation ? ` · ${layout.formation}` : ''}</h3>
              <p className="mt-1 text-xs text-ink-3">{layout?.status === 'positioned'
                ? `Layout based on the formation recorded ${layout.source_date}. Positions use prior lineups and verified squad listings.`
                : layout?.note ?? 'No sourced formation layout in this forecast. Refresh predictions to load position evidence.'}</p>
            </div>;
          })}
        </div>
        {hasLayout(homePlayers) || hasLayout(awayPlayers) ? <Pitch
          homePlayers={homePlayers}
          awayPlayers={awayPlayers}
          homeColor={homeColor}
          awayColor={awayColor}
          selected={selected}
          onSelect={handleSelect}
        /> : null}

        {/* Selected player expands in place */}
        <div
          className={`grid transition-[grid-template-rows,opacity] duration-300 ease-out ${
            selected ? 'grid-rows-[1fr] opacity-100' : 'grid-rows-[0fr] opacity-0'
          }`}
          aria-live="polite"
        >
          <div className="overflow-hidden">
            {selected ? (
              <div className="mt-4 flex flex-wrap items-center gap-x-10 gap-y-3 rounded-xl border border-line bg-paper px-5 py-4">
                <PersonPhoto id={selected.player_id} className="h-14 w-14" />
                <div className="min-w-[160px]">
                  <div className="font-medium text-ink">{selected.name}</div>
                  <div className="text-sm text-ink-3">
                    {roleLabel(playerPosition(selected))} · {selectedSide}
                  </div>
                </div>
                {[
                  ['Starting chance', playerValue(selected.starting_probability_pct, 0, '%')],
                  ['Appearance chance', playerValue(selected.appearance_probability_pct, 0, '%')],
                  ['Expected minutes', `${selected.expected_minutes}`],
                  ['Contribution index', playerValue(selected.projected_impact_score ?? selected.projected_fantasy_score)],
                  ['Goal involvement', playerValue(selected.goal_involvement_pct, 0, '%')],
                ].map(([k, v]) => (
                  <div key={k}>
                    <div className="text-xs text-ink-3">{k}</div>
                    <div className="num text-lg font-medium text-ink">{v}</div>
                  </div>
                ))}
                <button
                  type="button"
                  onClick={() => handleSelect(null)}
                  aria-label="Clear selected player"
                  className="ml-auto rounded-md p-1.5 text-ink-3 transition-colors hover:bg-wash hover:text-ink"
                >
                  <X className="h-4 w-4" strokeWidth={1.75} />
                </button>
              </div>
            ) : null}
          </div>
        </div>

        <div className="mt-10 grid grid-cols-1 gap-10 lg:grid-cols-2">
          <SquadTable teamName={homeName} teamCode={fixture.home_team_code} players={homePlayers} selected={selected} onSelect={handleSelect} />
          <SquadTable teamName={awayName} teamCode={fixture.away_team_code} players={awayPlayers} selected={selected} onSelect={handleSelect} />
        </div>
          </>
        ) : null}
      </Section>
    </div>
  );
};
