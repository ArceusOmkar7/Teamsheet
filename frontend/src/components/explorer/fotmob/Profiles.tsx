/** Profiles: search a player or coach, or pick a club. Players show season lines, shots, ratings, career and dated
 * market values; coaches show their Premier League spells; clubs show a season's shots, xG, squad and coaches. */
import React, { useEffect, useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { useQuery, useParam, shortDate, euros } from '../data';
import { ChartFrame, Empty, ValueTable, Tip, AXIS, GRID, LegendKey, Segmented } from '../charts';
import { Field } from '../controls';
import { KitStrip, ErrorNote, LoadingNote } from '../../ui';
import { PersonPhoto } from '../../Identity';
import { getClubBranding } from '../../../utils/teamUtils';
import { Pitch, halfPt, ShotLayer, ShotDetail, ShotLegend } from './Pitch';
import { Summary } from './ShotsPanel';
import type { FmOptions, Person, PersonHit, Shot, Spell, TeamPage, ShotSummary } from './types';
import { SOURCE, fmSeason } from './types';
import type { Open } from './MatchCentre';

const INK = '#3F4245';
const POSITION: Record<string, string> = {
  keeper_long: 'Goalkeeper', goalkeeper: 'Goalkeeper', striker: 'Striker', coach: 'Coach',
};
const position = (p: string | null) => (p ? POSITION[p] ?? p.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase()) : '–');
const age = (birth: string | null) => {
  if (!birth) return null;
  const b = new Date(birth);
  const now = new Date();
  return now.getFullYear() - b.getFullYear() - (now < new Date(now.getFullYear(), b.getMonth(), b.getDate()) ? 1 : 0);
};

export function Profiles({ options, open }: { options: FmOptions; open: Open }) {
  const [person, setPerson] = useParam('person', '');
  const [team, setTeam] = useParam('club', '');
  const [season, setSeason] = useParam('fseason', '');
  const [typed, setTyped] = useState('');
  const [query, setQuery] = useState('');
  // Debounce typing so each keystroke does not search the archive.
  useEffect(() => { const t = window.setTimeout(() => setQuery(typed.trim()), 250); return () => window.clearTimeout(t); }, [typed]);
  const hits = useQuery<{ rows: PersonHit[] }>(query.length >= 2 ? `/api/explorer/fotmob/people?q=${encodeURIComponent(query)}` : null);

  return (
    <div>
      <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_260px]">
        <Field label="Find a player or coach">
          <span className="relative block">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-4" strokeWidth={1.75} />
            <input type="search" className="field pl-9 pr-3" style={{ backgroundImage: 'none' }} placeholder="e.g. Haaland, Guardiola" value={typed} onChange={(e) => setTyped(e.target.value)} />
          </span>
        </Field>
        <Field label="Or pick a club">
          <select className="field" value={team} onChange={(e) => { setTeam(e.target.value); setPerson(''); setTyped(''); }}>
            <option value="">Choose a club</option>
            {options.teams.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
        </Field>
      </div>
      {query.length >= 2 ? (
        <ul className="unfold mt-3 divide-y divide-line rounded-xl border border-line bg-paper">
          {(hits.data?.rows ?? []).map((h) => (
            <li key={h.person_id}>
              <button type="button" className="flex w-full items-center justify-between gap-3 px-4 py-2.5 text-left text-sm hover:bg-wash/60"
                onClick={() => { setPerson(String(h.person_id)); setTeam(''); setTyped(''); }}>
                <span className="flex items-center gap-3"><PersonPhoto id={`FM_${h.person_id}`} className="h-8 w-8" /><span className="font-medium text-ink">{h.name}</span></span>
                <span className="text-xs text-ink-3">{h.is_coach ? 'Coach' : `${position(h.position)} · ${h.appearances} matches`}{h.last_match ? ` · last ${shortDate(h.last_match)}` : ''}</span>
              </button>
            </li>
          ))}
          {hits.data && !hits.data.rows.length ? <li className="px-4 py-3 text-sm text-ink-3">Nobody in the FotMob Premier League records matches that name.</li> : null}
        </ul>
      ) : null}
      <div className="mt-10">
        {person ? <PersonView key={person} id={person} open={open} />
          : team ? <TeamView key={`${team}-${season}`} id={team} season={season} setSeason={setSeason} open={open} />
            : <Empty>Search for anyone who played or coached in a Premier League match since 2010/11, or pick a club.</Empty>}
      </div>
    </div>
  );
}

function ProofRows({ rows }: { rows: [string, React.ReactNode][] }) {
  return (
    <dl className="divide-y divide-line border-y border-line">
      {rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2.5 text-sm"><dt className="text-ink-2">{k}</dt><dd className="num text-right text-[15px] font-medium text-ink">{v}</dd></div>)}
    </dl>
  );
}

function PersonView({ id, open }: { id: string; open: Open }) {
  const q = useQuery<Person>(`/api/explorer/fotmob/people/${id}`);
  if (q.error) return <ErrorNote message={q.error} />;
  if (!q.data) return <LoadingNote message="Loading the profile…" />;
  const p = q.data;
  const a = age(p.birth_date);
  return (
    <div className="view-in space-y-12">
      <header className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div>
          <div className="flex items-center gap-4"><PersonPhoto id={`FM_${id}`} className="h-20 w-20" /><h2 className="text-[2rem] font-semibold leading-[1.1] tracking-display text-ink sm:text-[2.5rem]">{p.name}</h2></div>
          <p className="mt-2 text-[15px] text-ink-3">{p.is_coach ? 'Coach' : position(p.position)}{p.country ? ` · ${p.country}` : ''}</p>
        </div>
        <ProofRows rows={[
          ['Born', p.birth_date ? `${shortDate(p.birth_date)}${a != null ? ` (age ${a})` : ''}` : '–'],
          ...(p.is_coach ? [] : [['Height', p.height_cm ? `${p.height_cm} cm` : '–'], ['Preferred foot', p.preferred_foot ?? '–']] as [string, string][]),
        ]} />
      </header>
      {p.is_coach ? <CoachSpells spells={p.spells ?? []} open={open} /> : <PlayerBody p={p} open={open} />}
      <Career p={p} />
      <p className="text-xs text-ink-3">Source: FotMob player page and match pages. Career and market values are as FotMob listed them on 29 Oct 2026.</p>
    </div>
  );
}

function PlayerBody({ p, open }: { p: Person; open: Open }) {
  const seasons = p.seasons ?? [];
  const shotSeasons = seasons.filter((s) => s.season >= 2020 && (s.shots ?? 0) > 0);
  const [season, setSeason] = useState<number | null>(shotSeasons[0]?.season ?? null);
  const [selected, setSelected] = useState<number | null>(null);
  const shots = useMemo(() => (p.shots ?? []).filter((s) => s.season === season), [p.shots, season]);
  const sel = selected != null ? shots[selected] : null;
  const rated = useMemo(() => (p.matches ?? []).filter((m) => m.rating_title != null).slice(0, 60).reverse()
    .map((m) => ({ date: m.date, rating: m.rating_title, minutes: m.minutes_played, goals: m.goals })), [p.matches]);
  const summary = useMemo<ShotSummary>(() => ({
    shots: shots.length, goals: shots.filter((s) => s.outcome === 'Goal').length,
    xg: shots.reduce((t, s) => t + (s.expectedGoals ?? 0), 0), on_target: 0, by_situation: [],
  }), [shots]);
  return (
    <>
      <section>
        <h3 className="text-[17px] font-semibold tracking-heading text-ink">Premier League seasons</h3>
        {seasons.length ? (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[720px] text-sm">
              <thead><tr className="text-right">{['Season', 'Club', 'Apps', 'Minutes', 'Goals', 'Assists', 'Shot xG', 'xA', 'Rating'].map((c, i) => <th key={c} className={`label border-b border-line py-2 ${i < 2 ? 'text-left' : ''}`}>{c}</th>)}</tr></thead>
              <tbody>
                {seasons.map((s) => (
                  <tr key={s.season} className="border-b border-line/70 text-right">
                    <td className="py-2.5 text-left text-ink">{s.label}</td>
                    <td className="py-2.5 text-left">
                      {s.teams.map((t) => <button key={t.id} type="button" className="mr-3 inline-flex items-center gap-1.5 hover:underline" onClick={() => open('profiles', { club: t.id, fseason: s.season })}><KitStrip club={t.code ?? undefined} />{t.name}</button>)}
                    </td>
                    {[s.appearances, s.minutes, s.goals, s.assists, s.xg, s.xa, s.rating].map((v, i) => (
                      <td key={i} className="num py-2.5">{v == null ? '–' : i >= 4 ? Number(v).toFixed(i === 6 ? 2 : 1) : Math.round(Number(v)).toLocaleString()}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-2 text-xs text-ink-3">Appearances count matches with minutes. Shot xG and xA start in 2020/21; ratings in 2016/17.</p>
          </div>
        ) : <div className="mt-4"><Empty>No Premier League appearances in the FotMob records.</Empty></div>}
      </section>
      {shotSeasons.length ? (
        <ChartFrame title="Shots" takeaway={`${summary.shots} shots and ${summary.goals} goals from ${summary.xg.toFixed(1)} shot xG in ${fmSeason(season!)}.`}
          controls={<Segmented label="Season" value={String(season)} onChange={(v) => { setSeason(Number(v)); setSelected(null); }} options={shotSeasons.slice(0, 6).map((s) => ({ id: String(s.season), label: s.label }))} />}
          legend={<ShotLegend colour={INK} />} source={`Source: ${SOURCE}`}
          table={<ValueTable columns={['Date', 'Minute', 'Outcome', 'xG']} rows={shots.map((s) => [shortDate(s.date), `${s.min}′`, s.outcome, (s.expectedGoals ?? 0).toFixed(2)])} />}>
          <div className="grid gap-6 lg:grid-cols-[minmax(0,560px)_1fr]">
            <Pitch label={`${shots.length} shots`}><ShotLayer shots={shots} pt={halfPt} colour={() => INK} selected={selected} onSelect={setSelected} /></Pitch>
            <div className="space-y-6">
              {sel ? <ShotDetail shot={sel} colour={INK} team={shortDate(sel.date)} onOpenMatch={(m) => open('match', { match: m, fseason: sel.season })} /> : null}
              <Summary s={summary} />
            </div>
          </div>
        </ChartFrame>
      ) : null}
      {rated.length ? (
        <ChartFrame title="Match ratings" takeaway={`FotMob ratings in the last ${rated.length} rated Premier League matches.`} source="Source: FotMob match ratings (0–10)."
          table={<ValueTable columns={['Date', 'Rating', 'Minutes', 'Goals']} rows={rated.map((r) => [shortDate(r.date), r.rating!.toFixed(1), r.minutes ?? '–', r.goals ?? '–'])} />}>
          <div className="h-[220px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={rated} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
                <CartesianGrid {...GRID} />
                <XAxis dataKey="date" tickFormatter={(d) => shortDate(d).replace(/^\d+ /, '')} minTickGap={40} {...AXIS} />
                <YAxis domain={[4, 10]} {...AXIS} width={40} />
                <Tooltip content={({ active, payload }) => active && payload?.length ? <Tip title={shortDate(payload[0].payload.date)} rows={[['Rating', Number(payload[0].payload.rating).toFixed(1)], ['Minutes', payload[0].payload.minutes ?? '–']]} /> : null} />
                <Line dataKey="rating" stroke={INK} strokeWidth={2} dot={{ r: 2.5, stroke: '#FFFFFF', strokeWidth: 1.5, fill: INK }} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>
      ) : null}
      <MarketValues p={p} />
    </>
  );
}

function MarketValues({ p }: { p: Person }) {
  const values = p.market_values.filter((v) => v.currency === 'EUR').map((v) => ({ ...v, t: Date.parse(v.date) }));
  if (!values.length) return null;
  const last = values[values.length - 1];
  const peak = values.reduce((a, b) => (b.value > a.value ? b : a));
  return (
    <ChartFrame title="Market value" takeaway={`${euros(last.value)} on ${shortDate(last.date)}; highest ${euros(peak.value)} on ${shortDate(peak.date)}.`}
      legend={<><LegendKey colour={INK} label="Estimate" line /><LegendKey colour="#A2A5A8" label="Lower and upper bound" line /></>}
      source="Source: SciSports estimates as published on the FotMob player page. An estimate, not a transfer fee."
      table={<ValueTable columns={['Date', 'Value', 'Lower', 'Upper']} rows={[...values].reverse().map((v) => [shortDate(v.date), euros(v.value), euros(v.lower_bound), euros(v.upper_bound)])} />}>
      <div className="h-[220px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={values} margin={{ top: 8, right: 12, bottom: 0, left: 4 }}>
            <CartesianGrid {...GRID} />
            <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']} tickFormatter={(t) => String(new Date(t).getFullYear())} minTickGap={40} {...AXIS} />
            <YAxis tickFormatter={(v) => euros(v)} {...AXIS} width={56} />
            <Tooltip content={({ active, payload }) => active && payload?.length ? <Tip title={shortDate(payload[0].payload.date)} rows={[['Value', euros(payload[0].payload.value)], ['Range', `${euros(payload[0].payload.lower_bound)}–${euros(payload[0].payload.upper_bound)}`]]} /> : null} />
            <Line dataKey="upper_bound" stroke="#A2A5A8" strokeWidth={1} dot={false} isAnimationActive={false} />
            <Line dataKey="lower_bound" stroke="#A2A5A8" strokeWidth={1} dot={false} isAnimationActive={false} />
            <Line dataKey="value" stroke={INK} strokeWidth={2.25} dot={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </ChartFrame>
  );
}

function Career({ p }: { p: Person }) {
  const kinds = [...new Set(p.career.map((c) => c.kind))];
  if (!p.career.length) return null;
  const label: Record<string, string> = { senior: 'Club career', youth: 'Youth', 'national team': 'National team', coach: 'Coaching career' };
  return (
    <section className="grid gap-8 lg:grid-cols-2">
      {kinds.map((k) => (
        <div key={k}>
          <h3 className="text-[17px] font-semibold tracking-heading text-ink">{label[k] ?? k}</h3>
          <ul className="mt-3 divide-y divide-line border-y border-line">
            {p.career.filter((c) => c.kind === k).map((c, i) => (
              <li key={i} className="flex items-center justify-between gap-4 py-2.5 text-sm">
                <span className="text-ink">{c.team}</span>
                <span className="num text-right text-ink-3">{c.start_date ? c.start_date.slice(0, 4) : '?'}–{c.end_date ? c.end_date.slice(0, 4) : 'now'}{c.appearances != null && c.appearances !== '' ? ` · ${c.appearances} apps` : ''}{c.goals != null && c.goals !== '' && k !== 'coach' ? `, ${c.goals} goals` : ''}</span>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}

function CoachSpells({ spells, open, title = 'Premier League spells' }: { spells: Spell[]; open: Open; title?: string }) {
  if (!spells.length) return <Empty>No Premier League matches with this coach on the line-up.</Empty>;
  return (
    <section>
      <h3 className="text-[17px] font-semibold tracking-heading text-ink">{title}</h3>
      <p className="mt-1 max-w-2xl text-sm text-ink-3">Built from the coach FotMob lists on each line-up, so a spell ends whenever someone else is listed, such as a stand-in for one match. League matches since 2010/11 only.</p>
      <div className="mt-4 overflow-x-auto">
        <table className="w-full min-w-[620px] text-sm">
          <thead><tr className="text-right">{[spells[0].team ? 'Club' : 'Coach', 'From', 'To', 'Matches', 'W', 'D', 'L', 'Points per game'].map((c, i) => <th key={c} className={`label border-b border-line py-2 ${i === 0 ? 'text-left' : ''}`}>{c}</th>)}</tr></thead>
          <tbody>
            {spells.map((s, i) => (
              <tr key={i} className="border-b border-line/70 text-right">
                <td className="py-2.5 text-left">
                  {s.team ? <button type="button" className="inline-flex items-center gap-1.5 hover:underline" onClick={() => open('profiles', { club: s.team!.id })}><KitStrip club={s.team.code ?? undefined} />{s.team.name}</button>
                    : s.person_id ? <button type="button" className="hover:underline" onClick={() => open('profiles', { person: s.person_id! })}>{s.name}</button> : s.name}
                </td>
                <td className="num py-2.5">{shortDate(s.first_match)}</td><td className="num py-2.5">{shortDate(s.last_match)}</td>
                <td className="num py-2.5">{s.matches}</td><td className="num py-2.5">{s.wins}</td><td className="num py-2.5">{s.draws}</td><td className="num py-2.5">{s.losses}</td>
                <td className="num py-2.5 font-medium">{s.points_per_game.toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function TeamView({ id, season, setSeason, open }: { id: string; season: string; setSeason: (s: string) => void; open: Open }) {
  const q = useQuery<TeamPage>(`/api/explorer/fotmob/teams/${id}${season ? `?season=${season}` : ''}`);
  const [view, setView] = useState<'for' | 'against'>('for');
  const [selected, setSelected] = useState<number | null>(null);
  if (q.error) {
    return <div className="space-y-3"><ErrorNote message="That club has no Premier League matches in that season." />
      {season ? <button type="button" className="btn-secondary" onClick={() => setSeason('')}>Show its latest season</button> : null}</div>;
  }
  if (!q.data) return <LoadingNote message="Loading the club…" />;
  const t = q.data;
  const colour = getClubBranding(t.team.code ?? undefined).primaryColor;
  const shots: Shot[] = view === 'for' ? t.shots_for : t.shots_against;
  const sel = selected != null ? shots[selected] : null;
  const pts = t.matches.reduce((a, m) => a + (m.goals_for > m.goals_against ? 3 : m.goals_for === m.goals_against ? 1 : 0), 0);
  const seasonCoaches = t.coaches.filter((c) => t.matches.some((m) => m.date >= c.first_match && m.date <= c.last_match));
  const hasXg = t.matches.some((m) => m.xg_for != null);
  return (
    <div className="view-in space-y-12">
      <header className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div>
          <div className="flex items-center gap-3"><KitStrip club={t.team.code ?? undefined} className="h-5 w-3.5" /><h2 className="text-[2rem] font-semibold leading-[1.1] tracking-display text-ink sm:text-[2.5rem]">{t.team.name}</h2></div>
          <div className="mt-4 w-44">
            <Field label="Season">
              <select className="field" value={String(t.season)} onChange={(e) => setSeason(e.target.value)}>
                {t.seasons.map((s) => <option key={s} value={s}>{fmSeason(s)}</option>)}
              </select>
            </Field>
          </div>
        </div>
        <ProofRows rows={[
          ['League matches', t.matches.length], ['Points', pts],
          ['Goals', `${t.matches.reduce((a, m) => a + m.goals_for, 0)} for, ${t.matches.reduce((a, m) => a + m.goals_against, 0)} against`],
          ...(hasXg ? [['FotMob xG', `${t.matches.reduce((a, m) => a + (m.xg_for ?? 0), 0).toFixed(1)} for, ${t.matches.reduce((a, m) => a + (m.xg_against ?? 0), 0).toFixed(1)} against`]] as [string, string][] : []),
          ['Coach', seasonCoaches.map((c) => c.name).join(', ') || '–'],
        ]} />
      </header>
      {hasXg ? (
        <ChartFrame title="Chances for and against, match by match" takeaway="FotMob's match xG for the club and for its opponents. Select a point for the match."
          legend={<><LegendKey colour={colour} label="xG for" line /><LegendKey colour="#A2A5A8" label="xG against" line /></>}
          source={`Source: ${SOURCE}`}
          table={<ValueTable columns={['Date', 'Opponent', 'Score', 'xG for', 'xG against']} rows={t.matches.map((m) => [shortDate(m.date), `${m.opponent.name} (${m.venue})`, `${m.goals_for}–${m.goals_against}`, m.xg_for?.toFixed(2) ?? '–', m.xg_against?.toFixed(2) ?? '–'])} />}>
          <div className="h-[240px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={t.matches} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}
                onClick={(e) => { const m = t.matches[Number(e?.activeTooltipIndex)]; if (m) open('match', { match: m.match_id, fseason: t.season }); }}>
                <CartesianGrid {...GRID} />
                <XAxis dataKey="date" tickFormatter={(d) => shortDate(d).replace(/ \d{4}$/, '')} minTickGap={30} {...AXIS} />
                <YAxis {...AXIS} width={40} />
                <Tooltip content={({ active, payload }) => active && payload?.length ? (
                  <Tip title={`${payload[0].payload.opponent.name} (${payload[0].payload.venue}) ${payload[0].payload.goals_for}–${payload[0].payload.goals_against}`}
                    rows={[['xG for', Number(payload[0].payload.xg_for ?? 0).toFixed(2), colour], ['xG against', Number(payload[0].payload.xg_against ?? 0).toFixed(2), '#A2A5A8']]} />) : null} />
                <Line dataKey="xg_against" stroke="#A2A5A8" strokeWidth={2} dot={false} isAnimationActive={false} />
                <Line dataKey="xg_for" stroke={colour} strokeWidth={2.25} dot={{ r: 2.5, stroke: '#FFFFFF', strokeWidth: 1.5, fill: colour }} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </ChartFrame>
      ) : null}
      {t.shots_for.length || t.shots_against.length ? (
        <ChartFrame title={view === 'for' ? 'Shots taken' : 'Shots faced'}
          takeaway={view === 'for' ? `${t.summary_for.shots} shots, ${t.summary_for.goals} goals from ${t.summary_for.xg.toFixed(1)} shot xG.` : `${t.summary_against.shots} shots faced, ${t.summary_against.goals} goals conceded from ${t.summary_against.xg.toFixed(1)} shot xG.`}
          controls={<Segmented label="Shots" value={view} onChange={(v) => { setView(v); setSelected(null); }} options={[{ id: 'for', label: 'Taken' }, { id: 'against', label: 'Faced' }]} />}
          legend={<ShotLegend colour={view === 'for' ? colour : INK} />} source={`Source: ${SOURCE} Own goals are left out.`}
          table={<ValueTable columns={['Situation', 'Shots', 'Goals', 'Shot xG']} rows={(view === 'for' ? t.summary_for : t.summary_against).by_situation.map((r) => [r.situation, r.shots, r.goals, r.xg.toFixed(1)])} />}>
          <div className="grid gap-6 lg:grid-cols-[minmax(0,560px)_1fr]">
            <Pitch label={`${shots.length} shots`}><ShotLayer shots={shots} pt={halfPt} colour={() => (view === 'for' ? colour : INK)} selected={selected} onSelect={setSelected} /></Pitch>
            <div className="space-y-6">
              {sel ? <ShotDetail shot={sel} colour={view === 'for' ? colour : INK} team={shortDate(sel.date)} onOpenPlayer={(p) => open('profiles', { person: p })} onOpenMatch={(m) => open('match', { match: m, fseason: t.season })} /> : null}
              <Summary s={view === 'for' ? t.summary_for : t.summary_against} />
            </div>
          </div>
        </ChartFrame>
      ) : <Empty>No shot map for {t.season_label}: FotMob shots start in 2020/21.</Empty>}
      <section>
        <h3 className="text-[17px] font-semibold tracking-heading text-ink">Squad, {t.season_label}</h3>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[620px] text-sm">
            <thead><tr className="text-right">{['Player', 'Apps', 'Minutes', 'Goals', 'Assists', 'Shot xG', 'Rating'].map((c, i) => <th key={c} className={`label border-b border-line py-2 ${i === 0 ? 'text-left' : ''}`}>{c}</th>)}</tr></thead>
            <tbody>
              {t.squad.map((p) => (
                <tr key={p.person_id} className="border-b border-line/70 text-right">
                  <td className="py-2.5 text-left"><button type="button" className="inline-flex items-center gap-2 text-ink hover:underline" onClick={() => open('profiles', { person: p.person_id })}><PersonPhoto id={`FM_${p.person_id}`} className="h-7 w-7" />{p.name}</button></td>
                  <td className="num py-2.5">{p.appearances}</td><td className="num py-2.5">{Math.round(p.minutes).toLocaleString()}</td>
                  <td className="num py-2.5">{p.goals ?? '–'}</td><td className="num py-2.5">{p.assists ?? '–'}</td>
                  <td className="num py-2.5">{p.xg != null ? p.xg.toFixed(1) : '–'}</td><td className="num py-2.5">{p.rating != null ? p.rating.toFixed(2) : '–'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <CoachSpells spells={t.coaches} open={open} title="Coaches since 2010/11" />
    </div>
  );
}
