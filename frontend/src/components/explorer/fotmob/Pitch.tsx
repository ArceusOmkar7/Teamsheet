/** Pitch drawings and shot maps. FotMob shot coordinates are metres on a 105 x 68 pitch, every shot attacking x = 105.
 * The half pitch is drawn vertically with the goal at the top (pitch y runs left to right); the full pitch is
 * horizontal with the home side attacking right in every match drawing (shot map and line-ups alike). */
import React from 'react';
import type { Shot } from './types';
import { SITUATION_LABELS, SHOT_TYPE_LABELS, minuteLabel } from './types';
import { CHALK, Turf } from '../../Turf';

const LINE = '#DCDCD8';
const M = 2; // margin around the drawing, in metres
const GOAL_HALF = 3.66; // half of the 7.32 m goal mouth
const GOAL_H = 2.44;

type Pt = (x: number, y: number) => [number, number];

/** Markings in pitch metres, transformed by pt (so one drawing serves both orientations). */
function Markings({ pt, full }: { pt: Pt; full: boolean }) {
  const line = (pts: [number, number][]) => pts.map(([x, y]) => pt(x, y).join(',')).join(' ');
  const box = (depth: number, half: number, end: number) => {
    const s = end === 105 ? -1 : 1;
    return line([[end, 34 - half], [end + s * depth, 34 - half], [end + s * depth, 34 + half], [end, 34 + half]]);
  };
  const ends = full ? [0, 105] : [105];
  const [cx, cy] = pt(52.5, 34);
  const arc = (end: number) => {
    // Penalty arc: radius 9.15 m around the spot (11 m out), drawn where it leaves the 16.5 m box.
    const dy = Math.sqrt(9.15 ** 2 - (16.5 - 11) ** 2);
    const edge = end === 105 ? 105 - 16.5 : 16.5;
    const [ax, ay] = pt(edge, 34 - dy);
    const [bx, by] = pt(edge, 34 + dy);
    return `M ${ax} ${ay} A 9.15 9.15 0 0 ${end === 105 ? 0 : 1} ${bx} ${by}`;
  };
  return (
    <g fill="none" stroke={CHALK} strokeWidth={0.25}>
      <polygon points={line([[full ? 0 : 52.5, 0], [105, 0], [105, 68], [full ? 0 : 52.5, 68]])} />
      {full ? <><polyline points={line([[52.5, 0], [52.5, 68]])} /><circle cx={cx} cy={cy} r={9.15} /></> : <path d={`M ${pt(52.5, 34 - 9.15).join(' ')} A 9.15 9.15 0 0 1 ${pt(52.5, 34 + 9.15).join(' ')}`} />}
      {ends.map((end) => (
        <g key={end}>
          <polyline points={box(16.5, 20.16, end)} />
          <polyline points={box(5.5, 9.16, end)} />
          <path d={arc(end)} />
          <circle cx={pt(end === 105 ? 94 : 11, 34)[0]} cy={pt(end === 105 ? 94 : 11, 34)[1]} r={0.3} fill={CHALK} />
          <Net pt={pt} end={end} />
          <polyline points={box(-1.2, GOAL_HALF, end)} strokeWidth={0.4} />
          {[0, 68].map((y) => {
            const [ax, ay] = pt(end, y === 0 ? 1 : 67);
            const [bx, by] = pt(end === 105 ? 104 : 1, y);
            return <path key={y} d={`M ${ax} ${ay} A 1 1 0 0 ${(end === 105) === (y === 0) ? 1 : 0} ${bx} ${by}`} />;
          })}
        </g>
      ))}
    </g>
  );
}

/** Goal net behind the line, as a fine mesh. */
function Net({ pt, end }: { pt: Pt; end: number }) {
  const out = end === 105 ? 1.2 : -1.2;
  const seg = (a: [number, number], b: [number, number]) => `M ${pt(...a).join(' ')} L ${pt(...b).join(' ')}`;
  const across = [1, 2, 3, 4, 5, 6, 7, 8, 9].map((i) => 34 - GOAL_HALF + (i * 2 * GOAL_HALF) / 10);
  return (
    <path strokeWidth={0.08} opacity={0.75} d={[
      ...across.map((y) => seg([end, y], [end + out, y])),
      ...[1 / 3, 2 / 3].map((k) => seg([end + out * k, 34 - GOAL_HALF], [end + out * k, 34 + GOAL_HALF])),
    ].join(' ')} />
  );
}

// Shots from a team's own half are drawn on the halfway line (callers say so in the source line).
export const halfPt: Pt = (x, y) => [y + M, 105 - Math.max(x, 52.5) + M];
export const fullPt: Pt = (x, y) => [x + M, y + M];

export function Pitch({ full = false, children, label, className = '' }: { full?: boolean; children?: React.ReactNode; label: string; className?: string }) {
  const w = (full ? 105 : 68) + 2 * M;
  const h = (full ? 68 : 52.5) + 2 * M;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} role="img" aria-label={label} className={`panel block h-auto w-full overflow-hidden ${className}`}>
      <Turf width={w} height={h} along={full ? 'x' : 'y'} offset={M} />
      <Markings pt={full ? fullPt : halfPt} full={full} />
      {children}
    </svg>
  );
}

export const shotRadius = (xg: number | null) => 0.45 + 1.5 * Math.sqrt(Math.max(0, xg ?? 0));

/** Straight top-down projection from the selected shot to its recorded goal-line crossing. */
function ShotTrajectory({ shot, pt, colour, flip }: { shot: Shot; pt: Pt; colour: string; flip: boolean }) {
  if (shot.goalCrossedY == null) return null;
  const [x1, y1] = pt(flip ? 105 - shot.x : shot.x, flip ? 68 - shot.y : shot.y);
  const [x2, y2] = pt(flip ? 0 : 105, flip ? 68 - shot.goalCrossedY : shot.goalCrossedY);
  return (
    <g aria-hidden="true">
      <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#FFFFFF" strokeWidth={0.35}
        strokeDasharray="1 0.7" strokeLinecap="round" opacity={0.9} />
      <circle cx={x2} cy={y2} r={0.55} fill="#FFFFFF" stroke={colour} strokeWidth={0.28} />
      <circle cx={x2} cy={y2} r={0.16} fill={colour} />
    </g>
  );
}

/** Shots as discs sized by xG: a goal is filled, anything else is a ring. Selecting one recedes the rest. */
export function ShotLayer({ shots, pt, colour, mirror, selected, onSelect }: {
  shots: Shot[]; pt: Pt; colour: (s: Shot) => string; mirror?: (s: Shot) => boolean;
  selected: number | null; onSelect: (i: number | null) => void;
}) {
  // Goals are drawn last so a miss never hides one.
  const order = shots.map((_, i) => i).sort((a, b) => Number(shots[a].outcome === 'Goal') - Number(shots[b].outcome === 'Goal'));
  const activeShot = selected == null ? null : shots[selected];
  return (
    <g>
      {activeShot ? <ShotTrajectory shot={activeShot} pt={pt} colour={colour(activeShot)} flip={mirror?.(activeShot) ?? false} /> : null}
      {order.map((i) => {
        const s = shots[i];
        const flip = mirror?.(s) ?? false;
        const [cx, cy] = pt(flip ? 105 - s.x : s.x, flip ? 68 - s.y : s.y);
        const c = colour(s);
        const goal = s.outcome === 'Goal';
        const active = selected === i;
        return (
          <circle key={i} cx={cx} cy={cy} r={shotRadius(s.expectedGoals)} tabIndex={0}
            role="button" aria-label={`${s.playerName ?? 'Unknown player'}, ${minuteLabel(s.min, s.minAdded)}, ${s.outcome}, xG ${(s.expectedGoals ?? 0).toFixed(2)}`}
            fill={goal ? c : '#FFFFFF'} fillOpacity={goal ? 1 : s.outcome === 'Blocked' ? 0.4 : 0.72} stroke={active ? '#0C0D0E' : goal ? '#FFFFFF' : c}
            strokeWidth={active ? 0.6 : goal ? 0.3 : 0.4} strokeDasharray={s.outcome === 'Blocked' ? '0.6 0.4' : undefined}
            opacity={selected == null || active ? 1 : 0.28}
            className="cursor-pointer outline-none transition-opacity duration-200"
            onClick={() => onSelect(active ? null : i)} onFocus={() => onSelect(i)}
            onKeyDown={(e) => { if (e.key === 'Escape') onSelect(null); }} />
        );
      })}
    </g>
  );
}

const CELL = 3; // density grid, metres

/** Many shots at once: a 3 m grid on the attacking half, darker where more shots were taken, with goals as dots. */
export function DensityLayer({ shots }: { shots: Shot[] }) {
  const cells = new Map<string, { x: number; y: number; n: number }>();
  for (const s of shots) {
    const cx = Math.floor((Math.max(s.x, 52.5) - 52.5) / CELL);
    const cy = Math.floor(s.y / CELL);
    const key = `${cx},${cy}`;
    const cell = cells.get(key) ?? { x: cx, y: cy, n: 0 };
    cell.n += 1;
    cells.set(key, cell);
  }
  const max = Math.max(1, ...[...cells.values()].map((c) => c.n));
  return (
    <g aria-hidden="true">
      {[...cells.values()].map((c) => {
        const [px, py] = halfPt(52.5 + (c.x + 1) * CELL, c.y * CELL);
        return <rect key={`${c.x},${c.y}`} x={px} y={py} width={CELL} height={CELL} fill="#0C0D0E" opacity={0.06 + 0.84 * Math.sqrt(c.n / max)} />;
      })}
      {shots.filter((s) => s.outcome === 'Goal').map((s, i) => {
        const [px, py] = halfPt(s.x, s.y);
        return <circle key={i} cx={px} cy={py} r={0.34} fill="#FFFFFF" stroke="#0C0D0E" strokeWidth={0.12} />;
      })}
    </g>
  );
}

/** Where a shot crossed the goal line, seen from the shooter: the 7.32 x 2.44 m frame plus a margin. */
export function GoalMouth({ shot, colour }: { shot: Shot; colour: string }) {
  if (shot.goalCrossedY == null || shot.goalCrossedZ == null) return null;
  const left = 34 - GOAL_HALF - 2;
  const w = 2 * GOAL_HALF + 4;
  const h = GOAL_H + 1.6;
  const x = shot.goalCrossedY - left;
  const y = h - 0.4 - shot.goalCrossedZ;
  const inView = x >= 0 && x <= w && y >= 0;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="block h-auto w-full max-w-[260px]" role="img"
      aria-label={inView ? 'Where the shot crossed the goal line' : 'The shot went well wide or high of the goal'}>
      <line x1={0} y1={h - 0.4} x2={w} y2={h - 0.4} stroke={LINE} strokeWidth={0.06} />
      <polyline points={`2,${h - 0.4} 2,${h - 0.4 - GOAL_H} ${w - 2},${h - 0.4 - GOAL_H} ${w - 2},${h - 0.4}`} fill="none" stroke="#A2A5A8" strokeWidth={0.12} />
      {inView ? <circle cx={x} cy={Math.max(0.2, y)} r={0.22} fill={shot.outcome === 'Goal' ? colour : '#FFFFFF'} stroke={colour} strokeWidth={0.08} /> : null}
    </svg>
  );
}

/** The selected shot's facts, in proof rows. */
export function ShotDetail({ shot, colour, team, onOpenPlayer, onOpenMatch }: {
  shot: Shot; colour: string; team?: string; onOpenPlayer?: (id: number) => void; onOpenMatch?: (id: number) => void;
}) {
  const distance = Math.hypot(105 - shot.x, 34 - shot.y);
  const rows: [string, React.ReactNode][] = [
    ['Minute', minuteLabel(shot.min, shot.minAdded)],
    ['Outcome', shot.outcome === 'Missed' ? 'Off target' : shot.outcome],
    ['Expected goals', (shot.expectedGoals ?? 0).toFixed(2)],
    ['xG on target', shot.expectedGoalsOnTarget != null ? shot.expectedGoalsOnTarget.toFixed(2) : '–'],
    ['Situation', SITUATION_LABELS[shot.situation] ?? shot.situation],
    ['Body part', SHOT_TYPE_LABELS[shot.shotType] ?? shot.shotType],
    ['Distance to goal centre', `${distance.toFixed(1)} m`],
  ];
  return (
    <div className="unfold rounded-xl bg-paper p-4 ring-1 ring-line">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-medium text-ink">{shot.playerName ?? 'Unknown player'}</p>
          {team ? <p className="text-xs text-ink-3">{team}</p> : null}
        </div>
        <span className="h-3 w-3 shrink-0 rounded-full" style={{ backgroundColor: colour }} aria-hidden="true" />
      </div>
      <dl className="mt-3 divide-y divide-line border-t border-line">
        {rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2 text-sm"><dt className="text-ink-3">{k}</dt><dd className="num font-medium text-ink">{v}</dd></div>)}
      </dl>
      {shot.goalCrossedY != null ? <p className="mt-3 text-xs leading-relaxed text-ink-3">The dashed line is a straight top-down projection to the recorded goal-line crossing. The goal view shows its height.</p> : null}
      {shot.goalCrossedY != null ? <div className="mt-3"><p className="mb-1.5 text-xs text-ink-3">Where it crossed the goal line</p><GoalMouth shot={shot} colour={colour} /></div> : null}
      <div className="mt-3 flex flex-wrap gap-2">
        {onOpenPlayer && shot.playerId ? <button type="button" className="btn-secondary py-1.5 text-xs" onClick={() => onOpenPlayer(shot.playerId!)}>Player profile</button> : null}
        {onOpenMatch ? <button type="button" className="btn-secondary py-1.5 text-xs" onClick={() => onOpenMatch(shot.match_id)}>Open the match</button> : null}
      </div>
    </div>
  );
}

export function ShotLegend({ colour }: { colour: string }) {
  return (
    <span className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-ink-2">
      <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: colour }} />Goal</span>
      <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full border-[1.5px] bg-white" style={{ borderColor: colour }} />No goal</span>
      <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full border-[1.5px] border-dashed bg-white" style={{ borderColor: colour }} />Blocked</span>
      <span className="inline-flex items-center gap-1.5 text-ink-3"><span className="h-1.5 w-1.5 rounded-full bg-ink-4" /><span className="h-3 w-3 rounded-full bg-ink-4" />Bigger disc, higher xG</span>
    </span>
  );
}
