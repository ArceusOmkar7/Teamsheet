/** Shared chart chrome: every chart states what it shows, its takeaway, its source, and its exact values. */
import React, { useState } from 'react';
import { Table2, BarChart3 } from 'lucide-react';

export const AXIS = {
  tick: { fill: '#666A6E', fontSize: 11, fontFamily: 'Satoshi, ui-sans-serif, system-ui, sans-serif' },
  tickLine: false,
  axisLine: { stroke: '#D3D3CF' },
} as const;
export const GRID = { stroke: '#EEEEEB', strokeDasharray: undefined, vertical: false } as const;
export const ANIM = { animationDuration: 750, animationEasing: 'ease-out' as const };

export function ChartFrame({ title, takeaway, controls, source, table, children, legend }: {
  title: string;
  takeaway?: React.ReactNode;
  controls?: React.ReactNode;
  source?: React.ReactNode;
  table?: React.ReactNode;
  legend?: React.ReactNode;
  children: React.ReactNode;
}) {
  const [showTable, setShowTable] = useState(false);
  return (
    <figure className="min-w-0">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="max-w-2xl">
          <h3 className="text-[17px] font-semibold tracking-heading text-ink">{title}</h3>
          {takeaway ? <p className="mt-1 text-sm leading-relaxed text-ink-2">{takeaway}</p> : null}
        </div>
        <div className="flex shrink-0 flex-wrap items-center gap-2">
          {controls}
          {table ? (
            <button type="button" onClick={() => setShowTable((v) => !v)} aria-pressed={showTable}
              className="inline-flex h-8 items-center gap-1.5 rounded-md px-2.5 text-xs font-medium text-ink-3 transition-colors hover:bg-wash hover:text-ink">
              {showTable ? <BarChart3 className="h-3.5 w-3.5" strokeWidth={1.75} /> : <Table2 className="h-3.5 w-3.5" strokeWidth={1.75} />}
              {showTable ? 'Show chart' : 'Show values'}
            </button>
          ) : null}
        </div>
      </div>
      {legend ? <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-ink-2">{legend}</div> : null}
      <div className="mt-4">
        {showTable && table ? <div className="view-in max-h-[420px] overflow-auto rounded-lg border border-line">{table}</div> : children}
      </div>
      {source ? <figcaption className="mt-3 text-xs text-ink-3">{source}</figcaption> : null}
    </figure>
  );
}

export const LegendKey: React.FC<{ colour: string; label: string; line?: boolean }> = ({ colour, label, line }) => (
  <span className="inline-flex items-center gap-1.5">
    <span aria-hidden="true" className={line ? 'h-[2px] w-3.5 rounded-full' : 'h-2.5 w-2.5 rounded-full'} style={{ backgroundColor: colour }} />
    {label}
  </span>
);

/** Recharts tooltip body in the Teamsheet style. */
export const Tip: React.FC<{ title?: React.ReactNode; rows: [React.ReactNode, React.ReactNode, string?][] }> = ({ title, rows }) => (
  <div className="chart-tip min-w-[150px]">
    {title ? <div className="mb-1.5 font-medium text-ink">{title}</div> : null}
    <dl className="space-y-1">
      {rows.map(([k, v, colour], i) => (
        <div key={i} className="flex items-center justify-between gap-4">
          <dt className="flex items-center gap-1.5">
            {colour ? <span className="h-2 w-2 rounded-full" style={{ backgroundColor: colour }} /> : null}{k}
          </dt>
          <dd className="num font-medium text-ink">{v}</dd>
        </div>
      ))}
    </dl>
  </div>
);

export function ValueTable({ columns, rows }: { columns: string[]; rows: React.ReactNode[][] }) {
  return (
    <table className="w-full text-sm">
      <thead className="sticky top-0 bg-paper">
        <tr>{columns.map((c, i) => <th key={c} className={`label border-b border-line px-3 py-2 ${i ? 'text-right' : 'text-left'}`}>{c}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-b border-line/70 last:border-0">
            {r.map((cell, j) => <td key={j} className={`px-3 py-2 ${j ? 'num text-right' : ''}`}>{cell}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** A segmented control for chart or view choices. */
export function Segmented<T extends string>({ options, value, onChange, label }: {
  options: { id: T; label: string }[]; value: T; onChange: (v: T) => void; label: string;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex max-w-full overflow-x-auto rounded-lg bg-wash p-1 [scrollbar-width:none]">
      {options.map((o) => (
        <button key={o.id} type="button" role="radio" aria-checked={value === o.id} onClick={() => onChange(o.id)}
          className={`whitespace-nowrap rounded-md px-3 py-1.5 text-sm transition-all duration-150 ${
            value === o.id ? 'bg-paper font-medium text-ink shadow-[0_1px_2px_rgba(12,13,14,0.08)]' : 'text-ink-3 hover:text-ink'
          }`}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export const Empty: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <p className="rounded-lg bg-wash/60 px-4 py-10 text-center text-sm text-ink-3">{children}</p>
);
