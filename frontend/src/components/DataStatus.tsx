import type { DataCoverage } from '../types';

function formatTime(value?: string | null) {
  if (!value) return 'No recorded check';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Unknown' : new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium', timeStyle: 'short', timeZoneName: undefined,
  }).format(date);
}

export function DataStatus({ coverage, error, refreshing, onRefresh }: {
  coverage: DataCoverage | null;
  error: string | null;
  refreshing: boolean;
  onRefresh: () => void;
}) {
  const run = coverage?.last_ingestion;
  return (
    <aside aria-label="Data freshness" className="mb-10 border-y border-line py-4 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="font-medium text-ink">Data freshness</h2>
        <button type="button" onClick={onRefresh} disabled={refreshing}
          className="text-ink-2 underline underline-offset-4 disabled:opacity-50">
          {refreshing ? 'Checking status…' : 'Refresh status'}
        </button>
      </div>
      {error ? <p role="status" className="mt-3 text-warn">{error}</p> : null}
      {coverage ? (
        <>
          <dl className="mt-3 grid gap-4 sm:grid-cols-3">
            <div><dt className="text-ink-3">Last ingestion check (local time)</dt>
              <dd className="mt-1 text-ink">{formatTime(run?.completed_at_utc ?? run?.started_at_utc)}</dd>
              {run ? <dd className="mt-1 text-xs text-ink-3">{run.status}</dd> : null}</div>
            <div><dt className="text-ink-3">Latest processed result</dt>
              <dd className="num mt-1 text-ink">{coverage.latest_result_date ?? 'Unavailable'}</dd></div>
            <div><dt className="text-ink-3">Coverage</dt>
              <dd className={`mt-1 ${coverage.processed_data_complete ? 'text-ink' : 'text-warn'}`}>
                {coverage.status === 'unverified' ? 'Unverified' : coverage.processed_data_complete ? 'Complete' : 'Incomplete'}
                {coverage.processed_matches !== undefined ? ` · ${coverage.processed_matches} processed matches this season` : ''}
              </dd></div>
          </dl>
          {coverage.understat_results_not_in_processed ? (
            <p className="mt-3 max-w-prose text-ink-2">
              {coverage.understat_results_not_in_processed} additional Understat results are outside the processed dataset.
              {' '}{coverage.source_gap_reason}
            </p>
          ) : null}
          {run?.status === 'running' ? <p role="status" className="mt-3 text-ink-2">Ingestion is running. Status refreshes every 30 seconds.</p> : null}
          {run?.errors?.map((message, index) => <p key={`run-${index}`} className="mt-2 text-warn">{message}</p>)}
          {coverage.errors.map((message, index) => <p key={`coverage-${index}`} className="mt-2 text-warn">{message}</p>)}
        </>
      ) : !error ? <p className="mt-3 text-ink-3">Coverage status is not available yet.</p> : null}
    </aside>
  );
}
