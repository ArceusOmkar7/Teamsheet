import React, { useState, useEffect, useMemo, startTransition } from 'react';
import type { Team, FreezeFrameItem, FeatureRecord, TacticalProfile } from '../types';
import { fetchFreezeFrames, queryFeatures, fetchTeamTacticalProfile } from '../api';
import { FreezeFramePitch } from './FreezeFramePitch';
import { Download, Search, Loader2 } from 'lucide-react';
import { pairColours } from '../utils/teamUtils';
import { ErrorNote, KitStrip, LoadingNote, PageHeader, Section, SectionTitle } from './ui';

interface DataExplorerViewProps {
  teams: Team[];
  seasons: string[];
}

const PROFILE_DIMENSIONS = [
  { key: 'attack', label: 'Attack (from Elo)' },
  { key: 'defense', label: 'Defence (from Elo)' },
  { key: 'transition_tempo', label: 'Shots per goal' },
  { key: 'compactness', label: 'Opp. xG per shot' },
  { key: 'sprint_load', label: 'Rest and congestion' },
  { key: 'set_piece_threat', label: 'Corner edge' },
] as const;

type NumericFeature =
  | 'elo_diff'
  | 'xg_diff_form_last_5'
  | 'points_diff_last_5'
  | 'tactical_transition_pace_diff'
  | 'high_speed_running_diff'
  | 'late_game_intensity_ratio'
  | 'shot_box_congestion_edge'
  | 'defensive_compactness_home';

const AXIS_OPTIONS: { key: NumericFeature; label: string }[] = [
  { key: 'elo_diff', label: 'Elo difference' },
  { key: 'xg_diff_form_last_5', label: 'xG difference, last 5' },
  { key: 'points_diff_last_5', label: 'Points difference, last 5' },
  { key: 'tactical_transition_pace_diff', label: 'Shots-per-goal difference (proxy)' },
  { key: 'high_speed_running_diff', label: 'Rest and congestion difference (proxy)' },
  { key: 'late_game_intensity_ratio', label: 'Clean-sheet ratio (proxy)' },
  { key: 'shot_box_congestion_edge', label: 'Shot quality edge (proxy)' },
  { key: 'defensive_compactness_home', label: 'Home opp. xG per shot (proxy, scaled)' },
];

const RESULT_COLOURS: Record<string, string> = { H: '#1F7A4D', D: '#A2A5A8', A: '#B42318' };
const RESULT_LABELS: Record<string, string> = { H: 'Home win', D: 'Draw', A: 'Away win' };

/** Rounded tick values covering [min, max]. */
function ticks(min: number, max: number, count = 5) {
  if (min === max) return [min];
  const raw = (max - min) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(min / step) * step; v <= max + 1e-9; v += step) out.push(+v.toFixed(6));
  return out;
}

const fmtTick = (v: number) => (Math.abs(v) >= 100 ? v.toFixed(0) : Math.abs(v) >= 10 ? v.toFixed(0) : v.toFixed(1));

// ── Profile radar (fixed 0–100 scale for both clubs) ─────────────────────────

const ProfileRadar: React.FC<{ a: TacticalProfile | null; b: TacticalProfile | null; colourA: string; colourB: string }> = ({
  a,
  b,
  colourA,
  colourB,
}) => {
  const R = 118;
  const cx = 180;
  const cy = 180;
  const angle = (i: number) => ((Math.PI * 2) / PROFILE_DIMENSIONS.length) * i - Math.PI / 2;
  const points = (p: TacticalProfile) =>
    PROFILE_DIMENSIONS.map((d, i) => {
      const r = (p[d.key] / 100) * R;
      return `${cx + r * Math.cos(angle(i))},${cy + r * Math.sin(angle(i))}`;
    }).join(' ');

  return (
    <svg viewBox="0 0 360 360" className="mx-auto aspect-square w-full max-w-[360px]" role="img" aria-label="Club profile comparison">
      {[25, 50, 75, 100].map((level) => (
        <polygon
          key={level}
          points={PROFILE_DIMENSIONS.map((_, i) => {
            const r = (level / 100) * R;
            return `${cx + r * Math.cos(angle(i))},${cy + r * Math.sin(angle(i))}`;
          }).join(' ')}
          fill="none"
          stroke={level === 100 ? '#D3D3CF' : '#E7E7E4'}
          strokeWidth="1"
        />
      ))}
      {PROFILE_DIMENSIONS.map((d, i) => (
        <g key={d.key}>
          <line x1={cx} y1={cy} x2={cx + R * Math.cos(angle(i))} y2={cy + R * Math.sin(angle(i))} stroke="#E7E7E4" />
          <text
            x={cx + (R + 24) * Math.cos(angle(i))}
            y={cy + (R + 24) * Math.sin(angle(i)) + 4}
            fill="#666A6E"
            fontSize="11"
            textAnchor="middle"
            fontFamily="Satoshi, sans-serif"
          >
            {d.label}
          </text>
        </g>
      ))}
      {a ? <polygon points={points(a)} fill={colourA} fillOpacity="0.14" stroke={colourA} strokeWidth="2" strokeLinejoin="round" /> : null}
      {b ? <polygon points={points(b)} fill={colourB} fillOpacity="0.14" stroke={colourB} strokeWidth="2" strokeLinejoin="round" /> : null}
    </svg>
  );
};

// ── Scatter (axes scaled to the data actually shown) ─────────────────────────

const W = 720;
const H = 320;
const PAD = { l: 52, r: 16, t: 16, b: 40 };

const FeatureScatter: React.FC<{
  records: FeatureRecord[];
  x: NumericFeature;
  y: NumericFeature;
  xLabel: string;
  yLabel: string;
}> = ({ records, x, y, xLabel, yLabel }) => {
  const [hovered, setHovered] = useState<FeatureRecord | null>(null);

  // Only matches with both values; nothing is filled in.
  const pts = useMemo(
    () => records.filter((r) => typeof r[x] === 'number' && typeof r[y] === 'number') as (FeatureRecord & Record<NumericFeature, number>)[],
    [records, x, y],
  );

  if (pts.length === 0) {
    return <p className="rounded-xl border border-line bg-paper py-16 text-center text-sm text-ink-3">No matches have both values. Pick different axes or widen the filters.</p>;
  }

  const xs = pts.map((p) => p[x]);
  const ys = pts.map((p) => p[y]);
  const pad = (lo: number, hi: number) => {
    const span = hi - lo || Math.abs(hi) || 1;
    return [lo - span * 0.05, hi + span * 0.05] as const;
  };
  const [x0, x1] = pad(Math.min(...xs), Math.max(...xs));
  const [y0, y1] = pad(Math.min(...ys), Math.max(...ys));
  const sx = (v: number) => PAD.l + ((v - x0) / (x1 - x0)) * (W - PAD.l - PAD.r);
  const sy = (v: number) => H - PAD.b - ((v - y0) / (y1 - y0)) * (H - PAD.t - PAD.b);

  return (
    <div className="panel relative p-3 sm:p-4">
      <svg viewBox={`0 0 ${W} ${H}`} className="block h-auto w-full" role="img" aria-label={`${yLabel} against ${xLabel}`} onMouseLeave={() => setHovered(null)}>
        {ticks(y0, y1).map((t) => (
          <g key={`y${t}`}>
            <line x1={PAD.l} x2={W - PAD.r} y1={sy(t)} y2={sy(t)} stroke={t === 0 ? '#D3D3CF' : '#EFEFEC'} />
            <text x={PAD.l - 8} y={sy(t) + 4} fill="#666A6E" fontSize="11" textAnchor="end" fontFamily="Satoshi, sans-serif">{fmtTick(t)}</text>
          </g>
        ))}
        {ticks(x0, x1, 6).map((t) => (
          <g key={`x${t}`}>
            <line y1={PAD.t} y2={H - PAD.b} x1={sx(t)} x2={sx(t)} stroke={t === 0 ? '#D3D3CF' : '#EFEFEC'} />
            <text x={sx(t)} y={H - PAD.b + 16} fill="#666A6E" fontSize="11" textAnchor="middle" fontFamily="Satoshi, sans-serif">{fmtTick(t)}</text>
          </g>
        ))}
        <text x={(PAD.l + W - PAD.r) / 2} y={H - 4} fill="#3F4245" fontSize="11.5" textAnchor="middle" fontFamily="Satoshi, sans-serif">{xLabel}</text>
        {pts.map((r) => {
          const isHover = hovered?.match_id === r.match_id;
          return (
            <circle
              key={r.match_id}
              cx={sx(r[x])}
              cy={sy(r[y])}
              r={isHover ? 6 : 4}
              fill={RESULT_COLOURS[r.result_label ?? ''] ?? '#A2A5A8'}
              fillOpacity={hovered && !isHover ? 0.35 : 0.85}
              stroke="#fff"
              strokeWidth="1"
              onMouseEnter={() => setHovered(r)}
              style={{ transition: 'fill-opacity 150ms' }}
            />
          );
        })}
      </svg>
      <div className="pointer-events-none absolute left-16 top-4 text-xs text-ink-2">{yLabel}</div>

      {hovered ? (
        <div className="pointer-events-none absolute right-4 top-4 rounded-lg border border-line bg-paper px-3 py-2.5 text-xs shadow-[0_4px_16px_-4px_rgba(12,13,14,0.12)]">
          <div className="font-medium text-ink">
            {hovered.home_team_id} {hovered.home_goals ?? ''}–{hovered.away_goals ?? ''} {hovered.away_team_id}
          </div>
          <div className="num mt-0.5 text-ink-3">{hovered.date} · MW {hovered.matchweek}</div>
          <div className="num mt-1.5 text-ink-2">{xLabel}: <span className="font-medium text-ink">{hovered[x]!.toFixed(2)}</span></div>
          <div className="num text-ink-2">{yLabel}: <span className="font-medium text-ink">{hovered[y]!.toFixed(2)}</span></div>
        </div>
      ) : null}

      <div className="mt-2 flex gap-5 px-1 text-xs text-ink-3">
        {Object.entries(RESULT_LABELS).map(([k, v]) => (
          <span key={k} className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full" style={{ backgroundColor: RESULT_COLOURS[k] }} />
            {v}
          </span>
        ))}
        <span className="num ml-auto">{pts.length} matches plotted</span>
      </div>
    </div>
  );
};

// ── View ─────────────────────────────────────────────────────────────────────

const num = (v: number | null | undefined, digits: number, suffix = '') =>
  typeof v === 'number' ? `${v.toFixed(digits)}${suffix}` : '—';
const signed = (v: number | null | undefined, digits: number) =>
  typeof v === 'number' ? (v > 0 ? `+${v.toFixed(digits)}` : v.toFixed(digits)) : '—';

export const DataExplorerView: React.FC<DataExplorerViewProps> = ({ teams, seasons }) => {
  const [freezeFrames, setFreezeFrames] = useState<FreezeFrameItem[]>([]);
  const [records, setRecords] = useState<FeatureRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [queryLoading, setQueryLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const [selectedSeason, setSelectedSeason] = useState<string>('');
  const [minMatchweek, setMinMatchweek] = useState<number>(1);
  const [maxMatchweek, setMaxMatchweek] = useState<number>(38);
  const [minEloDiff, setMinEloDiff] = useState<number>(-400);
  const [maxEloDiff, setMaxEloDiff] = useState<number>(400);
  const [selectedResult, setSelectedResult] = useState<string>('');
  const [selectedTeam, setSelectedTeam] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');

  const [clubA, setClubA] = useState<string>('ARS');
  const [clubB, setClubB] = useState<string>('MCI');
  const [profileA, setProfileA] = useState<TacticalProfile | null>(null);
  const [profileB, setProfileB] = useState<TacticalProfile | null>(null);

  const [scatterX, setScatterX] = useState<NumericFeature>('elo_diff');
  const [scatterY, setScatterY] = useState<NumericFeature>('xg_diff_form_last_5');

  useEffect(() => {
    const init = async () => {
      setLoading(true);
      setError(null);
      try {
        const [ffs, initial] = await Promise.all([
          fetchFreezeFrames().catch(() => []),
          queryFeatures({ limit: 100 }).catch(() => null),
        ]);
        setFreezeFrames(ffs);
        setRecords(initial?.records ?? []);
        if (!initial) setError('Match features could not be loaded.');
      } catch (err: any) {
        setError(err.message || 'The data explorer could not be loaded.');
      } finally {
        setLoading(false);
      }
    };
    init();
  }, []);

  useEffect(() => {
    if (clubA) fetchTeamTacticalProfile(clubA).then(setProfileA).catch(() => setProfileA(null));
  }, [clubA]);
  useEffect(() => {
    if (clubB) fetchTeamTacticalProfile(clubB).then(setProfileB).catch(() => setProfileB(null));
  }, [clubB]);

  const applyFilters = async () => {
    setQueryLoading(true);
    setError(null);
    try {
      const res = await queryFeatures({
        season: selectedSeason || undefined,
        min_matchweek: minMatchweek,
        max_matchweek: maxMatchweek,
        min_elo_diff: minEloDiff,
        max_elo_diff: maxEloDiff,
        result: selectedResult || undefined,
        team: selectedTeam || undefined,
        limit: 150,
      });
      startTransition(() => {
        setRecords(res.records || []);
      });
    } catch (err: any) {
      setError(err.message || 'The filtered query failed. Try again.');
    } finally {
      setQueryLoading(false);
    }
  };

  const filteredRecords = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return records;
    return records.filter(
      (r) => r.match_id.toLowerCase().includes(q) || r.home_team_id.toLowerCase().includes(q) || r.away_team_id.toLowerCase().includes(q),
    );
  }, [records, searchQuery]);

  const handleExportCsv = () => {
    if (filteredRecords.length === 0) return;
    const keys = Object.keys(filteredRecords[0]);
    const esc = (v: unknown) => (v == null ? '' : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const lines = [keys.join(','), ...filteredRecords.map((r) => keys.map((k) => esc((r as any)[k])).join(','))];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `teamsheet_features_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) return <LoadingNote message="Loading freeze frames and match features…" />;

  const { first: colourA, second: colourB } = pairColours(clubA, clubB);
  const nameOf = (code: string) => teams.find((t) => t.code === code)?.name ?? code;
  const xLabel = AXIS_OPTIONS.find((o) => o.key === scatterX)!.label;
  const yLabel = AXIS_OPTIONS.find((o) => o.key === scatterY)!.label;

  return (
    <div>
      <PageHeader
        title="Data explorer"
      >
        The features behind every match, simple club profiles, and a StatsBomb 360 freeze-frame demo. Profile and proxy columns are formulas over goals, shots, xG and rest days; no tracking data feeds the model.
      </PageHeader>

      {error ? <div className="mb-8"><ErrorNote message={error} /></div> : null}

      {freezeFrames.length > 0 ? (
        <Section>
          <SectionTitle title="Shot freeze frames">
            Where every player stood at the moment of the shot, from StatsBomb 360 open data for two Euro 2024 matches (not Premier League, not used by the model). Widen the radius to see who was pressing.
          </SectionTitle>
          <FreezeFramePitch events={freezeFrames} />
        </Section>
      ) : null}

      <Section>
        <SectionTitle
          title="Club profiles"
          aside={
            <div className="flex w-full items-center gap-2 sm:w-auto">
              <select aria-label="First club" value={clubA} onChange={(e) => { const v = e.target.value; startTransition(() => setClubA(v)); }} className="field min-w-0 flex-1 sm:w-auto sm:flex-none">
                {teams.map((t) => <option key={t.code} value={t.code}>{t.name}</option>)}
              </select>
              <span className="text-sm text-ink-3">v</span>
              <select aria-label="Second club" value={clubB} onChange={(e) => { const v = e.target.value; startTransition(() => setClubB(v)); }} className="field min-w-0 flex-1 sm:w-auto sm:flex-none">
                {teams.map((t) => <option key={t.code} value={t.code}>{t.name}</option>)}
              </select>
            </div>
          }
        >
          Six indicators from each club's last five matches, on a 0–100 scale. Attack and defence are rescaled Elo; the rest are proxies computed from goals, shots, xG, rest days and corners.
        </SectionTitle>

        <div className="grid grid-cols-1 items-center gap-10 lg:grid-cols-2">
          <ProfileRadar a={profileA} b={profileB} colourA={colourA} colourB={colourB} />
          <div>
            <div className="flex items-center justify-between border-b border-line pb-2.5 text-sm">
              <span className="flex items-center gap-2 font-medium text-ink"><span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: colourA }} />{profileA?.team_name ?? nameOf(clubA)}</span>
              <span className="flex items-center gap-2 font-medium text-ink">{profileB?.team_name ?? nameOf(clubB)}<span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: colourB }} /></span>
            </div>
            {PROFILE_DIMENSIONS.map((d) => {
              const a = profileA?.[d.key];
              const b = profileB?.[d.key];
              return (
                <div key={d.key} className="border-b border-line py-3">
                  <div className="num flex items-baseline justify-between text-sm">
                    <span className="w-10 font-medium text-ink">{num(a, 0)}</span>
                    <span className="text-ink-3">{d.label}</span>
                    <span className="w-10 text-right font-medium text-ink">{num(b, 0)}</span>
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-[3px]" aria-hidden="true">
                    <div className="flex h-1.5 justify-end overflow-hidden rounded-l-full bg-wash">
                      <div className="h-full rounded-l-full transition-[width] duration-500 ease-out" style={{ width: `${a ?? 0}%`, backgroundColor: colourA }} />
                    </div>
                    <div className="flex h-1.5 overflow-hidden rounded-r-full bg-wash">
                      <div className="h-full rounded-r-full transition-[width] duration-500 ease-out" style={{ width: `${b ?? 0}%`, backgroundColor: colourB }} />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </Section>

      <Section className="pb-4">
        <SectionTitle
          title="Match features"
          aside={
            <div className="flex gap-2">
              <button type="button" onClick={applyFilters} disabled={queryLoading} className="btn-primary">
                {queryLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <span className="h-3 w-3 rounded-full border-2 border-lime" aria-hidden="true" />}
                Apply filters
              </button>
              <button type="button" onClick={handleExportCsv} disabled={filteredRecords.length === 0} className="btn-secondary">
                <Download className="h-3.5 w-3.5" strokeWidth={1.75} />
                Export CSV
              </button>
            </div>
          }
        >
          Filter the engineered match features, plot any two against each other, and export what you see.
        </SectionTitle>

        <div className="grid grid-cols-1 gap-x-6 gap-y-5 sm:grid-cols-2 lg:grid-cols-5">
          <label className="block">
            <span className="mb-1.5 block text-xs text-ink-3">Season</span>
            <select value={selectedSeason} onChange={(e) => { const v = e.target.value; startTransition(() => setSelectedSeason(v)); }} className="field">
              <option value="">All seasons</option>
              {seasons.map((s) => <option key={s} value={s}>{s.replace('-', '/')}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="mb-1.5 block text-xs text-ink-3">Club</span>
            <select value={selectedTeam} onChange={(e) => { const v = e.target.value; startTransition(() => setSelectedTeam(v)); }} className="field">
              <option value="">All clubs</option>
              {teams.map((t) => <option key={t.code} value={t.code}>{t.name}</option>)}
            </select>
          </label>
          <div>
            <span className="mb-1.5 block text-xs text-ink-3">Result</span>
            <div className="flex h-[38px] rounded-lg bg-wash p-1" role="radiogroup" aria-label="Result">
              {[{ id: '', label: 'All' }, { id: 'H', label: 'Home' }, { id: 'D', label: 'Draw' }, { id: 'A', label: 'Away' }].map((o) => (
                <button
                  key={o.id}
                  type="button"
                  role="radio"
                  aria-checked={selectedResult === o.id}
                  onClick={() => startTransition(() => setSelectedResult(o.id))}
                  className={`flex-1 rounded-md text-sm transition-all duration-150 ${selectedResult === o.id ? 'bg-paper font-medium text-ink shadow-[0_1px_2px_rgba(12,13,14,0.08)]' : 'text-ink-3 hover:text-ink'}`}
                >
                  {o.label}
                </button>
              ))}
            </div>
          </div>
          <div>
            <div className="mb-1.5 flex justify-between text-xs text-ink-3">
              <span>Matchweeks</span>
              <span className="num text-ink">{minMatchweek}–{maxMatchweek}</span>
            </div>
            <div className="flex h-[38px] items-center gap-3">
              <input type="range" min="1" max={maxMatchweek} value={minMatchweek} onChange={(e) => { const v = parseInt(e.target.value); startTransition(() => setMinMatchweek(v)); }} className="range" aria-label="First matchweek" />
              <input type="range" min={minMatchweek} max="38" value={maxMatchweek} onChange={(e) => { const v = parseInt(e.target.value); startTransition(() => setMaxMatchweek(v)); }} className="range" aria-label="Last matchweek" />
            </div>
          </div>
          <div>
            <div className="mb-1.5 flex justify-between text-xs text-ink-3">
              <span>Elo difference</span>
              <span className="num text-ink">{signed(minEloDiff, 0)} to {signed(maxEloDiff, 0)}</span>
            </div>
            <div className="flex h-[38px] items-center gap-3">
              <input type="range" min="-400" max={maxEloDiff} step="25" value={minEloDiff} onChange={(e) => { const v = parseInt(e.target.value); startTransition(() => setMinEloDiff(v)); }} className="range" aria-label="Minimum Elo difference" />
              <input type="range" min={minEloDiff} max="400" step="25" value={maxEloDiff} onChange={(e) => { const v = parseInt(e.target.value); startTransition(() => setMaxEloDiff(v)); }} className="range" aria-label="Maximum Elo difference" />
            </div>
          </div>
        </div>

        <div className="mt-10 flex flex-wrap items-end gap-3">
          <label className="block">
            <span className="mb-1.5 block text-xs text-ink-3">Horizontal axis</span>
            <select value={scatterX} onChange={(e) => { const v = e.target.value as NumericFeature; startTransition(() => setScatterX(v)); }} className="field w-auto">
              {AXIS_OPTIONS.map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="mb-1.5 block text-xs text-ink-3">Vertical axis</span>
            <select value={scatterY} onChange={(e) => { const v = e.target.value as NumericFeature; startTransition(() => setScatterY(v)); }} className="field w-auto">
              {AXIS_OPTIONS.map((o) => <option key={o.key} value={o.key}>{o.label}</option>)}
            </select>
          </label>
        </div>
        <div className={`mt-4 transition-opacity duration-300 ${queryLoading ? 'opacity-40' : ''}`}>
          <FeatureScatter records={filteredRecords} x={scatterX} y={scatterY} xLabel={xLabel} yLabel={yLabel} />
        </div>

        <div className="mt-12 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <p className="num text-sm text-ink-3">
            {filteredRecords.length} {filteredRecords.length === 1 ? 'fixture' : 'fixtures'} loaded
            {filteredRecords.length > 50 ? '; table shows the first 50' : ''}
          </p>
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-3" strokeWidth={1.75} />
            <input
              type="search"
              placeholder="Search club or match ID"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-lg border border-line-strong bg-paper py-2 pl-8 pr-3 text-sm text-ink placeholder:text-ink-3 focus:border-ink focus:outline-none sm:w-64"
            />
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[880px] text-sm">
            <thead>
              <tr className="border-b border-line text-left">
                <th className="label py-2.5 pr-3 font-medium">Date</th>
                <th className="label py-2.5 pr-3 font-medium">Fixture</th>
                <th className="label py-2.5 pr-3 font-medium">Score</th>
                <th className="label py-2.5 pl-3 text-right font-medium">Elo diff</th>
                <th className="label py-2.5 pl-3 text-right font-medium">xG diff, last 5</th>
                <th className="label py-2.5 pl-3 text-right font-medium">Transition pace</th>
                <th className="label py-2.5 pl-3 text-right font-medium">Compactness H / A</th>
                <th className="label py-2.5 pl-3 text-right font-medium">Sprint load diff</th>
                <th className="label py-2.5 pl-3 text-right font-medium">Congestion edge</th>
              </tr>
            </thead>
            <tbody className="num">
              {filteredRecords.slice(0, 50).map((r) => (
                <tr key={r.match_id} className="border-b border-line/70 transition-colors hover:bg-wash/70">
                  <td className="py-2.5 pr-3 text-ink-3">{r.date}</td>
                  <td className="py-2.5 pr-3">
                    <span className="inline-flex items-center gap-1.5 font-medium text-ink">
                      <KitStrip club={r.home_team_id} />{r.home_team_id}
                      <span className="px-0.5 font-normal text-ink-4">v</span>
                      <KitStrip club={r.away_team_id} />{r.away_team_id}
                    </span>
                  </td>
                  <td className="py-2.5 pr-3 text-ink">
                    {r.home_goals != null && r.away_goals != null ? `${r.home_goals}–${r.away_goals}` : r.result_label ?? '—'}
                  </td>
                  <td className="py-2.5 pl-3 text-right text-ink">{signed(r.elo_diff, 0)}</td>
                  <td className="py-2.5 pl-3 text-right text-ink-2">{signed(r.xg_diff_form_last_5, 2)}</td>
                  <td className="py-2.5 pl-3 text-right text-ink-2">{num(r.tactical_transition_pace_diff, 1, ' s')}</td>
                  <td className="py-2.5 pl-3 text-right text-ink-2">
                    {typeof r.defensive_compactness_home === 'number' && typeof r.defensive_compactness_away === 'number'
                      ? `${Math.round(r.defensive_compactness_home)} / ${Math.round(r.defensive_compactness_away)} m²`
                      : '—'}
                  </td>
                  <td className="py-2.5 pl-3 text-right text-ink-2">{signed(r.high_speed_running_diff, 2)}</td>
                  <td className="py-2.5 pl-3 text-right text-ink-2">{signed(r.shot_box_congestion_edge, 2)}</td>
                </tr>
              ))}
              {filteredRecords.length === 0 ? (
                <tr><td colSpan={9} className="py-12 text-center text-sm text-ink-3">No fixtures match. Clear the search or widen the filters.</td></tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </Section>
    </div>
  );
};
