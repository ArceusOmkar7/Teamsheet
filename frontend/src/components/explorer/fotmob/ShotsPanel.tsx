/** League shot explorer: every Premier League shot FotMob mapped since 2020/21, filtered by club, situation,
 * body part and outcome, on one attacking half. */
import { useMemo, useState } from 'react';
import { RotateCcw, SlidersHorizontal } from 'lucide-react';
import { useQuery, useParam, qs } from '../data';
import { ChartFrame, Segmented, Empty, ValueTable, LegendKey } from '../charts';
import { Field } from '../controls';
import { ErrorNote, LoadingNote } from '../../ui';
import { getClubBranding } from '../../../utils/teamUtils';
import { Pitch, halfPt, ShotLayer, ShotDetail, ShotLegend, DensityLayer } from './Pitch';
import type { FmOptions, Shot, ShotColumns, ShotSummary } from './types';
import { OUTCOMES, SITUATION_LABELS, SHOT_TYPE_LABELS, SOURCE, fmSeason } from './types';
import type { Open } from './MatchCentre';

const INK = '#3F4245';
const DENSE = 400; // above this many shots the map opens as a density grid

/** Rebuilds shot objects from the API's columns (only the fields the map and detail need). */
function toShots(c: ShotColumns['columns'], season: number): Shot[] {
  return c.x.map((x, i) => ({
    match_id: c.match_id[i], date: '', season, teamId: c.team_id[i], playerId: c.player_id[i], playerName: c.player[i],
    min: c.minute[i], minAdded: null, period: '', x, y: c.y[i], expectedGoals: c.xg[i], expectedGoalsOnTarget: null,
    outcome: c.outcome[i], shotType: c.shot_type[i], situation: c.situation[i], isFromInsideBox: false,
    goalCrossedY: c.goal_crossed_y[i], goalCrossedZ: c.goal_crossed_z[i],
  }));
}

export function Summary({ s, label }: { s: ShotSummary; label?: string }) {
  const rows: [string, string][] = [
    ['Shots', s.shots.toLocaleString()], ['Goals', s.goals.toLocaleString()], ['Sum of shot xG', s.xg.toFixed(1)],
    ['Goals minus shot xG', `${s.goals - s.xg >= 0 ? '+' : '−'}${Math.abs(s.goals - s.xg).toFixed(1)}`],
    ['Shots that scored', s.shots ? `${((100 * s.goals) / s.shots).toFixed(1)}%` : '–'],
    ['xG per shot', s.shots ? (s.xg / s.shots).toFixed(3) : '–'],
  ];
  return (
    <div>
      {label ? <h4 className="text-sm font-medium text-ink">{label}</h4> : null}
      <dl className="mt-2 divide-y divide-line border-y border-line">
        {rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2.5 text-sm"><dt className="text-ink-2">{k}</dt><dd className="num text-[15px] font-medium text-ink">{v}</dd></div>)}
      </dl>
    </div>
  );
}

export function ShotsPanel({ options, open }: { options: FmOptions; open: Open }) {
  const seasons = options.seasons.filter((s) => s.with_shots >= 50);
  const [season, setSeason] = useParam('fseason', String(seasons[0]?.season ?? ''));
  const [team, setTeam] = useParam('fteam', '');
  const [side, setSide] = useParam('side', 'for');
  const [situation, setSituation] = useParam('situation', '');
  const [shotType, setShotType] = useParam('body', '');
  const [outcome, setOutcome] = useParam('outcome', '');
  const [person, setPerson] = useParam('person', '');
  const [selected, setSelected] = useState<number | null>(null);
  const [mode, setMode] = useState<'auto' | 'density' | 'shots'>('auto');
  const [adjusting, setAdjusting] = useState(Boolean(situation || shotType || outcome || (team && side === 'against')));
  const url = `/api/explorer/fotmob/shots?${qs({ season, team, against: team && side === 'against', person, situation, shot_type: shotType, outcome })}`;
  const q = useQuery<ShotColumns>(season ? url : null);
  const shots = useMemo(() => (q.data ? toShots(q.data.columns, Number(season)) : []), [q.data, season]);
  const teamName = (id: number) => options.teams.find((t) => t.id === id)?.name ?? '';
  const club = options.teams.find((t) => String(t.id) === team);
  const colour = club ? getClubBranding(club.code ?? undefined).primaryColor : INK;
  const sel = selected != null ? shots[selected] : null;
  const set = (f: (v: string) => void) => (v: string) => { f(v); setSelected(null); };
  const playerName = person && shots[0]?.playerName;
  const density = mode === 'density' || (mode === 'auto' && shots.length > DENSE);
  const advancedDirty = Boolean(situation || shotType || outcome || (team && side === 'against'));
  const resetAdvanced = () => {
    set(setSituation)('');
    set(setShotType)('');
    set(setOutcome)('');
    set(setSide)('for');
  };

  return (
    <div>
      <div className="border-b border-line pb-5">
        <div className="grid grid-cols-2 items-end gap-3 sm:flex sm:flex-wrap">
          <Field label="Season" className="sm:w-44">
            <select className="field" value={season} onChange={(e) => set(setSeason)(e.target.value)}>
              {seasons.map((s) => <option key={s.season} value={s.season}>{s.label}</option>)}
            </select>
          </Field>
          <Field label="Club" className="sm:w-56">
            <select className="field" value={team} onChange={(e) => set(setTeam)(e.target.value)}>
              <option value="">All clubs</option>
              {options.teams.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </Field>
          <div className="col-span-2 flex items-center gap-1 sm:col-span-1 sm:ml-auto">
            <button type="button" onClick={() => setAdjusting((v) => !v)} aria-expanded={adjusting}
              className="inline-flex h-[38px] items-center gap-2 rounded-lg px-3 text-sm text-ink-2 transition-colors hover:bg-wash hover:text-ink">
              <SlidersHorizontal className="h-4 w-4" strokeWidth={1.75} /> {adjusting ? 'Hide adjustments' : 'Adjust shot sample'}
            </button>
            {advancedDirty ? (
              <button type="button" onClick={resetAdvanced}
                className="inline-flex h-[38px] items-center gap-2 rounded-lg px-3 text-sm text-ink-2 transition-colors hover:bg-wash hover:text-ink">
                <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.75} /> Reset
              </button>
            ) : null}
          </div>
        </div>
        {adjusting ? (
          <div className="unfold mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Field label="Situation">
              <select className="field" value={situation} onChange={(e) => set(setSituation)(e.target.value)}>
                <option value="">Any situation</option>
                {options.situations.map((s) => <option key={s} value={s}>{SITUATION_LABELS[s] ?? s}</option>)}
              </select>
            </Field>
            <Field label="Body part">
              <select className="field" value={shotType} onChange={(e) => set(setShotType)(e.target.value)}>
                <option value="">Any</option>
                {options.shot_types.map((s) => <option key={s} value={s}>{SHOT_TYPE_LABELS[s] ?? s}</option>)}
              </select>
            </Field>
            <Field label="Outcome">
              <select className="field" value={outcome} onChange={(e) => set(setOutcome)(e.target.value)}>
                <option value="">Any outcome</option>
                {OUTCOMES.map((o) => <option key={o} value={o}>{o === 'Missed' ? 'Off target' : o}</option>)}
              </select>
            </Field>
            {team ? (
              <Field label="Perspective">
                <Segmented label="Shots by or against the club" value={side} onChange={set(setSide)} options={[{ id: 'for', label: 'By' }, { id: 'against', label: 'Against' }]} />
              </Field>
            ) : null}
          </div>
        ) : null}
      </div>
      {person ? (
        <p className="mt-3 text-sm text-ink-2">Showing shots by {playerName || 'one player'} only. <button type="button" className="font-medium text-ink underline" onClick={() => set(setPerson)('')}>Show everyone</button></p>
      ) : null}
      {q.error ? <div className="mt-6"><ErrorNote message={q.error} /></div> : null}
      {!q.data && q.loading ? <LoadingNote message="Loading shots…" /> : null}
      {q.data ? (
        <div className={`mt-8 grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px] ${q.loading ? 'opacity-60' : ''}`}>
          <ChartFrame
            title={`${q.data.matched.toLocaleString()} shots${club ? ` ${side === 'against' ? 'against' : 'by'} ${club.name}` : ''}, ${fmSeason(Number(season))}`}
            takeaway={q.data.matched ? `They produced ${q.data.summary.goals} goals from ${q.data.summary.xg.toFixed(1)} summed shot xG.${density ? ' Switch to every shot to select one.' : ' Select a shot for its details.'}` : undefined}
            controls={<Segmented label="Map" value={density ? 'density' : 'shots'} onChange={(v) => { setMode(v); setSelected(null); }} options={[{ id: 'density', label: 'Density' }, { id: 'shots', label: 'Every shot' }]} />}
            legend={density ? <span className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-ink-2"><span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-[2px] bg-ink/20" /><span className="h-2.5 w-2.5 rounded-[2px] bg-ink/80" />More shots from that 3 m square</span><span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full border-[1.5px] border-ink bg-white" />Goal</span></span>
              : <>{club ? <LegendKey colour={colour} label={club.name} /> : null}<ShotLegend colour={colour} /></>}
            source={`Source: ${SOURCE} Own goals are left out. Every shot is drawn attacking the goal at the top; shots from inside a team's own half sit on the halfway line.${q.data.truncated ? ' Only the first 12,000 shots are drawn.' : ''}`}
            table={<ValueTable columns={['Situation', 'Shots', 'Goals', 'Shot xG']} rows={q.data.summary.by_situation.map((r) => [SITUATION_LABELS[r.situation] ?? r.situation, r.shots.toLocaleString(), r.goals.toLocaleString(), r.xg.toFixed(1)])} />}>
            {shots.length ? (
              <div className="mx-auto max-w-[640px]">
                <Pitch label={`Shot map of ${shots.length} shots`}>
                  {density ? <DensityLayer shots={shots} /> : <ShotLayer shots={shots} pt={halfPt} colour={() => colour} selected={selected} onSelect={setSelected} />}
                </Pitch>
              </div>
            ) : <Empty>No shots fit these filters.</Empty>}
          </ChartFrame>
          <div className="space-y-6">
            {sel ? <ShotDetail shot={sel} colour={colour} team={teamName(sel.teamId)}
              onOpenPlayer={(id) => open('profiles', { person: id })} onOpenMatch={(id) => open('match', { match: id, fseason: season })} /> : null}
            <Summary s={q.data.summary} />
            <div>
              <h4 className="text-sm font-medium text-ink">By situation</h4>
              <table className="mt-2 w-full text-sm">
                <thead><tr><th className="label py-2 text-left">Situation</th><th className="label py-2 text-right">Shots</th><th className="label py-2 text-right">Goals</th><th className="label py-2 text-right">xG</th></tr></thead>
                <tbody>
                  {q.data.summary.by_situation.map((r) => (
                    <tr key={r.situation} className="border-t border-line/70">
                      <td className="py-2 text-ink-2">{SITUATION_LABELS[r.situation] ?? r.situation}</td>
                      <td className="num py-2 text-right">{r.shots}</td><td className="num py-2 text-right">{r.goals}</td><td className="num py-2 text-right">{r.xg.toFixed(1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
