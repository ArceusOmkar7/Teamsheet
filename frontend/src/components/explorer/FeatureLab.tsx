/** What shaped forecasts: pre-match evidence and how results split across it. */
import { useMemo } from 'react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, LabelList, ScatterChart, Scatter, ZAxis, CartesianGrid, Cell,
} from 'recharts';
import { Download } from 'lucide-react';
import type { Analysis, FeatureMeta, Options, Row } from './data';
import { useQuery, useParam, qs, num, pct, shortDate, OUTCOME } from './data';
import { ChartFrame, Tip, ValueTable, Segmented, LegendKey, Empty, AXIS, GRID, ANIM } from './charts';
import { FilterBar, Field } from './controls';
import { ErrorNote } from '../ui';

export function FeatureLab({ options }: { options: Options | null }) {
  const [season, setSeason] = useParam('season', '');
  const [team, setTeam] = useParam('team', '');
  const [start, setStart] = useParam('start', '');
  const [end, setEnd] = useParam('end', '');
  const [x, setX] = useParam('x', 'odds_elo_diff');
  const [y, setY] = useParam('y', 'implied_home_prob');
  const [view, setView] = useParam('chart', 'outcomes');
  const [minimum, setMinimum] = useParam('minimum', '');
  const [maximum, setMaximum] = useParam('maximum', '');
  const { data, error, loading } = useQuery<Analysis>(`/api/explorer/analysis?${qs({ season, team, start, end, x, y, minimum, maximum })}`);
  const name = (code: unknown) => options?.names[String(code)] ?? String(code);
  const metrics = useMemo(() => data?.metrics ?? {}, [data]);
  const groups = useMemo(() => {
    const out = new Map<string, [string, FeatureMeta][]>();
    for (const entry of Object.entries(metrics)) out.set(entry[1].group, [...(out.get(entry[1].group) ?? []), entry]);
    return [...out];
  }, [metrics]);
  const mx = metrics[x], my = metrics[y];
  const reset = () => { setTeam(''); setStart(''); setEnd(''); setMinimum(''); setMaximum(''); };

  const exportCsv = () => {
    if (!data) return;
    const cols = [...new Set(['date', 'match_id', 'home_team_id', 'away_team_id', x, y, 'result_label'])];
    const esc = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const csv = [cols.join(','), ...data.records.map((r) => cols.map((c) => esc(r[c])).join(','))].join('\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    const a = document.createElement('a'); a.href = url; a.download = 'teamsheet-features.csv'; a.click(); URL.revokeObjectURL(url);
  };

  const select = (value: string, set: (v: string) => void, label: string) => (
    <Field label={label} className="col-span-2 sm:w-64">
      <select className="field" value={value} onChange={(e) => set(e.target.value)}>
        {groups.length ? groups.map(([group, list]) => (
          <optgroup key={group} label={group}>{list.map(([k, m]) => <option key={k} value={k}>{m.label}</option>)}</optgroup>
        )) : <option value={value}>Loading features…</option>}
      </select>
    </Field>
  );

  return (
    <div>
      <FilterBar options={options} onReset={reset} showVenue={false} f={{ season, setSeason, team, setTeam, venue: '', setVenue: () => undefined, start, setStart, end, setEnd }}>
        {select(x, setX, 'Feature')}
      </FilterBar>
      <p className="mt-4 max-w-2xl text-sm text-ink-3">
        These are numbers available before kick-off for every match from 2020/21. Start with a question; the complete feature list remains above. {mx ? <><span className="font-medium text-ink-2">{mx.label}:</span> {mx.definition}</> : null}
      </p>

      <div className="mt-4 flex flex-wrap gap-x-5 gap-y-2" aria-label="Suggested questions">
        <button type="button" className="border-b border-line pb-1 text-sm text-ink-2 transition-colors hover:border-ink hover:text-ink"
          onClick={() => { setX('odds_elo_diff'); setView('outcomes'); }}>How did team strength shape results?</button>
        <button type="button" className="border-b border-line pb-1 text-sm text-ink-2 transition-colors hover:border-ink hover:text-ink"
          onClick={() => { setX('implied_home_prob'); setView('outcomes'); }}>What did the market expect?</button>
        <button type="button" className="border-b border-line pb-1 text-sm text-ink-2 transition-colors hover:border-ink hover:text-ink"
          onClick={() => { setX('odds_elo_diff'); setY('implied_home_prob'); setView('scatter'); }}>Did strength and the market agree?</button>
      </div>

      <div className="mt-6 flex flex-wrap items-end justify-between gap-3">
        <Segmented label="View" value={view} onChange={setView} options={[{ id: 'outcomes', label: 'Results by feature' }, { id: 'scatter', label: 'Against another feature' }, { id: 'distribution', label: 'Distribution' }]} />
        <div className="flex flex-wrap items-end gap-3">
          <Field label="From value" className="w-28"><input className="field pr-3" style={{ backgroundImage: 'none' }} type="number" value={minimum} onChange={(e) => setMinimum(e.target.value)} placeholder="Any" /></Field>
          <Field label="To value" className="w-28"><input className="field pr-3" style={{ backgroundImage: 'none' }} type="number" value={maximum} onChange={(e) => setMaximum(e.target.value)} placeholder="Any" /></Field>
          <button type="button" className="btn-secondary h-[38px]" disabled={!data} onClick={exportCsv}><Download className="h-3.5 w-3.5" strokeWidth={1.75} />CSV</button>
        </div>
      </div>
      {view === 'scatter' ? <div className="mt-4 grid grid-cols-2 gap-3 sm:flex">{select(y, setY, 'Against')}</div> : null}
      {error ? <div className="mt-6"><ErrorNote message={error} /></div> : null}

      <section className={`mt-8 transition-opacity duration-300 ${loading ? 'opacity-50' : ''}`} aria-busy={loading}>
        {!data ? <div className="skeleton h-[380px] rounded-xl" />
          : !data.records.length ? <Empty>No matches have this feature in the selection. Features start in 2020/21.</Empty>
          : view === 'scatter' && mx && my ? <Relationship data={data} x={x} y={y} mx={mx} my={my} name={name} />
          : view === 'distribution' && mx ? <Distribution data={data} mx={mx} />
          : mx ? <Outcomes data={data} mx={mx} /> : null}
        {data ? <p className="mt-4 text-xs text-ink-3"><span className="num">{data.plotted.toLocaleString()}</span> of <span className="num">{data.total.toLocaleString()}</span> matches in the selection have the values shown. {data.note}</p> : null}
      </section>
    </div>
  );
}

const fmtFeature = (v: number, m: FeatureMeta) => (m.unit === 'probability' ? pct(v) : num(v, Math.abs(v) >= 100 ? 0 : 2));

function Outcomes({ data, mx }: { data: Analysis; mx: FeatureMeta }) {
  const rows = data.outcomes.map((g) => ({ ...g, label: `${fmtFeature(g.from, mx)} to ${fmtFeature(g.to, mx)}` }));
  if (!rows.length) return <Empty>Too few matches to group. Widen the selection.</Empty>;
  const lo = rows[0], hi = rows[rows.length - 1];
  return (
    <ChartFrame title={`How results split by ${mx.label.toLowerCase()}`}
      takeaway={<>Matches grouped into {rows.length} equal-sized bands of this feature. In the lowest band home sides won <span className="num">{pct(lo.home)}</span> and away sides <span className="num">{pct(lo.away)}</span>; in the highest, <span className="num">{pct(hi.home)}</span> and <span className="num">{pct(hi.away)}</span>.</>}
      legend={<><LegendKey colour={OUTCOME.home} label="Home win" /><LegendKey colour={OUTCOME.draw} label="Draw" /><LegendKey colour={OUTCOME.away} label="Away win" /></>}
      source="Descriptive only: a feature that sorts results is not proof that it causes them."
      table={<ValueTable columns={['Band', 'Matches', 'Home win', 'Draw', 'Away win']} rows={rows.map((g) => [g.label, g.count, pct(g.home, 1), pct(g.draw, 1), pct(g.away, 1)])} />}>
      <div className="h-[340px]">
        <ResponsiveContainer>
          <BarChart data={rows} margin={{ top: 8, right: 0, bottom: 8, left: -12 }} barCategoryGap="18%">
            <CartesianGrid {...GRID} />
            <XAxis dataKey="label" {...AXIS} interval={0} tick={{ ...AXIS.tick, fontSize: 10 }} height={36} />
            <YAxis {...AXIS} domain={[0, 1]} tickFormatter={(v) => pct(v)} width={48} />
            <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const g = payload[0].payload as typeof rows[number];
              return <Tip title={`${mx.label}: ${g.label}`} rows={[['Matches', String(g.count)], ['Home win', pct(g.home, 1), OUTCOME.home], ['Draw', pct(g.draw, 1), OUTCOME.draw], ['Away win', pct(g.away, 1), OUTCOME.away]]} />;
            })() : null} />
            {(['home', 'draw', 'away'] as const).map((k, i) => (
              <Bar key={k} dataKey={k} stackId="r" fill={OUTCOME[k]} stroke="#fff" strokeWidth={2} radius={i === 2 ? [4, 4, 0, 0] : 0} maxBarSize={72} isAnimationActive {...ANIM}>
                <LabelList dataKey={k} content={(p) => {
                  const { x, y, width, height, value } = p as { x: number; y: number; width: number; height: number; value: number };
                  return height > 18 && width > 34 ? <text x={x + width / 2} y={y + height / 2 + 4} textAnchor="middle" fontSize={11} fontWeight={600} fill={k === 'draw' ? '#0C0D0E' : '#FFFFFF'}>{pct(value)}</text> : null;
                }} />
              </Bar>
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function Relationship({ data, x, y, mx, my, name }: { data: Analysis; x: string; y: string; mx: FeatureMeta; my: FeatureMeta; name: (c: unknown) => string }) {
  const points = data.records.map((r: Row) => ({ x: Number(r[x]), y: Number(r[y]), r }));
  const big = points.length > 900;
  const colour = (l: unknown) => (l === 'H' ? OUTCOME.home : l === 'A' ? OUTCOME.away : OUTCOME.draw);
  const n = points.length;
  const mean = (k: 'x' | 'y') => points.reduce((s, p) => s + p[k], 0) / n;
  const [ax, ay] = [mean('x'), mean('y')];
  const cov = points.reduce((s, p) => s + (p.x - ax) * (p.y - ay), 0);
  const corr = cov / Math.sqrt(points.reduce((s, p) => s + (p.x - ax) ** 2, 0) * points.reduce((s, p) => s + (p.y - ay) ** 2, 0));
  return (
    <ChartFrame title={`${my.label} against ${mx.label.toLowerCase()}`}
      takeaway={<>Each dot is a match, coloured by its result. Correlation <span className="num">{Number.isFinite(corr) ? corr.toFixed(2) : '–'}</span> {Math.abs(corr) > 0.7 ? '(the two move closely together)' : Math.abs(corr) > 0.3 ? '(a moderate link)' : '(little linear link)'}.</>}
      legend={<><LegendKey colour={OUTCOME.home} label="Home win" /><LegendKey colour={OUTCOME.draw} label="Draw" /><LegendKey colour={OUTCOME.away} label="Away win" /></>}
      source={`${my.label}: ${my.definition}`}
      table={<ValueTable columns={['Date', 'Fixture', mx.label, my.label, 'Result']} rows={points.map((p) => [shortDate(p.r.date), `${name(p.r.home_team_id)} v ${name(p.r.away_team_id)}`, fmtFeature(p.x, mx), fmtFeature(p.y, my), String(p.r.result_label)])} />}>
      <div className="h-[400px] sm:h-[460px]">
        <ResponsiveContainer>
          <ScatterChart margin={{ top: 8, right: 16, bottom: 16, left: 0 }}>
            <CartesianGrid {...GRID} vertical />
            <XAxis type="number" dataKey="x" {...AXIS} domain={['auto', 'auto']} tickFormatter={(v) => fmtFeature(v, mx)} label={{ value: `${mx.label} (${mx.unit})`, position: 'insideBottom', offset: -10, fill: '#666A6E', fontSize: 11 }} />
            <YAxis type="number" dataKey="y" {...AXIS} domain={['auto', 'auto']} tickFormatter={(v) => fmtFeature(v, my)} width={52} />
            <ZAxis range={[big ? 22 : 40, big ? 22 : 40]} />
            <Tooltip cursor={false} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const p = payload[0].payload as typeof points[number];
              return <Tip title={`${name(p.r.home_team_id)} v ${name(p.r.away_team_id)}`} rows={[['Date', shortDate(p.r.date)], [mx.label, fmtFeature(p.x, mx)], [my.label, fmtFeature(p.y, my)], ['Result', String(p.r.result_label), colour(p.r.result_label)]]} />;
            })() : null} />
            <Scatter data={points} isAnimationActive={!big} {...ANIM}>
              {points.map((p, i) => <Cell key={i} fill={colour(p.r.result_label)} fillOpacity={0.6} />)}
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function Distribution({ data, mx }: { data: Analysis; mx: FeatureMeta }) {
  const bins = data.histogram.map((b) => ({ ...b, label: fmtFeature((b.from + b.to) / 2, mx) }));
  const s = data.summary;
  return (
    <ChartFrame title={`Distribution of ${mx.label.toLowerCase()}`}
      takeaway={s ? <>Half of the matches fall between <span className="num">{fmtFeature(s.q25, mx)}</span> and <span className="num">{fmtFeature(s.q75, mx)}</span>; the median is <span className="num">{fmtFeature(s.median, mx)}</span>.</> : null}
      table={<ValueTable columns={['From', 'To', 'Matches']} rows={bins.map((b) => [fmtFeature(b.from, mx), fmtFeature(b.to, mx), b.count])} />}>
      <div className="h-[280px]">
        <ResponsiveContainer>
          <BarChart data={bins} margin={{ top: 8, right: 0, bottom: 4, left: -12 }} barCategoryGap={2}>
            <CartesianGrid {...GRID} />
            <XAxis dataKey="label" {...AXIS} interval="preserveStartEnd" />
            <YAxis {...AXIS} allowDecimals={false} width={44} />
            <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const b = payload[0].payload as typeof bins[number];
              return <Tip title={`${fmtFeature(b.from, mx)} to ${fmtFeature(b.to, mx)}`} rows={[['Matches', String(b.count)]]} />;
            })() : null} />
            <Bar dataKey="count" fill="#0C0D0E" radius={[4, 4, 0, 0]} isAnimationActive {...ANIM}>
              {bins.map((b, i) => <Cell key={i} fill={s && b.to > s.q25 && b.from < s.q75 ? '#0C0D0E' : '#A2A5A8'} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      {s ? (
        <dl className="mt-6 grid grid-cols-3 gap-4 border-t border-line pt-4 sm:grid-cols-6">
          {([['Matches', s.count], ['Lowest', s.min], ['Lower quartile', s.q25], ['Median', s.median], ['Upper quartile', s.q75], ['Highest', s.max]] as [string, number][]).map(([k, v]) => (
            <div key={k}><dt className="text-xs text-ink-3">{k}</dt><dd className="num mt-1 text-[17px] font-medium text-ink">{k === 'Matches' ? v.toLocaleString() : fmtFeature(v, mx)}</dd></div>
          ))}
        </dl>
      ) : null}
      <p className="mt-3 text-xs text-ink-3">Dark bars hold the middle half of matches (between the quartiles).</p>
    </ChartFrame>
  );
}
