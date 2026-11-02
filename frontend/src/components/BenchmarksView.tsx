import React, { useMemo, useState } from 'react';
import type { BenchmarkMetric, SystemOverview } from '../types';
import { ArrowDown, ArrowUp } from 'lucide-react';
import { LoadingNote, PageHeader, Section, SectionTitle } from './ui';

interface BenchmarksViewProps {
  overview: SystemOverview | null;
}

type MetricKey = 'log_loss' | 'brier_score' | 'ece' | 'accuracy_pct' | 'macro_f1_pct' | 'draw_recall_pct';

const COLUMNS: { key: MetricKey; label: string; lowerIsBetter: boolean; pct?: boolean; digits: number }[] = [
  { key: 'log_loss', label: 'Log loss', lowerIsBetter: true, digits: 4 },
  { key: 'brier_score', label: 'Brier', lowerIsBetter: true, digits: 4 },
  { key: 'ece', label: 'Calibration error', lowerIsBetter: true, digits: 4 },
  { key: 'accuracy_pct', label: 'Accuracy', lowerIsBetter: false, pct: true, digits: 1 },
  { key: 'macro_f1_pct', label: 'Macro F1', lowerIsBetter: false, pct: true, digits: 1 },
  { key: 'draw_recall_pct', label: 'Draw recall', lowerIsBetter: false, pct: true, digits: 1 },
];

const isProduction = (b: BenchmarkMetric) => b.model_name === 'odds_elo_score_model';
const isMarket = (b: BenchmarkMetric) => b.model_name.includes('market');

const cleanName = (b: BenchmarkMetric) =>
  b.display_name
    .replace(/\s*\(SOTA Production\)/i, '')
    .replace(/\(Temp Scaled\)/i, '(temperature scaled)')
    .replace(/\(Baseline\)/i, '');

const fmt = (v: number | null | undefined, digits: number, pct?: boolean) =>
  typeof v === 'number' ? `${v.toFixed(digits)}${pct ? '%' : ''}` : '—';

/** One comparison line between the production model and the market, worded from the numbers. */
function compare(model: BenchmarkMetric, market: BenchmarkMetric, key: MetricKey, label: string, lowerIsBetter: boolean, digits: number, pct?: boolean) {
  const a = model[key];
  const b = market[key];
  if (typeof a !== 'number' || typeof b !== 'number') return null;
  const modelBetter = lowerIsBetter ? a < b : a > b;
  return { label, model: fmt(a, digits, pct), market: fmt(b, digits, pct), modelBetter, tie: a === b };
}

export const BenchmarksView: React.FC<BenchmarksViewProps> = ({ overview }) => {
  const [sortKey, setSortKey] = useState<MetricKey>('log_loss');
  const [sortAsc, setSortAsc] = useState<boolean>(true);

  // Only rows that are 1X2 classifiers (the goal-difference regressor has no log loss).
  const rows = useMemo(
    () => (overview?.model_benchmarks ?? []).filter((b) => typeof b.log_loss === 'number'),
    [overview],
  );

  const sorted = useMemo(() => {
    const out = [...rows];
    out.sort((x, y) => {
      const a = x[sortKey];
      const b = y[sortKey];
      if (typeof a !== 'number') return 1;
      if (typeof b !== 'number') return -1;
      return sortAsc ? a - b : b - a;
    });
    return out;
  }, [rows, sortKey, sortAsc]);

  // Best value per column, computed once (n is tiny).
  const best = useMemo(() => {
    const m: Partial<Record<MetricKey, number>> = {};
    for (const c of COLUMNS) {
      const vals = rows.map((r) => r[c.key]).filter((v): v is number => typeof v === 'number');
      if (vals.length) m[c.key] = c.lowerIsBetter ? Math.min(...vals) : Math.max(...vals);
    }
    return m;
  }, [rows]);

  if (!overview) {
    return <LoadingNote message="Loading benchmark results…" />;
  }

  const production = rows.find(isProduction);
  const market = rows.find(isMarket);
  const comparisons =
    production && market
      ? COLUMNS.slice(0, 5)
          .map((c) => compare(production, market, c.key, c.label, c.lowerIsBetter, c.digits, c.pct))
          .filter((c): c is NonNullable<typeof c> => c !== null)
      : [];

  const { total_matches, seasons } = overview;

  const onSort = (key: MetricKey) => {
    const col = COLUMNS.find((c) => c.key === key)!;
    if (key === sortKey) setSortAsc((s) => !s);
    else {
      setSortKey(key);
      setSortAsc(col.lowerIsBetter);
    }
  };

  return (
    <div>
      <PageHeader title="Benchmarks">
        How the model scores on an untouched holdout season, next to the market benchmark's pre-closing odds (collected Friday/Tuesday). Trained on earlier seasons only, so nothing
        from the future leaks into the test.
      </PageHeader>

      {production && market ? (
        <div className="grid grid-cols-1 gap-12 pb-16 lg:grid-cols-12 lg:gap-16">
          <div className="lg:col-span-6">
            <div className="flex items-end gap-4">
              <span className="num text-[3.5rem] font-semibold leading-none tracking-display text-ink">{fmt(production.log_loss, 4)}</span>
              <span className="pb-2 text-sm text-ink-3">holdout log loss, {cleanName(production)}</span>
            </div>
            <p className="mt-5 max-w-md text-[15px] leading-relaxed text-ink-2">
              {(production.log_loss ?? 0) <= (market.log_loss ?? 0)
                ? `Ahead of the pre-closing market benchmark by ${((market.log_loss ?? 0) - (production.log_loss ?? 0)).toFixed(4)} on log loss.`
                : `The pre-closing market benchmark still leads on log loss, by ${((production.log_loss ?? 0) - (market.log_loss ?? 0)).toFixed(4)}.`}{' '}
              Lower is better; it rewards probabilities that are both confident and right.
            </p>
          </div>

          <div className="lg:col-span-6">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-line text-left">
                  <th className="label py-2.5 font-medium">Metric</th>
                  <th className="label py-2.5 text-right font-medium">Model</th>
                  <th className="label py-2.5 text-right font-medium">Market benchmark</th>
                </tr>
              </thead>
              <tbody>
                {comparisons.map((c) => (
                  <tr key={c.label} className="border-b border-line/70">
                    <td className="py-3 text-ink-2">{c.label}</td>
                    <td className={`num py-3 text-right ${c.modelBetter && !c.tie ? 'font-medium text-ink' : 'text-ink-3'}`}>
                      {c.model}
                      {c.modelBetter && !c.tie ? <span className="ml-2 inline-block h-2 w-2 rounded-full border-[1.5px] border-lime align-middle" title="Model better" /> : null}
                    </td>
                    <td className={`num py-3 text-right ${!c.modelBetter && !c.tie ? 'font-medium text-ink' : 'text-ink-3'}`}>{c.market}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-3 text-xs text-ink-3">The better value in each row is set in full ink.</p>
          </div>
        </div>
      ) : null}

      <Section>
        <SectionTitle title="Every model on the holdout">Select a column to sort. Best value per column in bold.</SectionTitle>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-sm">
            <thead>
              <tr className="border-b border-line text-left">
                <th className="label py-2.5 pr-4 font-medium">Model</th>
                {COLUMNS.map((c) => (
                  <th key={c.key} className="py-2.5 pl-4 text-right" aria-sort={sortKey === c.key ? (sortAsc ? 'ascending' : 'descending') : 'none'}>
                    <button
                      type="button"
                      onClick={() => onSort(c.key)}
                      className={`label inline-flex items-center gap-1 font-medium transition-colors hover:text-ink ${sortKey === c.key ? 'text-ink' : ''}`}
                    >
                      {c.label}
                      {sortKey === c.key ? (sortAsc ? <ArrowUp className="h-3 w-3" /> : <ArrowDown className="h-3 w-3" />) : null}
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sorted.map((b) => (
                <tr key={b.model_name} className={`border-b border-line/70 ${isProduction(b) ? 'bg-paper' : ''}`}>
                  <td className="py-3 pr-4">
                    <span className="flex items-center gap-2 text-ink">
                      {isProduction(b) ? <span className="h-2.5 w-2.5 rounded-full border-2 border-lime" title="Production model" /> : null}
                      <span className={isProduction(b) ? 'font-medium' : ''}>{cleanName(b)}</span>
                      {isProduction(b) ? <span className="text-xs text-ink-3">in production</span> : null}
                      {isMarket(b) ? <span className="text-xs text-ink-3">market</span> : null}
                    </span>
                  </td>
                  {COLUMNS.map((c) => {
                    const v = b[c.key];
                    const isBest = typeof v === 'number' && v === best[c.key];
                    return (
                      <td key={c.key} className={`num py-3 pl-4 text-right ${isBest ? 'font-semibold text-ink' : 'text-ink-2'}`}>
                        {fmt(v, c.digits, c.pct)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <Section className="pb-4">
        <SectionTitle title="How it is built" />
        <dl className="grid grid-cols-1 gap-x-12 gap-y-8 md:grid-cols-3">
          <div>
            <dt className="font-medium text-ink">One rating, a score model</dt>
            <dd className="mt-2 text-sm leading-relaxed text-ink-3">
              Each club has an Elo rating that moves toward the pre-match odds of every game it has played, never the odds of the game being
              predicted. Home and away goals follow Poisson distributions set by the rating gap, with a fitted extra share for draws.
            </dd>
          </div>
          <div>
            <dt className="font-medium text-ink">Chosen by a pre-registered test</dt>
            <dd className="mt-2 text-sm leading-relaxed text-ink-3">
              It replaced the tree ensemble after beating it on four earlier seasons, in a test whose rules were committed before any score
              was computed. The ensemble stays in the table for comparison.
            </dd>
          </div>
          <div>
            <dt className="font-medium text-ink">One forecast for both horizons</dt>
            <dd className="num mt-2 text-sm leading-relaxed text-ink-3">
              Match probabilities use only the rating, so they are the same 24 hours and one hour before kick-off. Confirmed line-ups are
              not supplied by the current sources. The database holds {total_matches.toLocaleString()} matches across {seasons.length} seasons.
            </dd>
          </div>
        </dl>
      </Section>
    </div>
  );
};
