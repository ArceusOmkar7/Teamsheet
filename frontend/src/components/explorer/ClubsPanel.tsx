/** Clubs: the league table first, then the stories inside it (race, luck, attack v defence), then one club in depth. */
import React, { Fragment, useMemo, useRef, useState } from 'react';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, BarChart, Bar, Cell,
  ScatterChart, Scatter, ZAxis, ReferenceLine, LabelList,
} from 'recharts';
import { X, Download } from 'lucide-react';
import type { Options, QueryResult, Row } from './data';
import { useQuery, useParam, qs, num, signed, euros, seasonLabel, shortDate, ordinal, STATS, TEAM_STATS } from './data';
import { ChartFrame, Tip, ValueTable, Segmented, LegendKey, Empty, AXIS, GRID, ANIM } from './charts';
import { FilterBar, Field } from './controls';
import { KitStrip, ErrorNote } from '../ui';
import { getClubBranding, seriesColours } from '../../utils/teamUtils';

type Story = 'race' | 'luck' | 'shape' | 'board';
const MUTED = '#E4E4E1';

export function ClubsPanel({ options }: { options: Options | null }) {
  const latest = options?.seasons[0] ?? '';
  const [season, setSeason] = useParam('season', latest);
  const [venue, setVenue] = useParam('venue', '');
  const [start, setStart] = useParam('start', '');
  const [end, setEnd] = useParam('end', '');
  const [story, setStory] = useParam('chart', 'race');
  const [stat, setStat] = useParam('stat', 'goals');
  const [focusParam, setFocusParam] = useParam('clubs', '');
  const [profile, setProfile] = useState<string | null>(null);
  const profileRef = useRef<HTMLDivElement>(null);
  const focus = focusParam ? focusParam.split(',') : [];
  const setFocus = (codes: string[]) => setFocusParam(codes.slice(-4).join(','));

  const base = { mode: 'teams', season, venue, start, end };
  const table = useQuery<QueryResult>(`/api/explorer/query?${qs({ ...base, sort_by: 'points', limit: 200 })}`);
  const games = useQuery<{ rows: Row[] }>(`/api/explorer/query?${qs({ ...base, detail: true })}`);
  const name = (code: unknown) => options?.names[String(code)] ?? getClubBranding(String(code)).name;

  const rows = useMemo(() => {
    const list = (table.data?.rows ?? []).map((r): ClubRow => ({ ...r, gd: Number(r.goals) - Number(r.conceded), luck: r.market_points == null ? null : Number(r.points_on_odds_games) - Number(r.market_points) }));
    return list.sort((a, b) => Number(b.points) - Number(a.points) || b.gd - a.gd || Number(b.goals) - Number(a.goals));
  }, [table.data]);
  const byClub = useMemo(() => {
    const map = new Map<string, Row[]>();
    for (const g of games.data?.rows ?? []) map.set(String(g.entity), [...(map.get(String(g.entity)) ?? []), g]);
    for (const list of map.values()) list.sort((a, b) => String(a.date).localeCompare(String(b.date)));
    return map;
  }, [games.data]);

  const highlighted = focus.length ? focus : rows.slice(0, 3).map((r) => String(r.entity));
  const colours = seriesColours(highlighted);
  const hasXg = rows.some((r) => Number(r.xg_games) > 0);
  const singleSeason = Boolean(season);

  const toggleProfile = (code: string) => {
    if (profile === code) { setProfile(null); return; }
    setProfile(code);
    if (!focus.includes(code)) setFocus([...focus, code]);
    requestAnimationFrame(() => profileRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' }));
  };
  const reset = () => { setVenue(''); setStart(''); setEnd(''); setFocus([]); setProfile(null); };

  const leader = rows[0];
  const played = rows.reduce((n, r) => n + Number(r.games), 0) / 2;

  return (
    <div>
      <FilterBar options={options} f={{ season, setSeason: (v) => { setSeason(v); setProfile(null); }, venue, setVenue, start, setStart, end, setEnd }} onReset={reset} />
      {table.error ? <div className="mt-6"><ErrorNote message={table.error} /></div> : null}

      {leader ? (
        <p className="mt-8 max-w-3xl text-[22px] font-semibold leading-snug tracking-heading text-ink sm:text-[26px]">
          {singleSeason ? <>{seasonLabel(season)}{venue ? ` (${venue} games)` : ''}, {played.toLocaleString()} matches in: </> : <>Across every season in the archive: </>}
          <span className="inline-flex items-baseline gap-2"><KitStrip club={String(leader.entity)} className="translate-y-[1px]" />{name(leader.entity)}</span>
          {' '}{singleSeason ? 'lead' : 'have the most points'} with <span className="num">{num(leader.points, 0)}</span> points
          {rows[1] ? (Number(leader.points) === Number(rows[1].points)
            ? <>, level with {name(rows[1].entity)} and ahead on goal difference.</>
            : <>, <span className="num">{Number(leader.points) - Number(rows[1].points)}</span> clear of {name(rows[1].entity)}.</>) : '.'}
        </p>
      ) : table.loading ? <div className="skeleton mt-8 h-8 w-2/3 rounded-md" /> : null}

      {/* League table */}
      <section className={`mt-8 transition-opacity duration-300 ${table.loading ? 'opacity-50' : ''}`} aria-busy={table.loading}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm md:min-w-[760px]">
            <caption className="sr-only">League table for the selection. Select a club to open its profile and highlight it in the charts.</caption>
            <thead>
              <tr className="text-right">
                <th className="label w-8 py-2 text-left">#</th>
                <th className="label py-2 text-left">Club</th>
                {['P', 'W', 'D', 'L', 'GF', 'GA', 'GD', 'Pts'].map((h) => <th key={h} className={`label px-2 py-2 ${['W', 'D', 'L', 'GF', 'GA'].includes(h) ? 'hidden sm:table-cell' : ''}`}>{h}</th>)}
                {hasXg ? <th className="label hidden px-2 py-2 md:table-cell" title="xG for minus xG against">xG diff</th> : null}
                <th className="label whitespace-nowrap px-2 py-2" title="Points minus the points Bet365 pre-closing odds expected">v market</th>
                {singleSeason ? <th className="label hidden px-2 py-2 lg:table-cell" title="Transfermarkt squad value before the club's first match">Squad value</th> : null}
                {singleSeason ? <th className="label hidden py-2 pl-3 text-left md:table-cell">Last 5</th> : null}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => {
                const code = String(r.entity);
                const on = highlighted.includes(code) && focus.length > 0;
                const last5 = (byClub.get(code) ?? []).slice(-5);
                return (
                  <tr key={code} onClick={() => toggleProfile(code)}
                    className={`cursor-pointer border-t border-line/70 text-right transition-colors ${profile === code ? 'bg-wash' : 'hover:bg-wash/70'}`}>
                    <td className="num py-2.5 text-left text-ink-3">{i + 1}</td>
                    <td className="py-2.5 text-left">
                      <button type="button" className="flex items-center gap-2.5 text-left font-medium text-ink" aria-expanded={profile === code}>
                        <KitStrip club={code} />{name(code)}
                        {on ? <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: colours[code] }} aria-label="highlighted" /> : null}
                      </button>
                    </td>
                    {[r.games, r.wins, r.draws, r.losses, r.goals, r.conceded].map((v, j) => <td key={j} className={`num px-2 py-2.5 text-ink-2 ${j ? 'hidden sm:table-cell' : ''}`}>{num(v, 0)}</td>)}
                    <td className="num px-2 py-2.5 text-ink-2">{signed(r.gd, 0)}</td>
                    <td className="num px-2 py-2.5 font-semibold text-ink">{num(r.points, 0)}</td>
                    {hasXg ? <td className="num hidden px-2 py-2.5 text-ink-2 md:table-cell">{r.xg == null ? '–' : signed(Number(r.xg) - Number(r.xga), 1)}</td> : null}
                    <td className={`num px-2 py-2.5 ${r.luck == null ? 'text-ink-4' : r.luck >= 0 ? 'text-pos' : 'text-neg'}`}>{r.luck == null ? '–' : signed(r.luck, 1)}</td>
                    {singleSeason ? <td className="num hidden px-2 py-2.5 text-ink-2 lg:table-cell">{euros(r.squad_value_eur)}</td> : null}
                    {singleSeason ? (
                      <td className="hidden py-2.5 pl-3 md:table-cell">
                        <span className="flex gap-1" aria-label={`Last five: ${last5.map((g) => g.result).join(' ')}`}>
                          {last5.map((g, k) => <ResultChip key={k} result={String(g.result)} title={`${shortDate(g.date)} ${g.side === 'home' ? 'v' : '@'} ${name(g.opponent)} ${num(g.goals, 0)}-${num(g.conceded, 0)}`} />)}
                        </span>
                      </td>
                    ) : null}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        {!rows.length && !table.loading ? <Empty>No matches fit these filters. Widen the dates or pick another season.</Empty> : null}
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 text-xs text-ink-3">
          <span>Select a club to open its profile. “v market”: points above or below what Bet365 pre-closing odds expected.</span>
          <a className="inline-flex items-center gap-1.5 font-medium text-ink-2 hover:text-ink" href={`/api/explorer/query?${qs({ ...base, sort_by: 'points', export: true })}`}>
            <Download className="h-3.5 w-3.5" strokeWidth={1.75} /> Download table (CSV)
          </a>
        </div>
      </section>

      {profile ? (
        <div ref={profileRef} className="unfold mt-8 scroll-mt-24">
          <ClubProfile code={profile} season={season} row={rows.find((r) => r.entity === profile)} rows={rows} games={byClub.get(profile) ?? []} name={name} onClose={() => setProfile(null)} />
        </div>
      ) : null}

      {/* Stories */}
      <section className="mt-12 border-t border-line pt-8">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <Segmented label="Chart" value={story as Story} onChange={setStory} options={[
            ...(singleSeason ? [{ id: 'race' as Story, label: 'Points race' }] : []),
            { id: 'luck', label: 'Versus the market' },
            ...(hasXg ? [{ id: 'shape' as Story, label: 'Attack v defence' }] : []),
            { id: 'board', label: 'Any statistic' },
          ]} />
          <HighlightChips codes={focus} colours={colours} name={name} onRemove={(c) => setFocus(focus.filter((x) => x !== c))} />
        </div>
        {story === 'race' && singleSeason ? <PointsRace rows={rows} byClub={byClub} highlighted={highlighted} colours={colours} name={name} />
          : story === 'shape' && hasXg ? <AttackDefence rows={rows} highlighted={focus} colours={colours} name={name} />
          : story === 'board' ? <Leaderboard rows={rows} stat={stat} setStat={setStat} highlighted={focus} colours={colours} name={name} />
          : <MarketLuck rows={rows} highlighted={focus} name={name} />}
      </section>
    </div>
  );
}

const ResultChip: React.FC<{ result: string; title?: string }> = ({ result, title }) => (
  <span title={title} className={`flex h-5 w-5 items-center justify-center rounded-[5px] text-[10px] font-semibold ${
    result === 'W' ? 'bg-pos text-paper' : result === 'L' ? 'bg-neg text-paper' : 'bg-line-strong text-ink-2'}`}>{result}</span>
);

function HighlightChips({ codes, colours, name, onRemove }: { codes: string[]; colours: Record<string, string>; name: (c: unknown) => string; onRemove: (c: string) => void }) {
  if (!codes.length) return <p className="text-xs text-ink-3">Select clubs in the table to highlight up to four.</p>;
  return (
    <div className="flex flex-wrap gap-2">
      {codes.map((c) => (
        <button key={c} type="button" onClick={() => onRemove(c)} className="inline-flex items-center gap-2 rounded-full border border-line bg-paper py-1 pl-2.5 pr-2 text-xs font-medium text-ink transition-colors hover:border-ink-4">
          <span className="h-2 w-2 rounded-full" style={{ backgroundColor: colours[c] }} />{name(c)}<X className="h-3 w-3 text-ink-3" strokeWidth={2} aria-label={`Stop highlighting ${name(c)}`} />
        </button>
      ))}
    </div>
  );
}

type ClubRow = Row & { gd: number; luck: number | null };

function PointsRace({ rows, byClub, highlighted, colours, name }: { rows: ClubRow[]; byClub: Map<string, Row[]>; highlighted: string[]; colours: Record<string, string>; name: (c: unknown) => string }) {
  const { data, maxGames } = useMemo(() => {
    const maxGames = Math.max(0, ...[...byClub.values()].map((g) => g.length));
    const data = Array.from({ length: maxGames + 1 }, (_, n) => {
      const point: Record<string, number | null> = { n };
      for (const [code, list] of byClub) point[code] = n <= list.length ? list.slice(0, n).reduce((s, g) => s + Number(g.points), 0) : null;
      return point;
    });
    return { data, maxGames };
  }, [byClub]);
  if (!maxGames) return <Empty>No games in this selection yet.</Empty>;
  const order = [...byClub.keys()].sort((a, b) => Number(highlighted.includes(a)) - Number(highlighted.includes(b)));
  // Clubs level at the end share one label, so end labels never overprint each other.
  const endLabel = new Map<string, string>();
  const finals = highlighted.map((c) => ({ c, v: (byClub.get(c) ?? []).reduce((s, g) => s + Number(g.points), 0), n: byClub.get(c)?.length ?? 0 }));
  for (const f of finals) {
    const level = finals.filter((o) => o.v === f.v && o.n === f.n);
    if (level[0].c === f.c) endLabel.set(f.c, `${level.map((o) => o.c).join(', ')} ${f.v}`);
  }
  const top = rows[0];
  return (
    <ChartFrame title="Points race"
      takeaway={top ? <>Cumulative points after each game. {name(top.entity)} average <span className="num">{num(Number(top.points) / Number(top.games), 2)}</span> points a game; the highlighted clubs are drawn in their kit colours.</> : null}
      legend={highlighted.map((c) => <LegendKey key={c} colour={colours[c]} label={name(c)} line />)}
      source="Results from Football-Data. Game number counts each club's own games in the selection."
      table={<ValueTable columns={['Club', ...Array.from({ length: maxGames }, (_, i) => `G${i + 1}`)]} rows={rows.map((r) => [name(r.entity), ...data.slice(1).map((d) => d[String(r.entity)] ?? '–')])} />}>
      <div className="h-[340px] sm:h-[400px]">
        <ResponsiveContainer>
          <LineChart data={data} margin={{ top: 8, right: 96, bottom: 4, left: -8 }}>
            <CartesianGrid {...GRID} />
            <XAxis dataKey="n" {...AXIS} tickFormatter={(n) => (n ? String(n) : '')} label={{ value: 'Game', position: 'insideBottomRight', offset: -2, fill: '#A2A5A8', fontSize: 11 }} />
            <YAxis {...AXIS} allowDecimals={false} width={44} />
            <Tooltip cursor={{ stroke: '#D3D3CF' }} content={({ active, label, payload }) => active && payload?.length ? (
              <Tip title={`After game ${label}`} rows={payload.filter((p) => highlighted.includes(String(p.dataKey))).sort((a, b) => Number(b.value) - Number(a.value)).map((p) => [name(p.dataKey), String(p.value), colours[String(p.dataKey)]])} />
            ) : null} />
            {order.map((code) => {
              const on = highlighted.includes(code);
              return (
                <Line key={code} dataKey={code} type="linear" dot={false} isAnimationActive {...ANIM}
                  stroke={on ? colours[code] : MUTED} strokeWidth={on ? 2.5 : 1.5} activeDot={on ? { r: 4, stroke: '#fff', strokeWidth: 2 } : false} connectNulls={false}>
                  {on ? <LabelList dataKey={code} content={(p) => {
                    const { x, y, index, value } = p as { x: number; y: number; index: number; value: number };
                    const list = byClub.get(code) ?? [];
                    return index === list.length && value != null && endLabel.has(code) ? <text x={Number(x) + 8} y={Number(y) + 4} fontSize={11} fontWeight={600} fill="#0C0D0E">{endLabel.get(code)}</text> : null;
                  }} /> : null}
                </Line>
              );
            })}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function MarketLuck({ rows, highlighted, name }: { rows: ClubRow[]; highlighted: string[]; name: (c: unknown) => string }) {
  const data = rows.filter((r) => r.luck != null).map((r) => ({ code: String(r.entity), luck: Number(r.luck), points: Number(r.points_on_odds_games), market: Number(r.market_points) })).sort((a, b) => b.luck - a.luck);
  if (!data.length) return <Empty>No pre-closing odds cover this selection.</Empty>;
  const best = data[0], worst = data[data.length - 1];
  return (
    <ChartFrame title="Points versus what the market expected"
      takeaway={<>Before each match, Bet365’s pre-closing odds imply a points expectation. {name(best.code)} have <span className="num">{signed(best.luck, 1)}</span> points more than those odds expected{worst.luck < 0 ? <>; {name(worst.code)} <span className="num">{signed(worst.luck, 1)}</span></> : null}. Large gaps are finishing, goalkeeping, refereeing and luck the market did not price.</>}
      source="Odds from Football-Data (Bet365 pre-closing), margin removed proportionally. Expected points = 3 × win chance + draw chance, per match."
      table={<ValueTable columns={['Club', 'Points', 'Market-expected', 'Difference']} rows={data.map((d) => [name(d.code), d.points, num(d.market, 1), signed(d.luck, 1)])} />}>
      <div style={{ height: Math.max(260, data.length * 26 + 40) }}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ top: 0, right: 44, bottom: 0, left: 0 }} barCategoryGap={4}>
            <CartesianGrid {...GRID} vertical horizontal={false} />
            <XAxis type="number" {...AXIS} tickFormatter={(v) => signed(Number(v), 0)} />
            <YAxis type="category" dataKey="code" {...AXIS} axisLine={false} width={120} tickFormatter={(c) => name(c)} interval={0} />
            <ReferenceLine x={0} stroke="#A2A5A8" />
            <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const d = payload[0].payload as typeof data[number];
              return <Tip title={name(d.code)} rows={[['Points', String(d.points)], ['Market expected', num(d.market, 1)], ['Difference', signed(d.luck, 1)]]} />;
            })() : null} />
            <Bar dataKey="luck" radius={[4, 4, 4, 4]} maxBarSize={18} isAnimationActive {...ANIM}>
              {data.map((d) => <Cell key={d.code} fill={d.luck >= 0 ? '#1F7A4D' : '#B42318'} fillOpacity={highlighted.length && !highlighted.includes(d.code) ? 0.3 : 0.9} />)}
              <LabelList dataKey="luck" position="right" formatter={(v: unknown) => signed(Number(v), 1)} style={{ fill: '#3F4245', fontSize: 11 }} />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function AttackDefence({ rows, highlighted, colours, name }: { rows: ClubRow[]; highlighted: string[]; colours: Record<string, string>; name: (c: unknown) => string }) {
  const data = rows.filter((r) => Number(r.xg_games) > 0).map((r) => ({ code: String(r.entity), x: Number(r.xg) / Number(r.xg_games), y: Number(r.xga) / Number(r.xg_games), games: Number(r.xg_games) }));
  const avg = (k: 'x' | 'y') => data.reduce((s, d) => s + d[k], 0) / data.length;
  const ax = avg('x'), ay = avg('y');
  const bestAttack = [...data].sort((a, b) => b.x - a.x)[0], bestDefence = [...data].sort((a, b) => a.y - b.y)[0];
  return (
    <ChartFrame title="Attack v defence: chances created and allowed"
      takeaway={<>Expected goals per game. Right is more chances created; up is fewer chances allowed, so the top-right corner is the strongest. {name(bestAttack.code)} create the most (<span className="num">{num(bestAttack.x, 2)}</span> xG a game); {name(bestDefence.code)} allow the least (<span className="num">{num(bestDefence.y, 2)}</span>).</>}
      source="Understat xG on games with xG coverage. Grey lines mark the selection average."
      table={<ValueTable columns={['Club', 'xG per game', 'xG conceded per game', 'Games']} rows={data.map((d) => [name(d.code), num(d.x, 2), num(d.y, 2), d.games])} />}>
      <div className="h-[380px] sm:h-[440px]">
        <ResponsiveContainer>
          <ScatterChart margin={{ top: 12, right: 24, bottom: 16, left: 0 }}>
            <CartesianGrid {...GRID} vertical />
            <XAxis type="number" dataKey="x" {...AXIS} domain={['dataMin - 0.1', 'dataMax + 0.1']} tickFormatter={(v) => num(v, 1)} label={{ value: 'xG created per game →', position: 'insideBottom', offset: -10, fill: '#666A6E', fontSize: 11 }} />
            <YAxis type="number" dataKey="y" {...AXIS} reversed domain={['dataMin - 0.1', 'dataMax + 0.1']} tickFormatter={(v) => num(v, 1)} width={44} label={{ value: 'xG allowed per game (fewer ↑)', angle: -90, position: 'insideLeft', offset: 12, fill: '#666A6E', fontSize: 11, dy: 80 }} />
            <ZAxis range={[90, 90]} />
            <ReferenceLine x={ax} stroke="#D3D3CF" />
            <ReferenceLine y={ay} stroke="#D3D3CF" />
            <Tooltip cursor={false} content={({ active, payload }) => active && payload?.[0] ? (() => {
              const d = payload[0].payload as typeof data[number];
              return <Tip title={name(d.code)} rows={[['xG created / game', num(d.x, 2)], ['xG allowed / game', num(d.y, 2)], ['Games', String(d.games)]]} />;
            })() : null} />
            <Scatter data={data} isAnimationActive {...ANIM}>
              {data.map((d) => {
                const on = highlighted.includes(d.code);
                return <Cell key={d.code} fill={on ? colours[d.code] : getClubBranding(d.code).primaryColor} fillOpacity={highlighted.length && !on ? 0.25 : 0.95} stroke="#fff" strokeWidth={2} />;
              })}
              <LabelList dataKey="code" position="top" offset={8} style={{ fill: '#3F4245', fontSize: 10, fontWeight: 600 }} />
            </Scatter>
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function Leaderboard({ rows, stat, setStat, highlighted, colours, name }: { rows: ClubRow[]; stat: string; setStat: (s: string) => void; highlighted: string[]; colours: Record<string, string>; name: (c: unknown) => string }) {
  const [perGame, setPerGame] = useState(false);
  const key = TEAM_STATS.includes(stat) ? stat : 'goals';
  const value = (r: ClubRow) => r[key] == null ? null : perGame ? Number(r[key]) / Number(key === 'xg' || key === 'xga' ? r.xg_games : r.games) : Number(r[key]);
  const data = rows.map((r) => ({ code: String(r.entity), v: value(r) })).filter((d): d is { code: string; v: number } => d.v != null && Number.isFinite(d.v)).sort((a, b) => b.v - a.v);
  const meta = STATS[key];
  return (
    <ChartFrame title={`${meta.label}${perGame ? ' per game' : ''}`}
      takeaway={data[0] ? <>{meta.definition} {name(data[0].code)} lead with <span className="num">{num(data[0].v, perGame ? 2 : 1)}</span>.</> : meta.definition}
      controls={<>
        <Field label="" className="w-48"><select aria-label="Statistic" className="field py-1.5" value={key} onChange={(e) => setStat(e.target.value)}>{TEAM_STATS.map((s) => <option key={s} value={s}>{STATS[s].label}</option>)}</select></Field>
        <Segmented label="Totals or per game" value={perGame ? 'pg' : 'tot'} onChange={(v) => setPerGame(v === 'pg')} options={[{ id: 'tot', label: 'Total' }, { id: 'pg', label: 'Per game' }]} />
      </>}
      source="Football-Data match statistics and results; Understat xG."
      table={<ValueTable columns={['Club', meta.label]} rows={data.map((d) => [name(d.code), num(d.v, 2)])} />}>
      {data.length ? (
        <div style={{ height: Math.max(240, data.length * 26 + 30) }}>
          <ResponsiveContainer>
            <BarChart data={data} layout="vertical" margin={{ top: 0, right: 48, bottom: 0, left: 0 }} barCategoryGap={4}>
              <XAxis type="number" hide />
              <YAxis type="category" dataKey="code" {...AXIS} axisLine={false} width={120} tickFormatter={(c) => name(c)} interval={0} />
              <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? <Tip title={name((payload[0].payload as { code: string }).code)} rows={[[meta.label, num(payload[0].value, 2)]]} /> : null} />
              <Bar dataKey="v" radius={[0, 4, 4, 0]} maxBarSize={18} isAnimationActive {...ANIM}>
                {data.map((d) => <Cell key={d.code} fill={highlighted.includes(d.code) ? colours[d.code] : '#0C0D0E'} fillOpacity={highlighted.length && !highlighted.includes(d.code) ? 0.25 : 0.9} />)}
                <LabelList dataKey="v" position="right" formatter={(v: unknown) => num(Number(v), perGame ? 2 : 1)} style={{ fill: '#3F4245', fontSize: 11 }} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : <Empty>This statistic is not recorded for the selection.</Empty>}
    </ChartFrame>
  );
}

function ClubProfile({ code, season, row, rows, games, name, onClose }: { code: string; season: string; row?: ClubRow; rows: ClubRow[]; games: Row[]; name: (c: unknown) => string; onClose: () => void }) {
  const values = useQuery<{ rows: Row[]; source: string }>(`/api/explorer/squad-values?${qs({ team: code })}`);
  if (!row) return null;
  const split = (side: string) => {
    const g = games.filter((x) => x.side === side);
    const pts = g.reduce((s, x) => s + Number(x.points), 0);
    return { n: g.length, pts, ppg: g.length ? pts / g.length : 0, gf: g.reduce((s, x) => s + Number(x.goals), 0), ga: g.reduce((s, x) => s + Number(x.conceded), 0) };
  };
  const home = split('home'), away = split('away');
  const valueRank = row.squad_value_eur == null ? null : rows.filter((r) => Number(r.squad_value_eur) > Number(row.squad_value_eur)).length + 1;
  const tablePos = rows.findIndex((r) => r.entity === code) + 1;
  const proof: [string, React.ReactNode, string?][] = [
    ['Record', <Fragment key="v">{num(row.wins, 0)}W {num(row.draws, 0)}D {num(row.losses, 0)}L</Fragment>, `${num(Number(row.points) / Number(row.games), 2)} points a game`],
    ['Goals', <Fragment key="v">{num(row.goals, 0)} <span className="text-ink-4">v</span> {num(row.conceded, 0)}</Fragment>, `${num(row.clean_sheets, 0)} clean sheets`],
    ...(row.xg != null ? [['Expected goals', <Fragment key="v">{num(row.xg, 1)} <span className="text-ink-4">v</span> {num(row.xga, 1)}</Fragment>, `scored ${signed(Number(row.goals_on_xg_games) - Number(row.xg), 1)} against their xG`] as [string, React.ReactNode, string]] : []),
    ...(row.luck != null ? [['Versus market', <span key="v" className={row.luck >= 0 ? 'text-pos' : 'text-neg'}>{signed(row.luck, 1)} points</span>, `${num(row.market_points, 1)} expected by pre-closing odds`] as [string, React.ReactNode, string]] : []),
    ['Discipline', <Fragment key="v">{num(row.yellow_cards, 0)} yellow · {num(row.red_cards, 0)} red</Fragment>, `${num(row.fouls, 0)} fouls committed`],
    ...(row.squad_value_eur != null ? [['Squad value', euros(row.squad_value_eur), `${valueRank === 1 ? 'Most valuable' : `${ordinal(valueRank ?? 0)} most valuable`} squad, ${ordinal(tablePos)} in the table`] as [string, React.ReactNode, string]] : []),
  ];
  const valueRows = (values.data?.rows ?? []).map((v) => ({ season: String(v.season), value: Number(v.value_eur) / 1e6, as_of: String(v.as_of), valued: `${v.n_valued}/${v.n_players}` }));
  return (
    <article className="panel p-5 sm:p-7" aria-label={`${name(code)} profile`}>
      <header className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <KitStrip club={code} className="h-7 w-5" />
          <div>
            <h3 className="text-xl font-semibold tracking-heading text-ink">{name(code)}</h3>
            <p className="text-sm text-ink-3">{season ? seasonLabel(season) : 'All seasons'} · {num(row.games, 0)} matches in the selection</p>
          </div>
        </div>
        <button type="button" onClick={onClose} aria-label="Close profile" className="rounded-md p-2 text-ink-3 transition-colors hover:bg-wash hover:text-ink"><X className="h-4 w-4" strokeWidth={1.75} /></button>
      </header>
      <div className="mt-6 grid gap-8 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
        <dl className="divide-y divide-line">
          {proof.map(([label, value, note]) => (
            <div key={label} className="flex items-baseline justify-between gap-4 py-3">
              <dt className="text-sm text-ink-2">{label}</dt>
              <dd className="text-right"><span className="num text-[15px] font-medium text-ink">{value}</span>{note ? <span className="mt-0.5 block text-xs text-ink-3">{note}</span> : null}</dd>
            </div>
          ))}
          <div className="grid grid-cols-3 gap-2 py-3 text-sm">
            <span className="text-ink-2">Home v away</span>
            {[['Home', home], ['Away', away]].map(([label, s]) => {
              const v = s as typeof home;
              return <span key={label as string} className="num text-right text-ink"><span className="block text-xs text-ink-3">{label as string}, {v.n} games</span>{num(v.ppg, 2)} pts/game · {v.gf}–{v.ga}</span>;
            })}
          </div>
        </dl>
        <div className="min-w-0 space-y-8">
          {games.length ? (
            <div>
              <h4 className="text-sm font-medium text-ink">Every result in the selection</h4>
              <div className="mt-3 flex flex-wrap gap-1">
                {games.map((g, i) => <ResultChip key={i} result={String(g.result)} title={`${shortDate(g.date)} ${g.side === 'home' ? 'v' : '@'} ${name(g.opponent)} ${num(g.goals, 0)}-${num(g.conceded, 0)}${g.xg != null ? ` (xG ${num(g.xg, 1)}-${num(g.xga, 1)})` : ''}`} />)}
              </div>
            </div>
          ) : null}
          {valueRows.length ? (
            <ChartFrame title="Squad value by season" takeaway={<>Transfermarkt valuations dated just before each season’s first match. The selected season is in ink.</>}
              source="Transfermarkt market values (latest valuation strictly before the club's first match; unvalued players add nothing)."
              table={<ValueTable columns={['Season', 'Squad value', 'Dated', 'Players valued']} rows={valueRows.map((v) => [seasonLabel(v.season), euros(v.value * 1e6), v.as_of, v.valued])} />}>
              <div className="h-[200px]">
                <ResponsiveContainer>
                  <BarChart data={valueRows} margin={{ top: 4, right: 4, bottom: 0, left: -6 }} barCategoryGap={2}>
                    <CartesianGrid {...GRID} />
                    <XAxis dataKey="season" {...AXIS} tickFormatter={(s) => `’${String(s).slice(2, 4)}`} interval="preserveStartEnd" minTickGap={8} />
                    <YAxis {...AXIS} width={52} tickFormatter={(v) => `€${v >= 1000 ? `${(v / 1000).toFixed(1)}bn` : `${Math.round(v)}m`}`} />
                    <Tooltip cursor={{ fill: '#F3F3F1' }} content={({ active, payload }) => active && payload?.[0] ? (() => {
                      const v = payload[0].payload as typeof valueRows[number];
                      return <Tip title={seasonLabel(v.season)} rows={[['Squad value', euros(v.value * 1e6)], ['Dated', v.as_of], ['Players valued', v.valued]]} />;
                    })() : null} />
                    <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={22} isAnimationActive {...ANIM}>
                      {valueRows.map((v) => <Cell key={v.season} fill={v.season === season ? '#0C0D0E' : '#D3D3CF'} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </ChartFrame>
          ) : null}
        </div>
      </div>
    </article>
  );
}
