import React, { useState } from 'react';
import type { FreezeFrameItem } from '../types';
import { CHALK, Turf } from './Turf';

interface FreezeFramePitchProps {
  events: FreezeFrameItem[];
}

// The drawing frames the action: from just behind the deepest player to the goal
// line, at the 750×500 drawing's aspect, so crowded boxes stay readable.
const VW = 750;
const VH = 500;
function frameFor(ev: FreezeFrameItem) {
  // At least the penalty area plus a margin, widened for long-range shots.
  const xMin = Math.max(52.5, Math.min(83, ev.shooter.x - 8));
  const wM = 105 - xMin;
  const hM = Math.min(68, wM / (VW / VH));
  const yMid = (ev.shooter.y + 34) / 2;
  const yMin = Math.max(0, Math.min(68 - hM, yMid - hM / 2));
  const scale = VW / wM; // px per metre
  return {
    scale,
    x: (m: number) => (m - xMin) * scale + 25,
    y: (m: number) => (m - yMin) * scale + 20,
  };
}
const GENERIC = /^(teammate|defender|goalkeeper|player)$/i;
const surname = (n: string) => (GENERIC.test(n.trim()) ? '' : n.split(' ').pop() ?? '');

const C = {
  line: CHALK,
  shooter: '#0C0D0E',
  team: '#666A6E',
  def: '#B42318',
  gk: '#9A5B00',
  cone: '#A3C43A',
};

export const FreezeFramePitch: React.FC<FreezeFramePitchProps> = ({ events }) => {
  const [selectedEventId, setSelectedEventId] = useState<string>(events[0]?.id || '');
  const [radiusM, setRadiusM] = useState<number>(3.5);

  const ev = events.find((e) => e.id === selectedEventId) || events[0];
  if (!ev) {
    return <p className="py-10 text-sm text-ink-3">No freeze frames are available.</p>;
  }

  const f = frameFor(ev);
  // StatsBomb outcome codes appear in the title, e.g. "(Off T)".
  const code = /\(([^)]+)\)/.exec(ev.title)?.[1] ?? '';
  const outcome = ({ 'Off T': 'off target', Saved: 'saved', Goal: 'goal', Blocked: 'blocked', Post: 'hit the post', Wayward: 'wayward' } as Record<string, string>)[code] ?? code.toLowerCase();
  const toSvgX = f.x;
  const toSvgY = f.y;
  const SCALE = f.scale;
  const sx = toSvgX(ev.shooter.x);
  const sy = toSvgY(ev.shooter.y);
  const distTo = (p: { x: number; y: number }) => Math.hypot(p.x - ev.shooter.x, p.y - ev.shooter.y);
  const pressing = ev.defenders
    .map((d) => ({ name: surname(d.name), dist: distTo(d) }))
    .filter((d) => d.dist <= radiusM)
    .sort((a, b) => a.dist - b.dist);
  const inRadius = pressing.length;

  const stats: [string, string, string?][] = [
    ['Distance to goal', `${ev.distance_m} m`, `${ev.angle_deg.toFixed(1)}° view of the goal`],
    ['xG, shot features only', ev.xg_tabular.toFixed(2)],
    ['xG, with freeze frame', ev.xg_freeze_frame.toFixed(2), 'Accounts for where every player stood'],
    ['Defenders within 3 m', `${ev.pressure_defenders_count_3m}`],
  ];

  return (
    <div>
      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Shots">
        {events.map((e) => {
          const active = e.id === ev.id;
          return (
            <button
              key={e.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setSelectedEventId(e.id)}
              className={`rounded-lg border px-3 py-1.5 text-sm transition-colors duration-150 ${
                active ? 'border-ink bg-ink text-paper' : 'border-line-strong bg-paper text-ink-2 hover:border-ink hover:text-ink'
              }`}
            >
              {e.shooter.name.split(' ').pop()} <span className={`num ${active ? 'text-paper/60' : 'text-ink-3'}`}>{e.minute}′</span>
            </button>
          );
        })}
      </div>

      <div className="mt-6 grid grid-cols-1 gap-10 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <div className="mb-3">
            <h3 className="text-lg font-medium tracking-heading text-ink">
              {ev.shooter.name}, {ev.minute}′{outcome ? `, ${outcome}` : ''}
            </h3>
            <p className="text-sm text-ink-3">{ev.match}</p>
          </div>
          <div className="panel overflow-hidden">
            <svg viewBox="0 0 800 540" className="block h-auto w-full select-none" overflow="hidden" role="img" aria-label={`Freeze frame of ${ev.title}`}>
              <Turf width={800} height={540} band={5.5 * SCALE} offset={toSvgX(105) % (11 * SCALE)} />
              <g fill="none" stroke={C.line} strokeWidth="1.25">
                <rect x={toSvgX(0)} y={toSvgY(0)} width={105 * SCALE} height={68 * SCALE} />
                <line x1={toSvgX(52.5)} y1={toSvgY(0)} x2={toSvgX(52.5)} y2={toSvgY(68)} />
                <rect x={toSvgX(88.5)} y={toSvgY(13.84)} width={toSvgX(105) - toSvgX(88.5)} height={toSvgY(54.16) - toSvgY(13.84)} />
                <rect x={toSvgX(99.5)} y={toSvgY(24.84)} width={toSvgX(105) - toSvgX(99.5)} height={toSvgY(43.16) - toSvgY(24.84)} />
                <path d={`M ${toSvgX(88.5)} ${toSvgY(27.5)} A ${9.15 * SCALE} ${9.15 * SCALE} 0 0 1 ${toSvgX(88.5)} ${toSvgY(40.5)}`} />
                <rect x={toSvgX(105)} y={toSvgY(30.34)} width="10" height={toSvgY(37.66) - toSvgY(30.34)} stroke="#FFFFFF" strokeWidth="3" />
              </g>
              <circle cx={toSvgX(94)} cy={toSvgY(34)} r="2.5" fill={C.line} />

              {/* Shooting cone to the posts */}
              <polygon
                points={`${sx},${sy} ${toSvgX(105)},${toSvgY(30.34)} ${toSvgX(105)},${toSvgY(37.66)}`}
                fill={C.cone}
                fillOpacity="0.4"
                stroke={C.cone}
                strokeWidth="1.25"
              />

              {/* Pressure radius */}
              <circle
                cx={sx}
                cy={sy}
                r={radiusM * SCALE}
                fill="#FFFFFF"
                fillOpacity="0.1"
                stroke="#FFFFFF"
                strokeOpacity="0.8"
                strokeWidth="1.25"
                strokeDasharray="4 4"
                style={{ transition: 'r 200ms cubic-bezier(0.16,1,0.3,1)' }}
              />

              {ev.teammates.map((tm, i) => (
                <g key={`tm-${i}`}>
                  <circle cx={toSvgX(tm.x)} cy={toSvgY(tm.y)} r="9" fill={C.team} stroke="#fff" strokeWidth="1.5" />
                  {surname(tm.name) ? (
                    <text className="max-sm:hidden" x={toSvgX(tm.x)} y={toSvgY(tm.y) + 24} fill="#FFFFFF" fontSize="15" textAnchor="middle" fontFamily="Satoshi, sans-serif">
                      {surname(tm.name)}
                    </text>
                  ) : null}
                </g>
              ))}

              {ev.defenders.map((d, i) => {
                const dist = distTo(d);
                const pressing = dist <= radiusM;
                return (
                  <g key={`def-${i}`}>
                    <circle
                      cx={toSvgX(d.x)}
                      cy={toSvgY(d.y)}
                      r="9"
                      fill={pressing ? C.def : '#fff'}
                      stroke={C.def}
                      strokeWidth="1.75"
                    />
                    {pressing ? (
                      <text className="max-sm:hidden" x={toSvgX(d.x) - 13} y={toSvgY(d.y) + 5} fill={C.def} fontSize="15" textAnchor="end" paintOrder="stroke" stroke="#fff" strokeWidth="4" fontFamily="Satoshi, sans-serif">
                        {[surname(d.name), `${dist.toFixed(1)} m`].filter(Boolean).join(' ')}
                      </text>
                    ) : null}
                  </g>
                );
              })}

              <g>
                <rect x={toSvgX(ev.goalkeeper.x) - 7} y={toSvgY(ev.goalkeeper.y) - 7} width="14" height="14" rx="3" fill="#fff" stroke={C.gk} strokeWidth="2" />
                <text className="max-sm:hidden" x={toSvgX(ev.goalkeeper.x) - 12} y={toSvgY(ev.goalkeeper.y) + 4} fill={C.gk} fontSize="15" textAnchor="end" paintOrder="stroke" stroke="#fff" strokeWidth="4" fontFamily="Satoshi, sans-serif">
                  {surname(ev.goalkeeper.name) || 'GK'}
                </text>
              </g>

              <g>
                <circle cx={sx} cy={sy} r="12" fill={C.shooter} stroke={C.cone} strokeWidth="3" />
                <text className="max-sm:hidden" x={sx} y={sy - 20} fill="#FFFFFF" fontSize="17" fontWeight="600" textAnchor="middle" fontFamily="Satoshi, sans-serif">
                  {surname(ev.shooter.name)}
                </text>
              </g>
            </svg>
          </div>
          <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1.5 text-xs text-ink-3">
            <li className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full border-2 border-lime bg-ink" />Shooter</li>
            <li className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-ink-3" />Teammates</li>
            <li className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full border-[1.5px] border-neg" />Defenders (filled and labelled inside the radius)</li>
            <li className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[2px] border-[1.5px] border-warn" />Goalkeeper</li>
          </ul>
        </div>

        <div className="lg:col-span-4">
          <dl>
            {stats.map(([k, v, note]) => (
              <div key={k} className="border-b border-line py-3.5 first:pt-0">
                <div className="flex items-baseline justify-between gap-4">
                  <dt className="text-sm text-ink-2">{k}</dt>
                  <dd className="num text-[15px] font-medium text-ink">{v}</dd>
                </div>
                {note ? <p className="mt-1 text-xs text-ink-3">{note}</p> : null}
              </div>
            ))}
          </dl>

          <div className="mt-6">
            <label htmlFor="pressure-radius" className="flex items-baseline justify-between text-sm text-ink-2">
              Pressure radius
              <span className="num font-medium text-ink">{radiusM.toFixed(1)} m</span>
            </label>
            <input
              id="pressure-radius"
              type="range"
              min="1"
              max="8"
              step="0.5"
              value={radiusM}
              onChange={(e) => setRadiusM(parseFloat(e.target.value))}
              className="range mt-3"
            />
            <p className="num mt-3 text-sm text-ink-3">
              <span className="font-medium text-ink">{inRadius}</span> {inRadius === 1 ? 'defender' : 'defenders'} within {radiusM.toFixed(1)} m of the shooter,
              measured from the frame.
            </p>
            {pressing.length > 0 ? (
              <ul className="num mt-2 text-sm text-ink-2">
                {pressing.map((d, i) => (
                  <li key={i} className="flex justify-between border-b border-line/70 py-1.5">
                    <span>{d.name || `Defender ${i + 1}`}</span>
                    <span className="text-neg">{d.dist.toFixed(1)} m</span>
                  </li>
                ))}
              </ul>
            ) : null}
          </div>

          <p className="mt-8 text-sm leading-relaxed text-ink-2">{ev.tactical_analysis}</p>
        </div>
      </div>
    </div>
  );
};
