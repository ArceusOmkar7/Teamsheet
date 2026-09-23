import type {
  Team,
  FixtureSummary,
  PredictionResult,
  SystemOverview,
} from './types';

const API_BASE = '/api';

export async function fetchHealth(): Promise<{ status: string; predictor_initialized: boolean }> {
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

export async function fetchFeaturesSummary(): Promise<import('./types').FeatureSummaryMap> {
  const res = await fetch(`${API_BASE}/data/features/summary`);
  if (!res.ok) {
    throw new Error(`Failed to load feature summaries: ${res.statusText}`);
  }
  return res.json();
}

export async function queryFeatures(params?: {
  season?: string;
  min_matchweek?: number;
  max_matchweek?: number;
  min_elo_diff?: number;
  max_elo_diff?: number;
  result?: string;
  team?: string;
  limit?: number;
}): Promise<import('./types').FeatureQueryResult> {
  const query = new URLSearchParams();
  if (params?.season) query.set('season', params.season);
  if (params?.min_matchweek !== undefined) query.set('min_matchweek', String(params.min_matchweek));
  if (params?.max_matchweek !== undefined) query.set('max_matchweek', String(params.max_matchweek));
  if (params?.min_elo_diff !== undefined) query.set('min_elo_diff', String(params.min_elo_diff));
  if (params?.max_elo_diff !== undefined) query.set('max_elo_diff', String(params.max_elo_diff));
  if (params?.result) query.set('result', params.result);
  if (params?.team) query.set('team', params.team);
  if (params?.limit) query.set('limit', String(params.limit));

  const res = await fetch(`${API_BASE}/data/features/query?${query.toString()}`);
  if (!res.ok) {
    throw new Error(`Failed to query features: ${res.statusText}`);
  }
  return res.json();
}

export async function fetchTeamTacticalProfile(teamCode: string): Promise<import('./types').TacticalProfile> {
  const res = await fetch(`${API_BASE}/data/teams/tactical-profile?team_code=${encodeURIComponent(teamCode)}`);
  if (!res.ok) {
    throw new Error(`Failed to load tactical profile for ${teamCode}: ${res.statusText}`);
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
