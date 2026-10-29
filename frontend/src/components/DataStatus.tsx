import React, { useEffect, useRef, useState } from 'react';
import { RefreshCw, ArrowRight } from 'lucide-react';
import type { DataCoverage } from '../types';

function formatTime(value?: string | null) {
  if (!value) return 'No recorded check';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Unknown' : new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(date);
}

function ago(value?: string | null) {
  const t = value ? Date.parse(value) : NaN;
  if (Number.isNaN(t)) return null;
  const minutes = Math.round((Date.now() - t) / 60000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  return hours < 48 ? `${hours} h ago` : `${Math.round(hours / 24)} days ago`;
}

export type Freshness = { tone: 'ok' | 'warn' | 'unknown'; headline: string };

/** One sentence for the navbar: is the data complete, and did the last update finish? */
export function freshness(coverage: DataCoverage | null, error: string | null): Freshness {
  if (error || !coverage) return { tone: 'unknown', headline: error ? 'Data status unavailable' : 'Checking data' };
  const run = coverage.last_ingestion;
  const problems = (run?.errors?.length ?? 0) + coverage.errors.length;
  if (coverage.status === 'unverified') return { tone: 'warn', headline: 'Coverage unverified' };
  if (!coverage.processed_data_complete) return { tone: 'warn', headline: 'Some results missing' };
  if (run?.status === 'running') return { tone: 'ok', headline: 'Updating data' };
  if (problems || (run && run.status !== 'complete' && run.status !== 'up_to_date')) return { tone: 'warn', headline: 'Last update needs attention' };
  return { tone: 'ok', headline: `Data to ${coverage.latest_result_date ?? 'unknown'}` };
}

/** Full freshness and coverage detail, shown in the explorer's Sources view. */
export function DataStatus({ coverage, error, refreshing, onRefresh, compact = false }: {
  coverage: DataCoverage | null;
  error: string | null;
  refreshing: boolean;
  onRefresh: () => void;
  compact?: boolean;
}) {
  const run = coverage?.last_ingestion;
  const rows: [string, React.ReactNode, React.ReactNode?][] = coverage ? [
    ['Last update check', formatTime(run?.completed_at_utc ?? run?.started_at_utc), run ? <>{run.status}{ago(run.completed_at_utc ?? run.started_at_utc) ? ` · ${ago(run.completed_at_utc ?? run.started_at_utc)}` : ''}</> : null],
    ['Latest result in the data', coverage.latest_result_date ?? 'Unavailable', coverage.processed_matches !== undefined ? `${coverage.processed_matches} matches processed this season` : null],
    ['Coverage', coverage.status === 'unverified' ? 'Unverified' : coverage.processed_data_complete ? 'Complete' : 'Incomplete',
      coverage.coverage_source === 'verified_live_snapshot' ? 'Checked against a verified live snapshot' : coverage.coverage_source === 'raw_understat_cache' ? 'Checked against the local Understat cache only' : null],
    ...(coverage.coverage_source === 'verified_live_snapshot' && !compact ? [[
      'Source snapshot', formatTime(coverage.source_captured_at_utc),
      `Latest source result ${coverage.latest_source_result_date ?? 'unavailable'}${coverage.understat_completed_matches !== undefined && coverage.football_data_results !== undefined ? ` · Understat ${coverage.understat_completed_matches}, Football-Data ${coverage.football_data_results} results` : ''}`,
    ] as [string, React.ReactNode, React.ReactNode]] : []),
  ] : [];
  const notes = coverage ? [
    coverage.understat_results_not_in_processed ? `${coverage.understat_results_not_in_processed} Understat results are still missing from this dataset. ${coverage.source_gap_reason ?? ''}` : null,
    coverage.results_awaiting_final_confirmation ? `${coverage.results_awaiting_final_confirmation} results await final confirmation${coverage.provisionally_finished_results ? `; ${coverage.provisionally_finished_results} are provisionally finished` : ''}.` : null,
    coverage.confirmed_results_not_processed ? `${coverage.confirmed_results_not_processed} confirmed source results still need to enter the processed dataset.` : null,
    run?.status === 'running' ? 'The data update is running. Status refreshes every 30 seconds.' : null,
  ].filter(Boolean) as string[] : [];
  const problems = [...(run?.errors ?? []), ...(coverage?.errors ?? [])];
  return (
    <div className="text-sm">
      {error ? <p role="status" className="mb-3 text-warn">{error}</p> : null}
      {coverage ? (
        <dl className="divide-y divide-line">
          {rows.map(([k, v, note]) => (
            <div key={k} className="flex items-baseline justify-between gap-6 py-2.5">
              <dt className="shrink-0 text-ink-3">{k}</dt>
              <dd className="text-right"><span className="num font-medium text-ink">{v}</span>{note ? <span className="mt-0.5 block text-xs text-ink-3">{note}</span> : null}</dd>
            </div>
          ))}
        </dl>
      ) : !error ? <p className="text-ink-3">Data coverage is not available yet.</p> : null}
      {notes.map((n, i) => <p key={i} className="mt-2 text-ink-2">{n}</p>)}
      {problems.map((m, i) => <p key={i} className="mt-2 text-warn">{m}</p>)}
      <button type="button" onClick={onRefresh} disabled={refreshing}
        className="mt-3 inline-flex items-center gap-2 text-sm font-medium text-ink-2 transition-colors hover:text-ink disabled:opacity-50">
        <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} strokeWidth={1.75} />
        {refreshing ? 'Checking status…' : 'Check again'}
      </button>
    </div>
  );
}

/** The navbar status: a dot and a word, opening the freshness summary in place. */
export function StatusButton({ online, checking, coverage, error, refreshing, onRefresh, onOpenSources }: {
  online: boolean; checking: boolean; coverage: DataCoverage | null; error: string | null;
  refreshing: boolean; onRefresh: () => void; onOpenSources: () => void;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const f = freshness(coverage, error);
  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent | KeyboardEvent) => {
      if (e instanceof KeyboardEvent ? e.key === 'Escape' : !ref.current?.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', close); document.addEventListener('keydown', close);
    return () => { document.removeEventListener('mousedown', close); document.removeEventListener('keydown', close); };
  }, [open]);
  const dot = checking ? 'bg-ink-4' : !online ? 'bg-neg' : f.tone === 'warn' ? 'bg-warn' : 'bg-pos';
  const word = checking ? 'Connecting' : !online ? 'Model offline' : f.headline;
  return (
    <div ref={ref} className="relative">
      <button type="button" onClick={() => setOpen((v) => !v)} aria-expanded={open} aria-haspopup="dialog"
        className="flex items-center gap-2 rounded-full px-2.5 py-1.5 text-xs text-ink-3 transition-colors hover:bg-wash hover:text-ink">
        <span className="relative flex h-2 w-2">
          {online && f.tone === 'ok' && !checking ? <span className="absolute inset-0 animate-ping rounded-full bg-pos opacity-40 [animation-duration:2.4s]" /> : null}
          <span className={`relative h-2 w-2 rounded-full ${dot}`} />
        </span>
        <span className="hidden sm:inline">{word}</span>
        <span className="sm:hidden">{checking ? 'Connecting' : online ? 'Online' : 'Offline'}</span>
      </button>
      {open ? (
        <div role="dialog" aria-label="Data freshness" className="pop-in absolute right-0 top-full z-50 mt-2 w-[min(360px,calc(100vw-32px))] rounded-xl border border-line bg-paper p-4 shadow-[0_12px_32px_-12px_rgba(12,13,14,0.18)]">
          <p className="font-medium text-ink">{online ? 'Prediction service online' : 'Prediction service offline'}</p>
          <p className="mb-2 text-xs text-ink-3">{f.headline}</p>
          <DataStatus coverage={coverage} error={error} refreshing={refreshing} onRefresh={onRefresh} compact />
          <button type="button" onClick={() => { setOpen(false); onOpenSources(); }} className="mt-3 flex w-full items-center justify-between border-t border-line pt-3 text-sm font-medium text-ink transition-colors hover:text-ink-2">
            Sources and coverage by season <ArrowRight className="h-4 w-4" strokeWidth={1.75} />
          </button>
        </div>
      ) : null}
    </div>
  );
}
