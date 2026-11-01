export interface Team {
  code: string;
  name: string;
  is_active?: boolean;
  status?: string;
  last_season?: string;
  is_promoted?: boolean;
}

export interface FixtureSummary {
  match_id: string;
  season: string;
  matchweek: number;
  date: string;
  home_team_code: string;
  home_team_name: string;
  away_team_code: string;
  away_team_name: string;
  home_goals?: number | null;
  away_goals?: number | null;
  home_xg?: number | null;
  away_xg?: number | null;
  venue?: string | null;
  status?: string | null;
  result_label?: string | null;
}

export interface PlayerProjection {
  player_id: string | number;
  name: string;
  role: string;
  position?: string | null;
  position_as_of?: string | null;
  lineup_position?: string | null;
  pitch_x?: number | null;
  pitch_y?: number | null;
  expected_minutes: number;
  starting_probability_pct?: number | null;
  appearance_probability_pct?: number | null;
  projected_fantasy_score: number | null;
  projected_impact_score?: number | null;
  history_as_of?: string | null;
  goal_involvement_pct: number | null;
}

export interface DataCoverage {
  checked_at_utc: string;
  latest_result_date?: string;
  status: string;
  processed_data_complete: boolean;
  processed_matches?: number;
  understat_results_not_in_processed?: number;
  understat_completed_matches?: number;
  football_data_results?: number;
  coverage_source?: 'verified_live_snapshot' | 'raw_understat_cache';
  source_captured_at_utc?: string;
  latest_source_result_date?: string;
  provisionally_finished_results?: number;
  results_awaiting_final_confirmation?: number;
  confirmed_results_not_processed?: number;
  quarantined_player_feature_rows?: number;
  source_gap_reason?: string;
  errors: string[];
  last_ingestion?: {
    started_at_utc: string;
    completed_at_utc: string | null;
    status: string;
    errors: string[];
  } | null;
}

export interface FixtureMetadata {
  match_id: string;
  home_team_code: string;
  away_team_code: string;
  home_team_name: string;
  away_team_name: string;
  date: string;
  matchweek: number;
  venue: string;
  horizon: "pre_lineup" | "confirmed_lineup" | string;
  kickoff_utc?: string | null;
}

export interface TacticalContext {
  home_elo: number;
  away_elo: number;
  elo_diff: number;
  odds_elo_diff?: number | null;
  home_form_points: number;
  away_form_points: number;
  attack_vs_defense_home_edge: number;
  attack_vs_defense_away_edge: number;
}

export interface FairOdds {
  home: number;
  draw: number;
  away: number;
}

export interface OutcomeProbabilities {
  home_win_pct: number;
  draw_pct: number;
  away_win_pct: number;
  fair_odds: FairOdds;
  expected_goal_diff: number;
  over_2_5_pct: number;
  under_2_5_pct: number;
  match_model?: string | null;
}

export interface MarketComparison {
  market_odds: Record<string, number>;
  edges: Record<string, number>;
}

export interface PredictionResult {
  fixture: FixtureMetadata;
  tactical_context: TacticalContext;
  probabilities: OutcomeProbabilities;
  market_comparison: MarketComparison;
  players: {
    home_players: PlayerProjection[];
    away_players: PlayerProjection[];
  };
  relegation_warning?: string | null;
  player_projection_warning?: string | null;
  player_projection_note?: string | null;
  player_eligibility?: Record<string, {
    status: string;
    forecast_date: string;
    historical: boolean;
    roster_as_of?: string | null;
    layout?: { status: string; formation: string | null; source_date: string | null; source_match_id: number | null; note: string };
    availability_as_of?: string | null;
    excluded: { person_id: number; name: string; reason: string }[];
    notes: string[];
  }>;
}

export interface BenchmarkMetric {
  model_name: string;
  display_name: string;
  log_loss?: number | null;
  brier_score?: number | null;
  ece?: number | null;
  accuracy_pct?: number | null;
  macro_f1_pct?: number | null;
  draw_recall_pct?: number | null;
  draw_precision_pct?: number | null;
  notes?: string | null;
}

export interface SystemOverview {
  total_matches: number;
  seasons: string[];
  teams: Team[];
  model_benchmarks: BenchmarkMetric[];
  features_count: {
    pre_lineup_features: number;
    conf_lineup_features: number;
    player_features: number;
    phase5d_features: number;
  };
}

export interface FreezeFramePlayer {
  name: string;
  team: string;
  role: string;
  x: number;
  y: number;
  dist_to_ball?: number;
}

export interface FreezeFrameItem {
  id: string;
  title: string;
  match: string;
  minute: number;
  shooter: FreezeFramePlayer;
  goalkeeper: FreezeFramePlayer;
  distance_m: number;
  angle_deg: number;
  xg_tabular: number;
  xg_freeze_frame: number;
  pressure_defenders_count_3m: number;
  defenders: FreezeFramePlayer[];
  teammates: FreezeFramePlayer[];
  tactical_analysis: string;
}

export interface ScheduledPredictionSlate {
  run_id: string;
  timestamp: string;
  horizon: string;
  total_fixtures: number;
  predictions: PredictionResult[];
  warning?: string;
}
