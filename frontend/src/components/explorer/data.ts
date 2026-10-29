/** Explorer contracts, labels and formatters. Every value shown comes from /api/explorer. */
import { useEffect, useState } from 'react';

export type Row = Record<string, string | number | null>;
export type QueryResult = {
  rows: Row[]; total_matched: number; observations: number; source: string; units: string;
  latest_result: string | null; coverage: Record<string, { available: number; total: number }>; trend: Row[];
};
export type CoverageSeason = { season: string; results: number; xg: number; match_stats: number; odds: number; player_appearances: number };
export type Options = {
  seasons: string[]; teams: string[]; roles: string[]; names: Record<string, string>;
  matches: number; player_rows: number; latest_result: string; coverage_by_season: CoverageSeason[]; note: string;
};
export type FeatureMeta = { group: string; label: string; unit: string; definition: string };
export type Analysis = {
  metrics: Record<string, FeatureMeta>; records: Row[]; total: number; plotted: number; note: string;
  histogram: { from: number; to: number; count: number }[];
  outcomes: { from: number; to: number; count: number; home: number; draw: number; away: number }[];
  summary: null | { count: number; min: number; q25: number; median: number; q75: number; max: number };
};

export async function getJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(url, { signal });
  if (!res.ok) throw new Error(res.status === 422 ? 'That combination of filters is not valid. Adjust the dates or range.' : 'The archive did not answer. Check that the API is running, then try again.');
  return res.json();
}

/** Fetch with abort on change; keeps the previous data visible while the next request runs. */
export function useQuery<T>(url: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  useEffect(() => {
    if (!url) { setData(null); return; }
    const ac = new AbortController();
    setLoading(true); setError('');
    getJson<T>(url, ac.signal).then(setData).catch((e) => { if (e.name !== 'AbortError') setError(e.message); })
      .finally(() => { if (!ac.signal.aborted) setLoading(false); });
    return () => ac.abort();
  }, [url]);
  return { data, error, loading };
}

/** A piece of explorer state mirrored into the URL, so any view can be shared or reloaded. */
export function useParam(key: string, initial: string) {
  const [value, setValue] = useState(() => new URLSearchParams(location.search).get(key) ?? initial);
  useEffect(() => {
    const u = new URL(location.href);
    if (value === initial) u.searchParams.delete(key); else u.searchParams.set(key, value);
    history.replaceState(history.state, '', u);
  }, [key, value, initial]);
  return [value, setValue] as const;
}

export const qs =(params: Record<string, string | number | boolean | undefined | null>) =>
  new URLSearchParams(Object.entries(params).filter(([, v]) => v !== '' && v !== undefined && v !== null && v !== false).map(([k, v]) => [k, String(v)])).toString();

export const num = (v: unknown, digits = 2) =>
  typeof v === 'number' && Number.isFinite(v) ? v.toLocaleString(undefined, { maximumFractionDigits: digits }) : '–';
export const signed = (v: number, digits = 1) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(digits)}`;
export const pct = (v: unknown, digits = 0) => (typeof v === 'number' && Number.isFinite(v) ? `${(v * 100).toFixed(digits)}%` : '–');
export const euros = (v: unknown) => {
  if (typeof v !== 'number' || !Number.isFinite(v)) return '–';
  return v >= 1e9 ? `€${(v / 1e9).toFixed(2)}bn` : `€${Math.round(v / 1e6)}m`;
};
export const ordinal = (n: number) => `${n}${[11, 12, 13].includes(n % 100) ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th'}`;
export const seasonLabel = (s: string) => s.replace(/^(\d{4})-\d{2}(\d{2})$/, '$1/$2');
export const shortDate = (d: unknown) => {
  const t = Date.parse(String(d));
  return Number.isNaN(t) ? String(d ?? '') : new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric' }).format(t);
};

export const ROLE_LABELS: Record<string, string> = {
  GK: 'Goalkeeper', CB: 'Centre-back', FB_WB: 'Full-back / wing-back', DM: 'Defensive midfield',
  CM: 'Central midfield', AM_WING: 'Attacking midfield / winger', ST_CF: 'Striker',
};

/** Statistic name, and what it actually measures. */
export const STATS: Record<string, { label: string; short?: string; definition: string }> = {
  points: { label: 'Points', definition: 'Three for a win, one for a draw, from results. Official deductions are not included.' },
  wins: { label: 'Wins', short: 'W', definition: 'Matches won.' },
  draws: { label: 'Draws', short: 'D', definition: 'Matches drawn.' },
  losses: { label: 'Losses', short: 'L', definition: 'Matches lost.' },
  goals: { label: 'Goals', definition: 'Goals scored. Own goals count for the side that benefits.' },
  conceded: { label: 'Goals conceded', definition: 'Goals the club let in.' },
  xg: { label: 'Expected goals (xG)', short: 'xG', definition: 'Understat expected goals: the summed scoring chance of every shot taken. It describes chances created, not a forecast.' },
  xga: { label: 'xG conceded', short: 'xGA', definition: 'Understat expected goals of the shots the club allowed.' },
  clean_sheets: { label: 'Clean sheets', definition: 'Matches without conceding.' },
  market_points: { label: 'Market-expected points', definition: 'Points Bet365’s pre-closing odds expected, with the margin removed: 3 × win chance + draw chance, summed over matches.' },
  shots: { label: 'Shots', definition: 'All shots, from Football-Data match statistics (Understat for players).' },
  shots_on_target: { label: 'Shots on target', definition: 'Shots that would have scored without a save, from Football-Data.' },
  corners: { label: 'Corners', definition: 'Corners won, from Football-Data.' },
  fouls: { label: 'Fouls committed', definition: 'Fouls committed, from Football-Data.' },
  yellow_cards: { label: 'Yellow cards', definition: 'Yellow cards shown.' },
  red_cards: { label: 'Red cards', definition: 'Red cards shown (a second yellow counts as a red).' },
  assists: { label: 'Assists', definition: 'Understat assists.' },
  xa: { label: 'Expected assists (xA)', short: 'xA', definition: 'Understat expected assists: the chance quality of passes that led to shots.' },
  key_passes: { label: 'Key passes', definition: 'Passes that led directly to a shot, from Understat.' },
  xg_chain: { label: 'xGChain', definition: 'Understat xG of every possession the player touched, including the shot and final pass.' },
  xg_buildup: { label: 'xGBuildup', definition: 'Understat xGChain without the shot and the final pass: build-up contribution.' },
  own_goals: { label: 'Own goals', definition: 'Own goals, from Understat.' },
  minutes: { label: 'Minutes', definition: 'Observed minutes. A missing appearance does not establish injury or non-selection.' },
};

export const TEAM_STATS = ['points', 'goals', 'conceded', 'xg', 'xga', 'clean_sheets', 'shots', 'shots_on_target', 'corners', 'fouls', 'yellow_cards', 'red_cards'];
export const PLAYER_STATS = ['goals', 'assists', 'xg', 'xa', 'shots', 'key_passes', 'xg_chain', 'xg_buildup', 'yellow_cards', 'red_cards'];

/** Outcome colours: home and away as opposite poles, the draw as the neutral midpoint. */
export const OUTCOME = { home: '#1F7A4D', draw: '#A2A5A8', away: '#B42318' } as const;
