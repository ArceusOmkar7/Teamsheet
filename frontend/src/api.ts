import type {
  Team,
  FixtureSummary,
  PredictionResult,
  SystemOverview,
  DataCoverage,
} from './types';

const API_BASE = '/api';

export async function fetchHealth(): Promise<{ status: string; predictor_initialized: boolean; data_quality?: DataCoverage }> {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) {
    throw new Error(`Health check failed (${res.status})`);
  }
  return res.json();
}

export async function fetchTeams(): Promise<Team[]> {
  const res = await fetch(`${API_BASE}/teams`);
  if (!res.ok) {
    throw new Error(`Failed to load teams: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchFixtures(params?: {
  season?: string;
  matchweek?: number;
  team?: string;
  limit?: number;
  offset?: number;
}): Promise<FixtureSummary[]> {
  const query = new URLSearchParams();
  if (params?.season) query.set('season', params.season);
  if (params?.matchweek) query.set('matchweek', String(params.matchweek));
  if (params?.team) query.set('team', params.team);
  if (params?.limit) query.set('limit', String(params.limit));
  if (params?.offset) query.set('offset', String(params.offset));

  const res = await fetch(`${API_BASE}/fixtures?${query.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to load fixtures: ${res.statusText}`);
  }
  return res.json();
}

export async function predictCustomFixture(
  homeTeam: string,
  awayTeam: string,
  horizon: 'pre_lineup' | 'confirmed_lineup' = 'pre_lineup'
): Promise<PredictionResult> {
  const res = await fetch(`${API_BASE}/predict/custom`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      home_team: homeTeam,
      away_team: awayTeam,
      horizon,
    }),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Prediction failed');
  }
  return res.json();
}

export async function predictMatchById(
  matchId: string,
  horizon: 'pre_lineup' | 'confirmed_lineup' = 'pre_lineup'
): Promise<PredictionResult> {
  const res = await fetch(`${API_BASE}/predict/match`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      match_id: matchId,
      horizon,
    }),
  });

  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errorData.detail || 'Match prediction failed');
  }
  return res.json();
}

export async function fetchSystemOverview(): Promise<SystemOverview> {
  const res = await fetch(`${API_BASE}/models/overview`);
  if (!res.ok) {
    throw new Error(`Failed to load system overview: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchFreezeFrames(): Promise<import('./types').FreezeFrameItem[]> {
  const res = await fetch(`${API_BASE}/data/freeze-frames`);
  if (!res.ok) {
    throw new Error(`Failed to load freeze frames: ${res.statusText}`);
  }
  return res.json();
}


export async function fetchUpcomingPredictions(horizon?: string): Promise<import('./types').ScheduledPredictionSlate> {
  const url = horizon ? `${API_BASE}/predictions/upcoming?horizon=${encodeURIComponent(horizon)}` : `${API_BASE}/predictions/upcoming`;
  const res = await fetch(url);
  if (!res.ok) {
    throw new Error(`Failed to load upcoming predictions: ${res.statusText}`);
  }
  return res.json();
}
