/** Match centre: pick a match, then read it as a story: score and xG, the moments, every shot, the line-ups and
 * the statistics. Everything comes from the FotMob match page. */
import React, { useMemo, useState } from 'react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ReferenceDot } from 'recharts';
import { useQuery, useParam, shortDate, qs } from '../data';
import { ChartFrame, Segmented, Empty, ValueTable, Tip, AXIS, GRID, LegendKey } from '../charts';
import { Field } from '../controls';
import { KitStrip, ErrorNote, LoadingNote } from '../../ui';
import { PersonPhoto } from '../../Identity';
import { pairColours, inkOn } from '../../../utils/teamUtils';
import { Pitch, fullPt, ShotLayer, ShotDetail, ShotLegend } from './Pitch';
import type { FmOptions, MatchDetail, MatchRow, LineupPlayer, TeamStat } from './types';
import { SOURCE, minuteLabel } from './types';

export type Open = (tab: 'match' | 'shots' | 'profiles', params: Record<string, string | number>) => void;

export function MatchCentre({ options, open }: { options: FmOptions; open: Open }) {
  const [season, setSeason] = useParam('fseason', String(options.seasons[0]?.season ?? ''));
  const [team, setTeam] = useParam('fteam', '');
  const [matchId, setMatchId] = useParam('match', '');
  const list = useQuery<{ rows: MatchRow[] }>(`/api/explorer/fotmob/matches?${qs({ season, team })}`);
  const rows = useMemo(() => list.data?.rows ?? [], [list.data]);
  const chosen = matchId || (rows[0] ? String(rows[0].match_id) : '');
  const detail = useQuery<MatchDetail>(chosen ? `/api/explorer/fotmob/matches/${chosen}` : null);
  const teamsInSeason = useMemo(() => {
    const ids = new Set(rows.flatMap((r) => [r.home_team_id, r.away_team_id]));
    return options.teams.filter((t) => ids.has(t.id) || String(t.id) === team);
  }, [rows, options.teams, team]);

  return (
    <div className="grid gap-8 lg:grid-cols-[300px_minmax(0,1fr)]">
      <aside className="min-w-0">
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-1">
          <Field label="Season">
            <select className="field" value={season} onChange={(e) => { setSeason(e.target.value); setMatchId(''); }}>
              {options.seasons.map((s) => <option key={s.season} value={s.season}>{s.label}{s.with_shots ? '' : ' · no shot data'}</option>)}
            </select>
          </Field>
          <Field label="Club">
            <select className="field" value={team} onChange={(e) => { setTeam(e.target.value); setMatchId(''); }}>
              <option value="">All clubs</option>
              {teamsInSeason.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </Field>
        </div>
        {list.error ? <div className="mt-4"><ErrorNote message={list.error} /></div> : null}
        <ol className={`mt-4 max-h-[70vh] overflow-y-auto border-t border-line pr-1 transition-opacity ${list.loading ? 'opacity-50' : ''}`} aria-label="Matches">
          {rows.map((m, i) => {
            const active = String(m.match_id) === chosen;
            return (
              <li key={m.match_id}>
                {i === 0 || rows[i - 1].date !== m.date ? <p className="label pb-1 pt-3">{shortDate(m.date)}</p> : null}
                <button type="button" onClick={() => setMatchId(String(m.match_id))} aria-current={active ? 'true' : undefined}
                  className={`grid w-full grid-cols-[1fr_auto] items-center gap-x-3 gap-y-0.5 rounded-md px-2 py-2 text-left text-sm transition-colors ${active ? 'bg-wash' : 'hover:bg-wash/60'}`}>
                  <span className="flex min-w-0 items-center gap-2"><KitStrip club={m.home_code ?? undefined} /><span className="truncate text-ink">{m.home_team}</span></span>
                  <span className="num font-semibold text-ink">{m.home_score}</span>
                  <span className="flex min-w-0 items-center gap-2"><KitStrip club={m.away_code ?? undefined} /><span className="truncate text-ink">{m.away_team}</span></span>
                  <span className="num font-semibold text-ink">{m.away_score}</span>
                </button>
              </li>
            );
          })}
        </ol>
        {!rows.length && !list.loading ? <div className="mt-4"><Empty>No matches for that choice.</Empty></div> : null}
      </aside>
      <div className="min-w-0">
        {detail.error ? <ErrorNote message={detail.error} /> : null}
        {detail.data ? <MatchView key={detail.data.match_id} m={detail.data} open={open} /> : detail.loading ? <LoadingNote message="Loading the match…" /> : null}
      </div>
    </div>
  );
}

function MatchView({ m, open }: { m: MatchDetail; open: Open }) {
  const { first: home, second: away } = pairColours(m.home.code ?? undefined, m.away.code ?? undefined);
  const colour = (teamId: number) => (teamId === m.home.id ? home : away);
  return (
    <div className="view-in space-y-12">
      <Header m={m} home={home} away={away} open={open} />
      <Timeline m={m} home={home} away={away} />
      {m.shots.length ? <ShotsSection m={m} colour={colour} open={open} /> : (
        <Empty>FotMob has no shot map for this match. Shots and xG start in 2020/21.</Empty>
      )}
      <Lineups m={m} home={home} away={away} open={open} />
      <Stats m={m} home={home} away={away} />
      <p className="text-xs text-ink-3">Source: {SOURCE} Data level for this match: {m.coverage_level}.</p>
    </div>
  );
}

function Header({ m, home, away, open }: { m: MatchDetail; home: string; away: string; open: Open }) {
  const side = (s: MatchDetail['home'], c: string, right: boolean) => (
    <div className={`min-w-0 ${right ? 'text-right' : ''}`}>
      <button type="button" onClick={() => open('profiles', { club: s.id, fseason: m.season })}
        className={`inline-flex max-w-full items-center gap-2.5 text-left hover:underline ${right ? 'flex-row-reverse' : ''}`}>
        <KitStrip club={s.code ?? undefined} /><span className="truncate text-lg font-semibold tracking-heading text-ink sm:text-xl">{s.name}</span>
      </button>
      <div className={`mt-2 flex items-center gap-2 ${right ? 'flex-row-reverse' : ''}`}>
        <PersonPhoto id={s.coach?.person_id ? `FM_${s.coach.person_id}` : null} className="h-8 w-8" />
        <p className="text-xs text-ink-3">{s.coach ? `Manager ${s.coach.name}` : 'Manager not recorded'}{s.formation ? ` · ${s.formation}` : ''}</p>
      </div>
      <span className="mt-2 block h-1 w-10 rounded-full" style={{ backgroundColor: c, marginLeft: right ? 'auto' : undefined }} />
    </div>
  );
  return (
    <header>
      <p className="text-sm text-ink-3">{shortDate(m.kickoff_utc)} · Premier League {m.season_label}</p>
      <div className="mt-3 grid grid-cols-[1fr_auto_1fr] items-center gap-4 sm:gap-8">
        {side(m.home, home, false)}
        <p className="num text-center text-[2.5rem] font-semibold leading-none tracking-heading text-ink sm:text-[3.25rem]">
          {m.home.score}<span className="px-2 text-ink-4">–</span>{m.away.score}
        </p>
        {side(m.away, away, true)}
      </div>
      {m.home.xg != null ? (
        <dl className="mt-6 grid grid-cols-[1fr_auto_1fr] items-center gap-4 border-y border-line py-2.5 text-sm sm:gap-8">
          <dd className="num text-[15px] font-medium text-ink">{m.home.xg.toFixed(2)}</dd>
          <dt className="text-center text-ink-3">Expected goals (FotMob)</dt>
          <dd className="num text-right text-[15px] font-medium text-ink">{(m.away.xg ?? 0).toFixed(2)}</dd>
        </dl>
      ) : null}
    </header>
  );
}

/** Goals and cards along the match clock: home above the line, away below. */
function Timeline({ m, home, away }: { m: MatchDetail; home: string; away: string }) {
  if (!m.events.length) return null;
  const end = Math.max(90, ...m.events.map((e) => e.minute)) + 3;
  const at = (minute: number, added: number | null) => `${(100 * Math.min(end, minute + (added ?? 0) * 0.15)) / end}%`;
  return (
    <section aria-label="Goals and cards">
      <h3 className="text-[17px] font-semibold tracking-heading text-ink">Key moments</h3>
      <div className="relative mt-6 h-24">
        <div className="absolute inset-x-0 top-1/2 h-px bg-line-strong" />
        <span className="absolute top-1/2 h-3 w-px -translate-y-1/2 bg-line-strong" style={{ left: `${(100 * 45) / end}%` }} />
        {[0, 45, 90].map((t) => <span key={t} className="num absolute top-1/2 mt-2 -translate-x-1/2 text-[11px] text-ink-3" style={{ left: `${(100 * t) / end}%` }}>{t}′</span>)}
        {m.events.map((e, i) => {
          const homeSide = e.side === 'home';
          const c = homeSide ? home : away;
          const label = `${minuteLabel(e.minute, e.added)} ${e.type === 'goal' ? (e.own_goal ? 'Own goal' : 'Goal') : `${e.card} card`}: ${e.name ?? ''}${e.type === 'goal' ? ` (${e.home_score}–${e.away_score})` : ''}`;
          return (
            <span key={i} title={label} aria-label={label} role="img"
              className={`absolute -translate-x-1/2 ${homeSide ? 'bottom-1/2 mb-1.5' : 'top-1/2 mt-6'}`} style={{ left: at(e.minute, e.added) }}>
              {e.type === 'goal'
                ? <span className="block h-3.5 w-3.5 rounded-full ring-2 ring-paper" style={{ backgroundColor: c }} />
                : <span className={`block h-3.5 w-2.5 rounded-[2px] ${e.card === 'Yellow' ? 'bg-warn' : 'bg-neg'}`} />}
            </span>
          );
        })}
      </div>
      <ul className="mt-2 grid gap-x-8 gap-y-1 text-sm sm:grid-cols-2">
        {(['home', 'away'] as const).map((s) => (
          <li key={s} className={s === 'away' ? 'sm:text-right' : ''}>
            {m.events.filter((e) => e.side === s).map((e, i) => (
              <span key={i} className="block text-ink-2">
                <span className="num text-ink-3">{minuteLabel(e.minute, e.added)}</span> {e.name}
                {e.type === 'goal' ? (e.own_goal ? ' (own goal)' : '') : <span className="text-ink-3"> · {e.card === 'YellowRed' ? 'second yellow' : e.card?.toLowerCase()}</span>}
              </span>
            ))}
          </li>
        ))}
      </ul>
    </section>
  );
}

function ShotsSection({ m, colour, open }: { m: MatchDetail; colour: (id: number) => string; open: Open }) {
  const [selected, setSelected] = useState<number | null>(null);
  const shots = m.shots;
  const sel = selected != null ? shots[selected] : null;
  const count = (id: number) => shots.filter((s) => s.teamId === id);
  const race = useMemo(() => {
    const t = { home: 0, away: 0 };
    const points: { minute: number; label: string; home: number; away: number; goal?: 'home' | 'away' }[] = [{ minute: 0, label: '0′', home: 0, away: 0 }];
    for (const s of shots) {
      const key = s.teamId === m.home.id ? 'home' : 'away';
      t[key] += s.expectedGoals ?? 0;
      points.push({ minute: s.min + (s.minAdded ?? 0) * 0.01, label: minuteLabel(s.min, s.minAdded), home: +t.home.toFixed(2), away: +t.away.toFixed(2), goal: s.outcome === 'Goal' ? key : undefined });
    }
    points.push({ minute: Math.max(90, points[points.length - 1].minute), label: 'End', home: +t.home.toFixed(2), away: +t.away.toFixed(2) });
    return points;
  }, [shots, m.home.id]);
  const sum = (id: number) => count(id).reduce((a, s) => a + (s.expectedGoals ?? 0), 0);
  return (
    <section className="space-y-10">
      <ChartFrame title="Every shot"
        takeaway={`${m.home.name} took ${count(m.home.id).length} shots, ${m.away.name} ${count(m.away.id).length}. ${m.home.name} attack to the right. Select a shot for its details.`}
        legend={<><LegendKey colour={colour(m.home.id)} label={m.home.name ?? 'Home'} /><LegendKey colour={colour(m.away.id)} label={m.away.name ?? 'Away'} /><ShotLegend colour="#666A6E" /></>}
        source={`Source: ${SOURCE} Own goals are not shots and are left out.`}
        table={<ValueTable columns={['Minute', 'Team', 'Player', 'Outcome', 'xG', 'xGOT']} rows={shots.map((s) => [
          minuteLabel(s.min, s.minAdded), s.teamId === m.home.id ? m.home.name : m.away.name, s.playerName ?? '–', s.outcome,
          (s.expectedGoals ?? 0).toFixed(2), s.expectedGoalsOnTarget != null ? s.expectedGoalsOnTarget.toFixed(2) : '–'])} />}>
        <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_260px]">
          <Pitch full label={`Shot map: ${shots.length} shots`}>
            <ShotLayer shots={shots} pt={fullPt} colour={(s) => colour(s.teamId)} mirror={(s) => s.teamId !== m.home.id}
              selected={selected} onSelect={setSelected} />
          </Pitch>
          {sel ? <ShotDetail shot={sel} colour={colour(sel.teamId)} team={sel.teamId === m.home.id ? m.home.name ?? '' : m.away.name ?? ''}
            onOpenPlayer={(id) => open('profiles', { person: id })} />
            : <p className="text-sm text-ink-3 xl:pt-2">Tap or tab to a shot to see who took it, the chance it carried and where it crossed the goal line.</p>}
        </div>
      </ChartFrame>
      <ChartFrame title="How the chances added up"
        takeaway={`Summed shot xG: ${m.home.name} ${sum(m.home.id).toFixed(2)}, ${m.away.name} ${sum(m.away.id).toFixed(2)}. Dots mark goals. FotMob's match xG above can be lower than the sum when shots come in one attack, such as a rebound after a save.`}
        source={`Source: ${SOURCE}`}
        table={<ValueTable columns={['Minute', m.home.name ?? 'Home', m.away.name ?? 'Away']} rows={race.map((p) => [p.label, p.home.toFixed(2), p.away.toFixed(2)])} />}>
        <div className="h-[240px]">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={race} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
              <CartesianGrid {...GRID} />
              <XAxis dataKey="minute" type="number" domain={[0, 'dataMax']} ticks={[0, 15, 30, 45, 60, 75, 90]} tickFormatter={(v) => `${v}′`} {...AXIS} />
              <YAxis {...AXIS} width={44} />
              <Tooltip content={({ active, payload }) => active && payload?.length ? (
                <Tip title={String(payload[0].payload.label)} rows={[[m.home.name, Number(payload[0].payload.home).toFixed(2), colour(m.home.id)], [m.away.name, Number(payload[0].payload.away).toFixed(2), colour(m.away.id)]]} />) : null} />
              <Line type="stepAfter" dataKey="home" stroke={colour(m.home.id)} strokeWidth={2.25} dot={false} isAnimationActive={false} />
              <Line type="stepAfter" dataKey="away" stroke={colour(m.away.id)} strokeWidth={2.25} dot={false} isAnimationActive={false} />
              {race.filter((p) => p.goal).map((p, i) => (
                <ReferenceDot key={i} x={p.minute} y={p[p.goal!]} r={4.5} fill={colour(p.goal === 'home' ? m.home.id : m.away.id)} stroke="#FFFFFF" strokeWidth={2} />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </ChartFrame>
    </section>
  );
}

const surname = (n: string) => n.split(' ').slice(-1)[0];

function Lineups({ m, home, away, open }: { m: MatchDetail; home: string; away: string; open: Open }) {
  const [selected, setSelected] = useState<number | null>(null);
  const starters = [...m.home.starters, ...m.away.starters].filter((p) => p.layout_x != null && p.layout_y != null);
  if (!starters.length) return null;
  const all = [...m.home.starters, ...m.home.subs, ...m.away.starters, ...m.away.subs];
  const sel = all.find((p) => p.person_id === selected) ?? null;
  const pos = (p: LineupPlayer) => {
    const x = p.layout_x! * 52.5;
    const y = p.layout_y! * 68;
    return p.side === 'home' ? fullPt(x, y) : fullPt(105 - x, 68 - y);
  };
  return (
    <section>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h3 className="text-[17px] font-semibold tracking-heading text-ink">Line-ups</h3>
          <p className="mt-1 text-sm text-ink-2">{m.home.name} {m.home.formation ?? ''} v {m.away.name} {m.away.formation ?? ''}. Numbers under each player are FotMob match ratings. Select a player for more.</p>
        </div>
      </div>
      <div className="mt-4">
        <Pitch full label="Starting line-ups">
          {starters.map((p) => {
            const [cx, cy] = pos(p);
            const c = p.side === 'home' ? home : away;
            const active = selected === p.person_id;
            return (
              <g key={`${p.side}-${p.person_id}-${p.name}`} tabIndex={0} role="button" aria-label={`${p.name}${p.rating ? `, rating ${p.rating}` : ''}`}
                onClick={() => setSelected(active ? null : p.person_id)} onFocus={() => setSelected(p.person_id)}
                opacity={selected == null || active ? 1 : 0.3} className="cursor-pointer outline-none transition-opacity duration-200">
                <circle cx={cx} cy={cy} r={2.6} fill={c} stroke={active ? '#0C0D0E' : '#FFFFFF'} strokeWidth={0.5} />
                <text x={cx} y={cy + 0.9} textAnchor="middle" fontSize={2.4} fontWeight={600} fill={inkOn(c)} className="num">{p.shirt ?? ''}</text>
                <text x={cx} y={cy + 5.3} textAnchor="middle" fontSize={2.1} fontWeight={500} fill="#FFFFFF">{surname(p.name)}</text>
                {p.rating ? <text x={cx} y={cy + 7.8} textAnchor="middle" fontSize={1.9} fill="#DCEFE3" className="num">{p.rating.toFixed(1)}</text> : null}
              </g>
            );
          })}
        </Pitch>
      </div>
      {sel ? <PlayerCard p={sel} colour={sel.side === 'home' ? home : away} team={sel.side === 'home' ? m.home.name : m.away.name} open={open} /> : null}
      <div className="mt-6 grid gap-8 sm:grid-cols-2">
        {([m.home, m.away] as const).map((s, k) => (
          <div key={k}>
            <h4 className="text-sm font-medium text-ink">{s.name} substitutes</h4>
            <ul className="mt-2 divide-y divide-line border-t border-line">
              {s.subs.map((p) => (
                <li key={`${p.person_id}-${p.name}`}>
                  <button type="button" onClick={() => setSelected(p.person_id)} className={`flex w-full items-center justify-between gap-3 py-2 text-left text-sm hover:bg-wash/60 ${p.sub_in_minute == null ? 'text-ink-3' : 'text-ink'}`}>
                    <span className="flex min-w-0 items-center gap-2"><PersonPhoto id={p.person_id ? `FM_${p.person_id}` : null} className="h-7 w-7" /><span className="truncate"><span className="num mr-2 inline-block w-5 text-ink-3">{p.shirt}</span>{p.name}</span></span>
                    <span className="num shrink-0 text-xs text-ink-3">{p.sub_in_minute != null ? `on ${p.sub_in_minute}′` : 'unused'}{p.rating ? ` · ${p.rating.toFixed(1)}` : ''}</span>
                  </button>
                </li>
              ))}
              {!s.subs.length ? <li className="py-2 text-sm text-ink-3">Not recorded.</li> : null}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}

function PlayerCard({ p, colour, team, open }: { p: LineupPlayer; colour: string; team: string | null; open: Open }) {
  const rows: [string, React.ReactNode][] = [
    ['Team', team ?? '–'], ['Shirt', p.shirt ?? '–'], ['FotMob rating', p.rating != null ? p.rating.toFixed(1) : '–'],
    ['Came on', p.sub_in_minute != null ? `${p.sub_in_minute}′` : p.role === 'starter' ? 'Started' : 'Did not play'],
    ['Taken off', p.sub_out_minute != null ? `${p.sub_out_minute}′` : '–'], ['Age', p.age ?? '–'],
  ];
  return (
    <div className="unfold mt-4 max-w-md rounded-xl bg-paper p-4 ring-1 ring-line">
      <div className="flex items-center justify-between gap-3">
        <span className="flex items-center gap-3"><PersonPhoto id={p.person_id ? `FM_${p.person_id}` : null} /><span className="font-medium text-ink">{p.name}</span></span>
        <span className="h-3 w-3 rounded-full" style={{ backgroundColor: colour }} aria-hidden="true" />
      </div>
      <dl className="mt-3 divide-y divide-line border-t border-line">
        {rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2 text-sm"><dt className="text-ink-3">{k}</dt><dd className="num font-medium text-ink">{v}</dd></div>)}
      </dl>
      {p.person_id ? <button type="button" className="btn-secondary mt-3 py-1.5 text-xs" onClick={() => open('profiles', { person: p.person_id! })}>Player profile</button> : null}
    </div>
  );
}

const GROUPS: Record<string, string> = {
  top_stats: 'Top stats', shots: 'Shots', expected_goals: 'Expected goals', passes: 'Passes', defense: 'Defence',
  duels: 'Duels', discipline: 'Discipline', physical_metrics: 'Physical',
};
const leading = (v: string | number) => (typeof v === 'number' ? v : Number.parseFloat(String(v)));

function Stats({ m, home, away }: { m: MatchDetail; home: string; away: string }) {
  const [period, setPeriod] = useState<'All' | 'FirstHalf' | 'SecondHalf'>('All');
  const rows = m.team_stats.filter((s) => s.period === period);
  if (!m.team_stats.length) return null;
  const groups = [...new Set(rows.map((r) => r.group))];
  return (
    <section>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h3 className="text-[17px] font-semibold tracking-heading text-ink">Match statistics</h3>
        <Segmented label="Period" value={period} onChange={setPeriod} options={[{ id: 'All', label: 'Match' }, { id: 'FirstHalf', label: '1st half' }, { id: 'SecondHalf', label: '2nd half' }]} />
      </div>
      {!rows.length ? <div className="mt-4"><Empty>No statistics for this period.</Empty></div> : null}
      <div className="mt-5 grid gap-x-12 gap-y-8 lg:grid-cols-2">
        {groups.map((g) => (
          <div key={g}>
            <h4 className="text-sm font-medium text-ink">{GROUPS[g] ?? g}</h4>
            <dl className="mt-3 space-y-3">
              {rows.filter((r) => r.group === g).map((r: TeamStat) => {
                const h = leading(r.home);
                const a = leading(r.away);
                const total = (Number.isFinite(h) ? h : 0) + (Number.isFinite(a) ? a : 0) || 1;
                return (
                  <div key={`${g}-${r.key}`}>
                    <div className="flex justify-between gap-3 text-sm">
                      <span className="num font-medium text-ink">{r.home}</span><dt className="text-center text-ink-3">{r.title}</dt><span className="num font-medium text-ink">{r.away}</span>
                    </div>
                    <dd className="mt-1.5 flex h-1.5 gap-[2px]" aria-hidden="true">
                      <span className="rounded-full" style={{ width: `${(100 * (h || 0)) / total}%`, backgroundColor: home, opacity: h >= a ? 1 : 0.45 }} />
                      <span className="rounded-full" style={{ width: `${(100 * (a || 0)) / total}%`, backgroundColor: away, opacity: a >= h ? 1 : 0.45 }} />
                    </dd>
                  </div>
                );
              })}
            </dl>
          </div>
        ))}
      </div>
    </section>
  );
}

