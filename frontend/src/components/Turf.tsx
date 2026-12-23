/** Grass for every pitch drawing: mowing bands, a faint cross-cut, blade texture and floodlight falloff.
 * Units are the parent SVG's. `along` is the direction the bands repeat in (the direction of play). */
import { useId } from 'react';

export const CHALK = 'rgba(255,255,255,0.88)';

export function Turf({ width, height, band = 5.5, along = 'x', offset = 0 }: {
  width: number; height: number; band?: number; along?: 'x' | 'y'; offset?: number;
}) {
  const id = useId().replace(/[^a-zA-Z0-9]/g, '');
  const p = band * 2;
  const shift = along === 'x' ? `translate(${offset} 0)` : `translate(0 ${offset})`;
  const area = { width, height };
  return (
    <g aria-hidden="true" style={{ pointerEvents: 'none' }}>
      <defs>
        <pattern id={`${id}m`} width={p} height={p} patternUnits="userSpaceOnUse" patternTransform={shift}>
          <rect width={p} height={p} fill="#25774B" />
          <rect width={along === 'x' ? band : p} height={along === 'x' ? p : band} fill="#1F6A42" />
        </pattern>
        <pattern id={`${id}c`} width={p} height={p} patternUnits="userSpaceOnUse">
          <rect width={along === 'x' ? p : band} height={along === 'x' ? band : p} fill="#FFFFFF" opacity={0.035} />
        </pattern>
        <radialGradient id={`${id}l`} cx="50%" cy="42%" r="75%">
          <stop offset="0%" stopColor="#D8F5B0" stopOpacity={0.13} />
          <stop offset="55%" stopColor="#D8F5B0" stopOpacity={0} />
          <stop offset="100%" stopColor="#04140B" stopOpacity={0.3} />
        </radialGradient>
        <filter id={`${id}n`} x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency={along === 'x' ? `${7 / band} ${2.6 / band}` : `${2.6 / band} ${7 / band}`} numOctaves={3} seed={7} />
          <feColorMatrix values="0 0 0 0 0.02  0 0 0 0 0.12  0 0 0 0 0.06  0 0 0 1.5 -0.55" />
        </filter>
      </defs>
      <rect {...area} fill={`url(#${id}m)`} />
      <rect {...area} fill={`url(#${id}c)`} />
      <rect {...area} filter={`url(#${id}n)`} opacity={0.4} />
      <rect {...area} fill={`url(#${id}l)`} />
    </g>
  );
}
