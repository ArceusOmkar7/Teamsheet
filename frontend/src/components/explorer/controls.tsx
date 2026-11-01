/** One filter row above everything it scopes. Fields a panel does not use are not shown. */
import React, { useState } from 'react';
import { SlidersHorizontal, RotateCcw } from 'lucide-react';
import type { Options } from './data';
import { seasonLabel } from './data';

export type FilterState = {
  season: string; setSeason: (v: string) => void;
  team?: string; setTeam?: (v: string) => void;
  venue: string; setVenue: (v: string) => void;
  start: string; setStart: (v: string) => void;
  end: string; setEnd: (v: string) => void;
};

export const Field: React.FC<{ label: string; children: React.ReactNode; className?: string }> = ({ label, children, className = '' }) => (
  <label className={`block min-w-0 text-xs text-ink-3 ${className}`}>
    <span className="mb-1.5 block">{label}</span>
    {children}
  </label>
);

export function FilterBar({ options, f, allSeasons = true, showVenue = true, children, onReset }: {
  options: Options | null; f: FilterState; allSeasons?: boolean; showVenue?: boolean; children?: React.ReactNode; onReset: () => void;
}) {
  const [more, setMore] = useState(Boolean(f.start || f.end || f.venue));
  const name = (code: string) => options?.names[code] ?? code;
  const dirty = Boolean(f.team || f.venue || f.start || f.end);
  return (
    <div className="border-b border-line pb-5">
      <div className="grid grid-cols-2 items-end gap-3 sm:flex sm:flex-wrap">
        <Field label="Season" className="sm:w-40">
          <select className="field" value={f.season} onChange={(e) => f.setSeason(e.target.value)}>
            {allSeasons ? <option value="">All seasons</option> : null}
            {options?.seasons.map((s) => <option key={s} value={s}>{seasonLabel(s)}</option>)}
          </select>
        </Field>
        {f.setTeam ? (
          <Field label="Club" className="sm:w-52">
            <select className="field" value={f.team} onChange={(e) => f.setTeam?.(e.target.value)}>
              <option value="">All clubs</option>
              {options?.teams.slice().sort((a, b) => name(a).localeCompare(name(b))).map((t) => <option key={t} value={t}>{name(t)}</option>)}
            </select>
          </Field>
        ) : null}
        {children}
        <div className="col-span-2 flex items-center gap-1 sm:col-span-1 sm:ml-auto">
          <button type="button" onClick={() => setMore((v) => !v)} aria-expanded={more}
            className="inline-flex h-[38px] items-center gap-2 rounded-lg px-3 text-sm text-ink-2 transition-colors hover:bg-wash hover:text-ink">
            <SlidersHorizontal className="h-4 w-4" strokeWidth={1.75} /> {more ? 'Hide adjustments' : 'Adjust analysis'}
          </button>
          {dirty ? (
            <button type="button" onClick={onReset} className="inline-flex h-[38px] items-center gap-2 rounded-lg px-3 text-sm text-ink-2 transition-colors hover:bg-wash hover:text-ink">
              <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.75} /> Reset
            </button>
          ) : null}
        </div>
      </div>
      {more ? (
        <div className="unfold mt-4 grid grid-cols-2 gap-3 sm:flex sm:flex-wrap">
          {showVenue ? <Field label="Home or away" className="col-span-2 sm:col-span-1">
            <div role="radiogroup" aria-label="Home or away" className="flex h-[38px] rounded-lg bg-wash p-1">
              {[['', 'Both'], ['home', 'Home'], ['away', 'Away']].map(([id, label]) => (
                <button key={id} type="button" role="radio" aria-checked={f.venue === id} onClick={() => f.setVenue(id)}
                  className={`flex-1 rounded-md px-3 text-sm transition-all duration-150 ${f.venue === id ? 'bg-paper font-medium text-ink shadow-[0_1px_2px_rgba(12,13,14,0.08)]' : 'text-ink-3 hover:text-ink'}`}>
                  {label}
                </button>
              ))}
            </div>
          </Field> : null}
          <Field label="From" className="sm:w-44">
            <input type="date" className="field pr-3" style={{ backgroundImage: 'none' }} value={f.start} max={f.end || undefined} onChange={(e) => f.setStart(e.target.value)} />
          </Field>
          <Field label="Through" className="sm:w-44">
            <input type="date" className="field pr-3" style={{ backgroundImage: 'none' }} value={f.end} min={f.start || undefined} onChange={(e) => f.setEnd(e.target.value)} />
          </Field>
        </div>
      ) : null}
    </div>
  );
}
