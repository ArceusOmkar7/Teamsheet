import React, { useState } from 'react';
import type { FreezeFrameItem } from '../types';
import { Target, Sliders, Info } from 'lucide-react';

interface FreezeFramePitchProps {
  events: FreezeFrameItem[];
}

export const FreezeFramePitch: React.FC<FreezeFramePitchProps> = ({ events }) => {
  const [selectedEventId, setSelectedEventId] = useState<string>(events[0]?.id || '');
  const [pressureRadiusM, setPressureRadiusM] = useState<number>(3.5);

  const activeEvent = events.find((e) => e.id === selectedEventId) || events[0];

  if (!activeEvent) {
    return (
      <div className="rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-8 text-center text-[#FAFAF7]/60">
        No freeze-frame tactical events available.
      </div>
    );
  }

  // Pitch coordinates: Standard 105m length x 68m width.
  // We render the attacking half: x from 60m to 105m (45m span), y from 0 to 68m.
  const X_MIN = 60.0;
  const X_MAX = 105.0;
  const Y_MAX = 68.0;

  const toSvgX = (xM: number) => {
    return ((xM - X_MIN) / (X_MAX - X_MIN)) * 750 + 25;
  };

  const toSvgY = (yM: number) => {
    return (yM / Y_MAX) * 500 + 20;
  };

  const scaleM = 750 / (X_MAX - X_MIN); // pixels per meter
  const pressureRadiusPx = pressureRadiusM * scaleM;

  const shooterX = toSvgX(activeEvent.shooter.x);
  const shooterY = toSvgY(activeEvent.shooter.y);

  // Goal post coordinates (goal line is at x=105m, posts at y=30.34m and y=37.66m)
  const leftPostX = toSvgX(105.0);
  const leftPostY = toSvgY(30.34);
  const rightPostX = toSvgX(105.0);
  const rightPostY = toSvgY(37.66);
  const goalCenterX = toSvgX(105.0);
  const goalCenterY = toSvgY(34.0);

  // Calculate defenders inside the user-adjusted pressure radius
  const defendersInPressure = activeEvent.defenders.filter((d) => {
    const dx = d.x - activeEvent.shooter.x;
    const dy = d.y - activeEvent.shooter.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    return dist <= pressureRadiusM;
  });

  // Calculate dynamic spatial xG penalty
  const dynamicCongestionFactor = Math.max(0.4, 1.0 - defendersInPressure.length * 0.12);
  const dynamicXg = Math.max(0.01, activeEvent.xg_tabular * dynamicCongestionFactor);

  return (
    <div className="w-full rounded-xl border border-[#FAFAF7]/10 bg-[#142723] p-6 space-y-6">
      {/* 1. Header & Event Scrubber */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between border-b border-[#FAFAF7]/10 pb-5">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold text-[#E9C46A]">
            <Target className="h-4 w-4" />
            <span>STATSBOMB 360 FREEZE-FRAME TACTICAL INSPECTOR</span>
          </div>
          <h2 className="text-xl font-bold text-[#FAFAF7] mt-0.5">
            {activeEvent.title}
          </h2>
          <div className="text-xs text-[#FAFAF7]/60">
            {activeEvent.match} • Min {activeEvent.minute} • Shooter: {activeEvent.shooter.name} ({activeEvent.shooter.role})
          </div>
        </div>

        {/* Event Selector Ribbon */}
        <div className="flex flex-wrap gap-1.5" role="tablist">
          {events.map((ev) => (
            <button
              key={ev.id}
              type="button"
              onClick={() => setSelectedEventId(ev.id)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                selectedEventId === ev.id
                  ? 'bg-[#1B4332] text-[#FAFAF7] border border-[#FAFAF7]/20 shadow-sm'
                  : 'bg-[#10201C] text-[#FAFAF7]/60 hover:text-[#FAFAF7] hover:bg-[#19312c]'
              }`}
            >
              {ev.shooter.name.split(' ').pop()} ({ev.minute}')
            </button>
          ))}
        </div>
      </div>

      {/* 2. Interactive Pressure Radius Slider & Live Metric Readout */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 bg-[#10201C] p-4 rounded-xl border border-[#FAFAF7]/10">
        {/* Slider */}
        <div className="md:col-span-2 space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold">
            <span className="flex items-center gap-1.5 text-[#FAFAF7]/80">
              <Sliders className="h-3.5 w-3.5 text-[#E9C46A]" />
              Defensive Pressure Radius
            </span>
            <span className="font-mono text-[#E9C46A] text-sm font-bold">
              {pressureRadiusM.toFixed(1)} meters
            </span>
          </div>
          <input
            type="range"
            min="1.0"
            max="8.0"
            step="0.5"
            value={pressureRadiusM}
            onChange={(e) => setPressureRadiusM(parseFloat(e.target.value))}
            className="w-full h-1.5 bg-[#1B4332] rounded-lg appearance-none cursor-pointer accent-[#E9C46A]"
            aria-label="Defensive pressure radius threshold slider"
          />
          <div className="flex justify-between text-[10px] text-[#FAFAF7]/40 font-mono">
            <span>1.0m (Tight Body Contact)</span>
            <span>4.5m</span>
            <span>8.0m (Zonal Influence)</span>
          </div>
        </div>

        {/* Metric Pill: Distance & Goal Angle */}
        <div className="space-y-1 bg-[#142723] p-2.5 rounded-lg border border-[#FAFAF7]/5">
          <div className="text-[11px] text-[#FAFAF7]/50 uppercase tracking-wider font-semibold">
            Distance & Angle
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-lg font-bold text-[#FAFAF7] font-mono">
              {activeEvent.distance_m}m
            </span>
            <span className="text-xs text-[#FAFAF7]/60 font-mono">
              ({activeEvent.angle_deg.toFixed(1)}° cone)
            </span>
          </div>
          <div className="text-[10px] text-[#FAFAF7]/50">
            Visibility arc to goal posts
          </div>
        </div>

        {/* Metric Pill: xG Impact */}
        <div className="space-y-1 bg-[#142723] p-2.5 rounded-lg border border-[#FAFAF7]/5">
          <div className="text-[11px] text-[#FAFAF7]/50 uppercase tracking-wider font-semibold">
            Pressure & xG Impact
          </div>
          <div className="flex items-baseline gap-2">
            <span className="text-lg font-bold text-[#EF4444] font-mono">
              {defendersInPressure.length} def
            </span>
            <span className="text-xs text-[#E9C46A] font-mono">
              xG: {dynamicXg.toFixed(2)}
            </span>
          </div>
          <div className="text-[10px] text-[#FAFAF7]/50">
            Tabular xG was {activeEvent.xg_tabular.toFixed(2)}
          </div>
        </div>
      </div>

      {/* 3. Top-Down Tactical Pitch Canvas (SVG) */}
      <div className="relative w-full aspect-[16/9] max-h-[500px] rounded-xl overflow-hidden border border-[#FAFAF7]/15 bg-[#1B4332] shadow-inner select-none">
        <svg
          viewBox="0 0 800 540"
          className="w-full h-full"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            {/* Turf pattern subtle lines */}
            <linearGradient id="pitchGrass" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#1B4332" />
              <stop offset="100%" stopColor="#173d2d" />
            </linearGradient>

            {/* Glowing marker filters */}
            <filter id="glowShooter" x="-50%" y="-50%" width="200%" height="200%">
              <feDropShadow dx="0" dy="0" stdDeviation="4" floodColor="#E9C46A" floodOpacity="0.8" />
            </filter>
            <filter id="glowPressure" x="-50%" y="-50%" width="200%" height="200%">
              <feDropShadow dx="0" dy="0" stdDeviation="5" floodColor="#EF4444" floodOpacity="0.7" />
            </filter>
          </defs>

          {/* Background Turf */}
          <rect x="0" y="0" width="800" height="540" fill="url(#pitchGrass)" />

          {/* Alternating lawn stripes */}
          {[0, 80, 160, 240, 320, 400, 480, 560, 640, 720].map((sx, idx) => (
            <rect
              key={idx}
              x={sx}
              y="20"
              width="40"
              height="500"
              fill="#FAFAF7"
              fillOpacity="0.02"
            />
          ))}

          {/* Pitch Markings (attacking towards right goal line) */}
          {/* Touchlines and Goal Line */}
          <rect
            x="25"
            y="20"
            width="750"
            height="500"
            fill="none"
            stroke="#FAFAF7"
            strokeOpacity="0.3"
            strokeWidth="2"
          />

          {/* Halfway line on left side */}
          <line
            x1="25"
            y1="20"
            x2="25"
            y2="520"
            stroke="#FAFAF7"
            strokeOpacity="0.3"
            strokeWidth="2"
          />

          {/* 18-Yard Penalty Box: x from 88.5m to 105m (16.5m deep), width 40.32m (y from 13.84 to 54.16) */}
          <rect
            x={toSvgX(88.5)}
            y={toSvgY(13.84)}
            width={toSvgX(105.0) - toSvgX(88.5)}
            height={toSvgY(54.16) - toSvgY(13.84)}
            fill="#FAFAF7"
            fillOpacity="0.03"
            stroke="#FAFAF7"
            strokeOpacity="0.35"
            strokeWidth="2"
          />

          {/* 6-Yard Box: x from 99.5m to 105m, y from 24.84 to 43.16 */}
          <rect
            x={toSvgX(99.5)}
            y={toSvgY(24.84)}
            width={toSvgX(105.0) - toSvgX(99.5)}
            height={toSvgY(43.16) - toSvgY(24.84)}
            fill="none"
            stroke="#FAFAF7"
            strokeOpacity="0.35"
            strokeWidth="2"
          />

          {/* Penalty Spot at x=94m, y=34m */}
          <circle
            cx={toSvgX(94.0)}
            cy={toSvgY(34.0)}
            r="3"
            fill="#FAFAF7"
            fillOpacity="0.6"
          />

          {/* Penalty Arc */}
          <path
            d={`M ${toSvgX(88.5)} ${toSvgY(27.5)} A ${9.15 * scaleM} ${9.15 * scaleM} 0 0 1 ${toSvgX(88.5)} ${toSvgY(40.5)}`}
            fill="none"
            stroke="#FAFAF7"
            strokeOpacity="0.3"
            strokeWidth="2"
          />

          {/* Goalmouth at right goal line (y: 30.34m to 37.66m, 7.32m wide) */}
          <rect
            x="775"
            y={toSvgY(30.34)}
            width="12"
            height={toSvgY(37.66) - toSvgY(30.34)}
            fill="#FAFAF7"
            fillOpacity="0.2"
            stroke="#FAFAF7"
            strokeWidth="3"
          />

          {/* 4. VISUAL TACTICAL CONES & TRAJECTORIES */}
          {/* Goalmouth Angle Cone (triangle from shooter to left and right posts) */}
          <polygon
            points={`${shooterX},${shooterY} ${leftPostX},${leftPostY} ${rightPostX},${rightPostY}`}
            fill="#E9C46A"
            fillOpacity="0.12"
            stroke="#E9C46A"
            strokeOpacity="0.4"
            strokeWidth="1.5"
            strokeDasharray="4 2"
          />

          {/* Trajectory vector to center of goal */}
          <line
            x1={shooterX}
            y1={shooterY}
            x2={goalCenterX}
            y2={goalCenterY}
            stroke="#E9C46A"
            strokeWidth="2"
            strokeDasharray="5 3"
          />

          {/* Pressure Radius Circle around the shooter */}
          <circle
            cx={shooterX}
            cy={shooterY}
            r={pressureRadiusPx}
            fill="#EF4444"
            fillOpacity="0.08"
            stroke="#EF4444"
            strokeOpacity="0.6"
            strokeWidth="1.5"
            strokeDasharray="3 3"
          />

          {/* 5. PLAYER MARKERS */}
          {/* Attacking Teammates */}
          {activeEvent.teammates.map((tm, idx) => {
            const px = toSvgX(tm.x);
            const py = toSvgY(tm.y);
            return (
              <g key={`tm-${idx}`}>
                <circle cx={px} cy={py} r="8" fill="#38BDF8" stroke="#FAFAF7" strokeWidth="1.5" />
                <text
                  x={px}
                  y={py + 16}
                  fill="#FAFAF7"
                  fontSize="9"
                  fontFamily="monospace"
                  textAnchor="middle"
                  className="font-bold select-none drop-shadow"
                >
                  {tm.name.split(' ').pop()}
                </text>
              </g>
            );
          })}

          {/* Defending Players */}
          {activeEvent.defenders.map((def, idx) => {
            const px = toSvgX(def.x);
            const py = toSvgY(def.y);
            const dx = def.x - activeEvent.shooter.x;
            const dy = def.y - activeEvent.shooter.y;
            const dist = Math.sqrt(dx * dx + dy * dy);
            const isPressuring = dist <= pressureRadiusM;

            return (
              <g key={`def-${idx}`}>
                {isPressuring && (
                  <circle
                    cx={px}
                    cy={py}
                    r="14"
                    fill="#EF4444"
                    fillOpacity="0.3"
                    stroke="#EF4444"
                    strokeWidth="1.5"
                    filter="url(#glowPressure)"
                  />
                )}
                <circle
                  cx={px}
                  cy={py}
                  r="8"
                  fill="#EF4444"
                  stroke="#FAFAF7"
                  strokeWidth="1.5"
                />
                <text
                  x={px}
                  y={py + 16}
                  fill="#FAFAF7"
                  fontSize="9"
                  fontFamily="monospace"
                  textAnchor="middle"
                  className="font-bold select-none drop-shadow"
                >
                  {def.name.split(' ').pop()} ({dist.toFixed(1)}m)
                </text>
              </g>
            );
          })}

          {/* Goalkeeper */}
          {(() => {
            const gkx = toSvgX(activeEvent.goalkeeper.x);
            const gky = toSvgY(activeEvent.goalkeeper.y);
            return (
              <g>
                <circle
                  cx={gkx}
                  cy={gky}
                  r="9"
                  fill="#F59E0B"
                  stroke="#FAFAF7"
                  strokeWidth="2"
                />
                <text
                  x={gkx}
                  y={gky + 17}
                  fill="#F59E0B"
                  fontSize="9"
                  fontFamily="monospace"
                  textAnchor="middle"
                  className="font-bold select-none drop-shadow"
                >
                  {activeEvent.goalkeeper.name.split(' ').pop()} (GK)
                </text>
              </g>
            );
          })()}

          {/* Shooter Marker */}
          <g filter="url(#glowShooter)">
            <circle
              cx={shooterX}
              cy={shooterY}
              r="11"
              fill="#E9C46A"
              stroke="#10201C"
              strokeWidth="2.5"
            />
            <circle cx={shooterX} cy={shooterY} r="4" fill="#10201C" />
            <text
              x={shooterX}
              y={shooterY - 16}
              fill="#E9C46A"
              fontSize="11"
              fontWeight="bold"
              fontFamily="monospace"
              textAnchor="middle"
              className="drop-shadow-md select-none"
            >
              ★ {activeEvent.shooter.name}
            </text>
          </g>
        </svg>

        {/* Legend Overlay in Pitch Corner */}
        <div className="absolute bottom-3 left-3 flex items-center gap-3 bg-[#10201C]/85 backdrop-blur-md px-3 py-1.5 rounded-lg border border-[#FAFAF7]/10 text-[10px]">
          <span className="flex items-center gap-1 text-[#E9C46A] font-semibold">
            <span className="h-2.5 w-2.5 rounded-full bg-[#E9C46A]"></span> Shooter
          </span>
          <span className="flex items-center gap-1 text-[#EF4444] font-semibold">
            <span className="h-2.5 w-2.5 rounded-full bg-[#EF4444]"></span> Defenders
          </span>
          <span className="flex items-center gap-1 text-[#38BDF8] font-semibold">
            <span className="h-2.5 w-2.5 rounded-full bg-[#38BDF8]"></span> Teammates
          </span>
          <span className="flex items-center gap-1 text-[#F59E0B] font-semibold">
            <span className="h-2.5 w-2.5 rounded-full bg-[#F59E0B]"></span> Goalkeeper
          </span>
        </div>
      </div>

      {/* 4. Tactical Analysis Narrative */}
      <div className="rounded-lg bg-[#10201C] p-4 border border-[#FAFAF7]/10 flex items-start gap-3">
        <Info className="h-4 w-4 text-[#E9C46A] shrink-0 mt-0.5" />
        <div className="text-xs text-[#FAFAF7]/80 leading-relaxed">
          <strong className="text-[#FAFAF7] font-semibold">Tactical Breakdown: </strong>
          {activeEvent.tactical_analysis}
        </div>
      </div>
    </div>
  );
};
