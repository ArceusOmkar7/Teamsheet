/** Players: who leads, who finishes above their chances, and one player's season in depth. */
import React, { Fragment, useEffect, useMemo, useState } from 'react';
import {
  ResponsiveContainer, BarChart, Bar, Cell, XAxis, YAxis, Tooltip, LabelList, ScatterChart, Scatter, ZAxis,
  ReferenceLine, CartesianGrid, LineChart, Line,
} from 'recharts';
import { Search, X, ChevronDown, Download } from 'lucide-react';
import type { Options, QueryResult, Row } from './data';
import { useQuery, useParam, qs, num, signed, seasonLabel, shortDate, STATS, PLAYER_STATS, ROLE_LABELS } from './data';
import { ChartFrame, Tip, ValueTable, Segmented, LegendKey, Empty, AXIS, GRID, ANIM } from './charts';
import { FilterBar, Field } from './controls';
import { ErrorNote } from '../ui';
import { PersonPhoto } from '../Identity';
import { getClubBranding, inkOn } from '../../utils/teamUtils';

const PAGE = 25;

export function PlayersPanel({ options }: { options: Options | null }) {
  const latest = options?.seasons[0] ?? '';
  const [season, setSeason] = useParam('season', latest);
  const [team, setTeam] = useParam('team', '');
  const [venue, setVenue] = useParam('venue', '');
  const [start, setStart] = useParam('start', '');
  const [end, setEnd] = useParam('end', '');
  const [role, setRole] = useParam('role', '');
  const [stat, setStat] = useParam('stat', 'goals');
  const [per90, setPer90] = useParam('per90', '');
  const [minimum, setMinimum] = useParam('min', '450');
  const [chart, setChart] = useParam('chart', 'leaders');
  const [search, setSearch] = useParam('q', '');
  const [typed, setTyped] = useState(search);
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState<string | null>(null);

  // Debounce typing so each keystroke does not query the archive.
  useEffect(() => { const t = window.setTimeout(() => { setSearch(typed); setOffset(0); }, 280); return () => window.clearTimeout(t); }, [typed, setSearch]);

  const key = PLAYER_STATS.includes(stat) ? stat : 'goals';
  const base = { mode: 'players', season, team, venue, start, end, role, search, minimum_minutes: minimum, per90: per90 === '1' };
  const list = useQuery<QueryResult>(`/api/explorer/query?${qs({ ...base, sort_by: key, limit: PAGE, offset })}`);
  const finishing = useQuery<QueryResult>(chart === 'finishing' ? `/api/explorer/query?${qs({ ...base, per90: false, sort_by: 'xg', limit: 60 })}` : null);
  const name = (code: unknown) => options?.names[String(code)] ?? getClubBranding(String(code)).name;
  const rows = list.data?.rows ?? [];
  const meta = STATS[key];
  const rate = per90 === '1';
  const leader = offset === 0 ? rows[0] : undefined;
  const reset = () => { setTeam(''); setVenue(''); setStart(''); setEnd(''); setRole(''); setTyped(''); setMinimum('450'); setPer90(''); setOffset(0); setOpen(null); };
  const onFilter = <T,>(set: (v: T) => void) => (v: T) => { set(v); setOffset(0); setOpen(null); };

  return (
    <div>
      <FilterBar options={options} onReset={reset} f={{ season, setSeason: onFilter(setSeason), team, setTeam: onFilter(setTeam), venue, setVenue: onFilter(setVenue), start, setStart: onFilter(setStart), end, setEnd: onFilter(setEnd) }}>
        <Field label="Role" className="sm:w-52">
          <select className="field" value={role} onChange={(e) => onFilter(setRole)(e.target.value)}>
            <option value="">All roles</option>
            {options?.roles.map((r) => <option key={r} value={r}>{ROLE_LABELS[r] ?? r}</option>)}
          </select>
        </Field>
        <Field label="Find a player" className="col-span-2 sm:w-56">
          <span className="relative block">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-4" strokeWidth={1.75} />
            <input type="search" className="field pl-9 pr-3" style={{ backgroundImage: 'none' }} placeholder="Name" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </span>
        </Field>
      </FilterBar>

      <div className="mt-5 flex flex-wrap items-end gap-3">
        <Field label="Rank by" className="w-52">
          <select className="field" value={key} onChange={(e) => { setStat(e.target.value); setOffset(0); }}>
            {PLAYER_STATS.map((s) => <option key={s} value={s}>{STATS[s].label}</option>)}
          </select>
        </Field>
        <Field label="Minimum minutes" className="w-36">
          <select className="field" value={minimum} onChange={(e) => onFilter(setMinimum)(e.target.value)}>
            {['0', '450', '900', '1350', '1800', '2700'].map((m) => <option key={m} value={m}>{m === '0' ? 'Any' : `${m}+`}</option>)}
          </select>
        </Field>
        <Segmented label="Totals or rates" value={rate ? 'r' : 't'} onChange={(v) => onFilter(setPer90)(v === 'r' ? '1' : '')} options={[{ id: 't', label: 'Totals' }, { id: 'r', label: 'Per 90 minutes' }]} />
      </div>
      <p className="mt-3 max-w-2xl text-sm text-ink-3">{meta.definition}{rate ? ' Per 90 = 90 × total ÷ minutes played, so a minimum-minutes filter keeps cameo appearances from topping the list.' : ''}</p>

      {list.error ? <div className="mt-6"><ErrorNote message={list.error} /></div> : null}

      {leader ? (
        <p className="mt-8 max-w-3xl text-[22px] font-semibold leading-snug tracking-heading text-ink sm:text-[26px]">
          {leader.label} {rate ? 'leads the rate' : 'leads'}{season ? ` in ${seasonLabel(season)}` : ''}: <span className="num">{num(leader[key], rate ? 2 : 1)}</span> {meta.label.toLowerCase()}{rate ? ' per 90' : ''}
          {key === 'goals' && leader.xg != null ? <> from <span className="num">{num(leader.xg, rate ? 2 : 1)}</span> xG</> : null}.
        </p>
      ) : null}

      <section className="mt-8">
        <div className="mb-6"><Segmented label="Chart" value={chart} onChange={setChart} options={[{ id: 'leaders', label: 'Leaders' }, { id: 'finishing', label: 'Finishing' }]} /></div>
        {chart === 'finishing' ? <Finishing data={finishing.data?.rows ?? []} loading={finishing.loading} name={name} />
          : <Leaders rows={rows.slice(0, 15)} stat={key} rate={rate} name={name} />}
      </section>

      <section className={`mt-10 border-t border-line pt-6 transition-opacity duration-300 ${list.loading ? 'opacity-50' : ''}`} aria-busy={list.loading}>
        <div className="mb-3 flex flex-wrap items-baseline justify-between gap-3">
          <h3 className="text-[17px] font-semibold tracking-heading text-ink">All matching players</h3>
          <span className="num text-sm text-ink-3">{(list.data?.total_matched ?? 0).toLocaleString()} players · {(list.data?.observations ?? 0).toLocaleString()} appearances</span>
        </div>
        <table className="w-full text-sm">
          <thead>
            <tr className="text-right">
              <th className="label w-8 py-2 text-left">#</th>
              <th className="label py-2 text-left">Player</th>
              <th className="label hidden px-2 py-2 sm:table-cell">Apps</th>
              <th className="label hidden px-2 py-2 sm:table-cell">Minutes</th>
              <th className="label px-2 py-2 text-ink">{meta.short ?? meta.label}{rate ? ' /90' : ''}</th>
              {key !== 'goals' ? <th className="label hidden px-2 py-2 md:table-cell">Goals</th> : null}
              {key !== 'xg' ? <th className="label hidden px-2 py-2 md:table-cell">xG</th> : null}
              {key !== 'assists' ? <th className="label hidden px-2 py-2 md:table-cell">Assists</th> : null}
              <th className="w-8" />
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => {
              const id = String(r.entity);
              const isOpen = open === id;
              return (
                <Fragment key={id}>
                  <tr onClick={() => setOpen(isOpen ? null : id)} className={`cursor-pointer border-t border-line/70 text-right transition-colors ${isOpen ? 'bg-wash' : 'hover:bg-wash/70'} ${open && !isOpen ? 'opacity-60' : ''}`}>
                    <td className="num py-2.5 text-left text-ink-3">{offset + i + 1}</td>
                    <td className="py-2.5 text-left">
                      <button type="button" aria-expanded={isOpen} className="flex items-center gap-2.5 text-left">
                        <PersonPhoto id={String(r.entity)} className="h-8 w-8" />
                        <span><span className="font-medium text-ink">{r.label}</span><span className="block text-xs text-ink-3">{name(r.club)} · {ROLE_LABELS[String(r.role)] ?? r.role ?? 'Role unknown'}</span></span>
                      </button>
                    </td>
                    <td className="num hidden px-2 py-2.5 text-ink-2 sm:table-cell">{num(r.appearances, 0)}</td>
                    <td className="num hidden px-2 py-2.5 text-ink-2 sm:table-cell">{num(r.minutes, 0)}</td>
                    <td className="num px-2 py-2.5 font-semibold text-ink">{num(r[key], rate ? 2 : 2)}</td>
                    {key !== 'goals' ? <td className="num hidden px-2 py-2.5 text-ink-2 md:table-cell">{num(r.goals, rate ? 2 : 0)}</td> : null}
                    {key !== 'xg' ? <td className="num hidden px-2 py-2.5 text-ink-2 md:table-cell">{num(r.xg, 2)}</td> : null}
                    {key !== 'assists' ? <td className="num hidden px-2 py-2.5 text-ink-2 md:table-cell">{num(r.assists, rate ? 2 : 0)}</td> : null}
                    <td className="py-2.5 text-ink-4"><ChevronDown className={`ml-auto h-4 w-4 transition-transform duration-200 ${isOpen ? 'rotate-180' : ''}`} strokeWidth={1.75} /></td>
                  </tr>
                  {isOpen ? (
                    <tr><td colSpan={9} className="pb-6 pt-2"><div className="unfold"><PlayerProfile row={r} filters={base} name={name} onClose={() => setOpen(null)} /></div></td></tr>
                  ) : null}
                </Fragment>
              );
            })}
          </tbody>
        </table>
        {!rows.length && !list.loading ? <Empty>No players match. Lower the minimum minutes, clear the search, or pick another season.</Empty> : null}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <a className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-2 hover:text-ink" href={`/api/explorer/query?${qs({ ...base, sort_by: key, export: true })}`}>
            <Download className="h-3.5 w-3.5" strokeWidth={1.75} /> Download all matching players (CSV)
          </a>
          <div className="flex items-center gap-2">
            <button className="btn-secondary py-1.5" disabled={offset === 0 || list.loading} onClick={() => { setOffset(Math.max(0, offset - PAGE)); setOpen(null); }}>Previous</button>
            <span className="num px-2 text-sm text-ink-3">{rows.length ? offset + 1 : 0}–{offset + rows.length} of {list.data?.total_matched ?? 0}</span>
            <button className="btn-secondary py-1.5" disabled={list.loading || offset + PAGE >= (list.data?.total_matched ?? 0)} onClick={() => { setOffset(offset + PAGE); setOpen(null); }}>Next</button>
          </div>
        </div>
      </section>
    </div>
  );
}

function Leaders({ rows, stat, rate, name }: { rows: Row[]; stat: string; rate: boolean; name: (c: unknown) => string }) {
  const meta = STATS[stat];
  const data = rows.filter((r) => r[stat] != null).map((r) => ({ id: String(r.entity), label: String(r.label), club: String(r.club ?? ''), v: Number(r[stat]) }));
  if (!data.length) return <Empty>No players to rank for this selection.</Empty>;
  return (
    <ChartFrame title={`Leaders: ${meta.label.toLowerCase()}${rate ? ' per 90' : ''}`}
      takeaway={<>The top {data.length} in the selection. Each bar is the player’s club colour.</>}
      source="Understat player match logs; eligible appearances only."
      table={<ValueTable columns={['Player', 'Club', meta.label]} rows={data.map((d) => [d.label, name(d.club), num(d.v, 2)])} />}>
      <div style={{ height: data.length * 28 + 20 }}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ top: 0, right: 48, bottom: 0, left: 0 }} barCategoryGap={5}>
            <XAxis type="number" hide />
            <YAxis type="category" dataKey="label" {...AXIS} axisLine={false} width={140} interval={0} />
            <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const d = payload[0].payload as typeof data[number];
              return <Tip title={d.label} rows={[['Club', name(d.club)], [meta.label, num(d.v, 2)]]} />;
            })() : null} />
            <Bar dataKey="v" radius={[0, 4, 4, 0]} maxBarSize={18} isAnimationActive {...ANIM}>
              {data.map((d) => <Cell key={d.id} fill={getClubBranding(d.club).primaryColor} />)}
              <LabelList dataKey="v" position="right" formatter={(v: unknown) => num(Number(v), rate ? 2 : 1)} style={{ fill: '#3F4245', fontSize: 11 }} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function Finishing({ data: rows, loading, name }: { data: Row[]; loading: boolean; name: (c: unknown) => string }) {
  const data = rows.filter((r) => r.xg != null && r.goals_on_xg_games != null).map((r) => ({ id: String(r.entity), label: String(r.label), club: String(r.club ?? ''), x: Number(r.xg), y: Number(r.goals_on_xg_games), d: Number(r.goals_on_xg_games) - Number(r.xg) }));
  if (!data.length) return loading ? <div className="skeleton h-[380px] rounded-xl" /> : <Empty>No xG for this selection. Understat xG starts in 2014/15.</Empty>;
  const max = Math.ceil(Math.max(...data.map((d) => Math.max(d.x, d.y))) + 1);
  const sorted = [...data].sort((a, b) => b.d - a.d);
  const labelled = new Set([...sorted.slice(0, 4), ...sorted.slice(-3)].map((d) => d.id));
  return (
    <ChartFrame title="Finishing: goals against expected goals"
      takeaway={<>The 60 players with the most xG. Above the diagonal means more goals than the chances were worth. {sorted[0].label} is furthest above (<span className="num">{signed(sorted[0].d, 1)}</span>); {sorted.at(-1)!.label} furthest below (<span className="num">{signed(sorted.at(-1)!.d, 1)}</span>).</>}
      legend={<><LegendKey colour="#0C0D0E" label="Player (club colour)" /><LegendKey colour="#A2A5A8" label="Goals = xG" line /></>}
      source="Understat goals and xG, counted on appearances with xG. Penalties are included in both."
      table={<ValueTable columns={['Player', 'xG', 'Goals', 'Difference']} rows={sorted.map((d) => [d.label, num(d.x, 1), d.y, signed(d.d, 1)])} />}>
      <div className="h-[400px] sm:h-[460px]">
        <ResponsiveContainer>
          <ScatterChart margin={{ top: 12, right: 24, bottom: 16, left: 0 }}>
            <CartesianGrid {...GRID} vertical />
            <XAxis type="number" dataKey="x" {...AXIS} domain={[0, max]} label={{ value: 'Expected goals (xG)', position: 'insideBottom', offset: -10, fill: '#666A6E', fontSize: 11 }} />
            <YAxis type="number" dataKey="y" {...AXIS} domain={[0, max]} width={40} label={{ value: 'Goals', angle: -90, position: 'insideLeft', offset: 14, fill: '#666A6E', fontSize: 11 }} />
            <ZAxis range={[70, 70]} />
            <ReferenceLine segment={[{ x: 0, y: 0 }, { x: max, y: max }]} stroke="#A2A5A8" strokeWidth={1.5} />
            <Tooltip cursor={false} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const d = payload[0].payload as typeof data[number];
              return <Tip title={d.label} rows={[['Club', name(d.club)], ['xG', num(d.x, 1)], ['Goals', String(d.y)], ['Difference', signed(d.d, 1)]]} />;
            })() : null} />
            <Scatter data={data} isAnimationActive {...ANIM}>
              {data.map((d) => <Cell key={d.id} fill={getClubBranding(d.club).primaryColor} stroke="#fff" strokeWidth={2} fillOpacity={0.9} />)}
              <LabelList dataKey="label" content={(p) => {
                const { x, y, value, index } = p as { x: number; y: number; value: string; index: number };
                return labelled.has(data[index]?.id) ? <text x={Number(x) + 9} y={Number(y) + 4} fontSize={11} fontWeight={600} fill="#0C0D0E">{String(value).split(' ').pop()}</text> : null;
              }} />
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function PlayerProfile({ row, filters, name, onClose }: { row: Row; filters: Record<string, unknown>; name: (c: unknown) => string; onClose: () => void }) {
  const id = String(row.entity);
  const detail = useQuery<{ rows: Row[] }>(`/api/explorer/query?${qs({ ...(filters as Record<string, string>), per90: false, detail: true, entity: id })}`);
  const apps = useMemo(() => [...(detail.data?.rows ?? [])].sort((a, b) => String(a.date).localeCompare(String(b.date))), [detail.data]);
  const series = useMemo(() => {
    const out: { i: number; date: string; goals: number; xg: number }[] = [];
    for (const [i, a] of apps.entries()) {
      const prev = out[i - 1] ?? { goals: 0, xg: 0 };
      out.push({ i: i + 1, date: String(a.date), goals: prev.goals + (Number(a.goals) || 0), xg: Math.round((prev.xg + (Number(a.xg) || 0)) * 100) / 100 });
    }
    return out;
  }, [apps]);
  const club = String(row.club ?? '');
  const colour = getClubBranding(club).primaryColor;
  type Totals = { goals: number; xg: number; assists: number; xa: number; shots: number; kp: number; min: number; y: number; r: number };
  const totals = apps.reduce<Totals>((s, a) => ({ goals: s.goals + (Number(a.goals) || 0), xg: s.xg + (Number(a.xg) || 0), assists: s.assists + (Number(a.assists) || 0), xa: s.xa + (Number(a.xa) || 0), shots: s.shots + (Number(a.shots) || 0), kp: s.kp + (Number(a.key_passes) || 0), min: s.min + (Number(a.minutes) || 0), y: s.y + (Number(a.yellow_cards) || 0), r: s.r + (Number(a.red_cards) || 0) }), { goals: 0, xg: 0, assists: 0, xa: 0, shots: 0, kp: 0, min: 0, y: 0, r: 0 });
  const p90 = (v: number) => (totals.min ? (90 * v) / totals.min : 0);
  const status: Record<string, string> = { a: 'Available', d: 'Doubtful', i: 'Injured', s: 'Suspended', u: 'Unavailable', n: 'Not in squad' };
  return (
    <article className="panel p-5 sm:p-6" aria-label={`${row.label} profile`}>
      <header className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-4">
          <Portrait photo={row.photo} name={String(row.label)} colour={colour} />
          <div>
            <h4 className="text-xl font-semibold tracking-heading text-ink">{row.label}</h4>
            <p className="text-sm text-ink-3">{name(club)} · {ROLE_LABELS[String(row.role)] ?? 'Role unknown'} · {num(totals.min, 0)} minutes in {apps.length} appearances</p>
          </div>
        </div>
        <button type="button" onClick={onClose} aria-label="Close profile" className="rounded-md p-2 text-ink-3 transition-colors hover:bg-wash hover:text-ink"><X className="h-4 w-4" strokeWidth={1.75} /></button>
      </header>
      <div className="mt-6 grid gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <div>
          <dl className="divide-y divide-line">
            {([['Goals', totals.goals, `${num(p90(totals.goals), 2)} per 90 · from ${num(totals.xg, 1)} xG`], ['Assists', totals.assists, `${num(p90(totals.assists), 2)} per 90 · from ${num(totals.xa, 1)} xA`], ['Shots', totals.shots, `${num(totals.kp, 0)} key passes`], ['Cards', `${totals.y} yellow · ${totals.r} red`, undefined]] as [string, React.ReactNode, string?][]).map(([k, v, note]) => (
              <div key={k} className="flex items-baseline justify-between gap-4 py-3">
                <dt className="text-sm text-ink-2">{k}</dt>
                <dd className="text-right"><span className="num text-[15px] font-medium text-ink">{v}</span>{note ? <span className="mt-0.5 block text-xs text-ink-3">{note}</span> : null}</dd>
              </div>
            ))}
          </dl>
          {row.fpl_current_club ? (
            <div className="mt-5 rounded-lg bg-wash px-4 py-3 text-sm">
              <p className="font-medium text-ink">Today, in the FPL snapshot</p>
              <p className="mt-1 text-ink-2">{row.fpl_current_club} · {row.fpl_position} · {status[String(row.fpl_status)] ?? row.fpl_status}{row.fpl_price != null ? ` · £${num(row.fpl_price, 1)}m fantasy price` : ''}</p>
              {row.fpl_news ? <p className="mt-1 text-ink-3">{row.fpl_news}</p> : null}
              <p className="mt-2 text-xs text-ink-3">Describes the current snapshot, not the season shown. Fantasy price is not a transfer value; status is the provider’s, not a prediction.</p>
            </div>
          ) : null}
        </div>
        <div className="min-w-0">
          {series.length > 1 ? (
            <ChartFrame title="Goals and xG, appearance by appearance"
              takeaway={<>Running totals. When the club-coloured line runs above grey, the player is scoring more than the chances were worth; {totals.goals >= totals.xg ? `here by ${num(totals.goals - totals.xg, 1)}` : `here it trails by ${num(totals.xg - totals.goals, 1)}`}.</>}
              legend={<><LegendKey colour={colour} label="Goals" line /><LegendKey colour="#A2A5A8" label="Expected goals" line /></>}
              table={<ValueTable columns={['Date', 'Club', 'Minutes', 'Goals', 'xG', 'Assists', 'xA']} rows={[...apps].reverse().map((a) => [shortDate(a.date), name(a.team_id), num(a.minutes, 0), num(a.goals, 0), num(a.xg, 2), num(a.assists, 0), num(a.xa, 2)])} />}>
              <div className="h-[220px]">
                <ResponsiveContainer>
                  <LineChart data={series} margin={{ top: 6, right: 12, bottom: 0, left: -18 }}>
                    <CartesianGrid {...GRID} />
                    <XAxis dataKey="i" {...AXIS} interval="preserveStartEnd" minTickGap={24} />
                    <YAxis {...AXIS} allowDecimals={false} width={40} />
                    <Tooltip cursor={{ stroke: '#D3D3CF' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
                      const d = payload[0].payload as typeof series[number];
                      return <Tip title={`Appearance ${d.i} · ${shortDate(d.date)}`} rows={[['Goals', String(d.goals), colour], ['xG', num(d.xg, 2), '#A2A5A8']]} />;
                    })() : null} />
                    <Line dataKey="xg" type="monotone" stroke="#A2A5A8" strokeWidth={2} dot={false} isAnimationActive {...ANIM} />
                    <Line dataKey="goals" type="stepAfter" stroke={colour === '#FFFFFF' ? '#0C0D0E' : colour} strokeWidth={2.5} dot={false} isAnimationActive {...ANIM} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </ChartFrame>
          ) : detail.loading ? <div className="skeleton h-[260px] rounded-lg" /> : <Empty>One appearance in this selection; widen it to see a trend.</Empty>}
        </div>
      </div>
    </article>
  );
}

function Portrait({ photo, name, colour }: { photo: unknown; name: string; colour: string }) {
  const [failed, setFailed] = useState(false);
  const code = typeof photo === 'string' && /^\d+\.jpg$/.test(photo) ? photo.split('.')[0] : null;
  const initials = name.split(' ').map((w) => w[0]).slice(0, 2).join('');
  return code && !failed ? (
    <img className="h-16 w-16 rounded-full bg-wash object-cover object-top" loading="lazy" width="64" height="64" alt={name}
      src={`https://resources.premierleague.com/premierleague/photos/players/250x250/p${code}.png`} onError={() => setFailed(true)} />
  ) : (
    <span className="flex h-16 w-16 items-center justify-center rounded-full text-lg font-semibold ring-2 ring-paper" style={{ backgroundColor: colour, color: inkOn(colour) }} aria-label={`${name}, no photo`}>{initials}</span>
  );
}
