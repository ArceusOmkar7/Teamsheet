/** Matches: each result beside what the market expected, and a full match sheet on demand. */
import React, { Fragment, useEffect, useState } from 'react';
import { Search, ChevronDown, Download } from 'lucide-react';
import type { Options, QueryResult, Row } from './data';
import { useQuery, useParam, qs, num, pct, shortDate } from './data';
import { Segmented, Empty } from './charts';
import { FilterBar, Field } from './controls';
import { KitStrip, ErrorNote } from '../ui';
import { Managers } from '../Identity';
import { getClubBranding, pairColours } from '../../utils/teamUtils';

const PAGE = 30;

export function MatchesPanel({ options }: { options: Options | null }) {
  const [season, setSeason] = useParam('season', options?.seasons[0] ?? '');
  const [team, setTeam] = useParam('team', '');
  const [venue, setVenue] = useParam('venue', '');
  const [start, setStart] = useParam('start', '');
  const [end, setEnd] = useParam('end', '');
  const [order, setOrder] = useParam('order', 'latest');
  const [search, setSearch] = useParam('q', '');
  const [typed, setTyped] = useState(search);
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState<string | null>(null);
  // Debounce typing so each keystroke does not query the archive.
  useEffect(() => { const t = window.setTimeout(() => { setSearch(typed); setOffset(0); }, 280); return () => window.clearTimeout(t); }, [typed, setSearch]);

  const base = { mode: 'matches', season, team, venue, start, end, search, sort_by: order === 'upset' ? 'upset' : '' };
  const list = useQuery<QueryResult>(`/api/explorer/query?${qs({ ...base, limit: PAGE, offset })}`);
  const rows = list.data?.rows ?? [];
  const name = (code: unknown) => options?.names[String(code)] ?? getClubBranding(String(code)).name;
  const onFilter = (set: (v: string) => void) => (v: string) => { set(v); setOffset(0); setOpen(null); };
  const reset = () => { setTeam(''); setVenue(''); setStart(''); setEnd(''); setTyped(''); setOffset(0); setOpen(null); };

  return (
    <div>
      <FilterBar options={options} onReset={reset} f={{ season, setSeason: onFilter(setSeason), team, setTeam: onFilter(setTeam), venue, setVenue: onFilter(setVenue), start, setStart: onFilter(setStart), end, setEnd: onFilter(setEnd) }}>
        <Field label="Search clubs, referee or date" className="col-span-2 sm:w-64">
          <span className="relative block">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-4" strokeWidth={1.75} />
            <input type="search" className="field pl-9 pr-3" style={{ backgroundImage: 'none' }} placeholder="e.g. Arsenal, M Oliver" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </span>
        </Field>
      </FilterBar>
      {venue && !team ? <p className="mt-3 text-xs text-ink-3">Home or away applies once a club is chosen.</p> : null}

      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        <Segmented label="Order" value={order} onChange={onFilter(setOrder)} options={[{ id: 'latest', label: 'Latest first' }, { id: 'upset', label: 'Biggest upsets' }]} />
        <span className="num text-sm text-ink-3">{(list.data?.total_matched ?? 0).toLocaleString()} matches</span>
      </div>
      <p className="mt-3 max-w-2xl text-sm text-ink-3">
        {order === 'upset' ? 'Sorted by how unlikely the result looked: the probability pre-closing market odds gave the outcome that happened, margin removed.' : 'The bar under each score is what pre-closing market odds expected (home, draw, away), margin removed. Open a match for its full sheet.'}
      </p>
      {list.error ? <div className="mt-6"><ErrorNote message={list.error} /></div> : null}

      <ol className={`mt-6 border-t border-line transition-opacity duration-300 ${list.loading ? 'opacity-50' : ''}`} aria-busy={list.loading}>
        {rows.map((m, i) => {
          const id = String(m.match_id);
          const isOpen = open === id;
          const prevDate = i > 0 ? rows[i - 1].date : null;
          return (
            <Fragment key={id}>
              {order === 'latest' && m.date !== prevDate ? <li className="label pb-1 pt-5" aria-hidden="true">{shortDate(m.date)}</li> : null}
              <li className={`border-b border-line/70 transition-opacity ${open && !isOpen ? 'opacity-60 hover:opacity-100' : ''}`}>
                <button type="button" onClick={() => setOpen(isOpen ? null : id)} aria-expanded={isOpen}
                  className={`grid w-full grid-cols-[1fr_auto_1fr_20px] items-center gap-3 px-1 py-3 text-left transition-colors sm:grid-cols-[1fr_auto_1fr_160px_20px] sm:gap-5 ${isOpen ? 'bg-wash' : 'hover:bg-wash/60'}`}>
                  <span className="flex min-w-0 items-center justify-end gap-2.5 text-right">
                    <span className={`truncate ${m.result_label === 'H' ? 'font-semibold text-ink' : 'text-ink-2'}`}>{name(m.home_team_id)}</span><KitStrip club={String(m.home_team_id)} />
                  </span>
                  <span className="min-w-[72px] text-center">
                    <span className="num block text-lg font-semibold tracking-heading text-ink">{num(m.home_goals, 0)}–{num(m.away_goals, 0)}</span>
                    {m.home_xg != null ? <span className="num block text-[11px] text-ink-3">xG {num(m.home_xg, 1)}–{num(m.away_xg, 1)}</span> : null}
                  </span>
                  <span className="flex min-w-0 items-center gap-2.5">
                    <KitStrip club={String(m.away_team_id)} /><span className={`truncate ${m.result_label === 'A' ? 'font-semibold text-ink' : 'text-ink-2'}`}>{name(m.away_team_id)}</span>
                  </span>
                  <span className="col-span-4 sm:col-span-1">
                    <MarketStrip m={m} />
                    {order === 'upset' ? <span className="num mt-1 block text-[11px] text-ink-3">{shortDate(m.date)} · market gave this result {pct(m.result_market_prob)}</span> : null}
                  </span>
                  <ChevronDown className={`h-4 w-4 text-ink-4 transition-transform duration-200 max-sm:row-start-1 max-sm:col-start-4 ${isOpen ? 'rotate-180' : ''}`} strokeWidth={1.75} />
                </button>
                {isOpen ? <div className="unfold pb-6 pt-2"><MatchSheet m={m} name={name} /></div> : null}
              </li>
            </Fragment>
          );
        })}
      </ol>
      {!rows.length && !list.loading ? <div className="mt-6"><Empty>No matches fit. Clear the search or pick another season.</Empty></div> : null}
      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
        <a className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-2 hover:text-ink" href={`/api/explorer/query?${qs({ ...base, export: true })}`}>
          <Download className="h-3.5 w-3.5" strokeWidth={1.75} /> Download all matching matches with statistics and odds (CSV)
        </a>
        <div className="flex items-center gap-2">
          <button className="btn-secondary py-1.5" disabled={offset === 0 || list.loading} onClick={() => { setOffset(Math.max(0, offset - PAGE)); setOpen(null); }}>Previous</button>
          <span className="num px-2 text-sm text-ink-3">{rows.length ? offset + 1 : 0}–{offset + rows.length} of {list.data?.total_matched ?? 0}</span>
          <button className="btn-secondary py-1.5" disabled={list.loading || offset + PAGE >= (list.data?.total_matched ?? 0)} onClick={() => { setOffset(offset + PAGE); setOpen(null); }}>Next</button>
        </div>
      </div>
    </div>
  );
}

function MarketStrip({ m }: { m: Row }) {
  const p = [m.market_home_prob, m.market_draw_prob, m.market_away_prob].map(Number);
  if (!p.every(Number.isFinite)) return <span className="text-[11px] text-ink-4">No pre-closing odds</span>;
  const { first, second } = pairColours(String(m.home_team_id), String(m.away_team_id));
  const won = { H: 0, D: 1, A: 2 }[String(m.result_label) as 'H' | 'D' | 'A'];
  return (
    <span className="flex h-2 gap-[2px]" role="img" aria-label={`Market: home ${pct(p[0])}, draw ${pct(p[1])}, away ${pct(p[2])}`}>
      {[first, '#D3D3CF', second].map((c, k) => (
        <span key={k} className="h-full rounded-full transition-[width] duration-700 ease-out" style={{ width: `${p[k] * 100}%`, backgroundColor: c, opacity: k === won ? 1 : 0.35 }} title={`${['Home', 'Draw', 'Away'][k]} ${pct(p[k])}`} />
      ))}
    </span>
  );
}

const STAT_ROWS: [string, string, string][] = [
  ['Shots', 'home_shots', 'away_shots'], ['Shots on target', 'home_shots_on_target', 'away_shots_on_target'],
  ['Corners', 'home_corners', 'away_corners'], ['Fouls', 'home_fouls', 'away_fouls'],
  ['Yellow cards', 'home_yellow_cards', 'away_yellow_cards'], ['Red cards', 'home_red_cards', 'away_red_cards'],
];
const BOOKS: [string, string][] = [['Market benchmark pre-closing', 'b365_'], ['Market benchmark closing', 'b365_close_'], ['Market average pre-closing', 'avg_'], ['Market average closing', 'avg_close_'], ['Pinnacle closing', 'pinnacle_close_']];

function MatchSheet({ m, name }: { m: Row; name: (c: unknown) => string }) {
  const { first, second } = pairColours(String(m.home_team_id), String(m.away_team_id));
  const stats: [string, number, number][] = [
    ...(m.home_xg != null ? [['Expected goals', Number(m.home_xg), Number(m.away_xg)] as [string, number, number]] : []),
    ...STAT_ROWS.filter(([, h]) => m[h] != null).map(([l, h, a]) => [l, Number(m[h]), Number(m[a])] as [string, number, number]),
  ];
  const books = BOOKS.filter(([, p]) => m[`${p}home`] != null);
  const fair = (prefix: string) => {
    const inv = ['home', 'draw', 'away'].map((s) => 1 / Number(m[`${prefix}${s}`]));
    const total = inv.reduce((a, b) => a + b, 0);
    return { probs: inv.map((v) => v / total), margin: total - 1 };
  };
  const context: [string, React.ReactNode][] = [
    ['Half-time', m.home_ht_goals != null ? `${num(m.home_ht_goals, 0)}–${num(m.away_ht_goals, 0)}` : null],
    ['Referee', m.referee],
    ['Kick-off', m.kickoff_time ? `${shortDate(m.date)}, ${m.kickoff_time}` : shortDate(m.date)],
    ['Weather at kick-off', m.weather_temp_c != null ? `${num(m.weather_temp_c, 1)}°C · ${num(m.weather_rain, 1)} mm rain · wind ${num(m.weather_wind_kmh, 0)} km/h` : null],
    ['Over/under 2.5 (market average)', m.avg_over_2_5 != null ? `${num(m.avg_over_2_5, 2)} / ${num(m.avg_under_2_5, 2)} · ${Number(m.home_goals) + Number(m.away_goals) > 2.5 ? 'over' : 'under'} landed` : null],
  ].filter(([, v]) => v != null && v !== '') as [string, React.ReactNode][];
  return (
    <div className="grid gap-8 px-1 lg:grid-cols-2">
      <div className="lg:col-span-2"><Managers home={String(m.home_team_id)} away={String(m.away_team_id)} date={String(m.date)} /></div>
      <div>
        <h4 className="text-sm font-medium text-ink">Match statistics</h4>
        {stats.length ? (
          <dl className="mt-3 space-y-3">
            {stats.map(([label, h, a]) => {
              const total = h + a || 1;
              return (
                <div key={label}>
                  <div className="flex justify-between text-sm"><span className="num font-medium text-ink">{num(h, label === 'Expected goals' ? 2 : 0)}</span><dt className="text-ink-3">{label}</dt><span className="num font-medium text-ink">{num(a, label === 'Expected goals' ? 2 : 0)}</span></div>
                  <dd className="mt-1.5 flex h-1.5 gap-[2px]" aria-hidden="true">
                    <span className="rounded-full transition-[width] duration-700 ease-out" style={{ width: `${(100 * h) / total}%`, backgroundColor: first, opacity: h >= a ? 1 : 0.45 }} />
                    <span className="rounded-full transition-[width] duration-700 ease-out" style={{ width: `${(100 * a) / total}%`, backgroundColor: second, opacity: a >= h ? 1 : 0.45 }} />
                  </dd>
                </div>
              );
            })}
          </dl>
        ) : <p className="mt-3 text-sm text-ink-3">No match statistics recorded.</p>}
        {context.length ? (
          <dl className="mt-6 divide-y divide-line border-t border-line">
            {context.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2.5 text-sm"><dt className="text-ink-3">{k}</dt><dd className="num text-right text-ink">{v}</dd></div>)}
          </dl>
        ) : null}
      </div>
      <div>
        <h4 className="text-sm font-medium text-ink">What the odds said</h4>
        {books.length ? (
          <table className="mt-3 w-full text-sm">
            <thead><tr className="text-right"><th className="label py-2 text-left">Source</th><th className="label px-2 py-2">{name(m.home_team_id)}</th><th className="label px-2 py-2">Draw</th><th className="label px-2 py-2">{name(m.away_team_id)}</th><th className="label py-2 pl-2">Margin</th></tr></thead>
            <tbody>
              {books.map(([label, p]) => {
                const f = fair(p);
                return (
                  <tr key={p} className="border-t border-line/70 text-right">
                    <td className="py-2.5 text-left text-ink-2">{label}</td>
                    {['home', 'draw', 'away'].map((s, k) => (
                      <td key={s} className="num px-2 py-2.5">
                        <span className={`${({ H: 0, D: 1, A: 2 } as Record<string, number>)[String(m.result_label)] === k ? 'font-semibold text-ink' : 'text-ink-2'}`}>{num(m[`${p}${s}`], 2)}</span>
                        <span className="block text-[11px] text-ink-3">{pct(f.probs[k])}</span>
                      </td>
                    ))}
                    <td className="num py-2.5 pl-2 text-ink-3">{pct(f.margin, 1)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        ) : <p className="mt-3 text-sm text-ink-3">No odds recorded for this match.</p>}
        <p className="mt-3 text-xs text-ink-3">Decimal odds from Football-Data, with the fair probability (margin removed proportionally) beneath. The bold price is the result that happened. Market average and market benchmark closing prices start in 2019/20; Pinnacle closing in 2012/13.</p>
        <p className="mt-4 flex items-center gap-3 text-xs text-ink-3">
          <span>Result: {({ H: `${name(m.home_team_id)} win`, D: 'Draw', A: `${name(m.away_team_id)} win` } as Record<string, string>)[String(m.result_label)]}</span>
          {m.result_market_prob != null ? <span>· pre-closing odds gave it {pct(m.result_market_prob)}</span> : null}
        </p>
      </div>
    </div>
  );
}
